from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_id: str
    user_id: int
    account_id: int
    amount: Decimal
    created_at: datetime


class WebhookPayload(BaseModel):
    """
    Структура webhook'а из ТЗ:
    {
        "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
        "user_id": 1,
        "account_id": 1,
        "amount": 100,
        "signature": "..."
    }
    """

    transaction_id: str = Field(min_length=1)
    user_id: int = Field(gt=0)
    account_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0)
    signature: str = Field(min_length=1)


class WebhookResponse(BaseModel):
    status: str
    transaction_id: str
    account_id: int
    new_balance: Decimal
