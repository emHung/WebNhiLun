from fastapi import APIRouter
from app.core.protection import limit
from fastapi import Depends, Query, Request
from app.core.database import get_db
from app.core.security import CurrentUser, require_roles
from app.schemas import AdminDecision
from app.services import administration_service as service

router = APIRouter(prefix="/api/v1", tags=["administration"])


@router.post("/admin/activities/{activity_id}/review")
async def review_activity(
    activity_id: str,
    payload: AdminDecision,
    request: Request,
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.review_activity(
        activity_id=activity_id, payload=payload, request=request, user=user, db=db
    )


@router.get("/admin/activities/pending")
async def admin_pending_activities(
    user: CurrentUser = Depends(require_roles("admin")), db=Depends(get_db)
):
    return await service.admin_pending_activities(user=user, db=db)


@router.get("/admin/audit-logs")
async def admin_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.admin_audit_logs(limit=limit, user=user, db=db)


@router.get("/admin/metrics")
async def admin_metrics(
    user: CurrentUser = Depends(require_roles("admin")), db=Depends(get_db)
):
    return await service.admin_metrics(user=user, db=db)


@router.get("/admin/audit-logs/export")
async def export_audit_logs(
    user: CurrentUser = Depends(require_roles("admin")), db=Depends(get_db)
):
    return await service.export_audit_logs(user=user, db=db)
