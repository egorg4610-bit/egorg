async def test_admin_me(client, admin_token):
    r = await client.get(
        "/api/admin/me", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "admin@example.com"


async def test_admin_me_forbidden_for_regular_user(client, user_token):
    r = await client.get(
        "/api/admin/me", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert r.status_code == 403


async def test_list_users(client, admin_token):
    r = await client.get(
        "/api/admin/users", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert r.status_code == 200
    users = r.json()
    assert len(users) == 2
    user_record = next(u for u in users if u["email"] == "user@example.com")
    assert len(user_record["accounts"]) == 1


async def test_create_and_delete_user(client, admin_token):
    payload = {
        "email": "newbie@example.com",
        "password": "secret_pw",
        "full_name": "New User",
    }
    r = await client.post(
        "/api/admin/users",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r.status_code == 201, r.text
    new_id = r.json()["id"]

    # дубликат → 409
    r2 = await client.post(
        "/api/admin/users",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r2.status_code == 409

    # удаление
    r3 = await client.delete(
        f"/api/admin/users/{new_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r3.status_code == 204


async def test_update_user(client, admin_token):
    r = await client.patch(
        "/api/admin/users/1",
        json={"full_name": "Updated Name"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r.status_code == 200
    assert r.json()["full_name"] == "Updated Name"


async def test_admin_cannot_delete_self(client, admin_token):
    r = await client.delete(
        "/api/admin/users/2",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r.status_code == 400
