from typing import List, Union
from pydantic import AnyHttpUrl, validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Enterprise Payment Processing Platform"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "super_secret_key_change_me_in_production_1234567890"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days

    # Database
    DATABASE_URL: str = "sqlite:///./payment_platform.db"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""

    # Fraud Settings
    FRAUD_LARGE_TRANSACTION_THRESHOLD: float = 10000.0
    FRAUD_VELOCITY_LIMIT: int = 5          # transfers
    FRAUD_VELOCITY_WINDOW_SECONDS: int = 60 # 1 minute
    FRAUD_DUPLICATE_WINDOW_SECONDS: int = 120 # 2 minutes
    FRAUD_FAILED_ATTEMPTS_LIMIT: int = 3

    # CORS Origins (allow all in local dev, restrict in prod)
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]

    class Config:
        case_sensitive = True
        env_file = ".env"

settings = Settings()
