"""Run integration tests against a disposable, loopback-only Docker PostgreSQL."""
import asyncio
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.parse import quote
from uuid import uuid4

import asyncpg

ROOT = Path(__file__).resolve().parents[2]
IMAGE = "postgres:17-alpine"


async def prepare(dsn, password):
    connection = None
    for _ in range(30):
        try:
            connection = await asyncpg.connect(dsn, timeout=2, ssl=False)
            break
        except (OSError, asyncpg.PostgresError):
            await asyncio.sleep(1)
    if connection is None:
        raise RuntimeError("Local PostgreSQL did not become ready")
    try:
        await connection.execute((ROOT / "backend/tests/fixtures/supabase_platform_stub.sql").read_text(encoding="utf-8"))
        await connection.execute((ROOT / "supabase/full_schema.sql").read_text(encoding="utf-8"))
        for path in sorted((ROOT / "supabase/migrations").glob("20261019*.sql")):
            await connection.execute(path.read_text(encoding="utf-8"))
        for path in sorted((ROOT / "supabase/migrations").glob("202612*.sql")):
            await connection.execute(path.read_text(encoding="utf-8"))
        # Locally generated hex only; no password supplied by a user is interpolated.
        assert len(password) == 48 and all(c in "0123456789abcdef" for c in password)
        await connection.execute(f"alter role volunteerhub_api password '{password}'")
    finally:
        await connection.close()


def main():
    name = "volunteerhub-teacher-test-" + uuid4().hex[:12]
    password = secrets.token_hex(24)
    env = {**os.environ, "POSTGRES_PASSWORD": password}
    created = False
    try:
        result = subprocess.run(["docker", "run", "--rm", "-d", "--name", name,
            "--label", "codex.task=volunteerhub-teacher-tests", "-e", "POSTGRES_PASSWORD",
            "-e", "POSTGRES_DB=volunteerhub_test", "-p", "127.0.0.1::5432", IMAGE],
            env=env, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise RuntimeError("Docker could not start the isolated database. Check Docker Desktop and the official postgres:17-alpine image.")
        created = True
        result = subprocess.run(["docker", "inspect", "--format", '{{json .NetworkSettings.Ports}}', name],
                                capture_output=True, text=True, check=True, timeout=15)
        port = int(json.loads(result.stdout)["5432/tcp"][0]["HostPort"])
        admin = f"postgresql://postgres:{quote(password)}@127.0.0.1:{port}/volunteerhub_test"
        runtime = admin.replace("//postgres:", "//volunteerhub_api:")
        asyncio.run(prepare(admin, password))
        environment = {**os.environ, "PYTHONPATH": str(ROOT / "backend"),
                       "TEST_POSTGRES_DSN": runtime, "TEST_POSTGRES_ADMIN_DSN": admin}
        print("Isolated PostgreSQL schema ready; running actual HTTP/service/repository workflow.", flush=True)
        result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "backend/tests", "-p", "test_postgres_workflow.py", "-v"],
                                cwd=ROOT, env=environment, timeout=120)
        return result.returncode
    except (RuntimeError, OSError, subprocess.SubprocessError, asyncpg.PostgresError) as error:
        print("Local DB test failed:", type(error).__name__, "(connection values hidden)")
        return 1
    finally:
        if created:
            subprocess.run(["docker", "stop", "--time", "5", name], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=20)


if __name__ == "__main__":
    raise SystemExit(main())
