"""Build a compact 512MB-friendly float16 vision catalog index (1 image per group_id)."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


def _sha256(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Compact ABO vision catalog index to 1-per-group float16.")
    parser.add_argument("--index", default="app/models/vision_catalog_index.npz")
    parser.add_argument("--manifest", default="app/models/vision_catalog_manifest.json")
    parser.add_argument("--out-index", default="app/models/vision_catalog_index_compact.npz")
    parser.add_argument("--out-manifest", default="app/models/vision_catalog_manifest_compact.json")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    catalog = manifest["catalog"]

    keep_indices: list[int] = []
    compact_catalog: list[dict] = []
    seen_groups: set[str] = set()
    for idx, entry in enumerate(catalog):
        group_key = str(entry.get("group_id") or entry.get("item_id") or idx)
        if group_key in seen_groups:
            continue
        seen_groups.add(group_key)
        keep_indices.append(idx)
        compact_catalog.append(entry)

    idx_arr = np.asarray(keep_indices, dtype=np.int64)
    with np.load(args.index, allow_pickle=False) as src:
        emb = np.asarray(src["embeddings"][idx_arr], dtype=np.float32)
        norms = np.linalg.norm(emb, axis=1, keepdims=True)
        emb = (emb / np.maximum(norms, 1e-12)).astype(np.float16)

        payload = {
            "embeddings": emb,
            "model_sha256": src["model_sha256"],
            "preprocessing": src["preprocessing"],
            "model_id": src["model_id"],
        }
        for optional_key in ("class_names", "classifier_weights", "classifier_bias"):
            if optional_key in src.files:
                payload[optional_key] = src[optional_key]

    out_index = Path(args.out_index)
    np.savez(out_index, **payload)

    out_manifest = Path(args.out_manifest)
    compact_manifest = dict(manifest)
    compact_manifest["catalog"] = compact_catalog
    out_manifest.write_text(json.dumps(compact_manifest), encoding="utf-8")

    print(
        f"Compact vision bundle ready: rows={len(compact_catalog)} "
        f"(from {len(catalog)}), index={out_index.stat().st_size / (1024 * 1024):.2f} MiB, "
        f"manifest={out_manifest.stat().st_size / (1024 * 1024):.2f} MiB"
    )
    print(f"VISION_CATALOG_INDEX_SHA256={_sha256(out_index)}")


if __name__ == "__main__":
    main()
