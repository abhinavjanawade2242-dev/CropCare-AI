import base64
import importlib.util
import json
import os
import time
import uuid
from io import BytesIO
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torchvision import models, transforms


# ============================================================
# PATHS & STORAGE LIMITS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_DIR = BASE_DIR / "models"
STATIC_DIR = BASE_DIR / "static"
STATIC_HEATMAPS_DIR = STATIC_DIR / "heatmaps"
STATIC_HEATMAPS_DIR.mkdir(parents=True, exist_ok=True)

MAX_HEATMAPS_TO_KEEP = 100
HEATMAP_TTL_SECONDS = 3600  # 1 hour

MODEL_PATH = MODEL_DIR / "model_best.pth"
LABEL_MAP_PATH = MODEL_DIR / "label_map.json"
CONFIG_PATH = MODEL_DIR / "model_config.json"

REGIONAL_MODEL_PATH = MODEL_DIR / "regional_model_best.pth"
REGIONAL_LABEL_MAP_PATH = MODEL_DIR / "regional_label_map.json"
REGIONAL_CONFIG_PATH = MODEL_DIR / "regional_model_config.json"


# ============================================================
# DEVICE
# ============================================================

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


# ============================================================
# MODEL CONFIGURATION
# ============================================================

NUM_CLASSES = 38
IMAGE_SIZE = 224

IMAGENET_MEAN = [
    0.485,
    0.456,
    0.406,
]

IMAGENET_STD = [
    0.229,
    0.224,
    0.225,
]


# ============================================================
# MODEL STATUS
# ============================================================

MODEL_STATUS = {
    "prediction_mode": "real",
    "model_loaded": False,
    "model_name": "ResNet18",
    "message": "Model is not loaded yet.",
}


# ============================================================
# LABEL MAP
# ============================================================

LABEL_MAP = {}


def load_label_map():
    """
    Load output-index -> PlantVillage class mapping.
    """
    global LABEL_MAP

    if not LABEL_MAP_PATH.exists():
        raise FileNotFoundError(
            f"label_map.json not found at: {LABEL_MAP_PATH}"
        )

    with open(
        LABEL_MAP_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    if isinstance(data, dict):
        LABEL_MAP = {
            int(key): value
            for key, value in data.items()
        }
    elif isinstance(data, list):
        LABEL_MAP = {
            index: value
            for index, value in enumerate(data)
        }
    else:
        raise ValueError(
            "Unsupported label_map.json format."
        )

    if len(LABEL_MAP) != NUM_CLASSES:
        raise ValueError(
            f"Expected {NUM_CLASSES} classes, "
            f"but label_map.json contains "
            f"{len(LABEL_MAP)} classes."
        )

    return LABEL_MAP


# ============================================================
# MODEL CONFIG
# ============================================================

def load_model_config():
    """
    Load model_config.json if available.
    """
    if not CONFIG_PATH.exists():
        return {}

    with open(
        CONFIG_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


# ============================================================
# IMAGE PREPROCESSING
# ============================================================

TRANSFORM = transforms.Compose([
    transforms.Resize(
        (IMAGE_SIZE, IMAGE_SIZE)
    ),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=IMAGENET_MEAN,
        std=IMAGENET_STD
    ),
])


# ============================================================
# MODEL DEFINITION & LOADING
# ============================================================

model = None


def build_resnet18(num_classes: int = NUM_CLASSES):
    """
    Create ResNet18 with configurable output classes.
    """
    network = models.resnet18(weights=None)
    network.fc = nn.Linear(
        network.fc.in_features,
        num_classes
    )
    return network


def _load_checkpoint_into(ckpt_path: Path, num_classes: int):
    checkpoint = torch.load(
        ckpt_path,
        map_location=DEVICE,
        weights_only=False
    )

    if isinstance(checkpoint, nn.Module):
        net = checkpoint
    else:
        net = build_resnet18(num_classes)
        if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
            state_dict = checkpoint["model_state_dict"]
        elif isinstance(checkpoint, dict):
            state_dict = checkpoint
        else:
            raise ValueError("Unsupported checkpoint format.")

        cleaned_state_dict = {
            (k[len("module."):] if k.startswith("module.") else k): v
            for k, v in state_dict.items()
        }
        net.load_state_dict(cleaned_state_dict, strict=True)

    net.to(DEVICE)
    net.eval()
    return net


def load_model():
    """
    Load model_best.pth checkpoint.
    """
    global model

    if not MODEL_PATH.exists():
        MODEL_STATUS.update({
            "prediction_mode": "error",
            "model_loaded": False,
            "model_name": "ResNet18",
            "message": f"Model file not found: {MODEL_PATH}",
        })
        raise FileNotFoundError(
            f"model_best.pth not found at: {MODEL_PATH}"
        )

    model = _load_checkpoint_into(MODEL_PATH, NUM_CLASSES)

    MODEL_STATUS.update({
        "prediction_mode": "real",
        "model_loaded": True,
        "model_name": "ResNet18",
        "message": "Real ResNet18 model loaded successfully.",
    })

    return model


# ============================================================
# INITIALIZATION (TEMPERATURE SCALING, REGIONAL SPECIALIST & OPTIONAL ONNX)
# ============================================================

TEMPERATURE = 1.0
ONNX_SESSION = None
INFERENCE_BACKEND = "pytorch"

REGIONAL_LABEL_MAP: dict[int, str] = {}
REGIONAL_CONFIG: dict = {}
REGIONAL_PLANT_PARTS: dict[str, str] = {}
REGIONAL_TEMPERATURE = 1.0
regional_model = None
REGIONAL_ONNX_SESSION = None


def _load_calibration_temperature(config: dict | None = None) -> float:
    cfg = config if config is not None else load_model_config()
    raw_t = cfg.get("calibration", {}).get("temperature", 1.0)
    try:
        t = float(raw_t)
        return max(0.5, min(5.0, t))
    except (TypeError, ValueError):
        return 1.0


def _load_regional_specialist():
    global REGIONAL_LABEL_MAP, REGIONAL_CONFIG, REGIONAL_PLANT_PARTS, REGIONAL_TEMPERATURE, regional_model
    if not (REGIONAL_MODEL_PATH.exists() and REGIONAL_LABEL_MAP_PATH.exists()):
        return
    with open(REGIONAL_LABEL_MAP_PATH, "r", encoding="utf-8") as f:
        raw_map = json.load(f)
    REGIONAL_LABEL_MAP = {int(k): v for k, v in raw_map.items()}
    if REGIONAL_CONFIG_PATH.exists():
        with open(REGIONAL_CONFIG_PATH, "r", encoding="utf-8") as f:
            REGIONAL_CONFIG = json.load(f)
    REGIONAL_PLANT_PARTS = REGIONAL_CONFIG.get("plant_parts", {})
    REGIONAL_TEMPERATURE = _load_calibration_temperature(REGIONAL_CONFIG)
    regional_model = _load_checkpoint_into(REGIONAL_MODEL_PATH, len(REGIONAL_LABEL_MAP))


def _maybe_load_onnx_session():
    global ONNX_SESSION, REGIONAL_ONNX_SESSION, INFERENCE_BACKEND
    onnx_path = MODEL_DIR / "model_best.onnx"
    reg_onnx_path = MODEL_DIR / "regional_model_best.onnx"
    use_onnx = os.getenv("USE_ONNX", "0").lower() in ("1", "true", "yes")
    if use_onnx and importlib.util.find_spec("onnxruntime") is not None:
        import onnxruntime as ort

        if onnx_path.exists():
            ONNX_SESSION = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
            INFERENCE_BACKEND = "onnx"
        if reg_onnx_path.exists():
            REGIONAL_ONNX_SESSION = ort.InferenceSession(str(reg_onnx_path), providers=["CPUExecutionProvider"])


def reload_models():
    """Reload primary and optional regional models (useful after training completes)."""
    global TEMPERATURE
    load_label_map()
    load_model()
    TEMPERATURE = _load_calibration_temperature()
    _load_regional_specialist()
    _maybe_load_onnx_session()


try:
    reload_models()
except Exception as error:
    MODEL_STATUS.update({
        "prediction_mode": "error",
        "model_loaded": False,
        "model_name": "ResNet18",
        "message": str(error),
    })


def get_model_status() -> dict:
    return {
        **MODEL_STATUS,
        "temperature": TEMPERATURE,
        "inference_backend": INFERENCE_BACKEND,
        "plantvillage_classes_count": len(LABEL_MAP),
        "regional_model_loaded": regional_model is not None,
        "regional_classes_count": len(REGIONAL_LABEL_MAP),
        "regional_temperature": REGIONAL_TEMPERATURE,
        "total_classes_count": len(LABEL_MAP) + len(REGIONAL_LABEL_MAP),
    }


# ============================================================
# CLASS NAME HELPERS
# ============================================================

def format_class_name(class_key: str) -> dict:
    """
    Convert PlantVillage class key into human-friendly fields.
    e.g. 'Tomato___Early_blight' -> crop: 'Tomato', disease: 'Early blight'
    """
    if "___" in class_key:
        crop, disease = class_key.split("___", 1)
    else:
        crop = class_key
        disease = "Healthy"

    crop = crop.replace("_", " ").strip()
    disease = disease.replace("_", " ").strip()

    crop = " ".join(crop.split())
    disease = " ".join(disease.split())

    disease_name = f"{crop} – {disease}"

    return {
        "crop": crop,
        "disease": disease,
        "disease_name": disease_name,
    }


# ============================================================
# GRAD-CAM IMPLEMENTATION
# ============================================================

class GradCAM:
    """
    Grad-CAM implementation for ResNet18 using layer4.
    """

    def __init__(self, model_instance, target_layer):
        self.model = model_instance
        self.target_layer = target_layer
        self.activations = None
        self.gradients = None

        self.forward_handle = self.target_layer.register_forward_hook(
            self._save_activation
        )
        self.backward_handle = self.target_layer.register_full_backward_hook(
            self._save_gradient
        )

    def _save_activation(self, module, input, output):
        self.activations = output

    def _save_gradient(self, module, grad_input, grad_output):
        self.gradients = grad_output[0]

    def generate(self, input_tensor, class_index, target_size=None) -> np.ndarray:
        """
        Generate Grad-CAM activation heatmap normalized to [0, 1].
        """
        self.model.zero_grad(set_to_none=True)

        output = self.model(input_tensor)
        score = output[0, class_index]
        score.backward(retain_graph=False)

        if self.activations is None or self.gradients is None:
            raise RuntimeError("Failed to capture Grad-CAM activations/gradients.")

        # Global average pooling of gradients
        weights = self.gradients.mean(dim=(2, 3), keepdim=True)

        # Weighted combination of activation maps
        cam = (weights * self.activations).sum(dim=1, keepdim=True)
        cam = torch.relu(cam)

        # Resize to desired target size or default IMAGE_SIZE
        interpolate_size = target_size if target_size is not None else (IMAGE_SIZE, IMAGE_SIZE)
        cam = torch.nn.functional.interpolate(
            cam,
            size=interpolate_size,
            mode="bilinear",
            align_corners=False
        )

        cam = cam[0, 0].detach().cpu().numpy()

        cam_min = cam.min()
        cam_max = cam.max()

        if cam_max > cam_min:
            cam = (cam - cam_min) / (cam_max - cam_min)
        else:
            cam = np.zeros_like(cam)

        return cam

    def remove_hooks(self):
        self.forward_handle.remove()
        self.backward_handle.remove()


# ============================================================
# COLORMAP & OVERLAY HELPERS
# ============================================================

def colormap_jet(cam: np.ndarray) -> np.ndarray:
    """
    Standard JET colormap mapping [0, 1] -> (H, W, 3) RGB uint8.
    Blue -> Cyan -> Yellow -> Red
    """
    cam_clipped = np.clip(cam, 0.0, 1.0)
    xp = [0.0, 0.125, 0.375, 0.64, 0.875, 1.0]
    r_pts = [0.0, 0.0, 0.0, 1.0, 1.0, 0.5]
    g_pts = [0.0, 0.0, 1.0, 1.0, 0.0, 0.0]
    b_pts = [0.5, 1.0, 1.0, 0.0, 0.0, 0.0]

    flat = cam_clipped.ravel()
    r = np.interp(flat, xp, r_pts).reshape(cam.shape)
    g = np.interp(flat, xp, g_pts).reshape(cam.shape)
    b = np.interp(flat, xp, b_pts).reshape(cam.shape)

    rgb = np.stack([r, g, b], axis=-1)
    return (rgb * 255.0).astype(np.uint8)


def cleanup_old_heatmaps() -> None:
    """
    Remove heatmaps older than HEATMAP_TTL_SECONDS and cap directory count
    to MAX_HEATMAPS_TO_KEEP to prevent unbounded disk growth.
    """
    try:
        now = time.time()
        files = []
        for path in STATIC_HEATMAPS_DIR.glob("heatmap_*.png"):
            try:
                mtime = path.stat().st_mtime
                if now - mtime > HEATMAP_TTL_SECONDS:
                    path.unlink(missing_ok=True)
                else:
                    files.append((mtime, path))
            except OSError:
                continue

        if len(files) > MAX_HEATMAPS_TO_KEEP:
            files.sort(key=lambda item: item[0])
            for _, old_path in files[: len(files) - MAX_HEATMAPS_TO_KEEP]:
                try:
                    old_path.unlink(missing_ok=True)
                except OSError:
                    continue
    except OSError:
        pass


def generate_and_save_heatmap(
    original_image: Image.Image,
    cam: np.ndarray
) -> tuple[str, str]:
    """
    Blend colormapped Grad-CAM with the original leaf image,
    save to static/heatmaps/<filename>.png, and return (heatmap_url, heatmap_base64).
    """
    orig_rgb = original_image.convert("RGB")
    orig_np = np.array(orig_rgb, dtype=np.uint8)

    jet_map = colormap_jet(cam)

    if jet_map.shape[:2] != orig_np.shape[:2]:
        jet_img = Image.fromarray(jet_map, mode="RGB").resize(
            (orig_np.shape[1], orig_np.shape[0]),
            resample=Image.Resampling.BILINEAR
        )
        jet_map = np.array(jet_img, dtype=np.uint8)

    # 60% original image + 40% heatmap overlay
    overlay_np = (0.6 * orig_np + 0.4 * jet_map).clip(0, 255).astype(np.uint8)
    overlay_img = Image.fromarray(overlay_np, mode="RGB")

    unique_id = uuid.uuid4().hex[:12]
    filename = f"heatmap_{unique_id}.png"
    file_path = STATIC_HEATMAPS_DIR / filename

    overlay_img.save(file_path, format="PNG")
    cleanup_old_heatmaps()
    heatmap_url = f"/static/heatmaps/{filename}"

    buffer = BytesIO()
    overlay_img.save(buffer, format="PNG")
    heatmap_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

    return heatmap_url, heatmap_base64


def _build_class_payload(
    class_index: int,
    confidence_pct: float,
    label_map: dict[int, str] | None = None,
) -> dict:
    """Build formatted metadata dictionary for a class index."""
    active_map = label_map if label_map is not None else LABEL_MAP
    if class_index not in active_map:
        raise RuntimeError(
            f"Predicted class index {class_index} is missing from label_map.json."
        )

    class_key = active_map[class_index]
    class_details = format_class_name(class_key)
    return {
        "disease_id": class_index,
        "class_key": class_key,
        "disease_name": class_details["disease_name"],
        "crop": class_details["crop"],
        "disease": class_details["disease"],
        "confidence": round(confidence_pct, 2),
    }


def estimate_severity(cam: np.ndarray | None, class_key: str) -> tuple[str, float]:
    """
    Estimate relative severity from Grad-CAM activation area above 0.45.
    Returns (severity_level, severity_percent).
    """
    if "healthy" in class_key.lower():
        return "None (Healthy)", 0.0

    if cam is None or cam.size == 0:
        return "Unknown", 0.0

    affected_pct = round(float((cam >= 0.45).mean()) * 100.0, 1)
    if affected_pct < 15.0:
        level = "Mild"
    elif affected_pct <= 40.0:
        level = "Moderate"
    else:
        level = "Severe"
    return level, affected_pct


def evaluate_out_of_distribution(
    outputs: torch.Tensor,
    probabilities: torch.Tensor,
    original_image: Image.Image,
    confidence_pct: float,
) -> tuple[bool, str]:
    """
    Strictly enforce leaf-only diagnosis: flag non-leaf images (trunks, nuts,
    screens, objects, backgrounds) or out-of-distribution inputs using raw logit
    strength, normalized Shannon entropy, and HSV plant-foliage color coverage.
    """
    logits = outputs[0].detach().cpu().numpy()
    max_logit = float(logits.max())

    probs = probabilities[0].detach().cpu().numpy()
    num_classes = max(2, len(probs))
    entropy = float(-np.sum(probs * np.log(probs + 1e-12)))
    norm_entropy = entropy / float(np.log(num_classes))

    hsv = np.array(original_image.resize((96, 96)).convert("HSV"), dtype=np.uint8)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    green_ratio = float(((h >= 30) & (h <= 105) & (s >= 30) & (v >= 25)).mean())
    foliage_ratio = float(((h >= 18) & (h <= 105) & (s >= 30) & (v >= 25)).mean())
    neutral_ratio = float((s < 35).mean())

    if (
        foliage_ratio < 0.08
        or (green_ratio < 0.035 and max_logit < 10.5)
        or (neutral_ratio > 0.85 and green_ratio < 0.04)
    ):
        return (
            True,
            "No crop leaf detected — this app strictly diagnoses plant leaf images only (non-leaf parts, objects, and screens are rejected).",
        )

    if (
        max_logit < 4.5
        or (foliage_ratio < 0.14 and max_logit < 7.0)
        or norm_entropy > 0.50
        or confidence_pct < 60.0
    ):
        return (
            True,
            "High prediction uncertainty — please upload a clear close-up photo of a supported crop leaf.",
        )

    return False, ""


REGIONAL_HINT_KEYWORDS = ("paddy", "rice", "coconut", "areca", "arecanut")
PV_HINT_KEYWORDS = (
    "apple", "blueberry", "cherry", "corn", "maize", "grape", "orange",
    "peach", "pepper", "potato", "raspberry", "soybean", "squash", "strawberry", "tomato",
)


def _forward_scope(scope: str, input_tensor: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, float]:
    if scope == "regional" and regional_model is not None:
        net = regional_model
        ort_sess = REGIONAL_ONNX_SESSION
        temp = REGIONAL_TEMPERATURE
    else:
        net = model
        ort_sess = ONNX_SESSION
        temp = TEMPERATURE

    if ort_sess is not None:
        ort_logits = ort_sess.run(None, {"input": input_tensor.cpu().numpy()})[0]
        outputs = torch.from_numpy(ort_logits).to(DEVICE)
    else:
        with torch.no_grad():
            outputs = net(input_tensor)

    raw_probs = torch.softmax(outputs, dim=1)
    cal_probs = torch.softmax(outputs / temp, dim=1)
    return outputs, raw_probs, cal_probs, temp


def _score_scope(scope: str, input_tensor: torch.Tensor, original_image: Image.Image) -> dict:
    outputs, raw_probs, cal_probs, temp = _forward_scope(scope, input_tensor)
    label_map = REGIONAL_LABEL_MAP if scope == "regional" else LABEL_MAP
    net = regional_model if scope == "regional" else model

    top_k = min(3, len(label_map))
    top_probs, top_indices = torch.topk(cal_probs, k=top_k, dim=1)
    top_predictions = [
        _build_class_payload(int(idx.item()), float(prob.item()) * 100.0, label_map)
        for prob, idx in zip(top_probs[0], top_indices[0])
    ]
    primary = top_predictions[0]
    class_index = primary["disease_id"]
    raw_confidence = round(float(raw_probs[0, class_index].item()) * 100.0, 2)
    plant_part = (
        REGIONAL_PLANT_PARTS.get(primary["class_key"], "leaf")
        if scope == "regional"
        else "leaf"
    )

    is_ood, ood_reason = evaluate_out_of_distribution(
        outputs,
        cal_probs,
        original_image,
        primary["confidence"],
    )
    max_logit = float(outputs[0].detach().cpu().max().item())
    return {
        "scope": scope,
        "net": net,
        "temp": temp,
        "top_predictions": top_predictions,
        "primary": primary,
        "class_index": class_index,
        "raw_confidence": raw_confidence,
        "plant_part": plant_part,
        "is_ood": is_ood,
        "ood_reason": ood_reason,
        "max_logit": max_logit,
    }


def predict_image(
    image_bytes: bytes,
    *,
    crop_scope: str = "auto",
    crop_hint: str = "",
) -> dict:
    """
    Perform ResNet18 forward pass across PlantVillage (38 classes) and/or
    Regional Specialist (Paddy/Coconut/Arecanut), with calibration, OOD check, Grad-CAM & severity.
    """
    global model

    if model is None:
        raise RuntimeError("ResNet18 model is not loaded.")

    if not LABEL_MAP:
        raise RuntimeError("label_map.json is not loaded.")

    t_start = time.perf_counter()

    try:
        opened = Image.open(BytesIO(image_bytes))
        original_image = ImageOps.exif_transpose(opened).convert("RGB")
    except Exception as error:
        raise ValueError(f"Invalid image: {error}")

    input_tensor = TRANSFORM(original_image).unsqueeze(0).to(DEVICE)

    hint_lower = (crop_hint or "").strip().lower()
    req_scope = (crop_scope or "auto").strip().lower()

    if req_scope == "regional" and regional_model is not None:
        chosen = _score_scope("regional", input_tensor, original_image)
    elif req_scope == "plantvillage" or regional_model is None:
        chosen = _score_scope("plantvillage", input_tensor, original_image)
    elif any(k in hint_lower for k in REGIONAL_HINT_KEYWORDS):
        chosen = _score_scope("regional", input_tensor, original_image)
    elif any(k in hint_lower for k in PV_HINT_KEYWORDS):
        chosen = _score_scope("plantvillage", input_tensor, original_image)
    else:
        pv_res = _score_scope("plantvillage", input_tensor, original_image)
        reg_res = _score_scope("regional", input_tensor, original_image)
        if not pv_res["is_ood"] and reg_res["is_ood"]:
            chosen = pv_res
        elif pv_res["is_ood"] and not reg_res["is_ood"]:
            chosen = reg_res
        elif not pv_res["is_ood"] and not reg_res["is_ood"]:
            pv_score = pv_res["primary"]["confidence"] + pv_res["max_logit"]
            reg_score = reg_res["primary"]["confidence"] + reg_res["max_logit"]
            chosen = reg_res if reg_score > pv_score else pv_res
        else:
            chosen = pv_res if pv_res["max_logit"] >= reg_res["max_logit"] else reg_res

    primary = chosen["primary"]
    heatmap_url = None
    heatmap_base64 = None
    cam = None
    grad_cam = None

    try:
        target_layer = chosen["net"].layer4
        grad_cam = GradCAM(chosen["net"], target_layer)
        cam = grad_cam.generate(
            input_tensor,
            chosen["class_index"],
            target_size=(original_image.height, original_image.width),
        )
        heatmap_url, heatmap_base64 = generate_and_save_heatmap(original_image, cam)
    except Exception as error:
        print(f"Grad-CAM generation failed: {error}")
        heatmap_url = None
        heatmap_base64 = None
    finally:
        if grad_cam is not None:
            grad_cam.remove_hooks()

    severity_level, severity_percent = estimate_severity(cam, primary["class_key"])
    latency_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

    return {
        **primary,
        "raw_confidence": chosen["raw_confidence"],
        "temperature": chosen["temp"],
        "severity_level": severity_level,
        "severity_percent": severity_percent,
        "is_out_of_distribution": chosen["is_ood"],
        "ood_reason": chosen["ood_reason"],
        "inference_backend": INFERENCE_BACKEND,
        "crop_scope": chosen["scope"],
        "plant_part": chosen["plant_part"],
        "top_predictions": chosen["top_predictions"],
        "latency_ms": latency_ms,
        "heatmap_url": heatmap_url,
        "heatmap_base64": heatmap_base64,
    }


def get_regional_supported_classes() -> list[dict]:
    """Return all regional classes from regional_label_map.json."""
    if not REGIONAL_LABEL_MAP:
        return []
    items = []
    for class_index in sorted(REGIONAL_LABEL_MAP.keys()):
        class_key = REGIONAL_LABEL_MAP[class_index]
        details = format_class_name(class_key)
        items.append({
            "disease_id": class_index,
            "class_key": class_key,
            "disease_name": details["disease_name"],
            "crop": details["crop"],
            "disease": details["disease"],
            "plant_part": REGIONAL_PLANT_PARTS.get(class_key, "leaf"),
        })
    return items


# ============================================================
# SUPPORTED CLASSES
# ============================================================

def get_supported_classes() -> list[dict]:
    """
    Return all 38 classes from label_map.json.
    """
    supported_classes = []

    for class_index in sorted(LABEL_MAP.keys()):
        class_key = LABEL_MAP[class_index]
        class_details = format_class_name(class_key)

        supported_classes.append({
            "disease_id": class_index,
            "class_key": class_key,
            "disease_name": class_details["disease_name"],
            "crop": class_details["crop"],
            "disease": class_details["disease"],
        })

    return supported_classes
