from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.schemas.payment import WebhookPayload, WebhookResponse
from app.services import account_service, webhook_service
from app.services.webhook_service import (
    AccountMismatchError,
    InvalidSignatureError,
    UserNotFoundError,
)

router = APIRouter(prefix="/api/webhook", tags=["webhook"])


@router.post("/payment", response_model=WebhookResponse)
async def process_payment_webhook(
    payload: WebhookPayload,
    session: AsyncSession = Depends(db_session),
) -> WebhookResponse:
    try:
        payment, _ = await webhook_service.process_webhook(session, payload)
        await session.commit()
    except InvalidSignatureError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        ) from None
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(e)
        ) from None
    except AccountMismatchError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(e)
        ) from None
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Constraint violation"
        ) from e

    # подгружаем актуальный баланс
    account = await account_service.get_for_user(
        session, account_id=payment.account_id, user_id=payment.user_id
    )
    new_balance = account.balance if account else payment.amount

    return WebhookResponse(
        status="ok",
        transaction_id=payment.transaction_id,
        account_id=payment.account_id,
        new_balance=new_balance,
    )
