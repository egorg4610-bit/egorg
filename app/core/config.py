from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    postgres_user: str = "app"
    postgres_password: str = "app_password"
    postgres_db: str = "payments"
    postgres_host: str = "db"
    postgres_port: int = 5432

    app_host: str = "0.0.0.0"
    app_port: int = 8000

    jwt_secret: str = "change_me"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60

    webhook_secret_key: str = "gfdmhghif38yrf9ew0jkf32"

    default_user_email: str = "user@example.com"
    default_user_password: str = "user_password"
    default_admin_email: str = "admin@example.com"
    default_admin_password: str = "admin_password"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
