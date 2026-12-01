"""Opt-in real Supabase acceptance; fixtures are retained with a private manifest."""

import argparse
import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo
import io
import json
from pathlib import Path
import secrets
import sys
import uuid

import httpx
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import get_settings
from app.core.database import connect_db, close_db
from app.main import app
from qa_auth import totp


async def run(apply=False, prepare=False, resume=False):
    if not apply:
        print(
            "Preview: create 3 labelled QA Auth users; MFA QA admin; exercise core APIs and Storage; retain labelled fixtures/audit. No existing account changes."
        )
        return
    settings = get_settings()
    if settings.app_env == "production":
        raise RuntimeError("Acceptance writes are disabled in production")
    if not (prepare or resume) or (prepare and resume):
        raise RuntimeError("Choose --prepare or --resume explicitly with --apply")
    tag = "accept-" + uuid.uuid4().hex[:12]
    manifest = {
        "tag": tag,
        "project": settings.supabase_url,
        "accounts": {},
        "results": [],
    }
    private = ROOT / ".secrets" / (tag + ".json")
    if resume:
        private = max(
            (ROOT / ".secrets").glob("accept-*.json"),
            key=lambda path: path.stat().st_mtime,
        )
        manifest = json.loads(private.read_text(encoding="utf-8"))
        tag = manifest["tag"]
        if manifest["project"] != settings.supabase_url:
            raise RuntimeError("Manifest project differs from current configuration")
    report = ROOT / "docs" / "acceptance-results.json"

    def save():
        private.parent.mkdir(exist_ok=True)
        private.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        report.write_text(
            json.dumps(
                {
                    "tag": tag,
                    "date": "2026-12-01",
                    "transport": "FastAPI ASGI with real JWT/DB/Auth/Storage; no dependency overrides",
                    "results": manifest["results"],
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    async with httpx.AsyncClient(timeout=30, trust_env=False) as auth:

        async def provider(path, body=None, token=None, admin=False, method="POST"):
            headers = {
                "apikey": (
                    settings.supabase_secret_key
                    if admin
                    else settings.supabase_publishable_key
                )
            }
            if token:
                headers["Authorization"] = "Bearer " + token
            response = await auth.request(
                method,
                settings.supabase_url + "/auth/v1" + path,
                headers=headers,
                json=body,
            )
            if response.status_code >= 300:
                raise RuntimeError("Auth provider HTTP " + str(response.status_code))
            return response.json() if response.content else {}

        try:
            for role in ("volunteer", "organizer", "admin"):
                if resume:
                    continue
                email = tag + "-" + role + "@example.test"
                password = secrets.token_urlsafe(24)
                user = await provider(
                    "/admin/users",
                    {
                        "email": email,
                        "password": password,
                        "email_confirm": True,
                        "user_metadata": {"name": tag + " " + role},
                    },
                    admin=True,
                )
                manifest["accounts"][role] = {
                    "id": user["id"],
                    "email": email,
                    "password": password,
                }
                save()
            if prepare:
                print(
                    "Prepared own QA accounts; use verified project administration to promote ONLY manifest admin, then --resume"
                )
                return
            tokens = {}
            for role, account in manifest["accounts"].items():
                session = await provider(
                    "/token?grant_type=password",
                    {"email": account["email"], "password": account["password"]},
                )
                tokens[role] = session["access_token"]
            await connect_db(app)
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://127.0.0.1",
                timeout=30,
            ) as api:

                async def check(
                    label, method, path, expected=200, role=None, body=None, files=None
                ):
                    response = await api.request(
                        method,
                        "/api/v1" + path,
                        headers=(
                            {"Authorization": "Bearer " + tokens[role]} if role else {}
                        ),
                        json=body,
                        files=files,
                    )
                    manifest["results"].append(
                        {
                            "case": label,
                            "method": method,
                            "path": path,
                            "role": role or "anonymous",
                            "expected": expected,
                            "actual": response.status_code,
                            "passed": response.status_code == expected,
                        }
                    )
                    save()
                    print(label, response.status_code)
                    if response.status_code != expected:
                        raise RuntimeError("Acceptance assertion failed: " + label)
                    return response

                await check("DB readiness", "GET", "/health/ready")
                await check("Anonymous admin blocked", "GET", "/admin/metrics", 401)
                await check(
                    "Volunteer admin blocked", "GET", "/admin/metrics", 403, "volunteer"
                )
                await check("Admin AAL1 blocked", "GET", "/admin/metrics", 403, "admin")
                factor = await provider(
                    "/factors",
                    {"factor_type": "totp", "friendly_name": tag},
                    tokens["admin"],
                )
                manifest["test_totp_secret"] = factor["totp"]["secret"]
                save()
                challenge = await provider(
                    "/factors/" + factor["id"] + "/challenge", {}, tokens["admin"]
                )
                verified = await provider(
                    "/factors/" + factor["id"] + "/verify",
                    {
                        "challenge_id": challenge["id"],
                        "code": totp(factor["totp"]["secret"]),
                    },
                    tokens["admin"],
                )
                tokens["admin"] = verified["access_token"]
                await check(
                    "Admin AAL2 accepted", "GET", "/admin/metrics", role="admin"
                )
                for role in tokens:
                    await check("Identity " + role, "GET", "/auth/me", role=role)
                await check(
                    "Profile edit",
                    "PATCH",
                    "/me/profile",
                    role="volunteer",
                    body={"bio": tag},
                )
                await check("Profile read", "GET", "/me/profile", role="volunteer")
                org = (
                    await check(
                        "Organization create",
                        "POST",
                        "/organizer/organization",
                        201,
                        "organizer",
                        {"name": tag, "representative": tag, "category": "Community"},
                    )
                ).json()["data"]["id"]
                await check(
                    "Organization edit",
                    "PATCH",
                    "/organizer/organization",
                    role="organizer",
                    body={"description": tag},
                )
                await check(
                    "Organization approve",
                    "POST",
                    "/admin/organizations/" + org + "/review",
                    role="admin",
                    body={"decision": "approve"},
                )
                today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()
                payload = {
                    "title": tag,
                    "category": "Community",
                    "event_date": today,
                    "event_time": "08:00 - 10:00",
                    "city": "QA",
                    "location": tag,
                    "capacity": 2,
                    "verified_hours": 3,
                    "description": tag,
                    "publish": False,
                    "schedule": [],
                }
                activity = (
                    await check(
                        "Activity create",
                        "POST",
                        "/organizer/activities",
                        201,
                        "organizer",
                        payload,
                    )
                ).json()["data"]["id"]
                manifest["activity"] = activity
                save()
                await check(
                    "Activity edit submit",
                    "PUT",
                    "/organizer/activities/" + activity,
                    role="organizer",
                    body={**payload, "publish": True},
                )
                await check(
                    "Activity approve",
                    "POST",
                    "/admin/activities/" + activity + "/review",
                    role="admin",
                    body={"decision": "approve"},
                )
                await check("Activity public read", "GET", "/activities/" + activity)
                application = (
                    await check(
                        "Apply",
                        "POST",
                        "/activities/" + activity + "/apply",
                        201,
                        "volunteer",
                        {},
                    )
                ).json()["data"]["id"]
                await check(
                    "Duplicate blocked",
                    "POST",
                    "/activities/" + activity + "/apply",
                    409,
                    "volunteer",
                    {},
                )
                await check(
                    "Application edit",
                    "PATCH",
                    "/me/applications/" + application,
                    role="volunteer",
                    body={"experience": tag},
                )
                await check(
                    "Application approve",
                    "POST",
                    "/organizer/applications/" + application + "/review",
                    role="organizer",
                    body={"decision": "approve"},
                )
                result = (
                    await check(
                        "Checkin",
                        "POST",
                        "/organizer/applications/" + application + "/checkin",
                        role="organizer",
                    )
                ).json()["data"]
                code = result["certificate_code"]
                await check("Certificate verify", "GET", "/certificates/verify/" + code)
                pdf = await check(
                    "Certificate PDF storage",
                    "GET",
                    "/certificates/" + code + "/pdf",
                    role="volunteer",
                )
                if not pdf.content.startswith(b"%PDF"):
                    raise RuntimeError("Invalid PDF bytes")
                again = await check(
                    "PDF reused",
                    "GET",
                    "/certificates/" + code + "/pdf",
                    role="volunteer",
                )
                if again.content != pdf.content:
                    raise RuntimeError("PDF cache mismatch")
                await check(
                    "Checkin revoke",
                    "POST",
                    "/organizer/applications/"
                    + application
                    + "/checkin?checked_in=false",
                    role="organizer",
                )
                await check(
                    "Application cancel",
                    "DELETE",
                    "/me/applications/" + application,
                    role="volunteer",
                )
                image = io.BytesIO()
                Image.new("RGB", (16, 16)).save(image, "PNG")
                await check(
                    "Avatar Storage upload",
                    "POST",
                    "/me/avatar",
                    role="volunteer",
                    files={"file": ("qa.png", image.getvalue(), "image/png")},
                )
                for role in tokens:
                    await check("Logout " + role, "POST", "/auth/logout", role=role)
                    await check("Revoked session " + role, "GET", "/auth/me", 401, role)
        finally:
            await close_db(app)
            save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    try:
        asyncio.run(run(args.apply, args.prepare, args.resume))
    except Exception as error:
        print(
            "Stopped:",
            type(error).__name__,
            (
                str(error)
                if isinstance(error, RuntimeError)
                else "private diagnostics hidden"
            ),
        )
        sys.exit(1)
