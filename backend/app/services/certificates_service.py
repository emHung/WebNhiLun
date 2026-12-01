from urllib.parse import quote
from app.services.certificate_files import certificate_file
from app.core.protection import limit
from fastapi import HTTPException, Request
from fastapi.responses import StreamingResponse
from app.core.security import CurrentUser
from app.repositories import certificates_repository as repository
from app.services.common_service import ok


async def my_certificates(user: CurrentUser, db):
    rows = await repository.my_certificates_select_certificates(db, user.id)
    return ok(
        [
            {
                **dict(row),
                "activity_id": str(row["activity_id"]) if row["activity_id"] else None,
            }
            for row in rows
        ]
    )


async def verify_certificate(code: str, request: Request, db):
    await limit(
        db,
        "certificate:verify",
        request.client.host if request.client else "unknown",
        30,
        60,
    )
    row = await repository.verify_certificate_select_certificates(db, code)
    if not row:
        raise HTTPException(404, "Không tìm thấy chứng nhận.")
    return ok(
        {
            **dict(row),
            "activity_id": str(row["activity_id"]) if row["activity_id"] else None,
        }
    )


async def download_certificate(code: str, user: CurrentUser, db):
    content, hit = await certificate_file(code, user, db)
    return StreamingResponse(
        iter([content]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'''attachment; filename="{quote(code, safe='')}.pdf"''',
            "Cache-Control": "private, no-store",
            "X-PDF-Cache": "HIT" if hit else "MISS",
        },
    )
