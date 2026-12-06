import numpy as np

from app.services.cv_service import cv_service
from app.services.product_vision_service import CatalogEntry, ProductVisionService


def test_read_image_bytes(sample_image_bytes):
    img_bgr = cv_service.read_image_bytes(sample_image_bytes)
    assert isinstance(img_bgr, np.ndarray)
    assert img_bgr.shape[2] == 3


def test_preprocess_image(sample_image_bytes):
    img_bgr = cv_service.read_image_bytes(sample_image_bytes)
    prep = cv_service.preprocess_image(img_bgr, target_size=(224, 224))

    assert "gray" in prep
    assert "edges" in prep
    assert "edge_pixel_count" in prep
    assert prep["resized_shape"] == (224, 224, 3)


def test_embedding_classification_rejection_and_normalized_cosine_search(monkeypatch):
    service = ProductVisionService()
    service._available = True
    service._reason = ""
    service._catalog = (
        CatalogEntry("ABO-1", "Sofa", "SOFA", "IMG-1"),
        CatalogEntry("ABO-2", "Lamp", "LAMP", "IMG-2"),
    )
    service._embeddings = np.vstack((np.array([1.0] + [0.0] * 575), np.array([0.0, 1.0] + [0.0] * 574))).astype(np.float32)
    service._class_names = ("SOFA", "LAMP")
    service._classifier_weights = service._embeddings.copy()
    service._classifier_bias = np.array([0.0, -1.0], dtype=np.float32)
    monkeypatch.setattr(service, "_embedding", lambda _image: np.array([1.0] + [0.0] * 575, dtype=np.float32))
    monkeypatch.setattr("app.services.product_vision_service.settings.VISION_REJECTION_THRESHOLD", 0.9)
    monkeypatch.setattr("app.services.product_vision_service.settings.VISION_SEARCH_MIN_SIMILARITY", 0.5)
    image = np.zeros((224, 224, 3), dtype=np.uint8)
    classified = service.classify(image)
    searched = service.search(image, limit=2)
    assert classified["rejected"] is True and classified["category"] is None
    assert searched["no_match"] is False
    assert [row["item_id"] for row in searched["results"]] == ["ABO-1"]


def test_search_returns_no_match_below_threshold(monkeypatch):
    service = ProductVisionService()
    service._available = True
    service._reason = ""
    service._catalog = (CatalogEntry("ABO-1", "Sofa", "SOFA", "IMG-1"),)
    service._embeddings = np.array([[1.0] + [0.0] * 575], dtype=np.float32)
    monkeypatch.setattr(service, "_embedding", lambda _image: np.array([0.0, 1.0] + [0.0] * 574, dtype=np.float32))
    monkeypatch.setattr("app.services.product_vision_service.settings.VISION_SEARCH_MIN_SIMILARITY", 0.65)
    result = service.search(np.zeros((224, 224, 3), dtype=np.uint8))
    assert result["no_match"] is True
    assert result["results"] == []
