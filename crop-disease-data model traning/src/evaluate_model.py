import os
import json
import torch
import pandas as pd
import matplotlib.pyplot as plt

from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score
)

# ============================================================
# PATHS
# ============================================================

BASE_DIR = r"C:\PlantDiseaseProject"

MODEL_PATH = os.path.join(BASE_DIR, "models", "model_best.pth")
LABEL_MAP_PATH = os.path.join(BASE_DIR, "models", "label_map.json")
DATA_DIR = os.path.join(BASE_DIR, "data", "PlantVillage", "val")
RESULTS_DIR = os.path.join(BASE_DIR, "results")

os.makedirs(RESULTS_DIR, exist_ok=True)

# ============================================================
# DEVICE
# ============================================================

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print("=" * 70)
print("PLANT DISEASE MODEL EVALUATION")
print("=" * 70)

print(f"Device: {device}")

if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")

# ============================================================
# LOAD LABEL MAP
# ============================================================

with open(LABEL_MAP_PATH, "r") as f:
    label_map = json.load(f)

class_names = [label_map[str(i)] for i in range(len(label_map))]

NUM_CLASSES = len(class_names)

print(f"Number of classes: {NUM_CLASSES}")

# ============================================================
# TRANSFORM
# ============================================================

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

# ============================================================
# DATASET
# ============================================================

dataset = datasets.ImageFolder(
    DATA_DIR,
    transform=transform
)

print(f"Validation images: {len(dataset)}")

# Check class order
print("\nChecking class mapping...")

if dataset.classes != class_names:
    print("WARNING: Dataset class order differs from label_map.json")

    print("\nDataset classes:")
    for i, name in enumerate(dataset.classes):
        print(i, name)

    print("\nLabel map classes:")
    for i, name in enumerate(class_names):
        print(i, name)
else:
    print("✓ Class mapping matches")

# ============================================================
# DATALOADER
# ============================================================

loader = DataLoader(
    dataset,
    batch_size=32,
    shuffle=False,
    num_workers=0
)

# ============================================================
# LOAD MODEL
# ============================================================

print("\nLoading ResNet18 model...")

model = models.resnet18(weights=None)

model.fc = torch.nn.Linear(
    model.fc.in_features,
    NUM_CLASSES
)

checkpoint = torch.load(
    MODEL_PATH,
    map_location=device,
    weights_only=False
)

# Support both checkpoint formats
if "model_state_dict" in checkpoint:
    model.load_state_dict(checkpoint["model_state_dict"])
else:
    model.load_state_dict(checkpoint)

model = model.to(device)
model.eval()

print("✓ Model loaded successfully")

# ============================================================
# PREDICTION
# ============================================================

all_predictions = []
all_labels = []

print("\nRunning evaluation...")

with torch.no_grad():

    for batch_idx, (images, labels) in enumerate(loader):

        images = images.to(device)
        labels = labels.to(device)

        outputs = model(images)

        predictions = torch.argmax(outputs, dim=1)

        all_predictions.extend(
            predictions.cpu().numpy()
        )

        all_labels.extend(
            labels.cpu().numpy()
        )

        if (batch_idx + 1) % 50 == 0:
            print(
                f"Processed batches: "
                f"{batch_idx + 1}/{len(loader)}"
            )

# ============================================================
# OVERALL ACCURACY
# ============================================================

accuracy = accuracy_score(
    all_labels,
    all_predictions
)

print("\n" + "=" * 70)
print("EVALUATION RESULTS")
print("=" * 70)

print(f"\nOverall Accuracy: {accuracy * 100:.2f}%")

# ============================================================
# CLASSIFICATION REPORT
# ============================================================

report = classification_report(
    all_labels,
    all_predictions,
    target_names=class_names,
    output_dict=True,
    zero_division=0
)

report_df = pd.DataFrame(report).transpose()

report_path = os.path.join(
    RESULTS_DIR,
    "classification_report.csv"
)

report_df.to_csv(report_path)

print(f"\n✓ Classification report saved:")
print(report_path)

# ============================================================
# PRINT PER-CLASS METRICS
# ============================================================

print("\nPER-CLASS METRICS")
print("-" * 70)

for class_name in class_names:

    precision = report[class_name]["precision"]
    recall = report[class_name]["recall"]
    f1 = report[class_name]["f1-score"]

    print(
        f"{class_name:55s} "
        f"P: {precision:.3f}  "
        f"R: {recall:.3f}  "
        f"F1: {f1:.3f}"
    )

# ============================================================
# CONFUSION MATRIX
# ============================================================

cm = confusion_matrix(
    all_labels,
    all_predictions
)

cm_df = pd.DataFrame(
    cm,
    index=class_names,
    columns=class_names
)

cm_csv_path = os.path.join(
    RESULTS_DIR,
    "confusion_matrix.csv"
)

cm_df.to_csv(cm_csv_path)

print(f"\n✓ Confusion matrix CSV saved:")
print(cm_csv_path)

# ============================================================
# CONFUSION MATRIX IMAGE
# ============================================================

plt.figure(figsize=(22, 20))

plt.imshow(cm)

plt.title("Plant Disease Classification - Confusion Matrix")

plt.xlabel("Predicted Class")
plt.ylabel("Actual Class")

plt.xticks(
    range(NUM_CLASSES),
    class_names,
    rotation=90,
    fontsize=7
)

plt.yticks(
    range(NUM_CLASSES),
    class_names,
    fontsize=7
)

plt.colorbar()

plt.tight_layout()

cm_image_path = os.path.join(
    RESULTS_DIR,
    "confusion_matrix.png"
)

plt.savefig(
    cm_image_path,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print(f"✓ Confusion matrix image saved:")
print(cm_image_path)

# ============================================================
# SAVE OVERALL RESULTS
# ============================================================

summary = {
    "model": "ResNet18",
    "framework": "PyTorch",
    "num_classes": NUM_CLASSES,
    "validation_images": len(dataset),
    "overall_accuracy": float(accuracy),
    "overall_accuracy_percent": float(accuracy * 100)
}

summary_path = os.path.join(
    RESULTS_DIR,
    "evaluation_summary.json"
)

with open(summary_path, "w") as f:
    json.dump(summary, f, indent=4)

print(f"\n✓ Evaluation summary saved:")
print(summary_path)

# ============================================================
# COMPLETE
# ============================================================

print("\n" + "=" * 70)
print("EVALUATION COMPLETE")
print("=" * 70)

print("\nGenerated files:")
print("1. classification_report.csv")
print("2. confusion_matrix.csv")
print("3. confusion_matrix.png")
print("4. evaluation_summary.json")

print("\n✓ Your model has been evaluated.")