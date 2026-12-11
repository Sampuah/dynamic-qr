from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models import ScanLog


def _auth_headers(client: TestClient, email: str = "kafe@example.com") -> dict[str, str]:
    client.post("/api/auth/register", json={"email": email, "password": "password123"})
    res = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_dynamic_302_redirect_swap_and_scan_logging(
    client: TestClient,
    db_session: Session,
) -> None:
    headers = _auth_headers(client)

    create_res = client.post(
        "/api/qr",
        json={"title": "Menu Utama", "target_url": "https://drive.google.com/menu-lama"},
        headers=headers,
    )
    assert create_res.status_code == 201
    slug = create_res.json()["slug"]

    scan_one = client.get(
        f"/r/{slug}",
        headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile/15E148"},
        follow_redirects=False,
    )
    assert scan_one.status_code == 302
    assert scan_one.headers["location"] == "https://drive.google.com/menu-lama"
    assert "no-store" in scan_one.headers["cache-control"]

    patch_res = client.patch(
        f"/api/qr/{slug}",
        json={"target_url": "https://instagram.com/kafe-baru"},
        headers=headers,
    )
    assert patch_res.status_code == 200

    scan_two = client.get(
        f"/r/{slug}",
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/130.0"},
        follow_redirects=False,
    )
    assert scan_two.status_code == 302
    assert scan_two.headers["location"] == "https://instagram.com/kafe-baru"

    total_logs = db_session.scalar(select(func.count(ScanLog.id)))
    assert total_logs == 2

    list_res = client.get("/api/qr", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()[0]["scan_count"] == 2


def test_inactive_qr_redirects_to_fallback_page(client: TestClient) -> None:
    headers = _auth_headers(client, email="tutup@example.com")
    create_res = client.post(
        "/api/qr",
        json={"title": "Promo Weekend", "target_url": "https://example.com/weekend"},
        headers=headers,
    )
    slug = create_res.json()["slug"]

    toggle_res = client.patch(
        f"/api/qr/{slug}",
        json={"is_active": False},
        headers=headers,
    )
    assert toggle_res.status_code == 200
    assert toggle_res.json()["is_active"] is False

    scan_res = client.get(f"/r/{slug}", follow_redirects=False)
    assert scan_res.status_code == 302
    assert scan_res.headers["location"] == "/inactive"


def test_unknown_slug_returns_404(client: TestClient) -> None:
    res = client.get("/r/tidakada", follow_redirects=False)
    assert res.status_code == 404
