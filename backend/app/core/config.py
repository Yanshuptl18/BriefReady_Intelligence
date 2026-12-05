import os
from dataclasses import dataclass, field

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


def _read_int(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return max(minimum, min(value, maximum))


def _read_float(name: str, default: float, minimum: float, maximum: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return max(minimum, min(value, maximum))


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
    analysis_mode: str = os.getenv("ANALYSIS_MODE", "auto").strip().lower()
    llm_enabled: bool = _read_bool("LLM_ENABLED", True)
    llm_provider: str = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""), repr=False)
    gemini_model: str = os.getenv("GEMINI_MODEL", "").strip()
    llm_fallback_to_mock: bool = _read_bool("LLM_FALLBACK_TO_MOCK", True)
    llm_timeout_seconds: float = _read_float("LLM_TIMEOUT_SECONDS", 20, 0.1, 120)
    llm_max_retries: int = _read_int("LLM_MAX_RETRIES", 1, 0, 2)
    llm_max_backoff_seconds: float = _read_float("LLM_MAX_BACKOFF_SECONDS", 8, 0, 30)
    llm_max_input_chars: int = _read_int("LLM_MAX_INPUT_CHARS", 12_000, 1, 20_000)
    llm_max_output_tokens: int = _read_int("LLM_MAX_OUTPUT_TOKENS", 3_072, 64, 8_192)
    analysis_rate_limit_requests: int = _read_int("ANALYSIS_RATE_LIMIT_REQUESTS", 30, 1, 1_000)
    analysis_rate_limit_window_seconds: int = _read_int("ANALYSIS_RATE_LIMIT_WINDOW_SECONDS", 60, 1, 86_400)
    analysis_rate_limit_db: str = os.getenv("ANALYSIS_RATE_LIMIT_DB", "rate_limits.sqlite3")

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
