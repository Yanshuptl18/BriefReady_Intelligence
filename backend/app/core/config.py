import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _read_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_api_prefix() -> str:
    prefix = os.getenv("API_PREFIX", "/api/v1").strip()
    if not prefix:
        return "/api/v1"
    return f"/{prefix.lstrip('/')}".rstrip("/") or "/api/v1"


@dataclass(frozen=True)
class Settings:
    """Environment-backed settings for local development and the MVP API."""

    application_name: str = os.getenv("APP_NAME", "BriefReady Intelligence")
    version: str = os.getenv("APP_VERSION", "0.1.0")
    debug: bool = _read_bool("DEBUG", False)
    api_prefix: str = _read_api_prefix()
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    frontend_url_alias: str = os.getenv("FRONTEND_URL_ALIAS", "http://127.0.0.1:5173")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    @property
    def frontend_allowed_origins(self) -> list[str]:
        configured_origins = os.getenv("FRONTEND_ALLOWED_ORIGINS", "")
        if configured_origins.strip():
            origins = [origin.strip() for origin in configured_origins.split(",")]
        else:
            origins = [self.frontend_url, self.frontend_url_alias]
        return list(dict.fromkeys(origin for origin in origins if origin))

    @property
    def api_version(self) -> str:
        return self.api_prefix.rsplit("/", 1)[-1]


settings = Settings()
