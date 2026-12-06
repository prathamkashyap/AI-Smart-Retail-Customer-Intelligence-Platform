"""Torch/ONNX parity test for the M2 vision backbone.

Requires the offline training environment (requirements-train.txt) and the
exported artifact; skipped otherwise. Verifies that the ONNX embedding matches
the torchvision reference within tolerance.
"""
import os

import numpy as np
import pytest

pytest.importorskip("torch")
pytest.importorskip("onnxruntime")

MODEL_PATH = os.path.join(
    os.path.dirname(__file__), "..", "app", "models", "vision_m2.onnx"
)


@pytest.mark.skipif(not os.path.exists(MODEL_PATH), reason="ONNX artifact not exported")
def test_onnx_matches_torchvision_reference():
    import torch
    import torchvision
    import onnxruntime as ort

    import json

    manifest_path = os.path.join(
        os.path.dirname(__file__), "..", "app", "models", "vision_catalog_manifest.json"
    )
    model_id = json.loads(open(manifest_path).read()).get("model_id", "")
    name = "mobilenet_v2" if "v2" in model_id else "mobilenet_v3_small"
    backbone = getattr(torchvision.models, name)(weights="IMAGENET1K_V1").eval()

    import torch.nn.functional as F

    class Embedder(torch.nn.Module):
        def forward(self, x):
            f = backbone.features(x)
            f = F.adaptive_avg_pool2d(f, (1, 1))
            return torch.flatten(f, 1)

    rng = np.random.default_rng(0)
    x = rng.random((2, 3, 224, 224), dtype=np.float32)
    with torch.no_grad():
        t_out = Embedder()(torch.from_numpy(x)).numpy()
    sess = ort.InferenceSession(MODEL_PATH, providers=["CPUExecutionProvider"])
    o_out = sess.run(None, {sess.get_inputs()[0].name: x})[0]
    t_n = t_out / (np.linalg.norm(t_out, axis=1, keepdims=True) + 1e-8)
    o_n = o_out / (np.linalg.norm(o_out, axis=1, keepdims=True) + 1e-8)
    cos = (t_n * o_n).sum(axis=1)
    assert cos.min() > 0.9999
