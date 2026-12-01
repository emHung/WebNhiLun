from app.services.pagination import page_result
from app.core.protection import limit
from fastapi import HTTPException
from app.core.security import CurrentUser
from app.schemas import NotificationReadInput
from app.repositories import notifications_repository as repository
from app.services.common_service import ok


async def notification_summary(user: CurrentUser, db):
    async with db.acquire() as conn, conn.transaction(
        isolation="repeatable_read", readonly=True
    ):
        items = await repository.notification_summary_select_notifications(
            conn, user.id
        )
        unread = await repository.notification_summary_select_notifications_2(
            conn, user.id
        )
    return ok({"items": [dict(row) for row in items], "unread_total": unread})


async def notifications(
    page: int, limit: int, search: str, unread: bool | None, user: CurrentUser, db
):
    where = "where user_id=$1 and ($2::boolean is null or unread=$2) and ($3='' or concat_ws(' ',title,description) ilike $3)"
    args = [user.id, unread, f"%{search.strip()}%" if search.strip() else ""]
    async with db.acquire() as conn, conn.transaction(
        isolation="repeatable_read", readonly=True
    ):
        total = await repository.notifications_select_notifications(
            conn, *args, where=where
        )
        rows = await repository.notifications_select_notifications_2(
            conn, *args, limit, (page - 1) * limit, where=where
        )
        count = await repository.notifications_select_notifications_3(conn, user.id)
    return ok(page_result(rows, total, page, limit, unread_total=count))


async def mark_notifications_read(user: CurrentUser, db):
    await repository.mark_notifications_read_update_notifications(db, user.id)
    return ok({"updated": True}, "Đã đánh dấu tất cả thông báo đã đọc.")


async def update_notification(
    notification_id: str, payload: NotificationReadInput, user: CurrentUser, db
):
    row = await repository.update_notification_update_notifications(
        db, notification_id, user.id, payload.unread
    )
    if not row:
        raise HTTPException(404, "Không tìm thấy thông báo.")
    return ok(dict(row), "Đã cập nhật thông báo.")


async def my_notifications(limit: int, user: CurrentUser, db):
    rows = await repository.my_notifications_select_notifications(db, user.id, limit)
    return ok([{**dict(row), "id": str(row["id"])} for row in rows])


async def mark_notification_read(notification_id: str, user: CurrentUser, db):
    await repository.mark_notification_read_update_notifications(
        db, notification_id, user.id
    )
    return ok({"id": notification_id}, "Đã cập nhật trạng thái thông báo.")


async def mark_all_notifications_read(user: CurrentUser, db):
    await repository.mark_all_notifications_read_update_notifications(db, user.id)
    return ok({"updated": True}, "Đã đánh dấu đã đọc tất cả thông báo.")
