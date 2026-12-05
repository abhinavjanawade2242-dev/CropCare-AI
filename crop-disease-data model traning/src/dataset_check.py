from pathlib import Path

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
TRAIN_DIR = PROJECT_DIR / "data" / "PlantVillage" / "train"
VAL_DIR = PROJECT_DIR / "data" / "PlantVillage" / "val"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def check_dataset(folder):
    print(f"\nChecking: {folder}")
    print("-" * 60)

    if not folder.exists():
        print("ERROR: Folder not found!")
        return

    classes = sorted([item for item in folder.iterdir() if item.is_dir()])

    print(f"Number of classes: {len(classes)}")

    total_images = 0

    for class_folder in classes:
        images = [
            file for file in class_folder.rglob("*")
            if file.is_file() and file.suffix.lower() in IMAGE_EXTENSIONS
        ]

        print(f"{class_folder.name}: {len(images)} images")
        total_images += len(images)

    print("-" * 60)
    print(f"Total images: {total_images}")


print("=" * 60)
print("       PLANT DISEASE DATASET CHECK")
print("=" * 60)

check_dataset(TRAIN_DIR)
check_dataset(VAL_DIR)