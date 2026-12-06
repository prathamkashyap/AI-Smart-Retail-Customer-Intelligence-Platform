from __future__ import annotations

from hashlib import sha256
import logging
from pathlib import Path
import pickle
from typing import Any, Optional
import warnings

import sklearn

from app.config import settings
from app.services.chatbot_service import chatbot_service
from app.services.product_vision_service import product_vision_service

logger = logging.getLogger("model_pipeline")


class ModelPipelineSingleton:
    _instance: Optional["ModelPipelineSingleton"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._is_initialized = False
            cls._instance._artifacts: dict[str, dict[str, str | bool]] = {}
        return cls._instance

    def initialize(self) -> None:
        if self._is_initialized:
            return
        self.sentiment_model = self._load_pickle("sentiment_model")
        self.sentiment_vectorizer = self._load_pickle("sentiment_vectorizer")
        self.chatbot_model = self._load_pickle("chatbot_model")
        self.chatbot_vectorizer = self._load_pickle("chatbot_vectorizer")
        chatbot_service.load_intents(settings.INTENTS_FILE_PATH)
        product_vision_service.initialize()
        self._is_initialized = True
        logger.info("Model pipeline initialized. component_status=%s", self.component_status())

    def component_status(self) -> dict[str, bool]:
        return {
            "product_vision": product_vision_service.available,
            "sentiment_model": self.sentiment_model is not None and self.sentiment_vectorizer is not None,
            "chatbot_model": self.chatbot_model is not None and self.chatbot_vectorizer is not None,
            "chatbot_faq": bool(chatbot_service.rule_patterns),
        }

    def artifact_metadata(self) -> dict[str, dict[str, str | bool]]:
        return {**self._artifacts.copy(), "product_vision": product_vision_service.metadata()}

    def _load_pickle(self, component: str) -> Optional[Any]:
        path = settings.model_paths[component]
        metadata: dict[str, str | bool] = {
            "available": False,
            "filename": path.name,
            "sha256": "",
            "runtime_sklearn": sklearn.__version__,
        }
        self._artifacts[component] = metadata
        try:
            resolved = path.resolve(strict=True)
            model_root = Path(settings.MODEL_DIR).resolve(strict=True)
            if not resolved.is_file() or model_root not in resolved.parents:
                raise ValueError("artifact path is outside the trusted model directory")
            artifact_bytes = resolved.read_bytes()
            metadata["sha256"] = sha256(artifact_bytes).hexdigest()
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                model = pickle.loads(artifact_bytes)
            metadata["compatibility_warning"] = any("InconsistentVersionWarning" in str(item.message) for item in caught)
            metadata["available"] = True
            return model
        except FileNotFoundError:
            logger.warning("Trusted model artifact unavailable. component=%s", component)
        except Exception:
            logger.exception("Trusted model artifact failed to load. component=%s", component)
        return None


pipeline = ModelPipelineSingleton()
