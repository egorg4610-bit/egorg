async def test_me_requires_auth(client):
    r = await client.get("/api/users/me")
    assert r.status_code == 401


async def test_me_returns_user_data(client, user_token):
    r = await client.get(
        "/api/users/me", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == 1
    assert body["email"] == "user@example.com"
    assert "password" not in body
    assert "password_hash" not in body


async def test_list_my_accounts(client, user_token):
    r = await client.get(
        "/api/users/me/accounts", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert r.status_code == 200
    accounts = r.json()
    assert len(accounts) == 1
    assert accounts[0]["id"] == 1
    assert accounts[0]["user_id"] == 1


async def test_list_my_payments_empty(client, user_token):
    r = await client.get(
        "/api/users/me/payments", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert r.status_code == 200
    assert r.json() == []
