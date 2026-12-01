import asyncio
import json
import urllib.error
import urllib.request
from app.core.protection import auth_limit
from fastapi import HTTPException, Request
from app.services.supabase_transport import open_supabase
from app.core.config import get_settings
from app.services.common_service import ok

_demo_accounts = {
    "volunteer": ("an.nguyen@email.com", "demo_password_usr_001"),
    "organizer": ("coordinator@quyxanh.vn", "demo_password_usr_002"),
    "admin": ("admin@volunteerhub.vn", "demo_password_usr_003"),
}


async def demo_login(role: str, request: Request, db):
    from app.core.config import get_settings

    settings = get_settings()
    if (
        role not in _demo_accounts
        or not settings.demo_login_enabled
        or settings.app_env.lower() == "production"
    ):
        raise HTTPException(404, "Đăng nhập demo hiện không khả dụng.")
    email, password_attribute = _demo_accounts[role]
    await auth_limit(db, request, "demo", email, settings.auth_login_limit)
    password = getattr(settings, password_attribute)
    if not password or not settings.supabase_publishable_key:
        raise HTTPException(503, "Tài khoản demo chưa được cấu hình ở backend.")

    def request_session():
        payload = json.dumps({"email": email, "password": password}).encode("utf-8")
        req = urllib.request.Request(
            f"{settings.supabase_url.rstrip('/')}/auth/v1/token?grant_type=password",
            data=payload,
            method="POST",
            headers={
                "apikey": settings.supabase_publishable_key,
                "Content-Type": "application/json",
            },
        )
        try:
            with open_supabase(req, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError("Supabase Auth rejected the demo sign-in") from exc

    try:
        session = await asyncio.to_thread(request_session)
    except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
        raise HTTPException(
            502, "Không thể đăng nhập tài khoản demo với Supabase Auth."
        ) from exc
    return ok(
        {
            "access_token": session["access_token"],
            "refresh_token": session["refresh_token"],
            "expires_in": session.get("expires_in"),
            "token_type": session.get("token_type", "bearer"),
        }
    )
