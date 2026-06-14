from collections.abc import AsyncIterator
from decimal import Decimal

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.deps import db_session
from app.core.database import Base
from app.core.security import hash_password
from app.main import app
from app.models import Account, User


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def session(session_factory) -> AsyncIterator[AsyncSession]:
    async with session_factory() as s:
        yield s


@pytest_asyncio.fixture
async def seed(session: AsyncSession):
    user = User(
        id=1,
        email="user@example.com",
        password_hash=hash_password("user_password"),
        full_name="Test User",
        is_admin=False,
    )
    admin = User(
        id=2,
        email="admin@example.com",
        password_hash=hash_password("admin_password"),
        full_name="Test Admin",
        is_admin=True,
    )
    account = Account(id=1, user_id=1, balance=Decimal("0"))
    session.add_all([user, admin, account])
    await session.commit()
    return {"user": user, "admin": admin, "account": account}


@pytest_asyncio.fixture
async def client(session_factory, seed) -> AsyncIterator[AsyncClient]:
    async def override_db():
        async with session_factory() as s:
            try:
                yield s
            except Exception:
                await s.rollback()
                raise

    app.dependency_overrides[db_session] = override_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def user_creds() -> dict[str, str]:
    return {"email": "user@example.com", "password": "user_password"}


@pytest.fixture
def admin_creds() -> dict[str, str]:
    return {"email": "admin@example.com", "password": "admin_password"}


@pytest_asyncio.fixture
async def user_token(client: AsyncClient, user_creds) -> str:
    r = await client.post("/api/auth/login", json=user_creds)
    return r.json()["access_token"]


@pytest_asyncio.fixture
async def admin_token(client: AsyncClient, admin_creds) -> str:
    r = await client.post("/api/auth/login", json=admin_creds)
    return r.json()["access_token"]
