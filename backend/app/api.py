from fastapi import APIRouter
router = APIRouter()
from app.routers import public
router.include_router(public.router)
from app.routers import profiles
router.include_router(profiles.router)
from app.routers import demo_auth
router.include_router(demo_auth.router)
from app.routers import activities
router.include_router(activities.router)
from app.routers import applications
router.include_router(applications.router)
from app.routers import organizations
router.include_router(organizations.router)
from app.routers import certificates
router.include_router(certificates.router)
from app.routers import notifications
router.include_router(notifications.router)
from app.routers import administration
router.include_router(administration.router)
from app.routers import extensions
router.include_router(extensions.router)
