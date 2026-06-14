from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session, get_current_user
from app.models import User
from app.schemas.account import AccountOut
from app.schemas.payment import PaymentOut
from app.schemas.user import UserMe
from app.services import account_service, payment_service

router = APIRouter(prefix="/api/users", tags=["user"])


@router.get("/me", response_model=UserMe)
async def get_me(current: User = Depends(get_current_user)) -> User:
    return current


@router.get("/me/accounts", response_model=list[AccountOut])
async def list_my_accounts(
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    return await account_service.list_by_user(session, current.id)


@router.get("/me/payments", response_model=list[PaymentOut])
async def list_my_payments(
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
):
    return await payment_service.list_by_user(session, current.id)
