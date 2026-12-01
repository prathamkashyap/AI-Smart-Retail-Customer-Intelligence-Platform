import os
import sys
import io
from secrets import token_hex

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
import cv2
from PIL import Image
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.pipeline import pipeline
from app.config import settings


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    test_db = tmp_path_factory.mktemp("retail-db") / "test.db"
    engine = create_engine(f"sqlite:///{test_db}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    pipeline.initialize()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()
    with sessionmaker(bind=connection)() as session:
        yield session
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session, monkeypatch):
    monkeypatch.setattr("app.main.init_db", lambda: None)
    monkeypatch.setattr(settings, "API_KEY", None)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db_session)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def operator_headers(client, monkeypatch):
    key = token_hex(32)
    monkeypatch.setattr(settings, "API_KEY", SecretStr(key))
    return {"X-API-Key": key}


@pytest.fixture
def sample_image_bytes():
    """Generates synthetic test image bytes (224x224 RGB)."""
    img_np = np.zeros((224, 224, 3), dtype=np.uint8)
    # Draw face shape for detection test
    cv2.circle(img_np, (112, 112), 60, (255, 200, 180), -1)
    cv2.circle(img_np, (90, 95), 10, (50, 50, 50), -1)
    cv2.circle(img_np, (134, 95), 10, (50, 50, 50), -1)
    cv2.ellipse(img_np, (112, 145), (25, 10), 0, 0, 180, (50, 50, 50), 3)

    img_pil = Image.fromarray(img_np)
    buf = io.BytesIO()
    img_pil.save(buf, format="JPEG")
    return buf.getvalue()
