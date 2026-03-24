"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    meta_access_token: str = ""
    database_url: str = "sqlite:///./ad_intelligence.db"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Meta Ad Library API
    meta_api_version: str = "v21.0"
    meta_api_base_url: str = "https://graph.facebook.com"

    # GCC Country codes (ISO 3166-1 alpha-2)
    gcc_countries: dict[str, str] = {
        "BH": "Bahrain",
        "AE": "United Arab Emirates",
        "SA": "Saudi Arabia",
        "KW": "Kuwait",
        "QA": "Qatar",
        "OM": "Oman",
    }

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
