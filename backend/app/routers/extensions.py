from fastapi import APIRouter
from app.core.protection import limit
from fastapi import Depends, File, Query, Request, UploadFile
from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_roles
from app.schemas import FavoriteInput, ThemeUpdate, StoryInput, AdminDeleteStoryInput
from app.services import extensions_service as service

router = APIRouter(prefix="/api/v1", tags=["extensions"])


@router.get("/me/favorites")
async def my_favorites(
    user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.my_favorites(user=user, db=db)


@router.post("/me/favorites", status_code=201)
async def add_favorite(
    payload: FavoriteInput,
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.add_favorite(payload=payload, user=user, db=db)


@router.delete("/me/favorites/{activity_id}")
async def remove_favorite(
    activity_id: str, user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.remove_favorite(activity_id=activity_id, user=user, db=db)


@router.get("/admin/stories/stats")
async def admin_stories_stats(
    user: CurrentUser = Depends(require_roles("admin")), db=Depends(get_db)
):
    return await service.admin_stories_stats(user=user, db=db)


@router.get("/admin/stories")
async def admin_stories(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    search: str = Query(default="", max_length=200),
    category: str = Query(default="all", max_length=100),
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.admin_stories(
        page=page, limit=limit, search=search, category=category, user=user, db=db
    )


@router.delete("/admin/stories/{story_id}")
async def admin_delete_story(
    story_id: str,
    request: Request,
    payload: AdminDeleteStoryInput | None = None,
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.admin_delete_story(
        story_id=story_id, request=request, payload=payload, user=user, db=db
    )


@router.get("/admin/themes")
async def admin_themes(
    user: CurrentUser = Depends(require_roles("admin")), db=Depends(get_db)
):
    return await service.admin_themes(user=user, db=db)


@router.post("/admin/themes", status_code=201)
async def create_theme(
    payload: ThemeUpdate,
    request: Request,
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.create_theme(
        payload=payload, request=request, user=user, db=db
    )


@router.put("/admin/themes/{theme_id}/activate")
async def activate_theme(
    theme_id: int,
    request: Request,
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.activate_theme(
        theme_id=theme_id, request=request, user=user, db=db
    )


@router.put("/admin/themes/{theme_id}")
async def update_theme(
    theme_id: int,
    payload: ThemeUpdate,
    request: Request,
    user: CurrentUser = Depends(require_roles("admin")),
    db=Depends(get_db),
):
    return await service.update_theme(
        theme_id=theme_id, payload=payload, request=request, user=user, db=db
    )


@router.get("/stories")
async def stories(
    page: int = Query(1, ge=1),
    limit: int = Query(6, ge=1, le=100),
    search: str = Query("", max_length=200),
    category: str = Query("all", max_length=100),
    db=Depends(get_db),
):
    return await service.stories(
        page=page, limit=limit, search=search, category=category, db=db
    )


@router.post("/stories", status_code=201)
async def share_story(
    payload: StoryInput,
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.share_story(payload=payload, user=user, db=db)


@router.post("/stories/upload-image")
async def upload_story_image(
    file: UploadFile = File(...),
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.upload_story_image(file=file, user=user, db=db)


@router.put("/stories/{story_id}/like")
async def like_story(
    story_id: str,
    liked: bool = True,
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.like_story(story_id=story_id, liked=liked, user=user, db=db)


@router.get("/me/story-likes")
async def my_story_likes(
    user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.my_story_likes(user=user, db=db)


@router.get("/me/documents")
async def profile_documents(
    user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.profile_documents(user=user, db=db)


@router.post("/me/documents", status_code=201)
async def add_profile_document(
    file: UploadFile = File(...),
    user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    return await service.add_profile_document(file=file, user=user, db=db)


@router.get("/me/documents/{document_id}/url")
async def profile_document_url(
    document_id: str, user: CurrentUser = Depends(get_current_user), db=Depends(get_db)
):
    return await service.profile_document_url(document_id=document_id, user=user, db=db)
