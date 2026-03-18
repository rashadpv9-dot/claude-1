from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App
    app_name: str = "AI Marketer"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me-in-production"
    api_v1_prefix: str = "/api/v1"

    # Database
    database_url: str = "postgresql+asyncpg://aimarketer:aimarketer@localhost:5432/aimarketer"
    database_sync_url: str = "postgresql://aimarketer:aimarketer@localhost:5432/aimarketer"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    jwt_secret_key: str = "change-me-jwt-secret"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    # Magic Link
    magic_link_secret: str = "change-me-magic-link"
    magic_link_expire_minutes: int = 15
    magic_link_base_url: str = "http://localhost:3000/auth/verify"

    # Email
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@aimarketer.com"
    smtp_tls: bool = True

    # Token Encryption
    fernet_key: str = ""

    # Google Ads
    google_ads_client_id: str = ""
    google_ads_client_secret: str = ""
    google_ads_developer_token: str = ""
    google_ads_redirect_uri: str = "http://localhost:8000/api/v1/channels/callback/google_ads"

    # Meta Ads
    meta_ads_app_id: str = ""
    meta_ads_app_secret: str = ""
    meta_ads_redirect_uri: str = "http://localhost:8000/api/v1/channels/callback/meta_ads"

    # Anthropic
    anthropic_api_key: str = ""

    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
