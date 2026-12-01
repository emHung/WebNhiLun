from fastapi import APIRouter
from app.core.protection import limit
from fastapi import Depends, Query, Request
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_roles
from app.schemas import ApplyInput, ReviewInput, ApplicationUpdate
from app.services import applications_service as service

router = APIRouter(prefix="/api/v1", tags=["applications"])


@router.patch("/me/applications/{application_id}")
async def update_application(
    application_id: str,
    payload: ApplicationUpdate,
    request: Request,
    user: CurrentUser = Depends(require_roles("volunteer")),
    db=Depends(get_db),
):
    return await service.update_application(application_id, payload, request, user, db)


@router.post("/activities/{activity_id}/apply", status_code=201)
async def apply(
    activity_id: str,
    payload: ApplyInput,
    request: Request,
    user: CurrentUser = Depends(require_roles("volunteer")),
    db=Depends(get_db),
):
    return await service.apply(
        activity_id=activity_id, payload=payload, request=request, user=user, db=db
    )


@router.get("/me/applications")
async def my_applications(
    user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.my_applications(user=user, db=db)


@router.post("/me/applications/{application_id}/cancel")
@router.delete("/me/applications/{application_id}")
async def cancel_application(
    application_id: str,
    request: Request,
    user: CurrentUser = Depends(require_roles("volunteer")),
    db=Depends(get_db),
):
    return await service.cancel_application(
        application_id=application_id, request=request, user=user, db=db
    )


@router.get("/organizer/applicants")
async def organizer_applicants(
    activity_id: str | None = None,
    search: str = Query("", max_length=200),
    status: str | None = Query(None, pattern="^(pending|approved|rejected|cancelled)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.organizer_applicants(
        activity_id=activity_id,
        search=search,
        status=status,
        page=page,
        limit=limit,
        user=user,
        db=db,
    )


@router.get("/organizer/export-csv")
async def export_applicants(
    activity_id: str,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.export_applicants(activity_id=activity_id, user=user, db=db)


@router.post("/organizer/applications/{application_id}/review")
async def review_application(
    application_id: str,
    payload: ReviewInput,
    request: Request,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.review_application(
        application_id=application_id,
        payload=payload,
        request=request,
        user=user,
        db=db,
    )


@router.post("/organizer/applications/{application_id}/checkin")
async def checkin_application(
    application_id: str,
    request: Request,
    checked_in: bool = True,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.checkin_application(
        application_id=application_id,
        request=request,
        checked_in=checked_in,
        user=user,
        db=db,
    )
