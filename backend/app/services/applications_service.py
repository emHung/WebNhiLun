from datetime import datetime, timezone
import csv
import io
from uuid import uuid4
from app.services.pagination import page_result
from app.core.protection import limit
import asyncpg
from fastapi import HTTPException, Request
from fastapi.responses import StreamingResponse
from app.core.security import CurrentUser
from app.schemas import ApplyInput, ReviewInput, ApplicationUpdate
from app.repositories import applications_repository as repository
from app.services.common_service import (
    business_today,
    ensure_open_for_registration,
    ok,
    write_audit,
)


async def apply(
    activity_id: str, payload: ApplyInput, request: Request, user: CurrentUser, db
):
    try:
        async with db.acquire() as conn, conn.transaction():
            activity = await repository.apply_select_activities(conn, activity_id)
            if not activity or activity["status"] in {
                "draft",
                "pending",
                "rejected",
                "Chờ Admin duyệt",
                "Bản nháp",
            }:
                raise HTTPException(
                    404, "Hoạt động không tồn tại hoặc chưa mở đăng ký."
                )
            ensure_open_for_registration(activity)
            if activity["applied"] >= activity["capacity"]:
                raise HTTPException(409, "Hoạt động đã đủ chỉ tiêu.")
            existing = await repository.apply_select_applications(
                conn, activity_id, user.id
            )
            if existing:
                raise HTTPException(409, "Bạn đã có đơn đăng ký cho hoạt động này.")
            app_id = await repository.apply_select_record(conn)
            row = await repository.apply_insert_applications(
                conn,
                app_id,
                activity_id,
                user.id,
                user.name,
                user.email,
                await repository.apply_select_profiles(conn, user.id) or "",
                activity["event_date"].isoformat(),
                payload.shift,
                payload.experience,
                payload.skills,
            )
            await repository.apply_insert_notifications(
                conn,
                f"NOTIF-{uuid4().hex[:12].upper()}",
                user.id,
                "Đã gửi đơn đăng ký thành công",
                f"Bạn đã nộp đơn tham gia '{activity['title']}'. Vui lòng chờ Ban tổ chức xét duyệt.",
                f"/volunteer/dashboard",
                activity_id,
            )
            await write_audit(
                conn, user, "application_submitted", app_id, activity_id, request
            )
            return ok(
                {**dict(row), "activity_id": str(row["activity_id"])},
                "Nộp đơn đăng ký thành công.",
            )
    except asyncpg.UniqueViolationError as exc:
        raise HTTPException(409, "Bạn đã có đơn đăng ký cho hoạt động này.") from exc


async def my_applications(user: CurrentUser, db):
    rows = await repository.my_applications_select_certificates(db, user.id)
    return ok([{**dict(row), "activity_id": str(row["activity_id"])} for row in rows])


async def update_application(
    application_id: str,
    payload: ApplicationUpdate,
    request: Request,
    user: CurrentUser,
    db,
):
    async with db.acquire() as conn, conn.transaction():
        row = await repository.lock_owned_application(conn, application_id, user.id)
        if not row:
            raise HTTPException(404, "Không tìm thấy đơn đăng ký của bạn.")
        if (
            row["status"] != "pending"
            or row["checkin_status"] == "checked_in"
            or row["is_historical"]
        ):
            raise HTTPException(
                409, "Chỉ được sửa đơn đang chờ duyệt, chưa hoàn thành."
            )
        ensure_open_for_registration(
            {
                "status": row["activity_status"],
                "event_date": row["activity_date"],
                "deadline_date": row["deadline_date"],
            }
        )
        fields = {
            key: getattr(payload, key) if key in payload.model_fields_set else row[key]
            for key in ("shift", "experience", "skills")
        }
        updated = await repository.update_pending_application(
            conn, application_id, **fields
        )
        await write_audit(
            conn, user, "application_updated", application_id, None, request
        )
    return ok(dict(updated), "Đã cập nhật đơn đăng ký.")


async def cancel_application(
    application_id: str, request: Request, user: CurrentUser, db
):
    async with db.acquire() as conn, conn.transaction():
        row = await repository.cancel_application_select_applications(
            conn, application_id, user.id
        )
        if not row:
            raise HTTPException(404, "Không tìm thấy đơn đăng ký.")
        if row["checkin_status"] == "checked_in" or row["is_historical"]:
            raise HTTPException(
                409,
                "Không thể hủy đơn đã hoàn thành; liên hệ Ban tổ chức nếu cần điều chỉnh.",
            )
        if row["status"] not in {"pending", "approved"}:
            raise HTTPException(409, "Đơn này không thể hủy.")
        if row["checkin_status"] == "checked_in" and row["user_id"]:
            await repository.cancel_application_delete_certificates(
                conn, application_id
            )
        await repository.cancel_application_update_applications(conn, application_id)
        await repository.cancel_application_insert_notifications(
            conn,
            f"NOTIF-{uuid4().hex[:12].upper()}",
            user.id,
            "Đã hủy đơn đăng ký",
            f"Đơn {application_id} đã được hủy.",
            "/volunteer/dashboard",
            row["activity_id"],
        )
        await write_audit(
            conn, user, "application_cancelled", application_id, None, request
        )
    return ok({"id": application_id, "status": "cancelled"}, "Đã hủy đơn đăng ký.")


async def organizer_applicants(
    activity_id: str | None,
    search: str,
    status: str | None,
    page: int,
    limit: int,
    user: CurrentUser,
    db,
):
    source = "from public.applications ap join public.activities a on a.id=ap.activity_id join public.organizations o on o.id=a.organization_id left join public.profiles p on p.id=ap.user_id"
    where = "where o.owner_id=$1 and ($2::text is null or a.id=$2) and ($3::text is null or ap.status=$3) and ($4='' or concat_ws(' ',ap.user_name,ap.user_email,a.title,ap.id) ilike $4)"
    args = [
        user.id,
        activity_id,
        status,
        f"%{search.strip()}%" if search.strip() else "",
    ]
    async with db.acquire() as conn, conn.transaction(
        isolation="repeatable_read", readonly=True
    ):
        total = await repository.organizer_applicants_select_record(
            conn, *args, source=source, where=where
        )
        rows = await repository.organizer_applicants_select_record_2(
            conn, *args, limit, (page - 1) * limit, source=source, where=where
        )
        stats = await repository.organizer_applicants_select_record_3(
            conn, user.id, source=source
        )
    return ok(page_result(rows, total, page, limit, stats=dict(stats)))


async def export_applicants(activity_id: str, user: CurrentUser, db):
    owns_activity = await repository.export_applicants_select_activities(
        db, activity_id, user.id
    )
    if not owns_activity:
        raise HTTPException(404, "Không tìm thấy hoạt động thuộc tổ chức của bạn.")
    rows = await repository.export_applicants_select_applications(db, activity_id)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        [
            "Mã đơn",
            "Họ tên",
            "Email",
            "Điện thoại",
            "Trạng thái",
            "Ca tham gia",
            "Kinh nghiệm",
            "Kỹ năng",
            "Ngày nộp",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row["id"],
                row["user_name"],
                row["user_email"],
                row["user_phone"],
                row["status_text"] or row["status"],
                row["shift"],
                row["experience"],
                row["skills"],
                row["applied_at"].isoformat(),
            ]
        )
    content = "\ufeff" + output.getvalue()
    return StreamingResponse(
        iter([content]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="applicants-{activity_id}.csv"'
        },
    )


async def review_application(
    application_id: str, payload: ReviewInput, request: Request, user: CurrentUser, db
):
    if payload.decision == "reject" and (not payload.reason):
        raise HTTPException(422, "Vui lòng nhập lý do từ chối.")
    async with db.acquire() as conn, conn.transaction():
        if await repository.organization_status(conn, user.id) != "approved":
            raise HTTPException(
                403, "Tổ chức cần được duyệt trước khi xét duyệt ứng viên."
            )
        row = await repository.review_application_select_applications(
            conn, application_id, user.id
        )
        if not row:
            raise HTTPException(404, "Không tìm thấy đơn thuộc hoạt động của tổ chức.")
        if row["status"] != "pending":
            raise HTTPException(409, "Đơn này đã được xử lý.")
        if payload.decision == "approve":
            ensure_open_for_registration(
                {
                    "status": row["activity_status"],
                    "event_date": row["activity_date"],
                    "deadline_date": None,
                }
            )
            if row["applied"] >= row["capacity"]:
                raise HTTPException(409, "Hoạt động đã đủ chỉ tiêu.")
            status, status_text, reason = ("approved", "Đã duyệt", None)
        else:
            status, status_text, reason = ("rejected", "Từ chối", payload.reason)
        updated = await repository.review_application_update_applications(
            conn, application_id, status, status_text, reason, user.id
        )
        await repository.review_application_insert_notifications(
            conn,
            f"NOTIF-{uuid4().hex[:12].upper()}",
            row["user_id"],
            "success" if payload.decision == "approve" else "warning",
            (
                "Đơn tham gia đã được phê duyệt"
                if payload.decision == "approve"
                else "Đơn tham gia chưa được tiếp nhận"
            ),
            f"{row['activity_title']}: {reason or status_text}",
            "/volunteer/dashboard",
            row["activity_id"],
        )
        await write_audit(
            conn,
            user,
            f"application_{payload.decision}",
            application_id,
            reason,
            request,
        )
    return ok(
        {**dict(updated), "activity_id": str(updated["activity_id"])},
        "Đã cập nhật trạng thái đơn.",
    )


async def checkin_application(
    application_id: str, request: Request, checked_in: bool, user: CurrentUser, db
):
    async with db.acquire() as conn, conn.transaction():
        if await repository.organization_status(conn, user.id) != "approved":
            raise HTTPException(403, "Tổ chức cần được duyệt trước khi điểm danh.")
        row = await repository.checkin_application_select_applications(
            conn, application_id, user.id
        )
        if not row:
            raise HTTPException(404, "Không tìm thấy đơn thuộc tổ chức.")
        if row["status"] != "approved":
            raise HTTPException(409, "Chỉ đơn đã duyệt mới được điểm danh.")
        if checked_in and row["activity_date"] > business_today():
            raise HTTPException(409, "Chưa đến ngày hoạt động để điểm danh.")
        if checked_in and row["checkin_status"] != "checked_in":
            if not row["user_id"]:
                raise HTTPException(
                    409, "Đơn cũ chưa được liên kết với tài khoản xác thực."
                )
            code_number = await repository.checkin_application_select_record(conn)
            year = datetime.now(timezone.utc).year
            code = f"CERT-{year}-{code_number:03d}"
            cert_id = f"CERT-{year}-{code_number:03d}"
            hours = row["activity_hours"]
            await repository.checkin_application_insert_certificates(
                conn,
                cert_id,
                code,
                application_id,
                row["user_id"],
                row["user_name"],
                row["activity_id"],
                row["activity_title"],
                row["organizer_name"],
                hours,
            )
            await repository.checkin_application_update_applications(
                conn, application_id, hours
            )
            await repository.checkin_application_insert_notifications(
                conn,
                f"NOTIF-{uuid4().hex[:12].upper()}",
                row["user_id"],
                "Bạn đã được ghi nhận giờ tình nguyện",
                f"Đã xác nhận {hours} giờ và cấp chứng nhận {code}.",
                "/certificates",
                row["activity_id"],
            )
            result = {"checked_in": True, "certificate_code": code, "hours": hours}
        elif not checked_in and row["checkin_status"] == "checked_in":
            await repository.checkin_application_delete_certificates(
                conn, application_id
            )
            await repository.checkin_application_update_applications_2(
                conn, application_id
            )
            result = {"checked_in": False, "revoked": True}
        else:
            result = {"checked_in": checked_in, "changed": False}
        if result.get("changed", True):
            await write_audit(
                conn,
                user,
                (
                    "application_checked_in"
                    if checked_in
                    else "application_checkin_revoked"
                ),
                application_id,
                None,
                request,
            )
    return ok(result, "Đã cập nhật điểm danh.")
