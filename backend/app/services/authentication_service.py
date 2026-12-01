from urllib.parse import urlencode
import httpx
from fastapi import HTTPException, Request
from app.core.config import get_settings
from app.core.protection import auth_limit
from app.core.security import CurrentUser
from app.schemas_auth import AuthLogin, AuthRecovery, AuthRegister
from app.repositories import authentication_repository as repository


async def upstream(path, payload):
    settings = get_settings()
    if not settings.supabase_publishable_key:
        raise HTTPException(503, "Dịch vụ đăng nhập tạm thời không khả dụng.")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                f"{settings.supabase_url.rstrip('/')}/auth/v1/{path}",
                headers={"apikey": settings.supabase_publishable_key},
                json=payload,
            )
    except httpx.HTTPError as error:
        raise HTTPException(
            503, "Dịch vụ đăng nhập tạm thời không khả dụng."
        ) from error
    if response.status_code == 429:
        raise HTTPException(
            429,
            "Bạn thao tác quá nhanh. Vui lòng thử lại sau.",
            headers={"Retry-After": "60"},
        )
    if response.status_code >= 400:
        raise HTTPException(
            400,
            "Không hoàn tất được xác thực. Vui lòng kiểm tra thông tin hoặc thử lại sau.",
        )
    try:
        return response.json()
    except ValueError as error:
        raise HTTPException(
            503, "Dịch vụ đăng nhập tạm thời không khả dụng."
        ) from error


def envelope(data):
    return {"success": True, "data": data}


def callback(request):
    settings = get_settings()
    origin = request.headers.get("origin")
    if origin not in settings.allowed_origins:
        origin = settings.allowed_origins[0]
    suffix = "?next=/auth/reset" if request.url.path.endswith("/recover") else ""
    return f"{origin.rstrip('/')}/auth/callback{suffix}"


async def login(payload: AuthLogin, request: Request, db):
    await auth_limit(
        db, request, "login", str(payload.email), get_settings().auth_login_limit
    )
    return await upstream("token?grant_type=password", payload.model_dump())


async def register(payload: AuthRegister, request: Request, db):
    await auth_limit(
        db, request, "register", str(payload.email), get_settings().auth_register_limit
    )
    return await upstream(
        "signup?" + urlencode({"redirect_to": callback(request)}),
        payload.model_dump(exclude_none=True),
    )


async def recover(payload: AuthRecovery, request: Request, db):
    await auth_limit(
        db, request, "recover", str(payload.email), get_settings().auth_recover_limit
    )
    await upstream(
        "recover?" + urlencode({"redirect_to": callback(request)}), payload.model_dump()
    )
    return {}


async def activity(user: CurrentUser, db):
    settings = get_settings()
    await repository.activity_select_record(
        db,
        user.id,
        user.session_id,
        settings.session_max_age_seconds,
        settings.session_idle_seconds,
    )
    return envelope({"active": True})


async def logout(request: Request, user: CurrentUser):
    settings = get_settings()
    if not settings.supabase_publishable_key:
        raise HTTPException(503, "Dịch vụ đăng nhập tạm thời không khả dụng.")
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=False) as client:
            response = await client.post(
                f"{settings.supabase_url.rstrip('/')}/auth/v1/logout?scope=local",
                headers={
                    "apikey": settings.supabase_publishable_key,
                    "Authorization": request.headers.get("authorization", ""),
                },
            )
    except httpx.HTTPError as error:
        raise HTTPException(
            503, "Không thể kết thúc phiên lúc này. Vui lòng thử lại."
        ) from error
    if not 200 <= response.status_code < 300:
        status = (
            401
            if response.status_code == 401
            else (
                503
                if response.status_code >= 500 or response.status_code < 400
                else 400
            )
        )
        raise HTTPException(
            status, "Không thể kết thúc phiên. Vui lòng kiểm tra và thử lại."
        )
    return envelope({"signed_out": True})
