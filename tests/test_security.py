"""
Проверяем, что наша реализация подписи совпадает с примером из ТЗ.

ТЗ:
    secret_key = "gfdmhghif38yrf9ew0jkf32"
    payload = {
        "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
        "user_id": 1,
        "account_id": 1,
        "amount": 100,
    }
    signature = "7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"
"""

from app.core.security import build_webhook_signature, verify_webhook_signature

SECRET = "gfdmhghif38yrf9ew0jkf32"
SAMPLE = {
    "account_id": 1,
    "amount": "100",
    "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
    "user_id": 1,
}
EXPECTED = "7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"


def test_build_matches_specification_example():
    assert build_webhook_signature(**SAMPLE, secret_key=SECRET) == EXPECTED


def test_verify_accepts_valid_signature():
    assert verify_webhook_signature(**SAMPLE, signature=EXPECTED, secret_key=SECRET)


def test_verify_rejects_invalid_signature():
    assert not verify_webhook_signature(**SAMPLE, signature="deadbeef", secret_key=SECRET)


def test_verify_rejects_wrong_secret():
    assert not verify_webhook_signature(
        **SAMPLE, signature=EXPECTED, secret_key="wrong_secret"
    )
