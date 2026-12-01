import asyncio
import urllib.error
import urllib.request
from urllib.parse import quote
from uuid import uuid4
from app.services.uploads import protected_upload
from fastapi import HTTPException, UploadFile
from app.services.supabase_transport import open_supabase
from app.core.config import get_settings
from app.core.security import CurrentUser
from app.schemas import ProfileUpdate
from app.repositories import profiles_repository as repository
from app.services.common_service import ok


async def me(user: CurrentUser, db):
    row = await repository.me_select_profiles(db, user.id)
    return ok(
        {
            **dict(row),
            "aal": user.aal,
            "requires_mfa": user.role == "admin"
            and get_settings().admin_mfa_required
            and (user.aal != "aal2"),
        }
    )


async def my_profile(user: CurrentUser, db):
    row = await repository.my_profile_select_profiles(db, user.id)
    settings = get_settings()
    points = row["verified_hours"] * settings.volunteer_points_per_hour
    thresholds = sorted(
        (int(value) for value in settings.volunteer_rank_thresholds.split(","))
    )
    next_points = next(
        (value for value in thresholds if value > points), max(points, thresholds[-1])
    )
    rank = (
        "Tình nguyện viên mới"
        if points == 0
        else "Tình nguyện viên tích cực" if points < thresholds[0] else "Người lan tỏa"
    )
    return ok(
        {
            **dict(row),
            "id": str(row["id"]),
            "volunteer_points": points,
            "next_rank_points": next_points,
            "rank_title": rank,
        }
    )


async def update_profile(payload: ProfileUpdate, user: CurrentUser, db):
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        return ok(
            {
                "id": str(user.id),
                "role": user.role,
                "name": user.name,
                "email": user.email,
            },
            "Không có thông tin cần cập nhật.",
        )
    if "name" in fields and (not fields["name"].strip()):
        raise HTTPException(422, "Tên không được để trống.")
    for key in ("skills", "interests"):
        if key in fields:
            fields[key] = list(
                dict.fromkeys(
                    (skill.strip()[:100] for skill in fields[key] if skill.strip())
                )
            )
    columns = list(fields)
    assignments = ",".join(
        (f"{column}=${index + 2}" for index, column in enumerate(columns))
    )
    values = [fields[column] for column in columns]
    row = await repository.update_profile_update_profiles(
        db, user.id, *values, assignments=assignments
    )
    return ok({**dict(row), "id": str(row["id"])}, "Đã cập nhật hồ sơ.")


async def upload_avatar(file: UploadFile, user: CurrentUser, db):
    settings = get_settings()
    if not settings.supabase_secret_key:
        raise HTTPException(503, "Storage chưa được cấu hình ở backend.")
    content, mime, extension = await protected_upload(
        db, user.id, file, 2 * 1024 * 1024, document=False
    )
    object_path = f"{user.id}/{uuid4().hex}.{extension}"
    url = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/avatars/{quote(object_path, safe='/')}"
    upload = urllib.request.Request(
        url,
        data=content,
        method="POST",
        headers={
            "apikey": settings.supabase_secret_key,
            "Content-Type": mime,
            "x-upsert": "false",
        },
    )
    try:
        await asyncio.to_thread(lambda: open_supabase(upload, timeout=20).read())
    except urllib.error.HTTPError as exc:
        raise HTTPException(502, "Supabase Storage từ chối tải ảnh lên.") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(502, "Không thể kết nối Supabase Storage.") from exc
    public_url = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/public/avatars/{quote(object_path, safe='/')}"
    return ok({"path": object_path, "url": public_url}, "Đã tải ảnh đại diện lên.")
