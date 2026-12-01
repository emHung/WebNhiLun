from fastapi import APIRouter
from fastapi import Depends
from app.core.database import get_db
from app.services import public_service as service

router = APIRouter(prefix="/api/v1", tags=["public"])


@router.get("/health")
async def health():
    return await service.health()


@router.get("/home/metrics")
async def home_metrics(db=Depends(get_db)):
    return await service.home_metrics(db=db)


@router.get("/site-content/{content_key}")
async def site_content(content_key: str, db=Depends(get_db)):
    return await service.site_content(content_key=content_key, db=db)


@router.get("/activities/filters")
async def activity_filters(db=Depends(get_db)):
    return await service.activity_filters(db=db)


@router.get("/themes")
async def active_theme(db=Depends(get_db)):
    return await service.active_theme(db=db)


@router.get("/health/ready")
async def ready(db=Depends(get_db)):
    return await service.ready(db=db)
