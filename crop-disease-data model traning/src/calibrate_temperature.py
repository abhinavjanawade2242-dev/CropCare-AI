"""
Empirically fit Temperature Scaling (T) on PlantVillage validation images
and measure Expected Calibration Error (ECE) before and after calibration.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms


def compute_ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 15) -> float:
    confidences = probs.max(axis=1)
    predictions = probs.argmax(axis=1)
    accuracies = (predictions == labels).astype(np.float64)

    bin_boundaries = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    total = len(labels)
    for idx in range(n_bins):
        low, high = bin_boundaries[idx], bin_boundaries[idx + 1]
        if idx == 0:
            mask = (confidences >= low) & (confidences <= high)
        else:
            mask = (confidences > low) & (confidences <= high)
        count = mask.sum()
        if count > 0:
            avg_conf = confidences[mask].mean()
            avg_acc = accuracies[mask].mean()
            ece += (count / total) * abs(avg_acc - avg_conf)
    return float(ece)


def fit_temperature(logits: torch.Tensor, labels: torch.Tensor) -> float:
    temperature = nn.Parameter(torch.ones(1) * 1.2)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.LBFGS([temperature], lr=0.05, max_iter=60)

    def eval_step():
        optimizer.zero_grad()
        loss = criterion(logits / temperature.clamp(min=0.5, max=5.0), labels)
        loss.backward()
        return loss

    optimizer.step(eval_step)
    return float(temperature.clamp(min=0.5, max=5.0).item())


def main():
    parser = argparse.ArgumentParser(description="Fit temperature scaling on validation set.")
    parser.add_argument("--per-class", type=int, default=25, help="Stratified images per class (0 = all).")
    args = parser.parse_args()

    train_proj = Path(__file__).resolve().parent.parent
    workspace_root = train_proj.parent
    backend_models = workspace_root / "crop-disease-backend" / "models"

    model_path = backend_models / "model_best.pth"
    label_map_path = backend_models / "label_map.json"
    config_path = backend_models / "model_config.json"
    val_dir = train_proj / "data" / "PlantVillage" / "val"

    with open(label_map_path, "r", encoding="utf-8") as f:
        label_map = json.load(f)
    num_classes = len(label_map)
    name_to_idx = {name: int(idx) for idx, name in label_map.items()}

    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    dataset = datasets.ImageFolder(val_dir, transform=transform, allow_empty=True)
    # Remap dataset samples to label_map indices directly
    remapped_samples = []
    for path_str, _ in dataset.samples:
        class_name = Path(path_str).parent.name
        if class_name in name_to_idx:
            remapped_samples.append((path_str, name_to_idx[class_name]))
    dataset.samples = remapped_samples
    dataset.targets = [lbl for _, lbl in remapped_samples]

    if args.per_class > 0:
        per_class_counts = {c: 0 for c in range(num_classes)}
        selected_indices = []
        for idx, (_, label) in enumerate(dataset.samples):
            if per_class_counts[label] < args.per_class:
                selected_indices.append(idx)
                per_class_counts[label] += 1
        eval_dataset = Subset(dataset, selected_indices)
    else:
        eval_dataset = dataset

    loader = DataLoader(eval_dataset, batch_size=32, shuffle=False, num_workers=0)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.resnet18(weights=None)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    ckpt = torch.load(model_path, map_location=device, weights_only=False)
    state_dict = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
    model.load_state_dict(state_dict, strict=True)
    model.to(device)
    model.eval()

    logits_list = []
    labels_list = []
    with torch.no_grad():
        for images, labels in loader:
            outputs = model(images.to(device))
            logits_list.append(outputs.cpu())
            labels_list.append(labels)

    all_logits = torch.cat(logits_list, dim=0)
    all_labels = torch.cat(labels_list, dim=0)

    probs_before = torch.softmax(all_logits, dim=1).numpy()
    labels_np = all_labels.numpy()
    acc = float((probs_before.argmax(axis=1) == labels_np).mean())
    ece_before = compute_ece(probs_before, labels_np)

    fitted_t = fit_temperature(all_logits, all_labels)
    probs_after = torch.softmax(all_logits / fitted_t, dim=1).numpy()
    ece_after = compute_ece(probs_after, labels_np)

    print(f"Evaluated samples: {len(labels_np)}")
    print(f"Accuracy: {acc * 100:.2f}%")
    print(f"Fitted Temperature T: {fitted_t:.4f}")
    print(f"ECE Before: {ece_before:.6f} | ECE After: {ece_after:.6f}")

    config = {}
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)

    config["calibration"] = {
        "temperature": round(fitted_t, 4),
        "ece_before": round(ece_before, 6),
        "ece_after": round(ece_after, 6),
        "calibration_samples": int(len(labels_np)),
        "calibration_accuracy": round(acc * 100, 2),
    }

    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)
    print(f"Saved calibration metadata to {config_path}")


if __name__ == "__main__":
    main()
