"""Interactive Tailscale setup with bounded waits and trusted browser destinations."""

import json
import re
import subprocess
import threading
import time
from urllib.parse import urlsplit
import webbrowser


def open_setup_url(text, opened):
    for candidate in re.findall(r"https://[^\s<>\"']+", text):
        try:
            url = urlsplit(candidate)
            port = url.port
        except ValueError:
            continue
        if (
            url.hostname != "login.tailscale.com"
            or port not in (None, 443)
            or url.username
            or url.password
        ):
            continue
        if not (
            url.path.startswith("/a/")
            or url.path == "/f/funnel"
            or url.path.startswith("/admin/")
        ):
            continue
        if candidate not in opened:
            opened.add(candidate)
            try:
                launched = webbrowser.open(candidate)
            except OSError:
                launched = False
            if not launched:
                print(
                    "Open the Tailscale application to finish sign-in/approval.",
                    flush=True,
                )
            else:
                print(
                    "Browser approval requested; finish Tailscale setup in your browser.",
                    flush=True,
                )
        return True
    return False


def ensure_connected(binary, environment, timeout=180):
    if not binary:
        raise RuntimeError(
            "Tailscale is not installed. Install it before starting Funnel."
        )

    def status():
        try:
            result = subprocess.run(
                [binary, "status", "--json"],
                capture_output=True,
                text=True,
                timeout=15,
                env=environment,
            )
        except (OSError, subprocess.TimeoutExpired):
            raise RuntimeError(
                "Tailscale service did not respond; open the Tailscale application."
            ) from None
        try:
            data = json.loads(result.stdout)
            if not isinstance(data, dict):
                raise ValueError("Unexpected status shape")
            return data
        except (ValueError, TypeError):
            raise RuntimeError(
                "Tailscale service unavailable. Open the Tailscale application."
            ) from None

    current = status()
    if current.get("BackendState") == "Running":
        return
    action = "up" if current.get("BackendState") == "Stopped" else "login"
    print(
        "Waiting for Tailscale sign-in/connection in browser. Ctrl+C cancels.",
        flush=True,
    )
    opened = set()
    process = subprocess.Popen(
        [binary, action, f"--timeout={timeout}s"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=environment,
    )

    def read():
        try:
            for line in process.stdout:
                open_setup_url(line, opened)
        finally:
            process.stdout.close()

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            current = status()
            if current.get("BackendState") == "Running":
                return
            open_setup_url(current.get("AuthURL") or "", opened)
            if process.poll() is not None:
                raise RuntimeError(
                    "Tailscale login/connection cancelled or rejected; no services started."
                )
            time.sleep(1)
        raise RuntimeError(
            "Timed out waiting for Tailscale login. Run start.bat again after signing in."
        )
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        reader.join(timeout=1)
