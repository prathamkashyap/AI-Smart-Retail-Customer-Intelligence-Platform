import pickle
import logging
from typing import Optional, Any

from app.config import settings
from app.services.chatbot_service import chatbot_service

logger = logging.getLogger("model_pipeline")


class ModelPipelineSingleton:

    _instance: Optional["ModelPipelineSingleton"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ModelPipelineSingleton, cls).__new__(cls)
            cls._instance._is_initialized = False
        return cls._instance

    def initialize(self):
        """Loads all serialized ML models and datasets into memory ONCE at application startup."""
        if getattr(self, "_is_initialized", False):
            logger.info("Model pipeline is already initialized.")
            return

        logger.info("Initializing Model Pipeline & Loading Artifacts...")

        self.product_classifier_model = self._load_pickle(settings.PRODUCT_CLASSIFIER_PATH)
        self.sentiment_model = self._load_pickle(settings.SENTIMENT_MODEL_PATH)
        self.sentiment_vectorizer = self._load_pickle(settings.SENTIMENT_VECTORIZER_PATH)

        self.chatbot_model = self._load_pickle(settings.CHATBOT_MODEL_PATH)
        self.chatbot_vectorizer = self._load_pickle(settings.CHATBOT_VECTORIZER_PATH)

        chatbot_service.load_intents(settings.INTENTS_FILE_PATH)

        self._is_initialized = True
        logger.info("Pipeline component availability: %s", self.component_status())

    def component_status(self) -> dict[str, bool]:
        return {
            "product_classifier": getattr(self, "product_classifier_model", None) is not None,
            "sentiment_model": (
                getattr(self, "sentiment_model", None) is not None
                and getattr(self, "sentiment_vectorizer", None) is not None
            ),
            "chatbot_model": (
                getattr(self, "chatbot_model", None) is not None
                and getattr(self, "chatbot_vectorizer", None) is not None
            ),
            "chatbot_faq": bool(chatbot_service.rule_patterns),
        }

    def _load_pickle(self, file_path: str) -> Optional[Any]:
        """Load a trusted, operator-provisioned local model artifact."""
        try:
            with open(file_path, "rb") as artifact:
                return pickle.load(artifact)
        except FileNotFoundError:
            logger.warning("Model artifact not found at %s", file_path)
        except Exception:
            logger.exception("Failed to load model artifact %s", file_path)
        return None


pipeline = ModelPipelineSingleton()
