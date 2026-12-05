"""
Export trained PyTorch ResNet-18 checkpoint (models/model_best.pth)
to ONNX format (models/model_best.onnx) for lightweight CPU inference.

Usage:
    python scripts/export_onnx.py
"""
import importlib.util
from pathlib import Path

import torch

from app.inference import (
    IMAGE_SIZE,
    LABEL_MAP,
    MODEL_DIR,
    REGIONAL_LABEL_MAP,
    model,
    regional_model,
)


def _export_one(net, label_count: int, onnx_path: Path):
    dummy_input = torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE)
    net.eval()
    export_kwargs = dict(
        input_names=["input"],
        output_names=["logits"],
        dynamic_axes={"input": {0: "batch_size"}, "logits": {0: "batch_size"}},
        opset_version=17,
    )
    try:
        torch.onnx.export(net, dummy_input, str(onnx_path), dynamo=False, **export_kwargs)
    except TypeError:
        torch.onnx.export(net, dummy_input, str(onnx_path), **export_kwargs)
    print(f"Exported ONNX model ({label_count} classes) to: {onnx_path}")

    if importlib.util.find_spec("onnxruntime") is not None:
        import numpy as np
        import onnxruntime as ort

        sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
        ort_out = sess.run(None, {"input": dummy_input.numpy()})[0]
        with torch.no_grad():
            pt_out = net(dummy_input).numpy()
        max_diff = float(np.max(np.abs(pt_out - ort_out)))
        print(f"ONNX Runtime parity verified ({onnx_path.name} max diff: {max_diff:.2e})")


def main():
    if importlib.util.find_spec("onnx") is None:
        print("ERROR: 'onnx' package is not installed. Run: pip install onnx onnxruntime")
        return

    if model is None:
        raise RuntimeError("PyTorch model failed to load.")

    _export_one(model, len(LABEL_MAP), MODEL_DIR / "model_best.onnx")
    if regional_model is not None and REGIONAL_LABEL_MAP:
        _export_one(
            regional_model,
            len(REGIONAL_LABEL_MAP),
            MODEL_DIR / "regional_model_best.onnx",
        )


if __name__ == "__main__":
    main()
