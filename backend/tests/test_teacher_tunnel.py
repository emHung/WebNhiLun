"""Offline HTTP contract tests; no app imports, credentials, or external traffic."""

import importlib.util
import asyncio
from pathlib import Path
import sys
import unittest
import threading
from unittest.mock import AsyncMock, Mock, MagicMock, patch
from types import SimpleNamespace

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
spec = importlib.util.spec_from_file_location(
    "teacher_tunnel", Path(__file__).resolve().parents[2] / "scripts/teacher_tunnel.py"
)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


class TeacherTunnelTests(unittest.IsolatedAsyncioTestCase):
    async def call(self, handler, path="/api/v1/health", config=None, **kwargs):
        app = module.TeacherProxy(
            config or module.Config(), httpx.MockTransport(handler)
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://proxy"
        ) as client:
            return await client.request(kwargs.pop("method", "GET"), path, **kwargs)

    def reply(self, status=200, body=b"ok", headers=None):
        return httpx.Response(status, headers=headers, stream=httpx.ByteStream(body))

    async def test_auth_query_and_forwarding(self):
        def handler(request):
            self.assertEqual(request.headers["authorization"], "Bearer test-only")
            self.assertEqual(request.url.query, b"page=2")
            self.assertNotIn("cookie", request.headers)
            self.assertNotIn("forwarded", request.headers)
            self.assertNotIn("x-forwarded-for", request.headers)
            self.assertEqual(request.headers["x-forwarded-proto"], "https")
            return self.reply(
                headers={"set-cookie": "hidden=yes", "x-auth-action": "mfa"}
            )

        response = await self.call(
            handler,
            "/api/v1/auth/me?page=2",
            module.Config(public_https=True),
            headers={
                "authorization": "Bearer test-only",
                "cookie": "secret=yes",
                "forwarded": "proto=http",
                "x-forwarded-proto": "http",
                "x-forwarded-for": "fake",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("set-cookie", response.headers)
        self.assertEqual(response.headers["x-auth-action"], "mfa")

    async def test_default_does_not_assert_https(self):
        def handler(request):
            self.assertNotIn("x-forwarded-proto", request.headers)
            return self.reply()

        self.assertEqual(
            (
                await self.call(handler, headers={"x-forwarded-proto": "https"})
            ).status_code,
            200,
        )

    async def test_blocked_paths(self):
        def forbidden(request):
            self.fail("blocked path reached upstream")

        for path in [
            "/",
            "/.env",
            "/api/v10",
            "/mcp",
            "/docs/extra",
            "/api/v1/%252e%252e/private",
        ]:
            with self.subTest(path=path):
                self.assertEqual((await self.call(forbidden, path)).status_code, 404)

    async def test_docs_and_schema(self):
        for path in ["/docs", "/redoc"]:
            response = await self.call(
                lambda r: self.fail("local docs must not call upstream"), path
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn("https://cdn.jsdelivr.net", response.text)
            self.assertIn("/openapi.json", response.text)
            self.assertIn(
                "connect-src 'self'", response.headers["content-security-policy"]
            )
        response = await self.call(
            lambda r: self.reply(body=b'{"openapi":"3.1.0"}'), "/openapi.json"
        )
        self.assertEqual(response.json()["openapi"], "3.1.0")

    async def test_request_limits_known_and_chunked(self):
        async def chunks():
            yield b"123"
            yield b"456"

        for content in [b"123456", chunks()]:
            response = await self.call(
                lambda r: self.fail("oversize sent upstream"),
                config=module.Config(request_limit=4),
                method="POST",
                content=content,
            )
            self.assertEqual(response.status_code, 413)

    async def test_response_limit_and_compression(self):
        response = await self.call(
            lambda r: self.reply(body=b"12345"), config=module.Config(response_limit=4)
        )
        self.assertEqual(response.status_code, 502)
        response = await self.call(
            lambda r: self.reply(headers={"content-encoding": "gzip"})
        )
        self.assertEqual(response.status_code, 502)

    async def test_redirect_never_followed(self):
        calls = []

        def handler(request):
            calls.append(request.url)
            return self.reply(
                307, headers={"location": "https://example.invalid/private"}
            )

        self.assertEqual((await self.call(handler)).status_code, 502)
        self.assertEqual(len(calls), 1)

    async def test_demo_login_is_not_exposed_and_local_redirect_is_relative(self):
        response = await self.call(
            lambda r: self.fail("demo endpoint forwarded"),
            "/api/v1/auth/demo-login/admin",
        )
        self.assertEqual(response.status_code, 404)
        response = await self.call(
            lambda r: self.reply(
                307, headers={"location": "http://127.0.0.1:8000/api/v1/activities"}
            )
        )
        self.assertEqual(response.headers["location"], "/api/v1/activities")

    async def test_upstream_failures(self):
        for error, expected in [
            (httpx.ConnectError("hidden"), 502),
            (httpx.ReadTimeout("hidden"), 504),
        ]:

            def handler(request):
                raise error

            self.assertEqual((await self.call(handler)).status_code, expected)

    async def test_total_deadline(self):
        async def handler(request):
            await asyncio.sleep(0.05)
            return self.reply()

        self.assertEqual(
            (await self.call(handler, config=module.Config(timeout=0.01))).status_code,
            504,
        )

    async def test_auth_error_and_hop_headers_preserved_safely(self):
        response = await self.call(
            lambda r: self.reply(
                401,
                headers={
                    "www-authenticate": "Bearer",
                    "connection": "x-private",
                    "x-private": "hidden",
                    "content-security-policy": "default-src 'none'",
                },
            )
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["www-authenticate"], "Bearer")
        self.assertNotIn("x-private", response.headers)
        self.assertNotIn("connection", response.headers)
        self.assertEqual(
            response.headers["content-security-policy"], "default-src 'none'"
        )

    async def test_ready_success_and_failure(self):
        def handler(request):
            status = "ready" if request.url.path.endswith("ready") else "ok"
            return httpx.Response(
                200,
                stream=httpx.ByteStream(
                    ('{"success":true,"data":{"status":"' + status + '"}}').encode()
                ),
            )

        await module.check_api(module.Config(), httpx.MockTransport(handler))
        with self.assertRaisesRegex(RuntimeError, "not ready"):
            await module.check_api(
                module.Config(), httpx.MockTransport(lambda r: self.reply(503))
            )

    def test_config_rejects_nonlocal_or_same_port(self):
        for upstream in [
            "http://example.com:8000",
            "http://127.0.0.1:8765",
            "http://127.0.0.1:8000/path",
            "http://user:pass@127.0.0.1:8000",
        ]:
            with self.assertRaises(ValueError):
                module.Config(upstream=upstream).validate()


class TeacherTunnelLifecycleTests(unittest.TestCase):
    def test_preflight_requires_connected_account_and_funnel_permission(self):
        import json

        for state, capabilities, expected in [
            ("Running", ["funnel"], True),
            ("NeedsLogin", ["funnel"], False),
            ("Running", [], False),
        ]:
            outputs = [
                "Funnel help",
                json.dumps(
                    {"BackendState": state, "Self": {"Capabilities": capabilities}}
                ),
                "{}",
            ]
            with patch.object(
                module.subprocess,
                "run",
                side_effect=[SimpleNamespace(returncode=0, stdout=s) for s in outputs],
            ) as run:
                self.assertEqual(module.tailscale_status("fake-tailscale"), expected)
                for call in run.call_args_list:
                    self.assertNotIn("reset", call.args[0])
                    self.assertNotIn("up", call.args[0])

    def test_preflight_preserves_existing_routes(self):
        outputs = [
            "help",
            '{"BackendState":"Running","Self":{"Capabilities":["funnel"]}}',
            '{"TCP":{"443":{"HTTPS":true}}}',
        ]
        with patch.object(
            module.subprocess,
            "run",
            side_effect=[SimpleNamespace(returncode=0, stdout=s) for s in outputs],
        ) as run:
            self.assertFalse(module.tailscale_status("fake-tailscale"))
            self.assertEqual(
                run.call_args_list[-1].args[0],
                ["fake-tailscale", "funnel", "status", "--json"],
            )

    def test_preflight_hides_raw_diagnostics(self):
        with patch.object(
            module.subprocess,
            "run",
            return_value=SimpleNamespace(
                returncode=1, stdout="private account diagnostic"
            ),
        ), patch("builtins.print") as output:
            self.assertFalse(module.tailscale_status("fake-tailscale"))
            self.assertNotIn("private account diagnostic", str(output.call_args_list))

    def test_child_environment_removes_provider_credentials(self):
        with patch.dict(
            module.os.environ,
            {
                "TS_AUTHKEY": "fixture",
                "TAILSCALE_API_KEY": "fixture",
                "SUPABASE_SECRET_KEY": "fixture",
                "APP_VISIBLE": "ok",
            },
        ):
            env = module.tunnel_environment()
        self.assertEqual(env["APP_VISIBLE"], "ok")
        self.assertTrue(
            all(
                key not in env
                for key in ("TS_AUTHKEY", "TAILSCALE_API_KEY", "SUPABASE_SECRET_KEY")
            )
        )

    def test_shutdown_reaps_child_created_after_cleanup_started(self):
        # Hold Popen beyond the old 0.5s join window. No executable or socket is used.
        for needs_kill in (False, True):
            with self.subTest(needs_kill=needs_kill):
                entered = threading.Event()
                joining = threading.Event()
                release = threading.Event()
                done = threading.Event()
                real_thread = threading.Thread
                state = {"returncode": None}
                child = Mock()
                child.stdout = MagicMock()
                child.stdout.__iter__.side_effect = AssertionError(
                    "read stdout after stop"
                )
                child.poll.side_effect = lambda: state["returncode"]

                def wait(timeout):
                    if needs_kill and not child.kill.called:
                        raise module.subprocess.TimeoutExpired(
                            "fake-tailscale", timeout
                        )
                    state["returncode"] = 0
                    return 0

                child.wait.side_effect = wait

                def popen(*args, **kwargs):
                    self.assertEqual(
                        args[0],
                        [
                            "fake-tailscale",
                            "funnel",
                            "--https=443",
                            "http://127.0.0.1:8765",
                        ],
                    )
                    entered.set()
                    if not release.wait(5):
                        raise RuntimeError("test did not release fake Popen")
                    return child

                class Worker(real_thread):
                    def join(self, timeout=None):
                        joining.set()
                        return super().join(timeout)

                server = Mock(started=True)
                server.run.side_effect = lambda: self.assertTrue(entered.wait(2))
                results = []
                errors = []

                def run():
                    try:
                        results.append(module.main())
                    except BaseException as error:
                        errors.append(error)
                    finally:
                        done.set()

                launcher = real_thread(target=run)
                with (
                    patch.object(sys, "argv", ["teacher_tunnel.py", "--tunnel"]),
                    patch.object(
                        module, "tailscale_binary", return_value="fake-tailscale"
                    ),
                    patch.object(module, "tailscale_status", return_value=True),
                    patch.object(module, "ensure_connected"),
                    patch.object(module, "check_api", new=AsyncMock()),
                    patch.object(module, "tunnel_environment", return_value={}),
                    patch.object(module, "socket", SimpleNamespace(socket=MagicMock())),
                    patch.object(module.uvicorn, "Server", return_value=server),
                    patch.object(module.subprocess, "Popen", side_effect=popen),
                    patch.object(module.threading, "Thread", Worker),
                ):
                    launcher.start()
                    try:
                        self.assertTrue(joining.wait(2), "shutdown never joined worker")
                        self.assertFalse(
                            done.wait(0.7), "launcher exited while Popen was pending"
                        )
                    finally:
                        release.set()
                        launcher.join(3)
                self.assertFalse(launcher.is_alive(), "shutdown failed to finish")
                self.assertEqual(errors, [])
                self.assertEqual(results, [0])
                child.terminate.assert_called_once_with()
                self.assertEqual(child.wait.call_count, 2 if needs_kill else 1)
                self.assertEqual(child.kill.call_count, int(needs_kill))
                child.stdout.__iter__.assert_not_called()
                child.stdout.close.assert_called_once_with()
