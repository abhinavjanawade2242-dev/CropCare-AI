"""
Fast CPU/GPU Regional Multi-Crop Training Pipeline (Paddy, Coconut, Arecanut)
- Reads consolidated datasets from `crop-disease-data model traning/data/`:
    crop-disease-data model traning/data/Paddy/train_images/<label>/
    crop-disease-data model traning/data/Coconut Tree Disease Dataset/<label>/
    crop-disease-data model traning/data/Arecanut/train/<0..8>/ and test/<0..8>/
- Performs grouped deduplicated train/val splitting (by _original_<id> for Arecanut
  and exact file-signature deduplication) to prevent train/val leakage.
- Initializes conv1..layer3 from local botanical ResNet-18 backbone (model_best.pth),
  caches layer3 activations once (in eval/no_grad mode), and trains layer4 + fc for
  12 epochs, then saves the complete standard ResNet-18 checkpoint (strict=True compatible
  with full Grad-CAM on layer4 & ONNX export).
"""
from collections import defaultdict
import hashlib
import json
import random
import re
import time
from pathlib import Path

from PIL import Image
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset, TensorDataset
from torchvision import models, transforms


REPO_ROOT = Path(__file__).resolve().parents[2]
DATASETS_ROOT = REPO_ROOT / "crop-disease-data model traning" / "data"
BACKEND_MODELS_DIR = REPO_ROOT / "crop-disease-backend" / "models"
RESULTS_DIR = REPO_ROOT / "crop-disease-data model traning" / "results"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

ARECANUT_IDX_MAP = {
    "2": ("Arecanut___Healthy_Leaf", "leaf"),
    "8": ("Arecanut___Yellow_Leaf_Disease", "leaf"),
}

COCONUT_DIR_MAP = {
    "Gray Leaf Spot": ("Coconut___Gray_Leaf_Spot", "leaf"),
    "Leaf Rot": ("Coconut___Leaf_Rot", "leaf"),
}

PADDY_DIR_MAP = {
    "bacterial_leaf_blight": ("Paddy___Bacterial_Leaf_Blight", "leaf"),
    "bacterial_leaf_streak": ("Paddy___Bacterial_Leaf_Streak", "leaf"),
    "blast": ("Paddy___Blast", "leaf"),
    "brown_spot": ("Paddy___Brown_Spot", "leaf"),
    "downy_mildew": ("Paddy___Downy_Mildew", "leaf"),
    "hispa": ("Paddy___Hispa", "leaf"),
    "normal": ("Paddy___Healthy", "leaf"),
    "tungro": ("Paddy___Tungro", "leaf"),
}


def _arecanut_group_id(filename: str) -> str:
    m = re.search(r"_original_(.+?)\.jpg", filename, re.I)
    if m:
        return m.group(1)
    return filename.split("_")[0]


def _fast_file_sig(path: Path) -> str:
    h = hashlib.md5()
    h.update(path.read_bytes()[:4096])
    return h.hexdigest()


def collect_samples():
    samples = []
    plant_parts = {}
    group_counts = defaultdict(set)

    paddy_root = DATASETS_ROOT / "Paddy" / "train_images"
    if paddy_root.exists():
        for folder_name, (class_key, part) in PADDY_DIR_MAP.items():
            d = paddy_root / folder_name
            if not d.exists():
                continue
            plant_parts[class_key] = part
            for img_path in sorted(d.iterdir()):
                if img_path.is_file() and img_path.suffix.lower() in IMAGE_EXTS:
                    gid = f"paddy_{folder_name}_{img_path.stem}"
                    group_counts[class_key].add(gid)
                    samples.append(
                        {"path": img_path, "class_key": class_key, "group_id": gid}
                    )

    coco_root = DATASETS_ROOT / "Coconut Tree Disease Dataset"
    if coco_root.exists():
        for folder_name, (class_key, part) in COCONUT_DIR_MAP.items():
            d = coco_root / folder_name
            if not d.exists():
                continue
            plant_parts[class_key] = part
            seen_sigs = set()
            for img_path in sorted(d.iterdir()):
                if img_path.is_file() and img_path.suffix.lower() in IMAGE_EXTS:
                    sig = _fast_file_sig(img_path)
                    if sig in seen_sigs:
                        continue
                    seen_sigs.add(sig)
                    gid = f"coco_{folder_name}_{img_path.stem}"
                    group_counts[class_key].add(gid)
                    samples.append(
                        {"path": img_path, "class_key": class_key, "group_id": gid}
                    )

    areca_root = DATASETS_ROOT / "Arecanut"
    if areca_root.exists():
        for idx_str, (class_key, part) in ARECANUT_IDX_MAP.items():
            plant_parts[class_key] = part
            seen_sigs = set()
            for split_dir in ("train", "test"):
                d = areca_root / split_dir / idx_str
                if not d.exists():
                    continue
                for img_path in sorted(d.iterdir()):
                    if img_path.is_file() and img_path.suffix.lower() in IMAGE_EXTS:
                        if " - Copy" in img_path.name:
                            continue
                        sig = _fast_file_sig(img_path)
                        if sig in seen_sigs:
                            continue
                        seen_sigs.add(sig)
                        gid = f"areca_{idx_str}_{_arecanut_group_id(img_path.name)}"
                        group_counts[class_key].add(gid)
                        samples.append(
                            {"path": img_path, "class_key": class_key, "group_id": gid}
                        )

    return samples, plant_parts, {k: len(v) for k, v in group_counts.items()}


def split_and_balance(samples, max_train_per_class=160, max_val_per_class=50, val_ratio=0.18, seed=42):
    rng = random.Random(seed)
    by_class = defaultdict(list)
    for s in samples:
        by_class[s["class_key"]].append(s)

    train_items, val_items = [], []
    single_source_classes = []

    for class_key in sorted(by_class.keys()):
        items = by_class[class_key]
        by_group = defaultdict(list)
        for it in items:
            by_group[it["group_id"]].append(it)

        groups = list(by_group.keys())
        rng.shuffle(groups)

        if len(groups) >= 2:
            n_val_groups = max(1, round(len(groups) * val_ratio))
            if n_val_groups >= len(groups):
                n_val_groups = len(groups) - 1
            val_groups = set(groups[:n_val_groups])
            cls_val = [it for g in val_groups for it in by_group[g]]
            cls_tr = [it for g in groups[n_val_groups:] for it in by_group[g]]
        else:
            single_source_classes.append(class_key)
            shuffled = list(items)
            rng.shuffle(shuffled)
            cut = max(1, int(len(shuffled) * (1 - val_ratio)))
            cls_tr = shuffled[:cut]
            cls_val = shuffled[cut:]

        if len(cls_tr) > max_train_per_class:
            rng.shuffle(cls_tr)
            cls_tr = cls_tr[:max_train_per_class]
        if len(cls_val) > max_val_per_class:
            rng.shuffle(cls_val)
            cls_val = cls_val[:max_val_per_class]

        train_items.extend(cls_tr)
        val_items.extend(cls_val)

    return train_items, val_items, single_source_classes


class PathListDataset(Dataset):
    def __init__(self, items, class_to_idx, transform):
        self.items = items
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self):
        return len(self.items)

    def __getitem__(self, idx):
        item = self.items[idx]
        with Image.open(item["path"]) as img:
            rgb = img.convert("RGB")
        return self.transform(rgb), self.class_to_idx[item["class_key"]]


def extract_layer3_features(stem_net, items, class_to_idx, eval_tf, device, desc="extract"):
    ds = PathListDataset(items, class_to_idx, eval_tf)
    loader = DataLoader(ds, batch_size=64, shuffle=False, num_workers=0)
    feats_list, lbls_list = [], []
    stem_net.eval()
    done = 0
    with torch.no_grad():
        for imgs, lbls in loader:
            x = stem_net.conv1(imgs.to(device))
            x = stem_net.bn1(x)
            x = stem_net.relu(x)
            x = stem_net.maxpool(x)
            x = stem_net.layer1(x)
            x = stem_net.layer2(x)
            x = stem_net.layer3(x)
            feats_list.append(x.cpu())
            lbls_list.append(lbls.cpu())
            done += len(lbls)
            if done % 640 == 0 or done == len(ds):
                print(f"[{desc}] {done}/{len(ds)} images encoded", flush=True)
    return torch.cat(feats_list, dim=0), torch.cat(lbls_list, dim=0)


def fit_temperature(logits: torch.Tensor, labels: torch.Tensor) -> tuple[float, float, float]:
    nll = nn.CrossEntropyLoss()
    log_t = nn.Parameter(torch.zeros(1))
    opt = torch.optim.LBFGS([log_t], lr=0.05, max_iter=50)

    def closure():
        opt.zero_grad()
        t = torch.exp(log_t).clamp(0.5, 5.0)
        loss = nll(logits / t, labels)
        loss.backward()
        return loss

    opt.step(closure)
    t_opt = float(torch.exp(log_t).clamp(0.5, 5.0).item())

    def ece(probs):
        confs, preds = probs.max(dim=1)
        accs = preds.eq(labels).float()
        total = len(labels)
        err = 0.0
        for b in range(10):
            lo, hi = b / 10.0, (b + 1) / 10.0
            mask = (confs > lo) & (confs <= hi) if b > 0 else (confs >= lo) & (confs <= hi)
            if mask.any():
                err += (mask.sum().item() / total) * abs(
                    accs[mask].mean().item() - confs[mask].mean().item()
                )
        return round(err, 6)

    ece_before = ece(torch.softmax(logits, dim=1))
    ece_after = ece(torch.softmax(logits / t_opt, dim=1))
    return round(t_opt, 4), ece_before, ece_after


def main():
    t0 = time.perf_counter()
    samples, plant_parts, unique_groups = collect_samples()
    if not samples:
        raise RuntimeError("No regional datasets found in repository root.")

    train_items, val_items, single_source_classes = split_and_balance(samples)
    class_keys = sorted({s["class_key"] for s in samples})
    class_to_idx = {k: i for i, k in enumerate(class_keys)}
    label_map = {str(i): k for i, k in enumerate(class_keys)}

    print(
        f"Collected {len(samples)} images across {len(class_keys)} regional classes | "
        f"Train={len(train_items)} | Val={len(val_items)} | "
        f"Single-source={single_source_classes}",
        flush=True,
    )

    eval_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.resnet18(weights=None)
    pv_ckpt_path = BACKEND_MODELS_DIR / "model_best.pth"
    if pv_ckpt_path.exists():
        pv_ckpt = torch.load(pv_ckpt_path, map_location="cpu", weights_only=False)
        pv_state = pv_ckpt.get("model_state_dict", pv_ckpt) if isinstance(pv_ckpt, dict) else pv_ckpt.state_dict()
        cleaned = {
            k.replace("module.", "", 1): v
            for k, v in pv_state.items()
            if not k.replace("module.", "", 1).startswith("fc.")
        }
        model.load_state_dict(cleaned, strict=False)
        print(f"Loaded botanical ResNet-18 backbone from {pv_ckpt_path.name}", flush=True)

    model.fc = nn.Linear(model.fc.in_features, len(class_keys))
    model = model.to(device)

    # Encode conv1..layer3 features once (frozen backbone), then train layer4 + fc fast
    train_x, train_y = extract_layer3_features(model, train_items, class_to_idx, eval_tf, device, "train")
    val_x, val_y = extract_layer3_features(model, val_items, class_to_idx, eval_tf, device, "val")

    for name, param in model.named_parameters():
        if not name.startswith("layer4.") and not name.startswith("fc."):
            param.requires_grad = False

    counts = [int((train_y == i).sum().item()) for i in range(len(class_keys))]
    tot = len(train_y)
    weights = torch.tensor(
        [tot / (len(class_keys) * max(1, c)) for c in counts], dtype=torch.float32
    ).to(device)

    criterion = nn.CrossEntropyLoss(weight=weights)
    head_params = list(model.layer4.parameters()) + list(model.fc.parameters())
    optimizer = torch.optim.AdamW(head_params, lr=4e-4, weight_decay=1e-4)
    epochs = 12
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    feat_train_loader = DataLoader(TensorDataset(train_x, train_y), batch_size=64, shuffle=True)
    feat_val_loader = DataLoader(TensorDataset(val_x, val_y), batch_size=64, shuffle=False)

    best_acc = 0.0
    best_logits = None
    best_state = None
    BACKEND_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    weights_out = BACKEND_MODELS_DIR / "regional_model_best.pth"

    for ep in range(1, epochs + 1):
        ep_t0 = time.perf_counter()
        model.layer4.train()
        model.fc.train()
        for bx, by in feat_train_loader:
            bx = bx.to(device)
            by = by.to(device)
            # Light horizontal flip augmentation on cached feature maps
            if torch.rand(1).item() > 0.5:
                bx = torch.flip(bx, dims=[3])
            optimizer.zero_grad()
            h = model.layer4(bx)
            h = model.avgpool(h)
            h = torch.flatten(h, 1)
            logits = model.fc(h)
            loss = criterion(logits, by)
            loss.backward()
            optimizer.step()
        scheduler.step()

        model.eval()
        val_logits_list = []
        with torch.no_grad():
            for bx, _ in feat_val_loader:
                h = model.layer4(bx.to(device))
                h = model.avgpool(h)
                h = torch.flatten(h, 1)
                val_logits_list.append(model.fc(h).cpu())
        all_val_logits = torch.cat(val_logits_list, dim=0)
        preds = all_val_logits.argmax(dim=1)
        val_acc = round(float((preds == val_y).float().mean().item()) * 100.0, 2)
        print(f"Epoch {ep}/{epochs} | Val Accuracy: {val_acc}% | {time.perf_counter() - ep_t0:.2f}s", flush=True)

        if val_acc >= best_acc:
            best_acc = val_acc
            best_logits = all_val_logits
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

    torch.save({"model_state_dict": best_state}, weights_out)
    temp_opt, ece_before, ece_after = fit_temperature(best_logits, val_y)

    # Per-crop accuracy breakdown
    preds_best = best_logits.argmax(dim=1)
    crop_stats = {}
    for crop_prefix in ("Paddy___", "Coconut___", "Arecanut___"):
        idxs = [i for i, y in enumerate(val_y.tolist()) if class_keys[y].startswith(crop_prefix)]
        if idxs:
            correct_c = sum(1 for i in idxs if preds_best[i].item() == val_y[i].item())
            crop_stats[crop_prefix.rstrip("_")] = round(100.0 * correct_c / len(idxs), 2)

    with open(BACKEND_MODELS_DIR / "regional_label_map.json", "w", encoding="utf-8") as f:
        json.dump(label_map, f, indent=4)

    config_data = {
        "architecture": "resnet18",
        "leaf_only": True,
        "num_classes": len(class_keys),
        "input_size": 224,
        "imagenet_mean": [0.485, 0.456, 0.406],
        "imagenet_std": [0.229, 0.224, 0.225],
        "gradcam_target_layer": "layer4",
        "best_val_accuracy": best_acc,
        "per_crop_val_accuracy": crop_stats,
        "plant_parts": plant_parts,
        "unique_groups_per_class": unique_groups,
        "single_source_classes": single_source_classes,
        "calibration": {
            "method": "temperature_scaling",
            "temperature": temp_opt,
            "ece_before": ece_before,
            "ece_after": ece_after,
            "val_samples": len(val_items),
        },
    }
    with open(BACKEND_MODELS_DIR / "regional_model_config.json", "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=4)

    with open(RESULTS_DIR / "regional_evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "best_val_accuracy": best_acc,
                "per_crop_val_accuracy": crop_stats,
                "num_classes": len(class_keys),
                "train_samples": len(train_items),
                "val_samples": len(val_items),
                "single_source_classes": single_source_classes,
                "calibration": config_data["calibration"],
                "elapsed_sec": round(time.perf_counter() - t0, 1),
            },
            f,
            indent=4,
        )

    print(
        f"Regional ResNet-18 saved to {weights_out} | Best Val Acc={best_acc}% | "
        f"Per-crop={crop_stats} | T={temp_opt} (ECE {ece_before}->{ece_after}) | "
        f"Total {time.perf_counter() - t0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
