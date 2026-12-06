import io
from datetime import UTC, datetime

import pytest
from PIL import Image

from app.config import Settings, settings
from app.database import ChatLog, Customer, CustomerVisit, PredictionLog, Review
from app.services.product_vision_service import product_vision_service
from app.request_limits import BODY_LIMITS, MAX_IMAGE_BYTES
from app.routers import dashboard


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "Online"
    assert response.json()["docs"] == "/docs"


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "Degraded"
    assert response.json()["models_loaded"] is False
    assert response.json()["components"]["product_vision"] is False


def test_missing_genuine_artifacts_degrade_health_and_product_returns_503(client, sample_image_bytes):
    data = client.get("/health").json()
    assert data["status"] == "Degraded"
    assert data["models_loaded"] is False
    assert data["components"]["product_vision"] is False
    response = client.post("/classify-product", files={"file": ("test.jpg", sample_image_bytes, "image/jpeg")})
    assert response.status_code == 503
    assert response.json()["code"] == "vision_model_unavailable"


def test_product_model_unavailable_does_not_persist(client, sample_image_bytes, db_session):
    response = client.post("/classify-product", files={"file": ("test.jpg", sample_image_bytes, "image/jpeg")})
    assert response.status_code == 503
    assert response.json()["code"] == "vision_model_unavailable"
    assert db_session.query(PredictionLog).count() == 0


def test_analyze_sentiment_public_demo(client, db_session):
    response = client.post("/analyze-sentiment", json={"text": "Excellent service and high quality retail products!"})
    assert response.status_code == 200
    assert response.json()["sentiment"] == "Positive"
    assert response.json()["confidence"] > 0.40
    assert db_session.query(Review).count() == 0
    assert db_session.query(PredictionLog).count() == 0


def test_chatbot_public_demo(client, db_session):
    response = client.post("/chatbot", json={"message": "What are your store hours?"})
    assert response.status_code == 200
    assert response.json()["intent"] == "store_hours"
    assert db_session.query(ChatLog).count() == 0
    assert db_session.query(PredictionLog).count() == 0


def test_classify_product_public_demo_is_explicitly_unavailable_without_real_bundle(client, sample_image_bytes, db_session):
    response = client.post("/classify-product", files={"file": ("test.jpg", sample_image_bytes, "image/jpeg")})
    assert response.status_code == 503
    assert db_session.query(PredictionLog).count() == 0


def test_genuine_product_contract_uses_service_results_without_anonymous_persistence(client, sample_image_bytes, monkeypatch, db_session):
    preprocessing = {"original_size": [224, 224, 3], "resized_size": [224, 224, 3], "has_blur": False, "edge_pixels": 0}
    monkeypatch.setattr(product_vision_service, "classify", lambda _image: {
        "category": None, "confidence": 0.42, "all_probabilities": {"SOFA": 0.42, "LAMP": 0.58},
        "preprocessing": preprocessing, "rejected": True, "rejection_threshold": 0.55,
        "model_version": "torchvision/mobilenet_v3_small:IMAGENET1K_V1",
    })
    monkeypatch.setattr(product_vision_service, "search", lambda _image, *, limit: {
        "model_version": "torchvision/mobilenet_v3_small:IMAGENET1K_V1", "no_match": False,
        "minimum_similarity": 0.65, "preprocessing": preprocessing,
        "results": [{"item_id": "ABO-1", "title": "Synthetic test response only", "category": "SOFA", "image_id": "IMG-1", "similarity": 0.9}][:limit],
    })
    classified = client.post("/api/v1/classify-product", files={"file": ("test.bin", sample_image_bytes, "application/octet-stream")})
    searched = client.post("/api/v1/visual-search?limit=1", files={"file": ("test.bin", sample_image_bytes, "application/octet-stream")})
    assert classified.status_code == 200
    assert classified.json()["rejected"] is True and classified.json()["category"] is None
    assert searched.status_code == 200 and searched.json()["results"][0]["similarity"] == 0.9
    assert db_session.query(PredictionLog).count() == 0


@pytest.mark.parametrize("path", ["/register-customer", "/recognize-face"])
def test_biometrics_disabled_even_for_operator(client, operator_headers, path, sample_image_bytes, db_session):
    files = {"file": ("face.jpg", sample_image_bytes, "image/jpeg")}
    for headers in ({}, operator_headers):
        response = client.post(path, headers=headers, data={"name": "Demo", "customer_code": "TEST"}, files=files)
        assert response.status_code == 410
    assert db_session.query(Customer).count() == 0
    assert db_session.query(CustomerVisit).count() == 0
    assert db_session.query(PredictionLog).count() == 0


@pytest.mark.parametrize("name", ["stats", "visits", "reviews", "logs"])
def test_dashboard_requires_operator_in_development(client, operator_headers, name, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    assert client.get(f"/dashboard/{name}").status_code == 401
    assert client.get(f"/dashboard/{name}", headers={"X-API-Key": "incorrect"}).status_code == 401
    response = client.get(f"/dashboard/{name}", headers=operator_headers)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("key", ["", "a" * 28, " " * 64])
def test_unset_or_short_operator_key_disables_access(key, client, monkeypatch):
    config = Settings(API_KEY=key, _env_file=None)
    assert config.API_KEY is None
    monkeypatch.setattr(settings, "API_KEY", config.API_KEY)
    assert client.get("/dashboard/stats", headers={"X-API-Key": "a" * 64}).status_code == 401


def test_authorized_inference_can_save_and_read_reviews(client, operator_headers, db_session):
    review = "Great service!"
    rejected = client.post("/analyze-sentiment", json={"text": review}, headers={"X-API-Key": "incorrect"})
    assert rejected.status_code == 401
    assert db_session.query(Review).count() == 0
    assert client.post("/analyze-sentiment", json={"text": review}, headers=operator_headers).status_code == 200
    assert client.get("/dashboard/reviews").status_code == 401
    response = client.get("/dashboard/reviews", headers=operator_headers)
    assert response.json()["reviews"][0]["text"] == review
    assert db_session.query(PredictionLog).count() == 1


def test_empty_dashboard_contains_no_fabricated_counts(client, operator_headers):
    response = client.get("/dashboard/stats", headers=operator_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_visits"] == 0
    assert all(entry["visits"] == 0 for entry in data["monthly_visits"])
    assert data["top_product_categories"] == {}


def test_dashboard_counts_month_bounds_across_years(client, operator_headers, db_session):
    dates = [
        datetime(2025, 12, 31, 23, 59, 59, 999999, tzinfo=UTC),
        datetime(2026, 1, 1, tzinfo=UTC),
    ]
    db_session.add_all([
        CustomerVisit(customer_code="TEST", status="Known", confidence=1, visit_time=date)
        for date in dates
    ])
    db_session.add(
        PredictionLog(
            prediction_type="product_classification",
            category="Shoes",
            confidence=1,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
    )
    db_session.flush()
    data = client.get(
        "/dashboard/stats?start=2025-12-31T00:00:00Z&end=2026-01-02T00:00:00Z",
        headers=operator_headers,
    ).json()
    assert data["total_visits"] == 2
    daily = {entry["date"]: entry["visits"] for entry in data["daily_visits"]}
    assert daily["2025-12-31"] == 1
    assert daily["2026-01-01"] == 1
    monthly = {entry["month"]: entry["visits"] for entry in data["monthly_visits"]}
    assert monthly["2025-12"] == 1
    assert monthly["2026-01"] == 1
    assert sum(entry["visits"] for entry in data["monthly_visits"]) == 2
    assert data["top_product_categories"] == {"Shoes": 1}


def test_returning_customer_counts_require_two_visits_in_the_same_period(client, operator_headers, db_session):
    customer = Customer(customer_code="RETURN-01", name="Synthetic Customer", source="test")
    db_session.add(customer)
    db_session.flush()
    db_session.add_all([
        CustomerVisit(customer_id=customer.id, customer_code=customer.customer_code, status="Known", confidence=1, visit_time=datetime(2026, 1, 1, 9, tzinfo=UTC)),
        CustomerVisit(customer_id=customer.id, customer_code=customer.customer_code, status="Known", confidence=1, visit_time=datetime(2026, 1, 1, 12, tzinfo=UTC)),
        CustomerVisit(customer_id=customer.id, customer_code=customer.customer_code, status="Known", confidence=1, visit_time=datetime(2026, 1, 2, 9, tzinfo=UTC)),
    ])
    db_session.flush()
    data = client.get(
        "/api/v1/dashboard/stats?start=2026-01-01T00:00:00Z&end=2026-01-03T00:00:00Z",
        headers=operator_headers,
    ).json()
    assert data["unique_customers"] == 1
    assert data["returning_customers"] == 1
    daily = {entry["date"]: entry["returning_customers"] for entry in data["daily_visits"]}
    assert daily == {"2026-01-01": 1, "2026-01-02": 0}


@pytest.mark.parametrize(("path", "field", "length"), [
    ("/analyze-sentiment", "text", 4001), ("/chatbot", "message", 2001),
])
def test_text_field_length_bound(client, path, field, length):
    assert client.post(path, json={field: "a" * length}).status_code == 422


@pytest.mark.parametrize("path", ["/analyze-sentiment", "/chatbot", "/classify-product"])
def test_body_size_bound_with_or_without_content_length(client, path):
    payload = b"x" * (BODY_LIMITS[path] + 1)
    content_type = "multipart/form-data; boundary=test" if path == "/classify-product" else "application/json"
    for content in (payload, iter([payload[:10], payload[10:]])):
        response = client.post(path, content=content, headers={"Content-Type": content_type})
        assert response.status_code == 413
        assert response.json()["code"] == "request_too_large"


def test_image_validation(client):
    def submit(contents):
        return client.post("/classify-product", files={"file": ("image.png", contents, "image/png")})

    assert submit(b"invalid image").status_code == 400
    assert submit(b"x" * (MAX_IMAGE_BYTES + 1)).status_code == 413
    with io.BytesIO() as buf:
        Image.new("1", (5000, 3000)).save(buf, format="PNG")
        assert submit(buf.getvalue()).status_code == 413
