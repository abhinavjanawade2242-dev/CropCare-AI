"""
Multi-Crop & Field-Condition Fine-Tuning Pipeline
Supports combining PlantVillage + Regional Crops (Paddy, Coconut, Arecanut)
+ Outdoor Field Datasets (e.g., PlantDoc) with stratified splitting,
field-robust augmentations, class-weighted loss, and artifact export.

Expected input folder structure:
    data/combined_leaf_diseases/<Crop>___<Condition>/*.jpg
"""
import argparse
import json
import random
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms


def build_transforms(image_size: int = 224):
    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(image_size, scale=(0.75, 1.0)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomVerticalFlip(p=0.2),
        transforms.RandomRotation(20),
        transforms.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.05),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    return train_tf, eval_tf


def stratified_split(samples, train_ratio=0.7, val_ratio=0.15, seed=42):
    rng = random.Random(seed)
    by_class = {}
    for idx, (_, label) in enumerate(samples):
        by_class.setdefault(label, []).append(idx)

    train_idx, val_idx, test_idx = [], [], []
    for indices in by_class.values():
        rng.shuffle(indices)
        n = len(indices)
        n_train = max(1, int(n * train_ratio))
        n_val = max(1, int(n * val_ratio)) if n > 2 else 0
        train_idx.extend(indices[:n_train])
        val_idx.extend(indices[n_train : n_train + n_val])
        test_idx.extend(indices[n_train + n_val :])

    return train_idx, val_idx, test_idx


def main():
    parser = argparse.ArgumentParser(description="Train multi-crop leaf disease classifier.")
    parser.add_argument("--data-dir", type=str, default="data/combined_leaf_diseases")
    parser.add_argument("--output-dir", type=str, default="models_multicrop")
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=2e-4)
    args = parser.parse_args()

    proj_dir = Path(__file__).resolve().parent.parent
    data_dir = (proj_dir / args.data_dir).resolve()
    out_dir = (proj_dir / args.output_dir).resolve()

    if not data_dir.exists():
        raise FileNotFoundError(
            f"Combined dataset folder not found: {data_dir}. "
            "Place <Crop>___<Condition> folders (PlantVillage + Paddy + Coconut + Arecanut + PlantDoc) there."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    train_tf, eval_tf = build_transforms(224)

    base_train = datasets.ImageFolder(data_dir, transform=train_tf)
    base_eval = datasets.ImageFolder(data_dir, transform=eval_tf)
    num_classes = len(base_train.classes)

    train_idx, val_idx, test_idx = stratified_split(base_train.samples)
    train_ds = Subset(base_train, train_idx)
    val_ds = Subset(base_eval, val_idx)
    test_ds = Subset(base_eval, test_idx)

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=0)

    # Save label_map.json
    label_map = {str(i): name for i, name in enumerate(base_train.classes)}
    with open(out_dir / "label_map.json", "w", encoding="utf-8") as f:
        json.dump(label_map, f, indent=4)

    # Compute inverse class weights for imbalance handling
    counts = [0] * num_classes
    for i in train_idx:
        counts[base_train.samples[i][1]] += 1
    total = sum(counts)
    weights = torch.tensor([total / (num_classes * max(1, c)) for c in counts], dtype=torch.float32)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    model = model.to(device)

    criterion = nn.CrossEntropyLoss(weight=weights.to(device))
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    best_val_acc = 0.0
    for epoch in range(1, args.epochs + 1):
        model.train()
        for imgs, lbls in train_loader:
            optimizer.zero_grad()
            loss = criterion(model(imgs.to(device)), lbls.to(device))
            loss.backward()
            optimizer.step()
        scheduler.step()

        model.eval()
        correct, total_val = 0, 0
        with torch.no_grad():
            for imgs, lbls in val_loader:
                preds = model(imgs.to(device)).argmax(dim=1).cpu()
                correct += int((preds == lbls).sum().item())
                total_val += len(lbls)

        val_acc = 100.0 * correct / max(1, total_val)
        print(f"Epoch {epoch}/{args.epochs} - Val Accuracy: {val_acc:.2f}%")
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save(
                {"model_state_dict": model.state_dict(), "num_classes": num_classes, "best_val_accuracy": best_val_acc},
                out_dir / "model_best.pth",
            )

    print(f"Training complete. Best Val Accuracy: {best_val_acc:.2f}% | Held-out test size: {len(test_ds)}")


if __name__ == "__main__":
    main()
