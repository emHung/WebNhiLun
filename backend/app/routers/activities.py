from fastapi import APIRouter
from app.core.protection import limit
from fastapi import Depends, File, Query, Request, UploadFile
from app.core.database import get_db
from app.core.security import CurrentUser, require_roles
from app.schemas import ActivityCreate
from app.services import activities_service as service

router = APIRouter(prefix="/api/v1", tags=["activities"])


@router.delete("/organizer/activities/{activity_id}")
async def delete_activity_draft(
    activity_id: str,
    request: Request,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.delete_activity_draft(activity_id, request, user, db)


@router.get("/activities")
async def activities(
    search: str | None = None,
    city: str | None = None,
    category: str | None = None,
    featured: bool | None = None,
    time_filter: str | None = Query(None, alias="time", pattern="^(7d|30d)$"),
    status: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1, le=100),
    db=Depends(get_db),
):
    return await service.activities(
        search=search,
        city=city,
        category=category,
        featured=featured,
        time_filter=time_filter,
        status=status,
        page=page,
        limit=limit,
        db=db,
    )


@router.get("/activities/{identifier}")
async def activity_detail(identifier: str, db=Depends(get_db)):
    return await service.activity_detail(identifier=identifier, db=db)


@router.get("/organizer/activities")
async def organizer_activities(
    user: CurrentUser = Depends(require_roles("organizer")), db=Depends(get_db)
):
    return await service.organizer_activities(user=user, db=db)


@router.post("/organizer/activities", status_code=201)
async def create_activity(
    payload: ActivityCreate,
    request: Request,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.create_activity(
        payload=payload, request=request, user=user, db=db
    )


@router.put("/organizer/activities/{activity_id}")
async def save_activity_draft(
    activity_id: str,
    payload: ActivityCreate,
    request: Request,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.save_activity_draft(
        activity_id=activity_id, payload=payload, request=request, user=user, db=db
    )


@router.get("/organizer/activities/{activity_id}")
async def get_activity_draft(
    activity_id: str,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.get_activity_draft(activity_id=activity_id, user=user, db=db)


@router.post("/organizer/activities/{activity_id}/banner")
async def upload_activity_banner(
    activity_id: str,
    file: UploadFile = File(...),
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.upload_activity_banner(
        activity_id=activity_id, file=file, user=user, db=db
    )
