from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Payment


async def list_by_user(session: AsyncSession, user_id: int) -> list[Payment]:
    stmt = select(Payment).where(Payment.user_id == user_id).order_by(Payment.id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_by_transaction_id(
    session: AsyncSession, transaction_id: str
) -> Payment | None:
    stmt = select(Payment).where(Payment.transaction_id == transaction_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
