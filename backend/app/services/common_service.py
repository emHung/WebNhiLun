from datetime import datetime, timezone
import re
from uuid import uuid4
from zoneinfo import ZoneInfo
from fastapi import HTTPException, Request
from app.core.security import CurrentUser
from app.repositories import common_repository as repository


def ok(data, message: str | None = None):
    return {
        "success": True,
        "data": data,
        "message": message,
        "meta": {"timestamp": datetime.now(timezone.utc).isoformat()},
    }


async def write_audit(
    conn,
    user: CurrentUser,
    action: str,
    target: str,
    details: str | None = None,
    request: Request | None = None,
):
    ip = None
    await repository.write_audit_insert_audit_logs(
        conn,
        f"LOG-{uuid4().hex[:12].upper()}",
        user.id,
        user.role,
        action,
        target,
        details,
        ip,
    )


def business_today():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()


def ensure_open_for_registration(activity):
    if activity["status"] not in {
        "recruiting",
        "upcoming",
        "Đang tuyển",
        "Sắp diễn ra",
        "Đang tuyển TNV",
    }:
        raise HTTPException(409, "Hoạt động không còn tuyển tình nguyện viên.")
    if activity["event_date"] < business_today():
        raise HTTPException(409, "Hoạt động đã kết thúc.")
    if activity.get("deadline_date") and activity["deadline_date"] < business_today():
        raise HTTPException(409, "Đã hết hạn đăng ký.")


def make_slug(value: str) -> str:
    value = value.casefold().strip()
    value = re.sub("[^\\w\\s-]", "", value, flags=re.UNICODE)
    return re.sub("[-\\s]+", "-", value).strip("-") or uuid4().hex[:10]
