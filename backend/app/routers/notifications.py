from fastapi import APIRouter
from app.core.protection import limit
from fastapi import Depends, Query
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas import NotificationReadInput
from app.services import notifications_service as service

router = APIRouter(prefix="/api/v1", tags=["notifications"])


@router.get("/notifications/summary")
async def notification_summary(
    user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.notification_summary(user=user, db=db)


@router.get("/notifications")
async def notifications(
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1, le=100),
    search: str = Query("", max_length=200),
    unread: bool | None = None,
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.notifications(
        page=page, limit=limit, search=search, unread=unread, user=user, db=db
    )


@router.post("/notifications/read-all")
async def mark_notifications_read(
    user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.mark_notifications_read(user=user, db=db)


@router.patch("/notifications/{notification_id}")
async def update_notification(
    notification_id: str,
    payload: NotificationReadInput,
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.update_notification(
        notification_id=notification_id, payload=payload, user=user, db=db
    )


@router.get("/me/notifications")
async def my_notifications(
    limit: int = Query(default=20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.my_notifications(limit=limit, user=user, db=db)


@router.patch("/me/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.mark_notification_read(
        notification_id=notification_id, user=user, db=db
    )


@router.post("/me/notifications/read-all")
async def mark_all_notifications_read(
    user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.mark_all_notifications_read(user=user, db=db)
