import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Small environment-backed settings object for the MVP foundation."""

    application_name: str = "BriefReady Intelligence"
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    frontend_url_alias: str = os.getenv("FRONTEND_URL_ALIAS", "http://127.0.0.1:5173")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
