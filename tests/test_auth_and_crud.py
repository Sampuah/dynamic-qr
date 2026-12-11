from fastapi.testclient import TestClient


def _register_and_login(client: TestClient, email: str, password: str) -> dict[str, str]:
    reg_res = client.post("/api/auth/register", json={"email": email, "password": password})
    assert reg_res.status_code == 201

    login_res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    client.cookies.clear()
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_access_returns_401(client: TestClient) -> None:
    res = client.get("/api/qr")
    assert res.status_code == 401


def test_user_isolation_prevents_cross_account_mutation(client: TestClient) -> None:
    headers_a = _register_and_login(client, "owner_a@kafe.id", "password123")
    headers_b = _register_and_login(client, "owner_b@kafe.id", "password123")

    create_res = client.post(
        "/api/qr",
        json={"title": "Menu Meja 1", "target_url": "https://drive.google.com/menu-a"},
        headers=headers_a,
    )
    assert create_res.status_code == 201
    slug = create_res.json()["slug"]

    patch_res = client.patch(
        f"/api/qr/{slug}",
        json={"target_url": "https://evil.example.com"},
        headers=headers_b,
    )
    assert patch_res.status_code == 404

    del_res = client.delete(f"/api/qr/{slug}", headers=headers_b)
    assert del_res.status_code == 404

    img_res = client.get(f"/api/qr/{slug}/image", headers=headers_b)
    assert img_res.status_code == 404


def test_qr_png_download_endpoint_returns_valid_image(client: TestClient) -> None:
    headers = _register_and_login(client, "barista@kafe.id", "password123")

    create_res = client.post(
        "/api/qr",
        json={"title": "Stiker Kasir", "target_url": "https://example.com/promo"},
        headers=headers,
    )
    assert create_res.status_code == 201
    slug = create_res.json()["slug"]

    img_res = client.get(f"/api/qr/{slug}/image", headers=headers)
    assert img_res.status_code == 200
    assert img_res.headers["content-type"] == "image/png"
    assert f'filename="qr-{slug}.png"' in img_res.headers["content-disposition"]
    assert img_res.content.startswith(b"\x89PNG\r\n\x1a\n")


def test_html_pages_and_static_assets(client: TestClient) -> None:
    home_guest = client.get("/", follow_redirects=False)
    assert home_guest.status_code == 200
    assert "Dynamic QR Manager" in home_guest.text

    dash_guest = client.get("/dashboard", follow_redirects=False)
    assert dash_guest.status_code == 302
    assert dash_guest.headers["location"] == "/"

    inactive_res = client.get("/inactive")
    assert inactive_res.status_code == 200
    assert "Tautan QR Sedang Nonaktif" in inactive_res.text

    js_res = client.get("/static/app.js")
    assert js_res.status_code == 200
    assert "initDashboardPage" in js_res.text

    client.post(
        "/api/auth/register",
        json={"email": "ui@kafe.id", "password": "password123"},
    )
    login_res = client.post(
        "/api/auth/login",
        json={"email": "ui@kafe.id", "password": "password123"},
    )
    assert login_res.status_code == 200

    dash_auth = client.get("/dashboard", follow_redirects=False)
    assert dash_auth.status_code == 200
    assert "ui@kafe.id" in dash_auth.text

    home_auth = client.get("/", follow_redirects=False)
    assert home_auth.status_code == 302
    assert home_auth.headers["location"] == "/dashboard"
