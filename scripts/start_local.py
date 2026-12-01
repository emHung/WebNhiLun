"""Read local environment files without evaluating them as shell commands."""

import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from urllib.parse import urlsplit

import httpx
from dotenv import dotenv_values
from setup_supabase import SetupError, configure
from teacher_tunnel import tailscale_binary, tailscale_status, tunnel_environment
from local_runtime import LocalRuntime
from tailscale_browser import ensure_connected

ROOT = Path(__file__).resolve().parents[1]


def needs_setup(root):
    fields = [
        (
            "backend/.env",
            (
                "SUPABASE_URL",
                "SUPABASE_PUBLISHABLE_KEY",
                "SUPABASE_SECRET_KEY",
                "SUPABASE_DB_URL",
            ),
        ),
        (
            "frontend/.env.local",
            ("NEXT_PUBLIC_SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY"),
        ),
    ]
    for relative, keys in fields:
        values = dotenv_values(root / relative, interpolate=False)
        for key in keys:
            value = values.get(key) or ""
            if not value or any(
                marker in value
                for marker in ("replace_me", "your-project-ref", "placeholder")
            ):
                return True
    return False


def read_config(root):
    paths = [root / "backend/.env", root / "frontend/.env.local"]
    for path in paths:
        if not path.is_file():
            raise ValueError(f"Missing {path.relative_to(root)}; use its .env.example.")
    backend, frontend = [
        dict(dotenv_values(p, interpolate=False, encoding="utf-8-sig")) for p in paths
    ]
    required = [
        (
            backend,
            [
                "SUPABASE_URL",
                "SUPABASE_PUBLISHABLE_KEY",
                "SUPABASE_SECRET_KEY",
                "SUPABASE_DB_URL",
            ],
        ),
        (
            frontend,
            ["NEXT_PUBLIC_SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY"],
        ),
    ]
    for values, keys in required:
        for key in keys:
            if (
                not values.get(key)
                or "replace_me" in values[key]
                or "your-project-ref" in values[key]
            ):
                raise ValueError(f"Missing or placeholder field: {key}")
    for key in frontend:
        if any(
            word in key.upper()
            for word in ("SECRET", "PASSWORD", "SERVICE_ROLE", "DB_URL")
        ):
            raise ValueError(f"Private field must not be in frontend/.env.local: {key}")
    if backend["SUPABASE_URL"].rstrip("/") != frontend[
        "NEXT_PUBLIC_SUPABASE_URL"
    ].rstrip("/"):
        raise ValueError("Backend and frontend Supabase URLs do not match.")
    if (
        backend["SUPABASE_PUBLISHABLE_KEY"]
        != frontend["NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY"]
    ):
        raise ValueError("Backend and frontend publishable keys do not match.")
    if backend.get("APP_MODE", "simple") != frontend.get(
        "NEXT_PUBLIC_APP_MODE", "simple"
    ):
        raise ValueError("APP_MODE and NEXT_PUBLIC_APP_MODE do not match.")
    api = urlsplit(
        frontend.get("API_INTERNAL_URL")
        or frontend.get("NEXT_PUBLIC_API_BASE_URL")
        or "http://localhost:8000"
    )
    origin = urlsplit(
        (backend.get("FRONTEND_ORIGINS") or "http://localhost:3000")
        .split(",")[0]
        .strip()
    )
    if any(
        url.hostname not in ("localhost", "127.0.0.1") or url.scheme != "http"
        for url in (api, origin)
    ):
        raise ValueError(
            "Local launcher requires HTTP localhost URLs for API and first FRONTEND_ORIGINS entry."
        )
    if backend.get("APP_ENV", "development") == "production":
        raise ValueError("Use a production deployment to run APP_ENV=production.")
    return backend, frontend, api.port or 80, origin.port or 80


def child_env(values):
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(
            (
                "SUPABASE_",
                "NEXT_PUBLIC_",
                "DEMO_",
                "SECURITY_",
                "PG",
                "APP_",
                "API_INTERNAL_URL",
                "FRONTEND_ORIGINS",
            )
        )
    }
    environment.update(
        {key: value for key, value in values.items() if value is not None}
    )
    return environment


def wait_for_api(port, timeout, process):
    deadline = time.monotonic() + timeout
    with httpx.Client(timeout=2, trust_env=False) as client:
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise ValueError("API process stopped before readiness.")
            try:
                response = client.get(f"http://127.0.0.1:{port}/api/v1/health/ready")
                data = response.json()
                if (
                    response.status_code == 200
                    and data.get("success") is True
                    and data.get("data", {}).get("status") == "ready"
                ):
                    return
            except (httpx.HTTPError, ValueError, AttributeError):
                pass
            time.sleep(0.5)
    raise ValueError("API/DB readiness timed out; no public tunnel started.")


def port_is_free(port):
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def free_port(port):
    if port_is_free(port):
        return
    if os.name == "nt":
        result = subprocess.run(
            ["netstat", "-ano", "-p", "tcp"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        pids = set()
        suffix = f":{port}"
        own_pid = str(os.getpid())
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 5 and parts[3].upper() == "LISTENING" and parts[1].endswith(suffix):
                pid = parts[-1]
                if pid.isdigit() and pid not in ("0", own_pid):
                    pids.add(pid)
        for pid in sorted(pids):
            subprocess.run(
                ["taskkill", "/PID", pid, "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
            )
            print(f"Da tat tien trinh cu tren port {port} (PID {pid}).")
        for _ in range(10):
            if port_is_free(port):
                return
            time.sleep(0.2)
    raise ValueError(
        f"Port {port} is already in use. Stop the existing local service first."
    )


def stop_started_process(process):
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
        )
        process.wait(timeout=5)
    else:
        process.terminate()
        process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(
        description="Start local services using separate environment files."
    )
    parser.add_argument(
        "--check", action="store_true", help="Validate only; do not start services."
    )
    parser.add_argument(
        "--setup", action="store_true", help="Configure Supabase, then start services."
    )
    parser.add_argument(
        "--setup-only",
        action="store_true",
        help="Configure and verify Supabase without starting services.",
    )
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Start web/API without public Tailscale Funnel.",
    )
    parser.add_argument(
        "--public-web",
        action="store_true",
        help="Expose Next.js web frontend over Tailscale Funnel instead of API/docs only.",
    )
    parser.add_argument(
        "--ready-timeout",
        type=float,
        default=30,
        help="Seconds to wait for API/DB readiness.",
    )
    parser.add_argument(
        "--tailscale-timeout",
        type=int,
        default=180,
        help="Seconds to finish browser login/Funnel approval.",
    )
    parser.add_argument(
        "--tunnel-port", type=int, default=8765, help="Loopback API proxy port."
    )
    parser.add_argument(
        "--https-port",
        type=int,
        choices=(443, 8443, 10000),
        default=443,
        help="Public Tailscale HTTPS port.",
    )
    args = parser.parse_args()
    if args.check and (args.setup or args.setup_only):
        parser.error("--check cannot be combined with setup options.")
    try:
        if args.setup or args.setup_only or (not args.check and needs_setup(ROOT)):
            configure(ROOT)
        if args.setup_only:
            return 0
        backend, frontend, api_port, web_port = read_config(ROOT)
        npm = shutil.which("npm.cmd")
        node = shutil.which("node")
        if not npm or not node or not (ROOT / "frontend/node_modules/next").is_dir():
            raise ValueError("Install Node.js and run npm ci in frontend first.")
        print("Environment fields checked. No secret values displayed.")
        if args.check:
            return 0
        if api_port == web_port:
            raise ValueError("Backend and frontend ports must differ.")
        if not 1 <= args.ready_timeout <= 300:
            raise ValueError("Readiness timeout must be between 1 and 300 seconds.")
        if not 10 <= args.tailscale_timeout <= 900:
            raise ValueError("Tailscale timeout must be between 10 and 900 seconds.")
        if not 1024 <= args.tunnel_port <= 65535 or args.tunnel_port in (
            api_port,
            web_port,
        ):
            raise ValueError(
                "Tunnel proxy needs a separate port between 1024 and 65535."
            )
        ports = (
            (api_port, web_port)
            if args.local_only or args.public_web
            else (api_port, web_port, args.tunnel_port)
        )
        for port in ports:
            free_port(port)
        if not args.local_only:
            ensure_connected(
                tailscale_binary(), tunnel_environment(), args.tailscale_timeout
            )
            if not tailscale_status(
                tailscale_binary(),
                allow_setup=True,
                tunnel_port=(args.tunnel_port, web_port),
            ):
                raise ValueError(
                    "Tailscale unavailable; use --local-only for private development."
                )
        runtime = LocalRuntime(
            api_port, web_port, stop_started_process, args.local_only, args.public_web
        )
        try:
            runtime.dashboard.render()
            backend_process = runtime.spawn(
                "api",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(api_port),
                    "--no-access-log",
                ],
                cwd=ROOT / "backend",
                env=child_env(backend),
            )
            wait_for_api(api_port, args.ready_timeout, backend_process)
            runtime.dashboard.update("api", "San sang")
            runtime.dashboard.update("db", "Da ket noi")
            runtime.spawn(
                "web",
                [
                    node,
                    str(ROOT / "frontend/node_modules/next/dist/bin/next"),
                    "dev",
                    "--hostname",
                    "127.0.0.1",
                    "--port",
                    str(web_port),
                ],
                cwd=ROOT / "frontend",
                env=child_env(frontend),
            )
            runtime.wait_for_web(args.ready_timeout)
            if not args.local_only:
                if args.public_web:
                    runtime.spawn(
                        "tunnel",
                        [
                            tailscale_binary(),
                            "funnel",
                            f"--https={args.https_port}",
                            str(web_port),
                        ],
                        cwd=ROOT,
                        env=tunnel_environment(),
                    )
                    runtime.wait_for_public(max(args.ready_timeout, args.tailscale_timeout))
                else:
                    tunnel_process = runtime.spawn(
                        "tunnel",
                        [
                            sys.executable,
                            str(ROOT / "scripts/teacher_tunnel.py"),
                            "--tunnel",
                            "--upstream",
                            f"http://127.0.0.1:{api_port}",
                            "--port",
                            str(args.tunnel_port),
                            "--https-port",
                            str(args.https_port),
                        ],
                        cwd=ROOT,
                        env=tunnel_environment(),
                    )
                    wait_for_api(args.tunnel_port, args.ready_timeout, tunnel_process)
                    runtime.wait_for_public(max(args.ready_timeout, args.tailscale_timeout))
            return runtime.monitor()
        finally:
            runtime.close()
    except SetupError as error:
        print(str(error))
        return 1
    except RuntimeError as error:
        print(str(error))
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nStartup cancelled. Any newly started services were asked to stop.")
        return 1
    except (ValueError, OSError):
        print(
            "Startup failed. Check configuration, dependencies and ports. Raw error hidden to protect credentials."
        )
        print("Chạy start.bat --check để kiểm tra cấu hình mà không khởi động dịch vụ.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
