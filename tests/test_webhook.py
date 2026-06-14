"""
Webhook integration tests:
    - корректная подпись из ТЗ → 200, баланс +amount
    - повтор того же transaction_id → 200, баланс не меняется (идемпотентность)
    - неверная подпись → 400
    - несуществующий пользователь → 404
    - новый account_id → автоматически создаётся
"""

from app.core.security import build_webhook_signature

# В тестах webhook_secret_key читается из app.core.config.get_settings(),
# а та из env. В тестах env не подгружается, значит используется default
# "gfdmhghif38yrf9ew0jkf32" — он же из примера ТЗ.
SECRET = "gfdmhghif38yrf9ew0jkf32"


def make_payload(
    transaction_id: str,
    user_id: int,
    account_id: int,
    amount: str | int,
) -> dict:
    amount_str = str(amount)
    sig = build_webhook_signature(
        account_id=account_id,
        amount=amount_str,
        transaction_id=transaction_id,
        user_id=user_id,
        secret_key=SECRET,
    )
    return {
        "transaction_id": transaction_id,
        "user_id": user_id,
        "account_id": account_id,
        "amount": amount,
        "signature": sig,
    }


async def test_webhook_specification_example(client, user_token):
    """Пример из ТЗ должен пройти как есть."""
    r = await client.post(
        "/api/webhook/payment",
        json={
            "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
            "user_id": 1,
            "account_id": 1,
            "amount": 100,
            "signature": "7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert body["account_id"] == 1
    assert float(body["new_balance"]) == 100

    # проверяем баланс через /accounts
    r2 = await client.get(
        "/api/users/me/accounts", headers={"Authorization": f"Bearer {user_token}"}
    )
    accounts = r2.json()
    assert float(accounts[0]["balance"]) == 100


async def test_webhook_idempotency(client, user_token):
    payload = make_payload("tx-abc-1", user_id=1, account_id=1, amount=50)

    r1 = await client.post("/api/webhook/payment", json=payload)
    assert r1.status_code == 200

    r2 = await client.post("/api/webhook/payment", json=payload)
    assert r2.status_code == 200

    # баланс должен быть 50, а не 100
    r3 = await client.get(
        "/api/users/me/accounts", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert float(r3.json()[0]["balance"]) == 50

    # платёж должен быть один
    r4 = await client.get(
        "/api/users/me/payments", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert len(r4.json()) == 1


async def test_webhook_invalid_signature(client):
    r = await client.post(
        "/api/webhook/payment",
        json={
            "transaction_id": "tx-bad",
            "user_id": 1,
            "account_id": 1,
            "amount": 10,
            "signature": "deadbeef",
        },
    )
    assert r.status_code == 400


async def test_webhook_unknown_user(client):
    payload = make_payload("tx-no-user", user_id=999, account_id=999, amount=10)
    r = await client.post("/api/webhook/payment", json=payload)
    assert r.status_code == 404


async def test_webhook_creates_missing_account(client, user_token):
    payload = make_payload("tx-new-acc", user_id=1, account_id=42, amount=75)
    r = await client.post("/api/webhook/payment", json=payload)
    assert r.status_code == 200, r.text
    assert r.json()["account_id"] == 42

    # у пользователя теперь 2 счёта
    r2 = await client.get(
        "/api/users/me/accounts", headers={"Authorization": f"Bearer {user_token}"}
    )
    accounts = r2.json()
    assert len(accounts) == 2
    new_account = next(a for a in accounts if a["id"] == 42)
    assert float(new_account["balance"]) == 75
