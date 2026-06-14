"""
Обработка платёжного webhook'а.

Логика по ТЗ:
    1. Проверяем подпись (SHA256 от account_id+amount+transaction_id+user_id+secret).
    2. Проверяем, существует ли пользователь — если нет, отказ.
    3. Проверяем, есть ли уже транзакция с таким transaction_id — если да, отдаём
       тот же результат (идемпотентность, не дублируем зачисление).
    4. Проверяем, есть ли счёт с таким id у пользователя — если нет, создаём.
    5. Сохраняем платёж и зачисляем сумму на счёт.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_webhook_signature
from app.models import Payment
from app.schemas.payment import WebhookPayload
from app.services import account_service, payment_service, user_service


class WebhookError(Exception):
    """Базовая ошибка обработки webhook'а."""


class InvalidSignatureError(WebhookError):
    pass


class UserNotFoundError(WebhookError):
    pass


class AccountMismatchError(WebhookError):
    """Счёт существует, но принадлежит другому пользователю."""


async def process_webhook(
    session: AsyncSession, payload: WebhookPayload
) -> tuple[Payment, bool]:
    """
    Возвращает (payment, created).
    created == False, если транзакция уже была обработана раньше (идемпотентность).
    """
    # 1. Подпись
    if not verify_webhook_signature(
        account_id=payload.account_id,
        amount=str(payload.amount),
        transaction_id=payload.transaction_id,
        user_id=payload.user_id,
        signature=payload.signature,
    ):
        raise InvalidSignatureError("Invalid signature")

    # 2. Пользователь должен существовать
    user = await user_service.get_by_id(session, payload.user_id)
    if user is None:
        raise UserNotFoundError(f"User {payload.user_id} not found")

    # 3. Идемпотентность
    existing = await payment_service.get_by_transaction_id(session, payload.transaction_id)
    if existing is not None:
        return existing, False

    # 4. Счёт — найти или создать
    account = await account_service.get_for_user(
        session, account_id=payload.account_id, user_id=payload.user_id
    )
    if account is None:
        # Проверим, не существует ли счёт с таким id у другого пользователя
        from app.models import Account as AccountModel

        existing_account = await session.get(AccountModel, payload.account_id)
        if existing_account is not None and existing_account.user_id != payload.user_id:
            raise AccountMismatchError(
                f"Account {payload.account_id} belongs to another user"
            )
        account = await account_service.create(
            session, user_id=payload.user_id, account_id=payload.account_id
        )

    # 5. Платёж + зачисление
    payment = Payment(
        transaction_id=payload.transaction_id,
        user_id=payload.user_id,
        account_id=account.id,
        amount=payload.amount,
    )
    session.add(payment)
    await account_service.add_to_balance(session, account, payload.amount)
    await session.flush()
    await session.refresh(payment)
    return payment, True
