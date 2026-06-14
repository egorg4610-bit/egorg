from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account


async def list_by_user(session: AsyncSession, user_id: int) -> list[Account]:
    stmt = select(Account).where(Account.user_id == user_id).order_by(Account.id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_for_user(
    session: AsyncSession, account_id: int, user_id: int
) -> Account | None:
    stmt = select(Account).where(Account.id == account_id, Account.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def create(
    session: AsyncSession, user_id: int, *, account_id: int | None = None
) -> Account:
    """
    Создание счёта. Если передан account_id — пробуем создать с конкретным id
    (нужно для webhook, который приходит с конкретным account_id, которого
    может ещё не быть в системе).
    """
    account = Account(user_id=user_id, balance=Decimal("0"))
    if account_id is not None:
        account.id = account_id
    session.add(account)
    await session.flush()
    await session.refresh(account)
    return account


async def add_to_balance(
    session: AsyncSession, account: Account, amount: Decimal
) -> Account:
    account.balance = (account.balance or Decimal("0")) + amount
    await session.flush()
    await session.refresh(account)
    return account
