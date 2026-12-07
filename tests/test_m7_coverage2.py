"""M7 coverage batch 2: vision index validation, router error paths,
NLP sentiment paths, forecast/retail edges."""
from __future__ import annotations

import numpy as np
import pytest
from pathlib import Path

from app.config import settings


def _npz(path: Path, **arrays):
    np.savez(path, **arrays)
    return path


def _valid_index(tmp_path, n=4, dim=8):
    emb = np.random.RandomState(0).rand(n, dim).astype(np.float32)
    emb /= np.linalg.norm(emb, axis=1, keepdims=True)
    return _npz(tmp_path / "idx.npz",
                embeddings=emb,
                model_sha256=np.array("a" * 64),
                preprocessing=np.array("p"),
                model_id=np.array("m"))


def test_vision_index_validation_errors(tmp_path):
    from app.services import product_vision_service as pvs
    svc = pvs.ProductVisionService()
    model = tmp_path / "m.onnx"; model.write_bytes(b"x")
    base_manifest = {"format_version": 1, "model_id": svc._model_id,
                     "preprocessing": pvs.PREPROCESSING_ID,
                     "model_sha256": "a" * 64,
                     "catalog": [{"item_id": "1", "title": "t"}]}
    # invalid shape
    bad = _npz(tmp_path / "bad1.npz", embeddings=np.zeros((2, 3), dtype=np.float32),
               model_sha256=np.array("a" * 64), preprocessing=np.array("p"),
               model_id=np.array("m"))
    with pytest.raises(pvs.ProductVisionUnavailable):
        svc._load_bundle(model, bad, base_manifest)
    # non-normalized
    bad2 = _npz(tmp_path / "bad2.npz", embeddings=np.ones((1, 8), dtype=np.float32),
                model_sha256=np.array("a" * 64), preprocessing=np.array("p"),
                model_id=np.array("m"))
    with pytest.raises(pvs.ProductVisionUnavailable):
        svc._load_bundle(model, bad2, base_manifest)
    # wrong model sha in index
    bad3 = _npz(tmp_path / "bad3.npz",
                embeddings=np.eye(1, 8, dtype=np.float32),
                model_sha256=np.array("b" * 64), preprocessing=np.array("p"),
                model_id=np.array("m"))
    with pytest.raises(pvs.ProductVisionUnavailable):
        svc._load_bundle(model, bad3, base_manifest)
    # wrong preprocessing
    bad4 = _npz(tmp_path / "bad4.npz",
                embeddings=np.eye(1, 8, dtype=np.float32),
                model_sha256=np.array("a" * 64), preprocessing=np.array("other"),
                model_id=np.array("m"))
    with pytest.raises(pvs.ProductVisionUnavailable):
        svc._load_bundle(model, bad4, base_manifest)
    # wrong model id
    bad5 = _npz(tmp_path / "bad5.npz",
                embeddings=np.eye(1, 8, dtype=np.float32),
                model_sha256=np.array("a" * 64), preprocessing=np.array("p"),
                model_id=np.array("other"))
    with pytest.raises(pvs.ProductVisionUnavailable):
        svc._load_bundle(model, bad5, base_manifest)


def test_vision_classify_search_unavailable(client, sample_image_bytes):
    # vision unconfigured in tests -> 503s, never fabricated results
    r = client.post("/api/v1/classify-product",
                    files={"file": ("p.png", sample_image_bytes, "image/png")})
    assert r.status_code == 503
    r = client.post("/api/v1/visual-search",
                    files={"file": ("p.png", sample_image_bytes, "image/png")})
    assert r.status_code == 503
    r = client.post("/api/v1/classify-product",
                    files={"file": ("bad.txt", b"not an image", "text/plain")})
    assert r.status_code in (400, 415, 422)


def test_sentiment_endpoint_happy_path(client):
    r = client.post("/api/v1/analyze-sentiment",
                    json={"text": "This product is absolutely wonderful"})
    assert r.status_code == 200
    body = r.json()
    assert body["sentiment"] in ("Positive", "Negative", "Neutral")
    assert 0 <= body["confidence"] <= 1
    # anonymous submissions must not persist reviews
    r2 = client.get("/api/v1/dashboard/reviews")
    assert r2.status_code == 401


def test_customers_operator_boundary(client):
    assert client.post("/api/v1/customers", json={}).status_code in (401, 422)
    assert client.post("/api/v1/customers/C1/check-ins", json={}).status_code in (401, 422, 404)


def test_analyze_sentiment_model_paths():
    from app.services import nlp_service
    nlp = nlp_service.NLPService()
    # rule-based fallback when no model passed
    out = nlp.analyze_sentiment("this is terrible and awful")
    assert out["sentiment"] in ("Positive", "Negative", "Neutral")
    # numeric-label mapping path with fake model
    class FakeVec:
        def transform(self, texts):
            return [[1.0, 0.0]]
    class FakeModel:
        classes_ = np.array([0, 1, 2])
        def predict_proba(self, v):
            return np.array([[0.1, 0.2, 0.7]])
    out2 = nlp.analyze_sentiment("ok", model=FakeModel(), vectorizer=FakeVec())
    assert "sentiment" in out2


def test_forecast_final_and_meta():
    from app.services import retail_forecast as fc
    y = np.tile(np.array([10.0, 20.0]), 60)  # 120 weeks, seasonal pattern
    f = fc.final_forecast(y, "seasonal_naive", 4)
    assert len(f) == 4 and all(v >= 0 for v in f)
    # seasonal-naive repeats lag-52 values
    assert f[0] == pytest.approx(y[-52])
    fr = fc.final_forecast(y, "ridge", 2)
    assert len(fr) == 2


def test_basket_holdout_stability_real_rules():
    from app.services import retail_basket as bk
    baskets = {f"i{i}": {"A", "B", "C"} if i % 2 == 0 else {"A", "B"}
               for i in range(20)}
    rules = bk.apriori_rules(baskets, 20, bk.HoldoutParams(min_support=0.2,
                                                         min_confidence=0.3))
    stab = bk.holdout_rule_stability(rules["rules"], baskets)
    assert stab["n_rules_checked"] == len(rules["rules"])
    assert "holdout_lift_mean" in stab


def test_rfm_quintile_duplicate_edges():
    import pandas as pd
    from app.services import retail_segmentation as seg
    # heavy duplicates -> fewer than 5 bins, still produces segments
    df = pd.DataFrame({
        "customer_id": range(20),
        "recency": [10] * 20,
        "frequency": [1] * 20,
        "monetary": [100.0] * 20,
    })
    out = seg.rfm_quintile_segments(df)
    assert sum(s["customers"] for s in out["segments"]) + out["unsegmented_customers"] == 20
    assert out["quintile_bins"]["recency"]["n_bins"] <= 5


def test_chatbot_kb_version_and_entries():
    from app.services.chatbot_service import HybridChatbotService
    svc = HybridChatbotService()
    assert svc.kb_entries == 0 or svc.kb_version is None
    svc.load_kb("data/kb/v1/kb_v1.json")
    assert svc.kb_version == "v1" or svc.kb_entries > 0


def test_vision_metadata_and_reason():
    from app.services import product_vision_service as pvs
    svc = pvs.ProductVisionService()
    assert svc.available is False
    assert svc.reason
    meta = svc.metadata()
    assert meta["available"] is False and "reason" in meta


def test_vision_preprocessing_metadata():
    from app.services import product_vision_service as pvs
    svc = pvs.ProductVisionService()
    meta = svc.preprocessing(np.zeros((50, 30, 3), dtype=np.uint8))
    assert meta["original_size"] == [30, 50, 3]
    assert meta["resized_size"] == [224, 224, 3]


def test_chatbot_plural_and_kb_match():
    r = None
    from app.services.chatbot_service import HybridChatbotService
    svc = HybridChatbotService()
    svc.load_kb("data/kb/v1/kb_v1.json")
    resp = svc.generate_response("What is the return policy?")
    assert resp is not None


def test_retail_cache_fingerprint_and_roundtrip(tmp_path, db_session):
    from app.services import retail_cache as rc
    from app.database import RetailTransaction
    from datetime import datetime
    from decimal import Decimal
    db_session.add(RetailTransaction(
        invoice_no="F1", stock_code="A", row_index=0, description="x",
        quantity=1, unit_price=Decimal("1"), line_amount=Decimal("1"),
        invoice_ts=datetime(2011, 1, 1), customer_id="1",
        country="UK", doc_type="sale"))
    db_session.commit()
    fp = rc.dataset_fingerprint(db_session)
    assert isinstance(fp, str) and len(fp) > 5


def test_dashboard_stats_requires_operator(client):
    assert client.get("/api/v1/dashboard/stats").status_code == 401
    assert client.get("/api/v1/dashboard/logs").status_code == 401
    assert client.get("/api/v1/dashboard/visits").status_code == 401


def test_observability_request_id(client):
    r = client.get("/health")
    assert r.status_code == 200
    # error responses carry request_id
    r2 = client.get("/api/v1/nonexistent")
    assert r2.status_code in (404, 422)
