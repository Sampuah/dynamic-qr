import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models import QRLink, User
from src.schemas import QRCreateRequest
from src.services.auth_service import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from src.services.qr_service import generate_unique_slug, parse_device_type, render_qr_png


def test_render_qr_png_returns_valid_png_bytes() -> None:
    buffer = render_qr_png("http://localhost:8000/r/abc1234", scale=8)
    data = buffer.read()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(data) > 100


@pytest.mark.parametrize(
    "bad_url",
    [
        "javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "file:///etc/passwd",
        "ftp://example.com/file.txt",
        "not-a-valid-url",
    ],
)
def test_schema_rejects_invalid_url_schemes(bad_url: str) -> None:
    with pytest.raises(ValidationError):
        QRCreateRequest.model_validate({"title": "Menu Kafe", "target_url": bad_url})


def test_schema_accepts_http_and_https_urls() -> None:
    req_https = QRCreateRequest.model_validate(
        {"title": "Menu Utama", "target_url": "https://example.com/menu"}
    )
    req_http = QRCreateRequest.model_validate(
        {"title": "Menu Lokal", "target_url": "http://localhost:3000/menu"}
    )
    assert str(req_https.target_url) == "https://example.com/menu"
    assert str(req_http.target_url) == "http://localhost:3000/menu"


@pytest.mark.parametrize(
    ("user_agent", "expected"),
    [
        ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148", "mobile"),
        ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Mobile", "mobile"),
        ("Mozilla/5.0 (X11; Linux x86_64; rv:130.0) Gecko/20100101 Firefox/130.0", "desktop"),
        ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/129.0.0.0", "desktop"),
        ("curl/8.7.1", "bot"),
        ("Googlebot/2.1 (+http://www.google.com/bot.html)", "bot"),
        (None, "unknown"),
        ("", "unknown"),
    ],
)
def test_parse_device_type(user_agent: str | None, expected: str) -> None:
    assert parse_device_type(user_agent) == expected


def test_generate_unique_slug_and_db_pragmas(db_session: Session) -> None:
    wal_mode = db_session.execute(text("PRAGMA journal_mode;")).scalar()
    fk_enabled = db_session.execute(text("PRAGMA foreign_keys;")).scalar()
    assert str(wal_mode).lower() == "wal"
    assert fk_enabled == 1

    user = User(email="owner@kafe.id", password_hash=hash_password("rahasia123"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    slug_one = generate_unique_slug(db_session, length=7)
    db_session.add(
        QRLink(
            user_id=user.id,
            title="Meja 1",
            slug=slug_one,
            target_url="https://example.com/1",
        )
    )
    db_session.commit()

    slug_two = generate_unique_slug(db_session, length=7)
    assert len(slug_one) == 7
    assert len(slug_two) == 7
    assert slug_one != slug_two


def test_auth_service_password_and_jwt() -> None:
    hashed = hash_password("kopisusu2026")
    assert hashed != "kopisusu2026"
    assert verify_password("kopisusu2026", hashed) is True
    assert verify_password("salahpassword", hashed) is False

    token = create_access_token(user_id=42)
    assert decode_access_token(token) == 42
    assert decode_access_token("invalid.jwt.token") is None
