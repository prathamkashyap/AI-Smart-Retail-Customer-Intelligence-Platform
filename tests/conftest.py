import io
import os
from pathlib import Path
from secrets import token_hex
import subprocess
import sys
import tempfile

import cv2
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image
from pydantic import SecretStr
import pytest
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.database import Base, configure_database, get_db
from app.database_safety import artifact_snapshot, assert_artifacts_unchanged
from app.main import app
from app.pipeline import pipeline


@pytest.fixture(scope="session")
def test_engine():
    snapshot = artifact_snapshot()
    descriptor, database_path = tempfile.mkstemp(prefix="smart-retail-m1-pytest-", dir=tempfile.gettempdir())
    os.close(descriptor)
    url = f"sqlite:///{database_path}"
    script = Path(__file__).resolve().parents[1] / "scripts" / "migrate.py"
    completed = subprocess.run(
        [sys.executable, str(script), "--database-url", url, "--disposable"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    engine = configure_database(url)
    try:
        yield engine
    finally:
        engine.dispose()
        assert_artifacts_unchanged(snapshot)
        Path(database_path).unlink(missing_ok=True)


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    pipeline.initialize()


@pytest.fixture
def db_session(test_engine):
    with sessionmaker(bind=test_engine)() as session:
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()
        yield session
        session.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()


@pytest.fixture
def client(db_session, monkeypatch):
    monkeypatch.setattr(settings, "API_KEY", None)
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def operator_headers(client, monkeypatch):
    key = token_hex(32)
    monkeypatch.setattr(settings, "API_KEY", SecretStr(key))
    return {"X-API-Key": key}


@pytest.fixture
def sample_image_bytes():
    img_np = np.zeros((224, 224, 3), dtype=np.uint8)
    cv2.circle(img_np, (112, 112), 60, (255, 200, 180), -1)
    img_pil = Image.fromarray(img_np)
    buffer = io.BytesIO()
    img_pil.save(buffer, format="JPEG")
    return buffer.getvalue()
