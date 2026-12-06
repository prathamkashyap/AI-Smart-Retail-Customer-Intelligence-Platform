from __future__ import annotations

import os

import pytest

from app.nltk_data import configure_nltk_data
from app.services.nlp_service import nlp_service


def test_default_nltk_cache_is_private_and_supports_lemmatization():
    path = configure_nltk_data()
    assert path.stat().st_mode & 0o077 == 0
    assert nlp_service.lemmatizer is not None
    assert "product" in nlp_service.preprocess_text("Products are excellent")["tokens"]


def test_owner_readable_but_non_private_nltk_directory_is_rejected(tmp_path, monkeypatch):
    os.chmod(tmp_path, 0o755)
    monkeypatch.setattr("app.nltk_data.settings.NLTK_DATA_DIR", str(tmp_path))
    with pytest.raises(RuntimeError, match="owner-only"):
        configure_nltk_data()
