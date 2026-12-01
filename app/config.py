import os
from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI-Powered Smart Retail & Customer Intelligence Platform"
    VERSION: str = "1.0.0"
    API_KEY: SecretStr | None = None
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite:///./smart_retail.db"
    LOG_LEVEL: str = "INFO"

    # Base directories
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    MODEL_DIR: str = os.path.join(BASE_DIR, "app", "models")
    DATA_DIR: str = os.path.join(BASE_DIR, "data")

    # Model file paths
    PRODUCT_CLASSIFIER_PATH: str = os.path.join(MODEL_DIR, "product_classifier.pkl")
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


settings = Settings()
