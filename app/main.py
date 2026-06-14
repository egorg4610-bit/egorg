from fastapi import FastAPI

from app.api import admin, auth, user, webhook


def create_app() -> FastAPI:
    app = FastAPI(
        title="DimaTech Payments API",
        description=(
            "Тестовое задание DimaTech: async REST API на FastAPI + PostgreSQL + SQLAlchemy. "
            "Пользователи, счета, платежи и webhook от платёжной системы."
        ),
        version="0.1.0",
    )

    app.include_router(auth.router)
    app.include_router(user.router)
    app.include_router(admin.router)
    app.include_router(webhook.router)

    @app.get("/healthz", tags=["health"])
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
