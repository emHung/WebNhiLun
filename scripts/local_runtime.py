"""One-console service supervision; child output is drained, never echoed raw."""

from dataclasses import dataclass
import os
import re
import shutil
import subprocess
import sys
import threading
import time

import httpx


@dataclass
class Service:
    name: str
    url: str
    state: str = "Cho khoi dong"
    process: object = None


class ConsoleDashboard:
    def __init__(self, services, stream=None, public_web=False):
        self.services = services
        self.stream = stream or sys.stdout
        self.public_web = public_web
        self.lock = threading.RLock()
        self.previous = None
        self.notice = ""
        self.interactive = self.stream.isatty()
        if self.interactive and os.name == "nt":
            import ctypes
            from ctypes import wintypes

            kernel = ctypes.windll.kernel32
            kernel.GetStdHandle.argtypes = [wintypes.DWORD]
            kernel.GetStdHandle.restype = wintypes.HANDLE
            kernel.GetConsoleMode.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(wintypes.DWORD),
            ]
            kernel.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            mode = wintypes.DWORD()
            handle = kernel.GetStdHandle(-11)
            self.interactive = bool(
                kernel.GetConsoleMode(handle, ctypes.byref(mode))
                and kernel.SetConsoleMode(handle, mode.value | 4)
            )

    def update(self, name, state=None, url=None):
        with self.lock:
            item = self.services[name]
            if state is not None:
                item.state = state
            if url is not None:
                item.url = url
            self.render()

    def render(self):
        with self.lock:
            rows = [
                (item.name, item.state, item.url) for item in self.services.values()
            ]
            widths = [
                max(
                    len(row[i]) for row in [("DICH VU", "TRANG THAI", "DIA CHI"), *rows]
                )
                for i in range(3)
            ]
            terminal_width = max(
                60, shutil.get_terminal_size(fallback=(110, 25)).columns
            )
            widths[2] = min(
                widths[2], max(16, terminal_width - widths[0] - widths[1] - 10)
            )
            border = "+-" + "-+-".join("-" * width for width in widths) + "-+"
            line = (
                lambda row: "| "
                + " | ".join(
                    (
                        value if len(value) <= width else value[: width - 3] + "..."
                    ).ljust(width)
                    for value, width in zip(row, widths)
                )
                + " |"
            )
            text = "\n".join(
                [
                    "NHILUN - BANG DIEU KHIEN HE THONG",
                    border,
                    line(("DICH VU", "TRANG THAI", "DIA CHI")),
                    border,
                    *[line(row) for row in rows],
                    border,
                    *(
                        ["Web cong khai:" if self.public_web else "Swagger cong khai:", self.services["tunnel"].url]
                        if self.services["tunnel"].url.startswith("https://")
                        else []
                    ),
                    "Ctrl+C: dung toan bo. Giu cua so nay mo khi su dung.",
                    (
                        "Funnel dang cong khai web Next.js + /api/v1."
                        if self.public_web
                        else "Funnel chi cong khai API/docs; web van chay rieng tren may."
                    ),
                    "Log tho duoc an de tranh lo token va du lieu ca nhan.",
                    self.notice,
                ]
            )
            if text != self.previous:
                self.stream.write(
                    ("\x1b[H\x1b[2J" if self.interactive else "\n") + text + "\n"
                )
                self.stream.flush()
                self.previous = text


class LocalRuntime:
    def __init__(self, api_port, web_port, stop_process, local_only=False, public_web=False):
        self.services = {
            "api": Service("FastAPI", f"http://127.0.0.1:{api_port}/docs"),
            "db": Service("Supabase DB", "Ket noi qua FastAPI"),
            "web": Service("Next.js", f"http://127.0.0.1:{web_port}"),
            "tunnel": Service(
                "Tailscale Funnel",
                "Tat" if local_only else "Dang lay URL",
                "Khong bat" if local_only else "Cho khoi dong",
            ),
        }
        self.public_web = public_web
        self.dashboard = ConsoleDashboard(self.services, public_web=public_web)
        self.stop_process = stop_process
        self.started = []
        self.readers = []
        self.public_ready = threading.Event()

    def spawn(self, name, command, cwd, env):
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.services[name].process = process
        self.started.append((name, process))
        self.dashboard.update(name, "Dang khoi dong")
        reader = threading.Thread(
            target=self.drain_output, args=(name, process), daemon=True
        )
        reader.start()
        self.readers.append(reader)
        return process

    def drain_output(self, name, process):
        try:
            for line in process.stdout:
                if name == "tunnel" and line.startswith("Browser approval requested;"):
                    self.dashboard.update("tunnel", "Cho duyet trinh duyet")
                for marker in (
                    "EADDRINUSE",
                    "ECONNREFUSED",
                    "Module not found",
                    "Cannot find module",
                    "Failed to compile",
                ):
                    if marker in line:
                        self.dashboard.notice = f"{self.services[name].name}: {marker}. Kiem tra cau hinh/dependency."
                        self.dashboard.render()
                if name == "tunnel":
                    pattern = (
                        r"\s*(https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net(?::[0-9]+)?)/?\s*"
                        if self.public_web
                        else r"Teacher API: (https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net(?::[0-9]+)?/docs)\s*"
                    )
                    match = re.fullmatch(pattern, line)
                    if match:
                        public_url = match.group(1)
                        self.dashboard.update(
                            "tunnel", "Cong khai HTTPS", public_url
                        )
                        if self.public_web:
                            self.dashboard.update("web", url=public_url)
                        self.public_ready.set()
        finally:
            process.stdout.close()

    def wait_for_web(self, timeout):
        deadline = time.monotonic() + timeout
        process = self.services["web"].process
        with httpx.Client(timeout=3, trust_env=False) as client:
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise ValueError("Next.js stopped during startup.")
                try:
                    response = client.get(self.services["web"].url)
                    if response.status_code in (200, 301, 302, 307, 308):
                        self.dashboard.update("web", "San sang")
                        return
                except httpx.HTTPError:
                    pass
                time.sleep(0.5)
        raise ValueError("Next.js startup timed out.")

    def wait_for_public(self, timeout):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.services["tunnel"].process.poll() is not None:
                raise ValueError("Funnel stopped before publishing its URL.")
            if self.public_ready.wait(0.2):
                return
        raise ValueError("Funnel did not publish its URL in time.")

    def monitor(self, health_interval=5):
        next_health = time.monotonic()
        try:
            with httpx.Client(timeout=2, trust_env=False) as client:
                while True:
                    for name, process in self.started:
                        code = process.poll()
                        if code is not None:
                            self.dashboard.notice = f"Dich vu {self.services[name].name} dung bat ngo (ma {code}); da dung he thong."
                            self.dashboard.update(name, f"Da dung (ma {code})")
                            return 1
                    if time.monotonic() >= next_health:
                        try:
                            response = client.get(
                                self.services["api"].url.replace(
                                    "/docs", "/api/v1/health/ready"
                                )
                            )
                            data = response.json()
                            ready = (
                                response.status_code == 200
                                and data.get("data", {}).get("status") == "ready"
                            )
                        except (httpx.HTTPError, ValueError, AttributeError):
                            ready = False
                        self.dashboard.update(
                            "db", "Da ket noi" if ready else "Mat ket noi"
                        )
                        next_health = time.monotonic() + health_interval
                    time.sleep(0.5)
        except KeyboardInterrupt:
            return 0

    def close(self):
        for name, process in reversed(self.started):
            try:
                self.stop_process(process)
                self.dashboard.update(name, "Da dung")
            except (OSError, subprocess.TimeoutExpired):
                self.dashboard.update(name, "Can dung thu cong")
        self.dashboard.update("db", "Da ngat")
        for reader in self.readers:
            reader.join(timeout=1)
