import csv
import io
from app.core.protection import limit
from fastapi import HTTPException, Request
from fastapi.responses import StreamingResponse
from app.core.security import CurrentUser
from app.schemas import AdminDecision
from app.repositories import administration_repository as repository
from app.services.common_service import ok, write_audit


async def review_activity(
    activity_id: str, payload: AdminDecision, request: Request, user: CurrentUser, db
):
    if payload.decision == "reject" and (not payload.reason):
        raise HTTPException(422, "Vui lòng nhập lý do từ chối.")
    status = "recruiting" if payload.decision == "approve" else "rejected"
    async with db.acquire() as conn, conn.transaction():
        row = await repository.review_activity_update_activities(
            conn, activity_id, status
        )
        if not row:
            raise HTTPException(404, "Không tìm thấy hoạt động chờ duyệt.")
        await write_audit(
            conn,
            user,
            f"activity_{payload.decision}",
            activity_id,
            payload.reason,
            request,
        )
    return ok({**dict(row), "id": str(row["id"])}, "Đã cập nhật trạng thái hoạt động.")


async def admin_pending_activities(user: CurrentUser, db):
    rows = await repository.admin_pending_activities_select_activities(db)
    return ok([{**dict(row), "id": str(row["id"])} for row in rows])


async def admin_audit_logs(limit: int, user: CurrentUser, db):
    rows = await repository.admin_audit_logs_select_audit_logs(db, limit)
    return ok(
        [
            {**dict(row), "actor_id": str(row["actor_id"]) if row["actor_id"] else None}
            for row in rows
        ]
    )


async def admin_metrics(user: CurrentUser, db):
    activities, applications, organizations, pending = (
        await repository.admin_metrics_select_activities(db)
    )
    return ok(
        {
            "activities": activities,
            "applications": applications,
            "organizations": organizations,
            "pending_activities": pending,
        }
    )


async def export_audit_logs(user: CurrentUser, db):
    rows = await repository.export_audit_logs_select_audit_logs(db)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        ["Thời gian", "Người thực hiện", "Hành động", "Đối tượng", "Chi tiết", "IP"]
    )
    for row in rows:
        writer.writerow(
            [
                row["created_at"].isoformat(),
                row["actor"],
                row["action"],
                row["target"],
                row["details"] or "",
                str(row["ip"]) if row["ip"] else "",
            ]
        )
    return StreamingResponse(
        iter(["\ufeff" + output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="audit-logs.csv"'},
    )
