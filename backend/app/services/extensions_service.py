import asyncio
import urllib.error
import urllib.request
from urllib.parse import quote
from uuid import uuid4
from app.services.storage import upload_document, signed_url
from app.services.pagination import page_result
from app.services.uploads import protected_upload
from app.core.protection import limit
from fastapi import HTTPException, Request, UploadFile
from app.services.supabase_transport import open_supabase
from app.core.config import get_settings
from app.core.security import CurrentUser
from app.schemas import FavoriteInput, ThemeUpdate, StoryInput, AdminDeleteStoryInput
from app.repositories import extensions_repository as repository
from app.services.common_service import ok, write_audit


async def my_favorites(user: CurrentUser, db):
    rows = await repository.my_favorites_select_favorites(db, user.id)
    return ok([{**dict(row), "id": str(row["id"])} for row in rows])


async def add_favorite(payload: FavoriteInput, user: CurrentUser, db):
    exists = await repository.add_favorite_select_activities(db, payload.activity_id)
    if not exists:
        raise HTTPException(404, "Không tìm thấy hoạt động.")
    await repository.add_favorite_insert_favorites(db, user.id, payload.activity_id)
    return ok({"activity_id": payload.activity_id}, "Đã lưu hoạt động.")


async def remove_favorite(activity_id: str, user: CurrentUser, db):
    await repository.remove_favorite_delete_favorites(db, user.id, activity_id)
    return ok({"activity_id": activity_id}, "Đã bỏ lưu hoạt động.")


async def admin_stories_stats(user: CurrentUser, db):
    async with db.acquire() as conn:
        total_stories = await repository.admin_stories_stats_select_stories(conn)
        total_likes = await repository.admin_stories_stats_select_story_likes(conn)
        categories = await repository.admin_stories_stats_select_stories_2(conn)
    return ok(
        {
            "total_stories": total_stories or 0,
            "total_likes": total_likes or 0,
            "categories": [dict(c) for c in categories],
        }
    )


async def admin_stories(
    page: int, limit: int, search: str, category: str, user: CurrentUser, db
):
    where = "where ($1='all' or s.category=$1) and ($2='' or concat_ws(' ', s.title, s.body, coalesce(p.name, s.author_name), p.email) ilike $2)"
    source = "from public.stories s left join public.profiles p on p.id=s.user_id"
    args = [category, f"%{search.strip()}%" if search.strip() else ""]
    async with db.acquire() as conn, conn.transaction(
        isolation="repeatable_read", readonly=True
    ):
        total = await repository.admin_stories_select_record(
            conn, *args, source=source, where=where
        )
        rows = await repository.admin_stories_select_story_likes(
            conn, *args, limit, (page - 1) * limit, source=source, where=where
        )
    return ok(page_result(rows, total, page, limit))


async def admin_delete_story(
    story_id: str,
    request: Request,
    payload: AdminDeleteStoryInput | None,
    user: CurrentUser,
    db,
):
    async with db.acquire() as conn, conn.transaction():
        story = await repository.admin_delete_story_select_stories(conn, story_id)
        if not story:
            raise HTTPException(404, "Không tìm thấy câu chuyện.")
        await repository.admin_delete_story_delete_stories(conn, story_id)
        reason = (
            payload.reason.strip()
            if payload and payload.reason
            else "Quản trị viên xóa bài viết vi phạm."
        )
        await write_audit(
            conn,
            user,
            "admin_delete_story",
            story_id,
            f"Tiêu đề: {story['title']} | Tác giả: {story['author_name'] or 'Ẩn danh'} | Lý do: {reason}",
            request,
        )
    return ok({"id": story_id}, "Đã xóa câu chuyện và lưu nhật ký thành công.")


async def admin_themes(user: CurrentUser, db):
    rows = await repository.admin_themes_select_system_themes(db)
    return ok([{**dict(row), "id": int(row["id"])} for row in rows])


async def create_theme(payload: ThemeUpdate, request: Request, user: CurrentUser, db):
    async with db.acquire() as conn, conn.transaction():
        row = await repository.create_theme_insert_system_themes(
            conn,
            payload.name.strip(),
            payload.primary_color,
            payload.cta_color,
            payload.cta_hover_color,
            payload.surface_color,
            payload.mode,
            payload.meaning,
        )
        await write_audit(
            conn, user, "theme_created", str(row["id"]), payload.name, request
        )
    return ok({**dict(row), "id": int(row["id"])}, "Đã tạo bảng màu.")


async def activate_theme(theme_id: int, request: Request, user: CurrentUser, db):
    async with db.acquire() as conn, conn.transaction():
        row = await repository.activate_theme_select_system_themes(conn, theme_id)
        if not row:
            raise HTTPException(404, "Không tìm thấy giao diện màu.")
        await repository.activate_theme_update_system_themes(conn)
        active = await repository.activate_theme_update_system_themes_2(conn, theme_id)
        await write_audit(conn, user, "theme_activated", str(theme_id), None, request)
    return ok({**dict(active), "id": int(active["id"])}, "Đã áp dụng giao diện màu.")


async def update_theme(
    theme_id: int, payload: ThemeUpdate, request: Request, user: CurrentUser, db
):
    async with db.acquire() as conn, conn.transaction():
        row = await repository.update_theme_update_system_themes(
            conn,
            theme_id,
            payload.name.strip(),
            payload.primary_color,
            payload.cta_color,
            payload.cta_hover_color,
            payload.surface_color,
            payload.mode,
            payload.meaning,
        )
        if not row:
            raise HTTPException(404, "Không tìm thấy giao diện màu.")
        await write_audit(conn, user, "theme_updated", str(theme_id), None, request)
    return ok({**dict(row), "id": int(row["id"])}, "Đã lưu cấu hình giao diện.")


async def stories(page: int, limit: int, search: str, category: str, db):
    where = "where ($1='all' or s.category=$1) and ($2='' or concat_ws(' ', s.title, s.body, coalesce(p.name, s.author_name)) ilike $2)"
    source = "from public.stories s left join public.profiles p on p.id=s.user_id"
    args = [category, f"%{search.strip()}%" if search.strip() else ""]
    async with db.acquire() as conn, conn.transaction(
        isolation="repeatable_read", readonly=True
    ):
        total = await repository.stories_select_record(
            conn, *args, source=source, where=where
        )
        rows = await repository.stories_select_story_likes(
            conn, *args, limit, (page - 1) * limit, source=source, where=where
        )
    return ok(page_result(rows, total, page, limit))


async def share_story(payload: StoryInput, user: CurrentUser, db):
    if not payload.title.strip() or not payload.body.strip():
        raise HTTPException(422, "Nội dung không được để trống.")
    row = await repository.share_story_insert_stories(
        db,
        user.id,
        payload.title.strip(),
        payload.body.strip(),
        payload.category,
        user.name,
        user.avatar_url or "/legacy/images/profile-avatar.jpg",
        payload.thumbnail_url or "/legacy/images/profile-cover.jpg",
    )
    return ok(dict(row))


async def upload_story_image(file: UploadFile, user: CurrentUser, db):
    settings = get_settings()
    if not settings.supabase_secret_key:
        raise HTTPException(503, "Storage chưa được cấu hình ở backend.")
    content, mime, extension = await protected_upload(
        db, user.id, file, 10 * 1024 * 1024, document=False
    )
    object_path = f"stories/{user.id}/{uuid4().hex}.{extension}"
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
    return ok(
        {"path": object_path, "url": public_url},
        "Đã tải ảnh câu chuyện lên thành công.",
    )


async def like_story(story_id: str, liked: bool, user: CurrentUser, db):
    if not await repository.like_story_select_stories(db, story_id):
        raise HTTPException(404, "Không tìm thấy câu chuyện.")
    if liked:
        await repository.like_story_insert_story_likes(db, story_id, user.id)
    else:
        await repository.like_story_delete_story_likes(db, story_id, user.id)
    return ok({"liked": liked})


async def my_story_likes(user: CurrentUser, db):
    return ok(
        [
            r["story_id"]
            for r in await repository.my_story_likes_select_story_likes(db, user.id)
        ]
    )


async def profile_documents(user: CurrentUser, db):
    return ok(
        [
            dict(row)
            for row in await repository.profile_documents_select_profile_documents(
                db, user.id
            )
        ]
    )


async def add_profile_document(file: UploadFile, user: CurrentUser, db):
    path = await upload_document("profile-docs", str(user.id), file, db)
    row = await repository.add_profile_document_insert_profile_documents(
        db, user.id, (file.filename or "Tài liệu")[:255], path
    )
    return ok(dict(row))


async def profile_document_url(document_id: str, user: CurrentUser, db):
    from uuid import UUID

    try:
        identifier = UUID(document_id)
    except ValueError:
        raise HTTPException(422, "Mã tài liệu không hợp lệ.")
    path = await repository.profile_document_url_select_profile_documents(
        db, identifier, user.id
    )
    if not path:
        raise HTTPException(404, "Không tìm thấy tài liệu của bạn.")
    return ok({"url": await signed_url("profile-docs", path)})
