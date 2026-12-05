from pathlib import Path
import json
import csv

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models


# ============================================================
# 1. PATHS
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

TRAIN_DIR = PROJECT_DIR / "data" / "PlantVillage" / "train"
VAL_DIR = PROJECT_DIR / "data" / "PlantVillage" / "val"

MODEL_DIR = PROJECT_DIR / "models"
RESULTS_DIR = PROJECT_DIR / "results"

MODEL_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)


# ============================================================
# 2. SETTINGS
# ============================================================

IMAGE_SIZE = 224

# GTX 1650 4 GB
BATCH_SIZE = 16

NUM_WORKERS = 0

# Start with 5 epochs
EPOCHS = 5

LEARNING_RATE = 0.0001


# ============================================================
# 3. DEVICE
# ============================================================

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("=" * 70)
print("FINAL MULTI-CROP PLANT DISEASE MODEL")
print("=" * 70)

print("Device:", device)

if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))
    print(
        "GPU Memory:",
        round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 2),
        "GB"
    )


# ============================================================
# 4. TRANSFORMS
# ============================================================

train_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.RandomHorizontalFlip(),

    transforms.RandomRotation(10),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


val_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# ============================================================
# 5. LOAD DATASET
# ============================================================

print("\nLoading dataset...")

train_dataset = datasets.ImageFolder(
    TRAIN_DIR,
    transform=train_transform
)

val_dataset = datasets.ImageFolder(
    VAL_DIR,
    transform=val_transform
)

class_names = train_dataset.classes
num_classes = len(class_names)

print("Training images:", len(train_dataset))
print("Validation images:", len(val_dataset))
print("Number of classes:", num_classes)


# ============================================================
# 6. VERIFY CLASS ORDER
# ============================================================

if train_dataset.classes != val_dataset.classes:
    raise RuntimeError(
        "ERROR: Train and validation class orders do not match!"
    )

print("\nClass order verified successfully.")


# ============================================================
# 7. LABEL MAP
# ============================================================

label_map = {
    str(index): class_name
    for index, class_name in enumerate(class_names)
}

label_map_path = MODEL_DIR / "label_map.json"

with open(
    label_map_path,
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        label_map,
        f,
        indent=4,
        ensure_ascii=False
    )

print("Label map saved:", label_map_path)


# ============================================================
# 8. DATA LOADERS
# ============================================================

train_loader = DataLoader(
    train_dataset,
    batch_size=BATCH_SIZE,
    shuffle=True,
    num_workers=NUM_WORKERS,
    pin_memory=torch.cuda.is_available()
)

val_loader = DataLoader(
    val_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=NUM_WORKERS,
    pin_memory=torch.cuda.is_available()
)


# ============================================================
# 9. CALCULATE CLASS WEIGHTS
# ============================================================

print("\nCalculating class weights...")

class_counts = [0] * num_classes

for _, label in train_dataset.samples:
    class_counts[label] += 1

total_samples = sum(class_counts)

class_weights = []

for count in class_counts:
    weight = total_samples / (num_classes * count)
    class_weights.append(weight)

class_weights = torch.tensor(
    class_weights,
    dtype=torch.float32
).to(device)

print("Class weighting enabled.")


# ============================================================
# 10. LOAD RESNET18
# ============================================================

print("\nLoading pretrained ResNet18...")

weights = models.ResNet18_Weights.DEFAULT

model = models.resnet18(
    weights=weights
)

# Replace final layer
model.fc = nn.Linear(
    model.fc.in_features,
    num_classes
)

model = model.to(device)


# ============================================================
# 11. LOSS + OPTIMIZER
# ============================================================

criterion = nn.CrossEntropyLoss(
    weight=class_weights
)

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=LEARNING_RATE
)


# ============================================================
# 12. TRAINING HISTORY
# ============================================================

history = []

best_accuracy = 0.0

best_model_path = MODEL_DIR / "model_best.pth"


# ============================================================
# 13. TRAINING LOOP
# ============================================================

print("\n")
print("=" * 70)
print("STARTING FINAL TRAINING")
print("=" * 70)

for epoch in range(EPOCHS):

    print(
        f"\nEpoch [{epoch + 1}/{EPOCHS}]"
    )

    # --------------------------------------------------------
    # TRAIN
    # --------------------------------------------------------

    model.train()

    running_loss = 0.0
    correct = 0
    total = 0

    for batch_number, (images, labels) in enumerate(train_loader):

        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()

        outputs = model(images)

        loss = criterion(
            outputs,
            labels
        )

        loss.backward()

        optimizer.step()

        running_loss += loss.item()

        _, predicted = torch.max(
            outputs,
            1
        )

        total += labels.size(0)

        correct += (
            predicted == labels
        ).sum().item()

        # Progress every 100 batches
        if (batch_number + 1) % 100 == 0:

            print(
                f"  Batch {batch_number + 1}/{len(train_loader)}"
            )

    train_loss = (
        running_loss /
        len(train_loader)
    )

    train_accuracy = (
        100.0 * correct / total
    )


    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    model.eval()

    val_loss_total = 0.0

    val_correct = 0
    val_total = 0

    with torch.no_grad():

        for images, labels in val_loader:

            images = images.to(device)
            labels = labels.to(device)

            outputs = model(images)

            loss = criterion(
                outputs,
                labels
            )

            val_loss_total += loss.item()

            _, predicted = torch.max(
                outputs,
                1
            )

            val_total += labels.size(0)

            val_correct += (
                predicted == labels
            ).sum().item()

    val_loss = (
        val_loss_total /
        len(val_loader)
    )

    val_accuracy = (
        100.0 * val_correct / val_total
    )


    # --------------------------------------------------------
    # PRINT RESULTS
    # --------------------------------------------------------

    print()
    print(f"Train Loss:     {train_loss:.4f}")
    print(f"Train Accuracy: {train_accuracy:.2f}%")
    print(f"Val Loss:       {val_loss:.4f}")
    print(f"Val Accuracy:   {val_accuracy:.2f}%")


    # --------------------------------------------------------
    # SAVE HISTORY
    # --------------------------------------------------------

    history.append({
        "epoch": epoch + 1,
        "train_loss": train_loss,
        "train_accuracy": train_accuracy,
        "val_loss": val_loss,
        "val_accuracy": val_accuracy
    })


    # --------------------------------------------------------
    # SAVE BEST MODEL
    # --------------------------------------------------------

    if val_accuracy > best_accuracy:

        best_accuracy = val_accuracy

        torch.save(
            {
                "model_state_dict": model.state_dict(),
                "architecture": "ResNet18",
                "num_classes": num_classes,
                "class_names": class_names,
                "image_size": IMAGE_SIZE,
                "mean": [
                    0.485,
                    0.456,
                    0.406
                ],
                "std": [
                    0.229,
                    0.224,
                    0.225
                ],
                "best_val_accuracy": best_accuracy
            },
            best_model_path
        )

        print()
        print("✓ NEW BEST MODEL SAVED")
        print(
            f"✓ Best validation accuracy: "
            f"{best_accuracy:.2f}%"
        )


# ============================================================
# 14. SAVE TRAINING HISTORY
# ============================================================

history_path = RESULTS_DIR / "training_history.csv"

with open(
    history_path,
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=[
            "epoch",
            "train_loss",
            "train_accuracy",
            "val_loss",
            "val_accuracy"
        ]
    )

    writer.writeheader()

    writer.writerows(history)


# ============================================================
# 15. SAVE MODEL CONFIGURATION
# ============================================================

config = {
    "framework": "PyTorch",
    "pytorch_version": torch.__version__,
    "architecture": "ResNet18",
    "number_of_classes": num_classes,
    "input_size": [
        IMAGE_SIZE,
        IMAGE_SIZE
    ],
    "normalization": {
        "mean": [
            0.485,
            0.456,
            0.406
        ],
        "std": [
            0.229,
            0.224,
            0.225
        ]
    },
    "resize": [
        IMAGE_SIZE,
        IMAGE_SIZE
    ],
    "horizontal_flip": True,
    "rotation_degrees": 10,
    "best_validation_accuracy": best_accuracy
}

config_path = MODEL_DIR / "model_config.json"

with open(
    config_path,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        config,
        f,
        indent=4
    )


# ============================================================
# 16. COMPLETE
# ============================================================

print()
print("=" * 70)
print("FINAL TRAINING COMPLETE")
print("=" * 70)

print(
    f"Best Validation Accuracy: "
    f"{best_accuracy:.2f}%"
)

print()
print("Generated files:")

print("Model:")
print(best_model_path)

print()
print("Label map:")
print(label_map_path)

print()
print("Configuration:")
print(config_path)

print()
print("Training history:")
print(history_path)

print()
print("Architecture: ResNet18")
print("Classes:", num_classes)
print(
    "Input:",
    f"{IMAGE_SIZE} x {IMAGE_SIZE}"
)

print("=" * 70)