from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session

from src.dependencies import DbSession
from src.models import QRLink, ScanLog
from src.services.qr_service import parse_device_type

router = APIRouter(tags=["redirect"])

NO_CACHE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate",
    "Pragma": "no-cache",
    "Expires": "0",
}


def _record_scan(
    qr_link_id: int,
    user_agent: str | None,
    bind: Engine | Connection,
) -> None:
    device_type = parse_device_type(user_agent)
    with Session(bind=bind) as bg_db:
        bg_db.add(ScanLog(qr_link_id=qr_link_id, device_type=device_type))
        bg_db.commit()


@router.get("/r/{slug}")
def redirect_qr_slug(
    slug: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> RedirectResponse:
    qr = db.scalar(select(QRLink).where(QRLink.slug == slug))
    if qr is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="QR link not found",
        )

    if not qr.is_active:
        return RedirectResponse(
            url="/inactive",
            status_code=status.HTTP_302_FOUND,
            headers=NO_CACHE_HEADERS,
        )

    user_agent = request.headers.get("user-agent")
    background_tasks.add_task(_record_scan, qr.id, user_agent, db.get_bind())

    return RedirectResponse(
        url=qr.target_url,
        status_code=status.HTTP_302_FOUND,
        headers=NO_CACHE_HEADERS,
    )
