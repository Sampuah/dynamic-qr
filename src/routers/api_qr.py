from fastapi import APIRouter, HTTPException, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.config import settings
from src.dependencies import CurrentUser, DbSession
from src.models import QRLink, ScanLog
from src.schemas import QRCreateRequest, QRResponse, QRUpdateRequest
from src.services.qr_service import generate_unique_slug, render_qr_png

router = APIRouter(prefix="/api/qr", tags=["qr"])


def _get_owned_qr(db: Session, slug: str, user_id: int) -> QRLink:
    qr = db.scalar(select(QRLink).where(QRLink.slug == slug, QRLink.user_id == user_id))
    if qr is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="QR link not found",
        )
    return qr


def _count_scans(db: Session, qr_link_id: int) -> int:
    count = db.scalar(select(func.count(ScanLog.id)).where(ScanLog.qr_link_id == qr_link_id))
    return int(count or 0)


def _to_qr_response(qr: QRLink, scan_count: int) -> QRResponse:
    return QRResponse(
        id=qr.id,
        title=qr.title,
        slug=qr.slug,
        target_url=qr.target_url,
        is_active=qr.is_active,
        scan_count=scan_count,
        created_at=qr.created_at,
        updated_at=qr.updated_at,
    )


@router.post("", response_model=QRResponse, status_code=status.HTTP_201_CREATED)
def create_qr_link(
    payload: QRCreateRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> QRResponse:
    slug = generate_unique_slug(db, length=7)
    qr = QRLink(
        user_id=current_user.id,
        title=payload.title.strip(),
        slug=slug,
        target_url=str(payload.target_url),
        is_active=True,
    )
    db.add(qr)
    db.commit()
    db.refresh(qr)
    return _to_qr_response(qr, scan_count=0)


@router.get("", response_model=list[QRResponse], status_code=status.HTTP_200_OK)
def list_qr_links(current_user: CurrentUser, db: DbSession) -> list[QRResponse]:
    stmt = (
        select(QRLink, func.count(ScanLog.id).label("scan_count"))
        .outerjoin(ScanLog, ScanLog.qr_link_id == QRLink.id)
        .where(QRLink.user_id == current_user.id)
        .group_by(QRLink.id)
        .order_by(QRLink.created_at.desc())
    )
    rows = db.execute(stmt).all()
    return [_to_qr_response(qr, scan_count=int(scan_count)) for qr, scan_count in rows]


@router.patch("/{slug}", response_model=QRResponse, status_code=status.HTTP_200_OK)
def update_qr_link(
    slug: str,
    payload: QRUpdateRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> QRResponse:
    qr = _get_owned_qr(db, slug=slug, user_id=current_user.id)

    if payload.title is not None:
        qr.title = payload.title.strip()
    if payload.target_url is not None:
        qr.target_url = str(payload.target_url)
    if payload.is_active is not None:
        qr.is_active = payload.is_active

    db.commit()
    db.refresh(qr)
    scan_count = _count_scans(db, qr.id)
    return _to_qr_response(qr, scan_count=scan_count)


@router.delete("/{slug}", status_code=status.HTTP_204_NO_CONTENT)
def delete_qr_link(slug: str, current_user: CurrentUser, db: DbSession) -> Response:
    qr = _get_owned_qr(db, slug=slug, user_id=current_user.id)
    db.delete(qr)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{slug}/image", status_code=status.HTTP_200_OK)
def download_qr_image(
    slug: str,
    current_user: CurrentUser,
    db: DbSession,
) -> StreamingResponse:
    qr = _get_owned_qr(db, slug=slug, user_id=current_user.id)
    full_redirect_url = f"{settings.base_url.rstrip('/')}/r/{qr.slug}"
    png_buffer = render_qr_png(full_redirect_url, scale=10)
    headers = {
        "Content-Disposition": f'attachment; filename="qr-{qr.slug}.png"',
        "Cache-Control": "no-store",
    }
    return StreamingResponse(png_buffer, media_type="image/png", headers=headers)
