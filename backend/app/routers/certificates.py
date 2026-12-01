from fastapi import APIRouter
from fastapi import Depends, Request
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_roles
from app.services import certificates_service as service

router = APIRouter(prefix="/api/v1", tags=["certificates"])


@router.get("/me/certificates")
async def my_certificates(
    user: CurrentUser = Depends(require_roles("volunteer")), db=Depends(get_db)
):
    return await service.my_certificates(user=user, db=db)


@router.get("/certificates/verify/{code}")
async def verify_certificate(code: str, request: Request, db=Depends(get_db)):
    return await service.verify_certificate(code=code, request=request, db=db)


@router.get("/certificates/{code}/pdf")
async def download_certificate(
    code: str, user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.download_certificate(code=code, user=user, db=db)
