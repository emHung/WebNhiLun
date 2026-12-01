from fastapi import APIRouter
from fastapi import Depends, File, UploadFile
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas import ProfileUpdate
from app.services import profiles_service as service

router = APIRouter(prefix="/api/v1", tags=["profiles"])


@router.get("/auth/me")
async def me(user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    return await service.me(user=user, db=db)


@router.get("/me/profile")
async def my_profile(user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    return await service.my_profile(user=user, db=db)


@router.patch("/me/profile")
async def update_profile(
    payload: ProfileUpdate,
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.update_profile(payload=payload, user=user, db=db)


@router.post("/me/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.upload_avatar(file=file, user=user, db=db)
