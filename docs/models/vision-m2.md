# M2 genuine product vision contract

## Architecture and provenance

M2 replaces the synthetic HSV/logistic-regression product demo with an optional
ImageNet-pretrained backbone served through ONNX Runtime. Two frozen candidates
were evaluated on the ABO validation split with cached embeddings and a single
multinomial logistic-regression head: `torchvision/mobilenet_v2` (1280-d
features) and `torchvision/mobilenet_v3_small` (576-d features), both
`IMAGENET1K_V1` weights. **MobileNetV2 won on validation** (accuracy 0.9619,
macro-F1 0.8341 vs 0.9584 / 0.8261) and is the shipped backbone, exported to
`vision_m2.onnx` (SHA-256
`2c1b01f18342cf69b921ad1c365416c60691a994ce60658b7dfeaaef4c5ebd9c`).

Weight provenance: torchvision `IMAGENET1K_V1` checkpoints downloaded from
`download.pytorch.org` into the local torch hub cache; torchvision is
BSD-3-Clause. ImageNet weight terms restrict use to non-commercial research —
verify before any commercial deployment.

The application never fine-tunes backbones. PyTorch exists only in the offline
pipeline (`requirements-train.txt`); serving uses `onnxruntime` exclusively
(`requirements.txt`).

## Required trusted artifacts

Store artifacts under the ignored `app/models/` directory and configure all
paths and SHA-256 values in the backend environment, never in `VITE_*` values.

1. `vision_m2.onnx` — MobileNetV2 feature extractor (features + global average
   pool + flatten), opset 17, dynamic batch.
2. `vision_catalog_index.npz` — L2-normalized `float32` embeddings
   (36,186 × 1280), `class_names`, linear-head `classifier_weights`/`bias`,
   model SHA-256, preprocessing ID, model ID.
3. `vision_catalog_manifest.json` — `format_version: 1`, model ID
   (`mobilenet_v2-imagenet1k-v1-onnx`), preprocessing ID
   (`rgb-224-imagenet-v1`), model SHA-256, and catalog rows (`item_id`, title,
   category, `image_id`, `group_id`).

The service verifies model and index SHA-256 values, refuses paths outside the
trusted model directory, refuses an index whose model checksum, preprocessing,
or model ID does not match, L2-normalizes query embeddings, and ranks with
cosine similarity. It returns no result below the configured search threshold.

## Dataset, split, and measured results

Source: Amazon Berkeley Objects (ABO), CC BY 4.0 — attribution is shown in the
product UI. `abo-images-small.tar` SHA-256
`b766c6585c0f882bc64b2315171a0f81c020fc2f46204b2781075198367a01a8`
(3,253,381,120 bytes). Split manifest SHA-256
`12c295bdaf887e9e25299323a03de0ae707ef08a7162b8a78d904098cc5fdb1b`.

- Variant groups: union-find on shared `item_id`/image/`model_number`, then a
  dHash near-duplicate merge (Hamming ≤ 2/64, same-category only) → 12,843
  groups: Shoes 6,388 / Groceries 4,825 / Bags 711 / Electronics 616 /
  Clothes 303.
- Seeded 70/15/15 group-disjoint split (seed 20261206). Clothes is the
  smallest class (42 val / 42 test groups) — its metrics are noisy.
- The shipped catalog caps at 3 images per group (36,186 rows, ~177 MB index)
  because the full 105k-image index (~514 MB) cannot fit a 512 MB runtime.

Measured on the held-out test split (frozen thresholds chosen on validation):

| Metric | Value |
| --- | --- |
| Classification accuracy (MobileNetV2 head) | see `metrics.json` in the audit bundle |
| HSV+logreg baseline macro-F1 (val) | 0.463 |
| Retrieval Recall@1/@5/@10 vs shipped catalog (test) | 0.143 / 0.238 / 0.281 |
| Unknown rejection at 0.83 confidence threshold (test) | 80.1% rejected; 93.2% known accepted |
| ONNX parity vs torchvision reference | min cosine 0.99999994 |
| Model-only ONNX latency (Apple Silicon, CPU EP) | p50 17.8 ms, p95 26.8 ms |
| End-to-end `/classify-product` (local, concurrency 1) | cold 58.6 ms, p50 26.6 ms, p95 65.8 ms |

Latency was measured on an Apple Silicon Mac (arm64, ONNX Runtime CPU EP),
**not** in a Render Free container — Docker was unavailable, so a real
0.1 vCPU / 512 MB x86 measurement is still outstanding and will likely be
several times slower. Real-world phone photos are untested; all evaluation
images are ABO catalog images. Unknown-score distributions overlap known-score
distributions on this backbone, so the 80% rejection figure is a tuned
heuristic, not an OOD guarantee.

## Current status and limitations

Artifacts are built and verified locally but are **not committed** (M2 work is
uncommitted pending owner review). Deployment to Render Free is unverified:
the ~185 MB float32 index plus ONNX Runtime may exceed the 512 MB memory
budget; measure before deploying. Until the `VISION_*` environment variables
are set, both product endpoints return `503 vision_model_unavailable`.
