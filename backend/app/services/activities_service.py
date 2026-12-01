import asyncio
import json
import urllib.error
import urllib.request
from urllib.parse import quote
from uuid import uuid4
from app.services.uploads import protected_upload
from app.core.protection import limit
from fastapi import HTTPException, Request, UploadFile
from app.services.supabase_transport import open_supabase
from app.core.config import get_settings
from app.core.security import CurrentUser
from app.schemas import ActivityCreate
from app.repositories import activities_repository as repository
from app.services.common_service import business_today, make_slug, ok, write_audit


async def activities(
    search: str | None,
    city: str | None,
    category: str | None,
    featured: bool | None,
    time_filter: str | None,
    status: str | None,
    page: int,
    limit: int,
    db,
):
    where = [
        "status not in ('draft','pending','rejected','Chờ Admin duyệt','Bản nháp')"
    ]
    args: list[object] = []
    for column, value in (("city", city), ("category", category)):
        if value:
            args.append(value)
            where.append(f"{column} = ${len(args)}")
    if search:
        args.append(f"%{search[:100]}%")
        where.append(
            f"(title ilike ${len(args)} or description ilike ${len(args)} or location ilike ${len(args)})"
        )
    if time_filter:
        args.extend([business_today(), 7 if time_filter == "7d" else 30])
        where.append(
            f"event_date between ${len(args) - 1}::date and (${len(args) - 1}::date + ${len(args)}::integer)"
        )
    if status:
        args.append(status)
        where.append(f"status = ${len(args)}")
    if featured is not None:
        args.append(featured)
        where.append(f"featured = ${len(args)}")
    count = await repository.activities_select_activities(db, *args, where=where)
    args.extend([limit, (page - 1) * limit])
    rows = await repository.activities_select_activities_2(
        db, *args, args=args, where=where
    )
    return ok(
        {
            "items": [{**dict(row), "id": str(row["id"])} for row in rows],
            "page": page,
            "limit": limit,
            "total": count,
        }
    )


async def activity_detail(identifier: str, db):
    row = await repository.activity_detail_select_activities(db, identifier)
    if not row:
        raise HTTPException(404, "Không tìm thấy hoạt động.")
    schedule = await repository.activity_detail_select_activity_schedules(db, row["id"])
    return ok(
        {
            **dict(row),
            "id": str(row["id"]),
            "schedule": [dict(item) for item in schedule],
        }
    )


async def organizer_activities(user: CurrentUser, db):
    rows = await repository.organizer_activities_select_activities(db, user.id)
    return ok([{**dict(row), "id": str(row["id"])} for row in rows])


async def store_activity(payload, user, conn, activity_id=None):
    organization = await repository.store_activity_select_organizations(conn, user.id)
    if not organization or (payload.publish and organization["status"] != "approved"):
        raise HTTPException(403, "Tổ chức cần được duyệt trước khi gửi hoạt động.")
    if activity_id:
        previous = await repository.store_activity_select_activities(
            conn, activity_id, user.id
        )
        if not previous:
            raise HTTPException(404, "Không tìm thấy bản nháp.")
        if previous["status"] not in {"draft", "rejected"}:
            if previous["idempotency_key"] == payload.idempotency_key:
                return previous
            raise HTTPException(409, "Chỉ bản nháp mới được chỉnh sửa.")
    elif payload.idempotency_key:
        await repository.store_activity_select_record(
            conn, str(user.id) + str(payload.idempotency_key)
        )
        previous = await repository.store_activity_select_activities_2(
            conn, user.id, payload.idempotency_key
        )
        if previous:
            return previous
    fields = payload.model_dump(exclude={"schedule", "publish"})
    if activity_id and "banner_url" not in payload.model_fields_set:
        fields.pop("banner_url", None)
    fields["draft_payload"] = (
        json.dumps(payload.draft_payload, ensure_ascii=False)
        if payload.draft_payload
        else None
    )
    fields.update(
        organization_id=organization["id"],
        organizer_name=organization["name"],
        organizer_verified=organization["verified"],
        status="pending" if payload.publish else "draft",
    )
    if activity_id:
        columns = list(fields)
        assignment = ",".join(
            (f"{column}=${i + 2}" for i, column in enumerate(columns))
        )
        row = await repository.store_activity_update_activities(
            conn, activity_id, *fields.values(), assignment=assignment
        )
        await repository.store_activity_delete_activity_schedules(conn, activity_id)
    else:
        activity_id = f"ACT-{uuid4().hex[:10].upper()}"
        fields.update(
            id=activity_id,
            slug=f"{make_slug(payload.title)}-{activity_id.lower()}",
            created_by=user.id,
        )
        columns = list(fields)
        binds = ",".join((f"${i + 1}" for i in range(len(columns))))
        row = await repository.store_activity_insert_activities(
            conn, *fields.values(), binds=binds, columns=columns
        )
    for order, item in enumerate(payload.schedule, 1):
        await repository.store_activity_insert_activity_schedules(
            conn, activity_id, order, item.time_frame, item.content
        )
    return row


async def create_activity(
    payload: ActivityCreate, request: Request, user: CurrentUser, db
):
    async with db.acquire() as conn, conn.transaction():
        row = await store_activity(payload, user, conn)
        await write_audit(
            conn, user, "activity_saved", row["id"], row["status"], request
        )
    return ok(dict(row))


async def delete_activity_draft(
    activity_id: str, request: Request, user: CurrentUser, db
):
    async with db.acquire() as conn, conn.transaction():
        row = await repository.lock_owned_activity(conn, activity_id, user.id)
        if not row:
            raise HTTPException(404, "Không tìm thấy hoạt động thuộc tổ chức của bạn.")
        if row["status"] not in {"draft", "rejected"}:
            raise HTTPException(409, "Chỉ xóa bản nháp hoặc hoạt động bị từ chối.")
        if await repository.has_activity_history(conn, activity_id):
            raise HTTPException(
                409, "Hoạt động có đơn hoặc chứng nhận, không thể xóa lịch sử."
            )
        await repository.delete_owned_draft(conn, activity_id)
        await write_audit(
            conn, user, "activity_draft_deleted", activity_id, None, request
        )
    return ok({"id": activity_id, "deleted": True}, "Đã xóa bản nháp.")


async def save_activity_draft(
    activity_id: str, payload: ActivityCreate, request: Request, user: CurrentUser, db
):
    async with db.acquire() as conn, conn.transaction():
        row = await store_activity(payload, user, conn, activity_id)
        await write_audit(
            conn, user, "activity_saved", row["id"], row["status"], request
        )
    return ok(dict(row))


async def get_activity_draft(activity_id: str, user: CurrentUser, db):
    row = await repository.get_activity_draft_select_activities(
        db, activity_id, user.id
    )
    if not row:
        raise HTTPException(404, "Không tìm thấy hoạt động.")
    schedule = await repository.get_activity_draft_select_activity_schedules(
        db, activity_id
    )
    return ok(
        {
            **dict(row),
            "draft_payload": (
                json.loads(row["draft_payload"]) if row["draft_payload"] else None
            ),
            "schedule": [dict(item) for item in schedule],
        }
    )


async def upload_activity_banner(
    activity_id: str, file: UploadFile, user: CurrentUser, db
):
    settings = get_settings()
    if not settings.supabase_secret_key:
        raise HTTPException(503, "Storage chưa được cấu hình ở backend.")
    activity = await repository.upload_activity_banner_select_activities(
        db, activity_id, user.id
    )
    if not activity:
        raise HTTPException(404, "Không tìm thấy hoạt động thuộc tổ chức của bạn.")
    content, mime, extension = await protected_upload(
        db, user.id, file, 10 * 1024 * 1024, document=False
    )
    object_path = f"{user.id}/{activity_id}/{uuid4().hex}.{extension}"
    url = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/activity-banners/{quote(object_path, safe='/')}"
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
    public_url = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/public/activity-banners/{quote(object_path, safe='/')}"
    await repository.upload_activity_banner_update_activities(
        db, activity_id, public_url
    )
    return ok({"path": object_path, "url": public_url}, "Đã tải ảnh hoạt động lên.")
