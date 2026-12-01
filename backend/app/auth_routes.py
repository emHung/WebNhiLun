from fastapi import Depends, Request
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from fastapi import APIRouter
from app.schemas_auth import (
    CaptchaSecurity,
    AuthEmail,
    AuthLogin,
    AuthMetadata,
    AuthRecovery,
    AuthRegister,
)
from app.services import authentication_service as service

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


@router.post("/logout")
async def logout(request: Request, user: CurrentUser = Depends(get_current_user)):
    return await service.logout(request, user)


@router.post("/login")
async def login(payload: AuthLogin, request: Request, db=Depends(get_db)):
    return await service.login(payload=payload, request=request, db=db)


@router.post("/register")
async def register(payload: AuthRegister, request: Request, db=Depends(get_db)):
    return await service.register(payload=payload, request=request, db=db)


@router.post("/recover")
async def recover(payload: AuthRecovery, request: Request, db=Depends(get_db)):
    return await service.recover(payload=payload, request=request, db=db)


@router.post("/activity")
async def activity(user: CurrentUser = Depends(get_current_user), db=Depends(get_db)):
    return await service.activity(user=user, db=db)
