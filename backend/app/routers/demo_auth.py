from fastapi import APIRouter
from fastapi import Depends, Request
from app.core.database import get_db
from app.services import demo_auth_service as service

router = APIRouter(prefix="/api/v1", tags=["demo_auth"])


@router.post("/auth/demo-login/{role}")
async def demo_login(role: str, request: Request, db=Depends(get_db)):
    return await service.demo_login(role=role, request=request, db=db)
