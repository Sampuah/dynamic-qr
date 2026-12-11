import io
import secrets

import segno
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import QRLink


def generate_unique_slug(db: Session, length: int = 7) -> str:
    while True:
        candidate = secrets.token_urlsafe(length)[:length]
        exists = db.scalar(select(QRLink.id).where(QRLink.slug == candidate))
        if exists is None:
            return candidate


def render_qr_png(full_redirect_url: str, scale: int = 10) -> io.BytesIO:
    qr = segno.make(full_redirect_url, error="h")
    buffer = io.BytesIO()
    qr.save(buffer, kind="png", scale=scale)
    buffer.seek(0)
    return buffer


def parse_device_type(user_agent: str | None) -> str:
    if not user_agent:
        return "unknown"

    ua = user_agent.lower()
    bot_tokens = ("bot", "crawler", "spider", "curl", "wget", "python-requests", "httpx")
    if any(token in ua for token in bot_tokens):
        return "bot"

    mobile_tokens = ("mobile", "android", "iphone", "ipad", "ipod", "windows phone")
    if any(token in ua for token in mobile_tokens):
        return "mobile"

    desktop_tokens = ("windows nt", "macintosh", "x11", "linux")
    if any(token in ua for token in desktop_tokens):
        return "desktop"

    return "unknown"
