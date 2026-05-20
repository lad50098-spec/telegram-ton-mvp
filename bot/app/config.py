from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BOT_DIR = Path(__file__).resolve().parent.parent
_ROOT_DIR = _BOT_DIR.parent

load_dotenv(_BOT_DIR / ".env")
load_dotenv(_ROOT_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_BOT_DIR / ".env", _ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str
    admin_channel_id: int
    database_url: str
    ton_deposit_address: str = ""
    toncenter_api_key: str = ""
    webapp_url: str
    frontend_url: str = "http://localhost:5173"
    api_base_url: str = "http://localhost:8080"
    api_host: str = "0.0.0.0"
    api_port: int = 8080
    cors_origins: str = ""

    @field_validator("admin_channel_id", mode="before")
    @classmethod
    def parse_admin_channel_id(cls, value: object) -> object:
        if isinstance(value, str) and value.strip():
            return int(value.strip())
        return value

    def allowed_cors_origins(self) -> set[str]:
        origins = {
            self.frontend_url.rstrip("/"),
            self.webapp_url.rstrip("/"),
        }
        if self.cors_origins:
            for item in self.cors_origins.split(","):
                origin = item.strip().rstrip("/")
                if origin:
                    origins.add(origin)
        # Local dev helpers
        origins.add("http://localhost:5173")
        origins.add("http://127.0.0.1:5173")
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
