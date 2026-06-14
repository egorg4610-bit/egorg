from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session, get_current_admin
from app.models import User
from app.schemas.user import UserCreate, UserMe, UserUpdate, UserWithAccounts
from app.services import user_service

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/me", response_model=UserMe)
async def get_admin_me(admin: User = Depends(get_current_admin)) -> User:
    return admin


@router.get("/users", response_model=list[UserWithAccounts])
async def list_users(
    session: AsyncSession = Depends(db_session),
    _admin: User = Depends(get_current_admin),
):
    return await user_service.list_all(session)


@router.post(
    "/users",
    response_model=UserMe,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    data: UserCreate,
    session: AsyncSession = Depends(db_session),
    _admin: User = Depends(get_current_admin),
):
    existing = await user_service.get_by_email(session, str(data.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )
    try:
        user = await user_service.create(session, data, is_admin=False)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        ) from None
    return user


@router.patch("/users/{user_id}", response_model=UserMe)
async def update_user(
    user_id: int,
    data: UserUpdate,
    session: AsyncSession = Depends(db_session),
    _admin: User = Depends(get_current_admin),
):
    user = await user_service.get_by_id(session, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    try:
        user = await user_service.update(session, user, data)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already in use",
        ) from None
    return user


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    session: AsyncSession = Depends(db_session),
    admin: User = Depends(get_current_admin),
):
    user = await user_service.get_by_id(session, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete yourself",
        )
    await user_service.delete(session, user)
    await session.commit()
    return None
