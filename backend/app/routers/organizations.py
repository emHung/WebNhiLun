from fastapi import APIRouter
from fastapi import Depends, File, Query, Request, UploadFile
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_roles
from app.schemas import AdminDecision, OrganizationCreate, OrganizationUpdate
from app.services import organizations_service as service

router = APIRouter(prefix="/api/v1", tags=["organizations"])


@router.patch("/organizer/organization")
async def update_organization(
    payload: OrganizationUpdate,
    request: Request,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.update_organization(payload, request, user, db)


@router.delete("/organizer/organization")
async def withdraw_organization(
    request: Request,
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.withdraw_organization(request, user, db)


@router.get("/organizer/organization")
async def organizer_organization(
    user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.organizer_organization(user=user, db=db)


@router.post("/organizer/organization", status_code=201)
async def register_organization(
    payload: OrganizationCreate,
    request: Request,
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.register_organization(
        payload=payload, request=request, user=user, db=db
    )


@router.post("/organizer/organization/documents")
async def upload_organization_document(
    file: UploadFile = File(...),
    user: CurrentUser = Depends(require_roles("organizer")),
    db=Depends(get_db),
):
    return await service.upload_organization_document(file=file, user=user, db=db)


@router.get("/admin/organizations/{organization_id}/document-url")
async def organization_document_url(
    organization_id: str,
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.organization_document_url(
        organization_id=organization_id, user=user, db=db
    )


@router.get("/admin/organizations")
async def admin_organizations(
    status: str | None = Query(default=None, pattern="^(pending|approved|rejected)$"),
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.admin_organizations(status=status, user=user, db=db)


@router.post("/admin/organizations/{organization_id}/review")
async def review_organization(
    organization_id: str,
    payload: AdminDecision,
    request: Request,
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.review_organization(
        organization_id=organization_id,
        payload=payload,
        request=request,
        user=user,
        db=db,
    )
