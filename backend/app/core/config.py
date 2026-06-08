from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    app_env: str = "development"
    app_debug: bool = True
    app_secret_key: str = "change-me-to-a-random-secret-key"

    database_url: str = "sqlite:///./data.db"
    redis_url: str = "redis://localhost:6379/0"

    upload_dir: str = "./storage/uploads"
    report_dir: str = "./storage/reports"

    qwenpaw_base_url: str = "http://172.16.105.103:8088"
    qwenpaw_timeout_seconds: int = 300
    qwenpaw_api_key: Optional[str] = None

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
