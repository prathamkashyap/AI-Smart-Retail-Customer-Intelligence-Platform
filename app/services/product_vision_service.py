"""Trusted genuine-vision product classification and retrieval (ONNX Runtime).

M2 never turns the legacy synthetic scikit-learn product model into a fallback.
The service is available only with a checksum-verified ONNX backbone artifact, a
matching catalog manifest, and a matching normalized index. PyTorch is used only
in the offline training/export pipeline (requirements-train.txt); serving uses
onnxruntime exclusively.
"""

from __future__ import annotations

from dataclasses import dataclass
import gc
from hashlib import sha256
import json
import logging
from pathlib import Path
from typing import Any

import numpy as np

from app.config import settings

logger = logging.getLogger("product_vision")
PREPROCESSING_ID = "rgb-224-imagenet-v1"
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


class ProductVisionUnavailable(RuntimeError):
    """Raised whenever the trusted model/index bundle is not usable."""


def _sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _trusted_path(raw_path: str | None, *, suffixes: set[str]) -> Path:
    if not raw_path:
        raise ProductVisionUnavailable("Genuine vision artifacts are not configured.")
    path = Path(raw_path).expanduser().resolve(strict=True)
    root = Path(settings.MODEL_DIR).resolve(strict=True)
    if not path.is_file() or root not in path.parents or path.suffix.lower() not in suffixes:
        raise ProductVisionUnavailable("Vision artifact path is not trusted.")
    return path


def _verified_path(raw_path: str | None, expected_hash: str | None, *, suffixes: set[str]) -> Path:
    if not expected_hash or len(expected_hash) != 64:
        raise ProductVisionUnavailable("Vision artifact checksum is not configured.")
    path = _trusted_path(raw_path, suffixes=suffixes)
    if _sha256(path) != expected_hash.lower():
        raise ProductVisionUnavailable("Vision artifact checksum mismatch.")
    return path


@dataclass(frozen=True)
class CatalogEntry:
    item_id: str
    title: str
    category: str | None
    image_id: str | None


class ProductVisionService:
    def __init__(self) -> None:
        self._initialized = False
        self._available = False
        self._reason = "Genuine vision artifacts have not been initialized."
        self._session: Any | None = None
        self._input_name: str | None = None
        self._feature_dim = 0
        self._embeddings: np.ndarray | None = None
        self._catalog: tuple[CatalogEntry, ...] = ()
        self._class_names: tuple[str, ...] = ()
        self._classifier_weights: np.ndarray | None = None
        self._classifier_bias: np.ndarray | None = None
        self._model_sha256 = ""
        self._model_id = settings.VISION_MODEL_ID

    @property
    def available(self) -> bool:
        return self._available

    @property
    def reason(self) -> str:
        return self._reason

    def metadata(self) -> dict[str, str | bool]:
        return {
            "available": self._available,
            "model_id": self._model_id,
            "preprocessing": PREPROCESSING_ID,
            "artifact_sha256": self._model_sha256,
            "reason": "" if self._available else self._reason,
        }

    def initialize(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        try:
            model_path = _verified_path(settings.VISION_MODEL_PATH, settings.VISION_MODEL_SHA256, suffixes={".onnx"})
            index_path = _verified_path(settings.VISION_CATALOG_INDEX_PATH, settings.VISION_CATALOG_INDEX_SHA256, suffixes={".npz"})
            manifest_path = _trusted_path(settings.VISION_CATALOG_MANIFEST_PATH, suffixes={".json"})
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self._load_bundle(model_path, index_path, manifest)
            self._model_sha256 = settings.VISION_MODEL_SHA256 or ""
            self._available = True
            self._reason = ""
        except Exception as exc:
            self._available = False
            self._reason = str(exc) if isinstance(exc, ProductVisionUnavailable) else "Genuine vision artifacts could not be initialized."
            logger.warning("Genuine product vision unavailable. reason=%s", self._reason)

    def _load_bundle(self, model_path: Path, index_path: Path, manifest: dict[str, Any]) -> None:
        if manifest.get("format_version") != 1:
            raise ProductVisionUnavailable("Unsupported catalog manifest format.")
        if manifest.get("model_id") != self._model_id or manifest.get("preprocessing") != PREPROCESSING_ID:
            raise ProductVisionUnavailable("Catalog manifest is incompatible with the vision model.")
        if manifest.get("model_sha256") != settings.VISION_MODEL_SHA256:
            raise ProductVisionUnavailable("Catalog manifest references a different model artifact.")
        entries = manifest.get("catalog")
        if not isinstance(entries, list) or not entries:
            raise ProductVisionUnavailable("Catalog manifest contains no products.")
        self._catalog = tuple(
            CatalogEntry(
                item_id=str(entry["item_id"]),
                title=str(entry["title"]),
                category=str(entry["category"]) if entry.get("category") is not None else None,
                image_id=str(entry["image_id"]) if entry.get("image_id") is not None else None,
            )
            for entry in entries
        )
        with np.load(index_path, allow_pickle=False) as index:
            raw_embeddings = index["embeddings"]
            if raw_embeddings.ndim != 2 or raw_embeddings.shape[0] != len(self._catalog):
                raise ProductVisionUnavailable("Catalog embedding index has an invalid shape.")
            if str(index["model_sha256"].item()) != settings.VISION_MODEL_SHA256:
                raise ProductVisionUnavailable("Catalog embedding index references a different model artifact.")
            if str(index["preprocessing"].item()) != PREPROCESSING_ID:
                raise ProductVisionUnavailable("Catalog embedding index has incompatible preprocessing.")
            if str(index["model_id"].item()) != self._model_id:
                raise ProductVisionUnavailable("Catalog embedding index references a different model.")

            is_fp16 = raw_embeddings.dtype == np.float16
            norm_atol = 5e-3 if is_fp16 else 1e-4
            embeddings_fp16 = np.asarray(raw_embeddings, dtype=np.float16)
            total_rows = embeddings_fp16.shape[0]
            for start in range(0, total_rows, 4096):
                chunk = embeddings_fp16[start : min(total_rows, start + 4096)].astype(np.float32)
                if not np.all(np.isfinite(chunk)):
                    raise ProductVisionUnavailable("Catalog embedding index is not normalized.")
                norms = np.linalg.norm(chunk, axis=1)
                if not np.allclose(norms, 1.0, atol=norm_atol):
                    raise ProductVisionUnavailable("Catalog embedding index is not normalized.")

            self._embeddings = embeddings_fp16
            self._feature_dim = int(embeddings_fp16.shape[1])
            del raw_embeddings
            gc.collect()
            if {"class_names", "classifier_weights", "classifier_bias"} <= set(index.files):
                class_names = tuple(str(value) for value in index["class_names"].tolist())
                weights = np.asarray(index["classifier_weights"], dtype=np.float32)
                bias = np.asarray(index["classifier_bias"], dtype=np.float32)
                if not class_names or weights.shape != (len(class_names), self._feature_dim) or bias.shape != (len(class_names),):
                    raise ProductVisionUnavailable("Catalog classifier head has an invalid shape.")
                self._class_names, self._classifier_weights, self._classifier_bias = class_names, weights, bias
        self._load_session(model_path)

    def _load_session(self, model_path: Path) -> None:
        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise ProductVisionUnavailable("onnxruntime is required for genuine vision inference.") from exc
        try:
            session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
            inputs = session.get_inputs()
            if len(inputs) != 1:
                raise ProductVisionUnavailable("Vision ONNX artifact must expose exactly one input.")
            shape = inputs[0].shape
            if len(shape) != 4 or shape[1] != 3 or shape[2] != 224 or shape[3] != 224:
                raise ProductVisionUnavailable("Vision ONNX artifact has an incompatible input shape.")
            output_dim = session.get_outputs()[0].shape[-1]
            if output_dim != self._feature_dim:
                raise ProductVisionUnavailable("Vision ONNX artifact output dimension does not match the catalog index.")
        except ProductVisionUnavailable:
            raise
        except Exception as exc:
            raise ProductVisionUnavailable("Trusted ONNX vision artifact could not be loaded.") from exc
        self._session = session
        self._input_name = inputs[0].name

    def _embedding(self, image_rgb: np.ndarray) -> np.ndarray:
        if not self._available or self._session is None:
            raise ProductVisionUnavailable(self._reason)
        if image_rgb.ndim != 3 or image_rgb.shape[2] != 3:
            raise ValueError("Decoded image must be RGB.")
        from PIL import Image

        pil = Image.fromarray(image_rgb).resize((224, 224), Image.BILINEAR)
        resized = np.asarray(pil, dtype=np.float32) / 255.0
        normalized = (resized - IMAGENET_MEAN) / IMAGENET_STD
        tensor = np.ascontiguousarray(normalized.transpose(2, 0, 1)[None, ...])
        features = self._session.run(None, {self._input_name: tensor})[0][0].astype(np.float32)
        norm = float(np.linalg.norm(features))
        if not np.isfinite(norm) or norm == 0:
            raise ProductVisionUnavailable("Vision backbone produced an invalid embedding.")
        return features / norm

    @staticmethod
    def preprocessing(image_rgb: np.ndarray) -> dict[str, Any]:
        height, width, channels = image_rgb.shape
        return {
            "original_size": [width, height, channels],
            "resized_size": [224, 224, 3],
            "has_blur": False,
            "edge_pixels": 0,
        }

    def classify(self, image_rgb: np.ndarray) -> dict[str, Any]:
        embedding = self._embedding(image_rgb)
        if self._classifier_weights is None or self._classifier_bias is None or not self._class_names:
            raise ProductVisionUnavailable("A compatible trained classification head is unavailable.")
        logits = self._classifier_weights @ embedding + self._classifier_bias
        logits -= np.max(logits)
        probabilities = np.exp(logits) / np.exp(logits).sum()
        selected = int(np.argmax(probabilities))
        confidence = float(probabilities[selected])
        rejected = confidence < settings.VISION_REJECTION_THRESHOLD
        return {
            "category": None if rejected else self._class_names[selected],
            "confidence": confidence,
            "all_probabilities": {name: float(value) for name, value in zip(self._class_names, probabilities)},
            "preprocessing": self.preprocessing(image_rgb),
            "rejected": rejected,
            "rejection_threshold": settings.VISION_REJECTION_THRESHOLD,
            "model_version": self._model_id,
        }

    def search(self, image_rgb: np.ndarray, *, limit: int = 5) -> dict[str, Any]:
        embedding = self._embedding(image_rgb)
        if self._embeddings is None:
            raise ProductVisionUnavailable("A compatible catalog embedding index is unavailable.")
        total_rows = self._embeddings.shape[0]
        scores = np.empty(total_rows, dtype=np.float32)
        chunk_size = 4096
        for start in range(0, total_rows, chunk_size):
            end = min(total_rows, start + chunk_size)
            scores[start:end] = self._embeddings[start:end].astype(np.float32) @ embedding
        ordered = np.argsort(-scores, kind="stable")[:limit]
        results = [
            {
                "item_id": self._catalog[int(index)].item_id,
                "title": self._catalog[int(index)].title,
                "category": self._catalog[int(index)].category,
                "image_id": self._catalog[int(index)].image_id,
                "similarity": float(scores[int(index)]),
            }
            for index in ordered
            if float(scores[int(index)]) >= settings.VISION_SEARCH_MIN_SIMILARITY
        ]
        return {
            "model_version": self._model_id,
            "no_match": not results,
            "minimum_similarity": settings.VISION_SEARCH_MIN_SIMILARITY,
            "results": results,
            "preprocessing": self.preprocessing(image_rgb),
        }


product_vision_service = ProductVisionService()
