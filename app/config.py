import os
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI-Powered Smart Retail & Customer Intelligence Platform"
    VERSION: str = "2.0.0-m1"
    API_KEY: SecretStr | None = None
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite:///./smart_retail.db"
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    AUTO_MIGRATE: bool = False
    INFERENCE_MAX_CONCURRENCY: int = 2
    INFERENCE_MAX_QUEUE: int = 4
    INFERENCE_QUEUE_TIMEOUT_SECONDS: float = 0.25
    INFERENCE_EXECUTION_TIMEOUT_SECONDS: float = 10.0
    PUBLIC_INFERENCE_RATE_LIMIT: int = 30
    PUBLIC_INFERENCE_RATE_WINDOW_SECONDS: int = 60
    NLTK_DATA_DIR: str | None = None
    VISION_MODEL_ID: str = "mobilenet_v3_small-imagenet1k-v1-onnx"
    VISION_MODEL_PATH: str | None = None
    VISION_MODEL_SHA256: str | None = None
    VISION_CATALOG_INDEX_PATH: str | None = None
    VISION_CATALOG_INDEX_SHA256: str | None = None
    VISION_CATALOG_MANIFEST_PATH: str | None = None
    VISION_REJECTION_THRESHOLD: float = 0.55
    VISION_SEARCH_MIN_SIMILARITY: float = 0.65

    # Base directories
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    MODEL_DIR: str = os.path.join(BASE_DIR, "app", "models")
    DATA_DIR: str = os.path.join(BASE_DIR, "data")

    # Model file paths
    SENTIMENT_MODEL_PATH: str = os.path.join(MODEL_DIR, "sentiment_model.pkl")
    SENTIMENT_VECTORIZER_PATH: str = os.path.join(MODEL_DIR, "sentiment_vectorizer.pkl")
    CHATBOT_MODEL_PATH: str = os.path.join(MODEL_DIR, "chatbot_model.pkl")
    CHATBOT_VECTORIZER_PATH: str = os.path.join(MODEL_DIR, "chatbot_vectorizer.pkl")
    INTENTS_FILE_PATH: str = os.path.join(DATA_DIR, "intents.json")

    # Image processing defaults
    IMAGE_TARGET_SIZE: tuple[int, int] = (224, 224)
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    @field_validator("API_KEY", mode="before")
    @classmethod
    def disable_unset_or_short_key(cls, value: str | SecretStr | None) -> str | SecretStr | None:
        # The formerly published key is shorter than the minimum.
        raw = value.get_secret_value() if isinstance(value, SecretStr) else value
        return value if raw and len(raw.strip()) >= 32 and raw.isascii() and raw == raw.strip() else None

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def model_paths(self) -> dict[str, Path]:
        return {
            "sentiment_model": Path(self.SENTIMENT_MODEL_PATH),
            "sentiment_vectorizer": Path(self.SENTIMENT_VECTORIZER_PATH),
            "chatbot_model": Path(self.CHATBOT_MODEL_PATH),
            "chatbot_vectorizer": Path(self.CHATBOT_VECTORIZER_PATH),
        }


settings = Settings()
