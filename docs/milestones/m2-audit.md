# M2 initial audit — genuine vision and visual product search

> **M2b outcome (2026-12-06):** the blocked state below was resolved. ABO
> `abo-images-small.tar` was acquired and checksum-recorded, the union-find +
> dHash split protocol was applied, MobileNetV2 (frozen ImageNet features +
> logistic-regression head) was selected on validation over MobileNetV3-Small
> and the HSV baseline, exported to ONNX, and packaged as a checksum-verified
> catalog index. Measured gates and caveats are in
> `docs/models/vision-m2.md`; pipeline scripts and `metrics.json` live outside
> Git in `~/Library/Application Support/SmartRetail/abo-audit-20261206/`.

Audit date: 2026-12-03.  M2 starts from M1 commit
`cbf312c29dfe9577a5d72142eecf191076c63da8`.

## Current implementation

`app/services/cv_service.py` currently extracts HSV histograms and resized
grayscale pixels, then calls `predict_proba()` on
`app/models/product_classifier.pkl`. `scripts/train_all_models.py` constructs
250 synthetic colour/spatial patterns (50 for each of five labels) and trains a
scikit-learn `LogisticRegression`. It is neither MobileNetV2 nor a genuine
product-image classifier. It has no held-out retail evaluation, calibration,
product catalog, image embeddings, catalog index, retrieval metrics, or
SKU-aware split. The frontend correctly labels it as experimental/synthetic,
but it must not remain the live product-classification implementation.

The public route `POST /api/v1/classify-product` has bounded multipart input,
decoded-image checks, worker-thread execution, explicit 503 behavior, and
anonymous non-persistence. It needs a real model contract and a visual-search
route while retaining those controls. There is no committed Playwright package,
configuration, or test file. Existing browser smoke evidence is therefore not
reproducible from the repository.

No product-image or catalog dataset exists in the repository. The only model
artifacts are legacy pickle demonstrations; the protected face pickle is out of
scope and was not opened or used during this audit.

## Candidate dataset assessment

Amazon Berkeley Objects (ABO), published by Amazon/UC Berkeley, is the
selected candidate pending successful acquisition. The official AWS Open Data
registry identifies 147,702 listings, 398,212 catalog images, stable `item_id`
identifiers, product-type metadata, and CC BY 4.0 licensing. The official
dataset page documents the 2023 license update, the required attribution, a
83 MiB listing archive, a 3 GiB max-256-pixel catalog archive, and 4 MiB
multi-view retrieval split metadata. It is suitable for product-only image
retrieval and an item-aware split.

Local free disk was 37 GiB before acquisition, sufficient for an explicitly
bounded subset but not for indiscriminate archives. Dataset material must stay
outside Git and the repository. The direct official listing archive and a
single 5.3 MiB listing shard both stalled after partial transfers in this
environment. Their partial files are isolated under
`/private/tmp/smart-retail-m2-abo-20261203/`; neither is treated as a dataset,
training input, or evaluation source.

Consequently, M2 training, a catalog index, held-out classification/retrieval
metrics, artifact checksum, and performance benchmark are **blocked**, not
omitted or simulated. The implementation may only expose an explicit
model-unavailable result until an official, complete, checksum-recorded ABO
subset is acquired and prepared.

## Required M2 changes

1. Remove the synthetic classifier from serving and from current-product claims.
2. Add an optional genuine pretrained vision-runtime contract, catalog/index
   manifest validation, normalized embedding retrieval, and no-match handling.
3. Add an acquisition/preparation/training workflow that enforces item/SKU
   grouping before split and writes reproducibility manifests outside Git.
4. Add a committed Playwright smoke harness and frontend visual-search states.
5. Keep biometric paths retired and public image inference stateless.

## Sources

- [Amazon Berkeley Objects on AWS Open Data](https://registry.opendata.aws/amazon-berkeley-objects/)
- [ABO official dataset page](https://amazon-berkeley-objects.s3.amazonaws.com/index.html)
- [CC BY 4.0 license text](https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/LICENSE-CC-BY-4.0.txt)
