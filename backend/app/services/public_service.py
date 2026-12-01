from fastapi import HTTPException
from app.repositories import public_repository as repository
from app.services.common_service import ok


async def health():
    return ok({"status": "ok"})


async def home_metrics(db):
    row = await repository.home_metrics_select_activities(db)
    return ok({key: int(value) for key, value in dict(row).items()})


async def site_content(content_key: str, db):
    if content_key not in {"aboutContent", "storiesContent"}:
        raise HTTPException(404, "Không tìm thấy nội dung.")
    row = await repository.site_content_select_site_content(db, content_key)
    if not row:
        raise HTTPException(404, "Nội dung chưa được nạp vào cơ sở dữ liệu.")
    return ok({"html": row["content_html"]})


async def activity_filters(db):
    cities = await repository.activity_filters_select_activities(db)
    categories = await repository.activity_filters_select_activities_2(db)
    statuses = await repository.activity_filters_select_activities_3(db)
    return ok(
        {
            "cities": [row["city"] for row in cities],
            "categories": [row["category"] for row in categories],
            "statuses": [row["status"] for row in statuses],
        }
    )


async def active_theme(db):
    row = await repository.active_theme_select_system_themes(db)
    return ok({**dict(row), "id": int(row["id"])} if row else None)


async def ready(db):
    await repository.ready_select_record(db)
    return ok({"status": "ready", "database": "connected"})
