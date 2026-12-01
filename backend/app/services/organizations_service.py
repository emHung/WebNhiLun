import asyncio
import json
import urllib.error
import urllib.request
from urllib.parse import quote
from uuid import uuid4
from app.services.storage import signed_url
from app.services.uploads import protected_upload
import asyncpg
from fastapi import HTTPException, Request, UploadFile
from app.services.supabase_transport import open_supabase
from app.core.config import get_settings
from app.core.security import CurrentUser
from app.schemas import AdminDecision, OrganizationCreate, OrganizationUpdate
from app.repositories import organizations_repository as repository
from app.services.common_service import ok, write_audit


async def organizer_organization(user: CurrentUser, db):
    row = await repository.organizer_organization_select_organizations(db, user.id)
    return ok(
        {**dict(row), "owner_id": str(row["owner_id"]) if row["owner_id"] else None}
        if row
        else None
    )


async def register_organization(
    payload: OrganizationCreate, request: Request, user: CurrentUser, db
):
    if user.role not in {"volunteer", "organizer"}:
        raise HTTPException(
            403, "Chỉ tài khoản tình nguyện viên mới có thể đăng ký tổ chức."
        )
    organization_id = f"ORG-{uuid4().hex[:10].upper()}"
    try:
        async with db.acquire() as conn, conn.transaction():
            await repository.register_organization_select_profiles(conn, user.id)
            existing = await repository.register_organization_select_organizations(
                conn, user.id
            )
            if existing:
                raise HTTPException(
                    409,
                    f"Tài khoản đã có hồ sơ tổ chức ở trạng thái {existing['status']}.",
                )
            row = await repository.register_organization_insert_organizations(
                conn,
                organization_id,
                user.id,
                payload.name.strip(),
                payload.representative.strip(),
                payload.category.strip(),
                payload.description,
            )
            await repository.register_organization_update_profiles(conn, user.id)
            await write_audit(
                conn,
                user,
                "organization_registered",
                organization_id,
                "Submitted for admin review",
                request,
            )
    except asyncpg.UniqueViolationError as exc:
        raise HTTPException(409, "Tài khoản đã được liên kết với một tổ chức.") from exc
    return ok(
        {**dict(row), "owner_id": str(row["owner_id"]) if row["owner_id"] else None},
        "Hồ sơ tổ chức đã gửi quản trị viên xét duyệt.",
    )


async def update_organization(
    payload: OrganizationUpdate, request: Request, user: CurrentUser, db
):
    async with db.acquire() as conn, conn.transaction():
        previous = await repository.lock_owned_organization(conn, user.id)
        if not previous:
            raise HTTPException(404, "Không tìm thấy tổ chức của bạn.")
        if previous["status"] not in {"pending", "rejected"}:
            raise HTTPException(
                409, "Chỉ hồ sơ chờ duyệt hoặc bị từ chối mới được sửa và gửi lại."
            )
        fields = {
            key: (
                getattr(payload, key)
                if key in payload.model_fields_set
                else previous[key]
            )
            for key in ("name", "representative", "category", "description")
        }
        row = await repository.replace_pending_organization(
            conn, previous["id"], **fields
        )
        await write_audit(
            conn, user, "organization_resubmitted", previous["id"], None, request
        )
    return ok(
        {**dict(row), "owner_id": str(row["owner_id"])},
        "Đã cập nhật hồ sơ và gửi lại để xét duyệt.",
    )


async def withdraw_organization(request: Request, user: CurrentUser, db):
    async with db.acquire() as conn, conn.transaction():
        row = await repository.lock_owned_organization(conn, user.id)
        if not row:
            raise HTTPException(404, "Không tìm thấy tổ chức của bạn.")
        if row["status"] not in {
            "pending",
            "rejected",
        } or await repository.has_activities(conn, row["id"]):
            raise HTTPException(
                409, "Không xóa tổ chức đã duyệt hoặc đã có hoạt động; cần giữ lịch sử."
            )
        await repository.delete_organization(conn, row["id"])
        await repository.restore_volunteer_role(conn, user.id)
        await write_audit(
            conn, user, "organization_withdrawn", row["id"], None, request
        )
    return ok({"id": row["id"], "withdrawn": True}, "Đã rút hồ sơ tổ chức.")


async def upload_organization_document(file: UploadFile, user: CurrentUser, db):
    settings = get_settings()
    if not settings.supabase_secret_key:
        raise HTTPException(503, "Storage chưa được cấu hình ở backend.")
    organization = await repository.upload_organization_document_select_organizations(
        db, user.id
    )
    if not organization:
        raise HTTPException(404, "Tài khoản chưa liên kết với tổ chức.")
    content, mime, extension = await protected_upload(
        db, user.id, file, 15 * 1024 * 1024, document=True
    )
    object_path = f"{user.id}/{organization['id']}/{uuid4().hex}.{extension}"
    url = f"{settings.supabase_url.rstrip('/')}/storage/v1/object/organization-docs/{quote(object_path, safe='/')}"
    request_obj = urllib.request.Request(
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
        await asyncio.to_thread(lambda: open_supabase(request_obj, timeout=20).read())
    except urllib.error.HTTPError as exc:
        raise HTTPException(502, "Supabase Storage từ chối tải tài liệu lên.") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(502, "Không thể kết nối Supabase Storage.") from exc
    await repository.upload_organization_document_update_organizations(
        db,
        organization["id"],
        object_path,
        (file.filename or f"document.{extension}")[:255],
    )
    return ok(
        {"path": object_path, "name": file.filename}, "Đã tải tài liệu tổ chức lên."
    )


async def organization_document_url(organization_id: str, user: CurrentUser, db):
    settings = get_settings()
    if not settings.supabase_secret_key:
        raise HTTPException(503, "Storage chưa được cấu hình ở backend.")
    organization = await repository.organization_document_url_select_organizations(
        db, organization_id
    )
    if not organization or not organization["doc_url"]:
        raise HTTPException(404, "Tổ chức chưa tải tài liệu.")
    path = quote(organization["doc_url"], safe="/")
    sign_request = urllib.request.Request(
        f"{settings.supabase_url.rstrip('/')}/storage/v1/object/sign/organization-docs/{path}",
        data=json.dumps({"expiresIn": 300}).encode(),
        method="POST",
        headers={
            "apikey": settings.supabase_secret_key,
            "Content-Type": "application/json",
        },
    )
    try:
        response = await asyncio.to_thread(
            lambda: open_supabase(sign_request, timeout=10).read()
        )
        result = json.loads(response.decode())
    except (
        urllib.error.URLError,
        TimeoutError,
        urllib.error.HTTPError,
        json.JSONDecodeError,
    ) as exc:
        raise HTTPException(502, "Không thể tạo liên kết xem tài liệu.") from exc
    signed_path = result.get("signedURL") or result.get("signedUrl")
    if not signed_path:
        raise HTTPException(502, "Supabase không trả về liên kết tài liệu.")
    signed_url = (
        signed_path
        if signed_path.startswith("http")
        else f"{settings.supabase_url.rstrip('/')}/storage/v1{signed_path}"
    )
    return ok({"url": signed_url, "expires_in": 300})


async def admin_organizations(status: str | None, user: CurrentUser, db):
    if status:
        rows = await repository.admin_organizations_select_organizations(db, status)
    else:
        rows = await repository.admin_organizations_select_organizations_2(db)
    return ok(
        [
            {**dict(row), "owner_id": str(row["owner_id"]) if row["owner_id"] else None}
            for row in rows
        ]
    )


async def review_organization(
    organization_id: str,
    payload: AdminDecision,
    request: Request,
    user: CurrentUser,
    db,
):
    if payload.decision == "reject" and (not payload.reason):
        raise HTTPException(422, "Vui lòng nhập lý do từ chối.")
    status = "approved" if payload.decision == "approve" else "rejected"
    async with db.acquire() as conn, conn.transaction():
        row = await repository.review_organization_update_organizations(
            conn, organization_id, status
        )
        if not row:
            raise HTTPException(404, "Không tìm thấy tổ chức.")
        if status == "approved" and row["owner_id"]:
            await repository.review_organization_update_profiles(conn, row["owner_id"])
        await write_audit(
            conn,
            user,
            f"organization_{payload.decision}",
            organization_id,
            payload.reason,
            request,
        )
    return ok(
        {**dict(row), "owner_id": str(row["owner_id"]) if row["owner_id"] else None},
        "Đã cập nhật trạng thái tổ chức.",
    )
