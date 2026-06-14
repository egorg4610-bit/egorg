async def test_login_user_success(client, user_creds):
    r = await client.post("/api/auth/login", json=user_creds)
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


async def test_login_admin_success(client, admin_creds):
    r = await client.post("/api/auth/login", json=admin_creds)
    assert r.status_code == 200


async def test_login_wrong_password(client, user_creds):
    r = await client.post(
        "/api/auth/login",
        json={"email": user_creds["email"], "password": "wrong"},
    )
    assert r.status_code == 401


async def test_login_unknown_email(client):
    r = await client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "whatever"},
    )
    assert r.status_code == 401
