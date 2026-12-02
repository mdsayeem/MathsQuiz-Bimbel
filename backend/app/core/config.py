from functools import lru_cache

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Settings(BaseSettings):
    app_name: str = (
        "MathQuest Indonesia"
    )

    environment: str = (
        "development"
    )

    debug: bool = True

    database_url: str

    jwt_secret_key: str

    jwt_algorithm: str = "HS256"

    access_token_expire_minutes: int = 60

    frontend_urls: str = (
        "http://localhost:5173,"
        "http://127.0.0.1:5173"
    )

    cloudinary_url: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def allowed_frontend_urls(
        self,
    ) -> list[str]:
        return [
            url.strip().rstrip("/")
            for url in (
                self.frontend_urls.split(",")
            )
            if url.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()