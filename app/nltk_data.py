"""Provision only hash-verified, locally vendored NLTK archives into a private path."""

from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import tempfile

import nltk

from app.config import settings

RESOURCE_HASHES = {
    Path("corpora/stopwords.zip"): "48c0e52d8b52546e827f53761fb30300c0ab94f70660d28bd65ba0a86270946b",
    Path("corpora/wordnet.zip"): "cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59",
    Path("tokenizers/punkt_tab.zip"): "e57f64187974277726a3417ca6f181ec5403676c717672eef6a748a7b20e0106",
}


def _sha256(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _assert_private_directory(path: Path) -> None:
    metadata = path.stat()
    if not path.is_dir() or metadata.st_mode & 0o077:
        raise RuntimeError("NLTK_DATA_DIR must be an owner-only directory.")
    if hasattr(os, "geteuid") and metadata.st_uid != os.geteuid():
        raise RuntimeError("NLTK_DATA_DIR must be owned by the current user.")


def _provision_default(target: Path) -> None:
    source_root = Path(settings.DATA_DIR) / "nltk_data"
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(target, 0o700)
    _assert_private_directory(target)
    for relative, expected_hash in RESOURCE_HASHES.items():
        source = source_root / relative
        artifact = source.read_bytes()
        if sha256(artifact).hexdigest() != expected_hash:
            raise RuntimeError(f"Vendored NLTK archive checksum mismatch: {relative}")
        destination = target / relative
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if destination.exists() and _sha256(destination) == expected_hash:
            continue
        temporary = destination.with_suffix(destination.suffix + ".tmp")
        temporary.write_bytes(artifact)
        os.chmod(temporary, 0o600)
        temporary.replace(destination)


def configure_nltk_data() -> Path:
    """Configure NLTK without trusting a group-writable repository data tree."""
    if settings.NLTK_DATA_DIR:
        target = Path(settings.NLTK_DATA_DIR).expanduser().resolve()
        _assert_private_directory(target)
        for relative, expected_hash in RESOURCE_HASHES.items():
            if _sha256(target / relative) != expected_hash:
                raise RuntimeError(f"Configured NLTK archive is missing or untrusted: {relative}")
    else:
        target = Path(tempfile.gettempdir()) / "smart-retail-nltk-v1"
        _provision_default(target)
    target_string = str(target)
    if target_string not in nltk.data.path:
        nltk.data.path.insert(0, target_string)
    return target
