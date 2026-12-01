import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import start_local as launcher


class StartupTests(unittest.TestCase):
    def invoke(self, arguments=(), ready_error=None, spawn_error=None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "frontend/node_modules/next").mkdir(parents=True)
            backend = {"SUPABASE_SECRET_KEY": "backend-only-fixture"}
            frontend = {"NEXT_PUBLIC_SUPABASE_URL": "https://fixture.supabase.co"}
            processes = [Mock(pid=n) for n in (101, 102, 103)]
            for process in processes:
                process.stdout = io.StringIO("")
                process.poll.return_value = None
            spawns = processes if not spawn_error else [processes[0], spawn_error]
            readiness = [None, ready_error] if ready_error else None
            with contextlib.ExitStack() as stack:
                for owner, name, value in [
                    (launcher, "ROOT", root),
                    (sys, "argv", ["start_local", *arguments]),
                ]:
                    stack.enter_context(patch.object(owner, name, value))
                stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                stack.enter_context(
                    patch.object(launcher, "needs_setup", return_value=False)
                )
                stack.enter_context(
                    patch.object(
                        launcher,
                        "read_config",
                        return_value=(backend, frontend, 8100, 3100),
                    )
                )
                stack.enter_context(
                    patch.object(
                        launcher.shutil, "which", return_value="fixture-npm.cmd"
                    )
                )
                stack.enter_context(
                    patch.object(launcher.socket, "socket", return_value=MagicMock())
                )
                status = stack.enter_context(
                    patch.object(launcher, "tailscale_status", return_value=True)
                )
                stack.enter_context(patch.object(launcher, "ensure_connected"))
                stack.enter_context(
                    patch.object(
                        launcher, "tailscale_binary", return_value="fixture-tailscale"
                    )
                )
                stack.enter_context(
                    patch.object(
                        launcher.subprocess, "CREATE_NEW_CONSOLE", 16, create=True
                    )
                )
                spawn = stack.enter_context(
                    patch.object(launcher.subprocess, "Popen", side_effect=spawns)
                )
                ready = stack.enter_context(
                    patch.object(launcher, "wait_for_api", side_effect=readiness)
                )
                stop = stack.enter_context(
                    patch.object(launcher, "stop_started_process")
                )
                stack.enter_context(patch.object(launcher.LocalRuntime, "wait_for_web"))
                stack.enter_context(
                    patch.object(launcher.LocalRuntime, "wait_for_public")
                )
                stack.enter_context(
                    patch.object(launcher.LocalRuntime, "monitor", return_value=0)
                )
                result = launcher.main()
            return (
                result,
                spawn.call_args_list,
                ready.call_args_list,
                stop.call_args_list,
                status.call_count,
            )

    def test_default_starts_backend_then_frontend_and_public_api_without_backend_secrets(
        self,
    ):
        result, spawns, readiness, stops, checks = self.invoke()
        self.assertEqual(result, 0)
        self.assertEqual(len(spawns), 3)
        self.assertEqual([call.args[0] for call in readiness], [8100, 8765])
        command = spawns[2].args[0]
        self.assertIn("--tunnel", command)
        self.assertIn("http://127.0.0.1:8100", command)
        self.assertNotIn("SUPABASE_SECRET_KEY", spawns[2].kwargs["env"])
        self.assertEqual(
            spawns[0].kwargs["env"]["SUPABASE_SECRET_KEY"], "backend-only-fixture"
        )
        self.assertEqual([call.args[0].pid for call in stops], [103, 102, 101])
        for call in spawns:
            self.assertEqual(call.kwargs["stdout"], launcher.subprocess.PIPE)
            self.assertEqual(call.kwargs["creationflags"] & 16, 0)
        self.assertEqual(checks, 1)

    def test_local_only_never_opens_funnel(self):
        result, spawns, readiness, stops, checks = self.invoke(["--local-only"])
        self.assertEqual(result, 0)
        self.assertEqual(len(spawns), 2)
        self.assertEqual(len(readiness), 1)
        self.assertEqual(checks, 0)

    def test_check_never_starts_services_or_inspects_tailnet(self):
        result, spawns, readiness, stops, checks = self.invoke(["--check"])
        self.assertEqual(result, 0)
        self.assertEqual((spawns, readiness, stops, checks), ([], [], [], 0))

    def test_proxy_failure_stops_only_new_children_in_reverse_order(self):
        result, spawns, readiness, stops, checks = self.invoke(
            ready_error=ValueError("fixture proxy failure")
        )
        self.assertEqual(result, 1)
        self.assertEqual([call.args[0].pid for call in stops], [103, 102, 101])

    def test_frontend_spawn_failure_stops_backend(self):
        result, spawns, readiness, stops, checks = self.invoke(
            spawn_error=OSError("fixture")
        )
        self.assertEqual(result, 1)
        self.assertEqual([call.args[0].pid for call in stops], [101])

    def test_readiness_retries_until_database_ready(self):
        client = MagicMock()
        client.__enter__.return_value = client
        client.get.side_effect = [
            Mock(status_code=503, json=lambda: {"success": False}),
            Mock(
                status_code=200,
                json=lambda: {"success": True, "data": {"status": "ready"}},
            ),
        ]
        with patch.object(launcher.httpx, "Client", return_value=client), patch.object(
            launcher.time, "sleep"
        ):
            launcher.wait_for_api(8100, 5, Mock(poll=lambda: None))
        self.assertEqual(client.get.call_count, 2)

    def test_readiness_stops_when_process_exits_or_timeout(self):
        with patch.object(launcher.httpx, "Client", return_value=MagicMock()):
            with self.assertRaises(ValueError):
                launcher.wait_for_api(8100, 5, Mock(poll=lambda: 1))
            with patch.object(launcher.time, "monotonic", side_effect=[0, 2]):
                with self.assertRaises(ValueError):
                    launcher.wait_for_api(8100, 1, Mock(poll=lambda: None))
