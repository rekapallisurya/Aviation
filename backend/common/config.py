"""
Application configuration using pydantic-settings.
Loads from environment variables and .env files.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    app_name: str = "Aviation Intelligence Platform"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: str = "development"

    # Database
    database_url: str = "postgresql+asyncpg://aviationist:aviationist@localhost:5432/aviation_intel"
    database_pool_size: int = 20
    database_max_overflow: int = 10
    database_echo: bool = False

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_ttl_seconds: int = 300

    # Auth
    jwt_secret_key: str = "CHANGE-ME-IN-PRODUCTION-use-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    # Kafka
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_group_id: str = "aviation-intel"

    # External APIs
    flightaware_api_key: str = ""
    opensky_username: str = ""
    opensky_password: str = ""
    yahoo_finance_api_key: str = ""
    openai_api_key: str = ""

    # Services
    flight_service_url: str = "http://localhost:8001"
    financial_service_url: str = "http://localhost:8002"
    regulator_service_url: str = "http://localhost:8003"
    supplier_service_url: str = "http://localhost:8004"
    ai_service_url: str = "http://localhost:8005"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8000"]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
