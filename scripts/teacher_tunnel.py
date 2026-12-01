"""Bounded, loopback-only API handoff; never reads application env files."""

import argparse
import asyncio
from dataclasses import dataclass
import logging
import json
from tailscale_browser import open_setup_url, ensure_connected
import math
import re
import shutil
import socket
import subprocess
import sys
import threading
import os
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:
    import httpx
    import uvicorn
    from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
    from starlette.requests import ClientDisconnect, Request
    from starlette.responses import JSONResponse, Response
except ImportError as error:
    raise SystemExit(
        "Missing backend dependency; prepare backend/.venv using docs/05-local-setup.md"
    ) from error


HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}
DOCS = {"/docs", "/redoc", "/openapi.json"}
METHODS = {"GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"}
DOC_CSP = (
    "default-src 'none'; script-src 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; img-src data: https://fastapi.tiangolo.com; "
    "connect-src 'self'; worker-src blob:; frame-ancestors 'none'; base-uri 'none'"
)


@dataclass(frozen=True)
class Config:
    upstream: str = "http://127.0.0.1:8000"
    port: int = 8765
    request_limit: int = 8 * 1024 * 1024
    response_limit: int = 16 * 1024 * 1024
    timeout: float = 30.0
    public_https: bool = False

    def validate(self):
        url = urlsplit(self.upstream)
        if (
            url.scheme != "http"
            or url.hostname != "127.0.0.1"
            or url.username
            or url.password
            or url.path not in {"", "/"}
            or url.query
            or url.fragment
            or not url.port
        ):
            raise ValueError(
                "upstream must be http://127.0.0.1:PORT without path/credentials"
            )
        if not 1024 <= self.port <= 65535 or self.port == url.port:
            raise ValueError("proxy needs a dedicated port between 1024 and 65535")
        if min(
            self.request_limit, self.response_limit, self.timeout
        ) <= 0 or not math.isfinite(self.timeout):
            raise ValueError("limits and timeout must be positive")


def allowed_path(path):
    # Reject ambiguous separators/traversal before httpx normalizes a URL.
    decoded = path
    for _ in range(4):
        expanded = unquote(decoded)
        if expanded == decoded:
            break
        decoded = expanded
    return (
        not decoded.startswith("/api/v1/auth/demo-login")
        and "%" not in decoded
        and "\\" not in decoded
        and "//" not in decoded
        and not any(part in {".", ".."} for part in decoded.split("/"))
        and (decoded in DOCS or decoded == "/api/v1" or decoded.startswith("/api/v1/"))
    )


def filtered_headers(headers, extra=()):
    blocked = HOP | set(extra)
    for value in headers.get_list("connection"):
        blocked.update(part.strip().lower() for part in value.split(","))
    return [
        (key, value)
        for key, value in headers.multi_items()
        if key.lower() not in blocked
        and not key.lower().startswith(("x-forwarded-", "cf-"))
    ]


class TeacherProxy:
    def __init__(self, config, transport=None):
        config.validate()
        self.config = config
        self.transport = transport

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return
        request = Request(scope, receive)
        try:
            async with asyncio.timeout(self.config.timeout):
                response = await self.handle(request)
        except (TimeoutError, httpx.TimeoutException):
            response = JSONResponse(
                {"detail": "Upstream/request timeout"}, status_code=504
            )
        except httpx.HTTPError:
            response = JSONResponse(
                {"detail": "Local API unavailable"}, status_code=502
            )
        except ClientDisconnect:
            return
        response.headers["cache-control"] = "no-store"
        response.headers["x-content-type-options"] = "nosniff"
        response.headers["referrer-policy"] = "no-referrer"
        response.headers["x-frame-options"] = "DENY"
        await response(scope, receive, send)

    async def handle(self, request):
        raw = request.scope.get("raw_path", b"").decode("ascii", errors="replace")
        if not allowed_path(raw) or not allowed_path(request.url.path):
            return JSONResponse({"detail": "Path not exposed"}, status_code=404)
        if request.method not in METHODS:
            return Response(status_code=405)
        if request.url.path in DOCS and request.method not in {"GET", "HEAD"}:
            return Response(status_code=405)
        if request.url.path in {"/docs", "/redoc"}:
            factory = (
                get_swagger_ui_html if request.url.path == "/docs" else get_redoc_html
            )
            response = factory(openapi_url="/openapi.json", title="Teacher API")
            response.headers["content-security-policy"] = DOC_CSP
            if request.method == "HEAD":
                response.body = b""
            return response
        try:
            length = int(request.headers.get("content-length", "0"))
            if length < 0:
                raise ValueError
        except ValueError:
            return Response(status_code=400)
        if length > self.config.request_limit:
            return Response(status_code=413)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > self.config.request_limit:
                return Response(status_code=413)
            body.extend(chunk)
        headers = filtered_headers(
            httpx.Headers(request.headers.raw),
            {"host", "cookie", "content-length", "forwarded", "accept-encoding"},
        )
        headers.append(("accept-encoding", "identity"))
        # Only this dedicated proxy asserts HTTPS. Incoming forwarding claims are discarded.
        if self.config.public_https:
            headers.append(("x-forwarded-proto", "https"))
        url = httpx.URL(self.config.upstream.rstrip("/") + raw).copy_with(
            query=request.scope.get("query_string", b"")
        )
        # A fresh cookie jar per call prevents upstream Set-Cookie leaking across users.
        async with httpx.AsyncClient(
            transport=self.transport,
            trust_env=False,
            follow_redirects=False,
            timeout=self.config.timeout,
        ) as client:
            async with client.stream(
                request.method, url, headers=headers, content=bytes(body)
            ) as upstream:
                location = upstream.headers.get("location")
                if location and location.startswith(
                    self.config.upstream.rstrip("/") + "/"
                ):
                    upstream.headers["location"] = location[
                        len(self.config.upstream.rstrip("/")) :
                    ]
                elif location and (
                    urlsplit(location).scheme or location.startswith("//")
                ):
                    return JSONResponse(
                        {"detail": "External upstream redirect blocked"},
                        status_code=502,
                    )
                if (
                    upstream.headers.get("content-encoding", "identity").lower()
                    != "identity"
                ):
                    return JSONResponse(
                        {"detail": "Unexpected upstream compression"}, status_code=502
                    )
                content = bytearray()
                async for chunk in upstream.aiter_raw():
                    if len(content) + len(chunk) > self.config.response_limit:
                        return JSONResponse(
                            {"detail": "Upstream response too large"}, status_code=502
                        )
                    content.extend(chunk)
                response = Response(bytes(content), status_code=upstream.status_code)
                response.raw_headers = [
                    (key.encode("latin-1"), value.encode("latin-1"))
                    for key, value in filtered_headers(
                        upstream.headers, {"set-cookie", "content-length"}
                    )
                ]
                response.headers["content-length"] = str(len(content))
                return response


async def check_api(config, transport=None):
    proxy = TeacherProxy(config, transport)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=proxy), base_url="http://check"
    ) as client:
        for path, expected in [
            ("/api/v1/health", "ok"),
            ("/api/v1/health/ready", "ready"),
        ]:
            response = await client.get(path)
            try:
                data = response.json()
                valid = (
                    data.get("success") is True
                    and data.get("data", {}).get("status") == expected
                )
            except (ValueError, AttributeError):
                valid = False
            if response.status_code != 200 or not valid:
                raise RuntimeError(
                    f"Local API not ready: {path} HTTP {response.status_code}; check backend/DB (body hidden)"
                )
            print(f"OK {path}")


def is_own_stale_funnel(funnel_data, tunnel_ports=(8765, 3000)):
    if not isinstance(funnel_data, dict) or set(funnel_data.keys()) != {"Foreground"}:
        return False
    foreground = funnel_data.get("Foreground")
    if not isinstance(foreground, dict) or not foreground:
        return False
    if isinstance(tunnel_ports, int):
        ports = (tunnel_ports,)
    else:
        ports = tuple(tunnel_ports)
    targets = {f"http://127.0.0.1:{p}" for p in ports}
    found_handler = False
    for entry in foreground.values():
        if not isinstance(entry, dict):
            return False
        web = entry.get("Web")
        if not isinstance(web, dict) or not web:
            return False
        for site in web.values():
            handlers = site.get("Handlers") if isinstance(site, dict) else None
            if not isinstance(handlers, dict) or not handlers:
                return False
            for handler in handlers.values():
                if not isinstance(handler, dict) or handler.get("Proxy") not in targets:
                    return False
                found_handler = True
    return found_handler


def tailscale_status(binary, allow_setup=False, tunnel_port=8765):
    if not binary:
        print("Tailscale not installed; see docs/09-teacher-tunnel.md")
        return False
    try:

        def inspect(*args):
            result = subprocess.run(
                [binary, *args],
                capture_output=True,
                text=True,
                timeout=15,
                env=tunnel_environment(),
            )
            if result.returncode:
                raise RuntimeError(
                    "Tailscale command failed; check connection in Tailscale app"
                )
            return result.stdout

        inspect("funnel", "--help")
        status = json.loads(inspect("status", "--json"))
        if status.get("BackendState") != "Running":
            raise RuntimeError("Tailscale must be logged in and connected")
        caps = set(status.get("Self", {}).get("Capabilities", [])) | set(
            status.get("Self", {}).get("CapMap", {})
        )
        if "funnel" not in caps and not allow_setup:
            raise RuntimeError("Enable Funnel for this device in Tailscale first")
        funnel_data = json.loads(inspect("funnel", "status", "--json"))
        if funnel_data:
            if allow_setup and is_own_stale_funnel(funnel_data, tunnel_port):
                subprocess.run(
                    [binary, "funnel", "reset"],
                    env=tunnel_environment(),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=15,
                    check=True,
                )
                print("Cleared stale local Tailscale Funnel configuration.")
            else:
                raise RuntimeError(
                    "Existing Serve/Funnel configuration found; refusing to replace it"
                )
        print("Tailscale connected; no existing Serve/Funnel configuration")
        if "funnel" not in caps:
            print(
                "Funnel needs browser approval; the tunnel command will open its setup link."
            )
        return True
    except RuntimeError as error:
        print(str(error))
    except (OSError, subprocess.TimeoutExpired, ValueError, TypeError, AttributeError):
        print("Tailscale validation failed; diagnostics hidden")
    return False


def tailscale_binary():
    installed = shutil.which("tailscale")
    if installed:
        return installed
    installed = (
        Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        / "Tailscale"
        / "tailscale.exe"
    )
    return str(installed) if installed.is_file() else None


def tunnel_environment():
    return {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(
            (
                "SUPABASE_",
                "NEXT_PUBLIC_",
                "SECURITY_",
                "DEMO_",
                "TUNNEL_",
                "CLOUDFLARE_",
                "CF_",
                "TS_",
                "TAILSCALE_",
                "PGPASSWORD",
                "PGPASSFILE",
            )
        )
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Read-only tooling + API health/readiness check",
    )
    parser.add_argument(
        "--tunnel",
        action="store_true",
        help="Explicitly open a public Tailscale Funnel",
    )
    parser.add_argument(
        "--public-https",
        action="store_true",
        help="Assert HTTPS to trusted loopback upstream; implied by --tunnel",
    )
    parser.add_argument(
        "--https-port",
        type=int,
        choices=(443, 8443, 10000),
        default=443,
        help="Public Tailscale HTTPS port",
    )
    parser.add_argument("--upstream", default=Config.upstream)
    parser.add_argument("--port", type=int, default=Config.port)
    parser.add_argument("--request-limit", type=int, default=Config.request_limit)
    parser.add_argument("--response-limit", type=int, default=Config.response_limit)
    parser.add_argument("--timeout", type=float, default=Config.timeout)
    args = parser.parse_args()
    if args.check and args.tunnel:
        parser.error("--check cannot open a tunnel")
    config = Config(
        args.upstream,
        args.port,
        args.request_limit,
        args.response_limit,
        args.timeout,
        args.public_https or args.tunnel,
    )
    logging.getLogger("httpx").disabled = True
    logging.getLogger("httpcore").disabled = True
    try:
        config.validate()
        print(
            f"Python {sys.version.split()[0]}; httpx {httpx.__version__}; uvicorn {uvicorn.__version__}"
        )
        binary = tailscale_binary()
        if args.tunnel:
            ensure_connected(binary, tunnel_environment())
        available = (
            tailscale_status(binary, allow_setup=args.tunnel)
            if args.check or args.tunnel
            else False
        )
        asyncio.run(check_api(config))
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", config.port))
        if args.check:
            if not available:
                raise RuntimeError(
                    "Tailscale Funnel unavailable; local proxy dependencies/API checked"
                )
            print("CHECK PASSED; no listener or public tunnel started")
            return 0
        if args.tunnel and not available:
            raise RuntimeError("Tailscale Funnel unavailable; refusing to start tunnel")
        server = uvicorn.Server(
            uvicorn.Config(
                TeacherProxy(config),
                host="127.0.0.1",
                port=config.port,
                access_log=False,
                proxy_headers=False,
                lifespan="off",
                log_level="warning",
                limit_concurrency=16,
            )
        )
        child = None
        child_lock = threading.Lock()
        stop = threading.Event()
        tunnel_failed = threading.Event()

        def cleanup_child():
            # Both owners may clean up; serialize poll/terminate/wait to avoid races.
            with child_lock:
                if child is None or child.poll() is not None:
                    return
                try:
                    child.terminate()
                except ProcessLookupError:
                    pass
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    try:
                        child.kill()
                    except ProcessLookupError:
                        pass
                    child.wait(timeout=5)

        def tunnel_worker():
            nonlocal child
            opened = set()
            while not stop.wait(0.1):
                if server.started:
                    break
            if stop.is_set():
                return
            try:
                launched = subprocess.Popen(
                    [
                        binary,
                        "funnel",
                        f"--https={args.https_port}",
                        f"http://127.0.0.1:{config.port}",
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    env=tunnel_environment(),
                )
                with child_lock:
                    child = launched
                # Shutdown can finish its first cleanup while Popen is still pending.
                # Do not enter a blocking stdout read after shutdown was requested.
                if stop.is_set():
                    return
                for line in child.stdout:
                    open_setup_url(line, opened)
                    match = re.search(
                        r"https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net(?::[0-9]+)?", line
                    )
                    if match:
                        print(f"Teacher API: {match.group(0)}/docs", flush=True)
                if not stop.is_set():
                    tunnel_failed.set()
                    print("Tailscale Funnel exited; stopping local proxy", flush=True)
                    server.should_exit = True
            except OSError:
                tunnel_failed.set()
                print("Tailscale Funnel launch failed; stopping proxy", flush=True)
                server.should_exit = True
            finally:
                try:
                    cleanup_child()
                finally:
                    if child is not None and child.stdout is not None:
                        child.stdout.close()

        worker = threading.Thread(target=tunnel_worker) if args.tunnel else None
        worker_started = False
        try:
            if worker:
                worker.start()
                worker_started = True
            print(
                f"Proxy: http://127.0.0.1:{config.port}/docs; Ctrl+C stops both processes",
                flush=True,
            )
            server.run()
        finally:
            stop.set()
            try:
                # Stop an already-published child to unblock the stdout reader.
                cleanup_child()
            finally:
                try:
                    if worker_started:
                        # Popen cannot be cancelled: wait for the worker to publish and
                        # reap a late child before the launcher is allowed to exit.
                        worker.join()
                finally:
                    cleanup_child()
        return 1 if tunnel_failed.is_set() else 0
    except (ValueError, OSError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
