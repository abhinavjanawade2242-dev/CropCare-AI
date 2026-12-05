import os
import json
import shutil
import random

BASE_DIR = r"C:\PlantDiseaseProject"

VAL_DIR = os.path.join(
    BASE_DIR, "data", "PlantVillage", "val"
)

OUTPUT_DIR = os.path.join(
    BASE_DIR, "results", "sample_images"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load label map
LABEL_MAP_PATH = os.path.join(
    BASE_DIR, "models", "label_map.json"
)

with open(LABEL_MAP_PATH, "r") as f:
    label_map = json.load(f)

class_names = [
    label_map[str(i)]
    for i in range(len(label_map))
]

# Select 10 different classes
random.seed(42)

selected_classes = random.sample(
    class_names, 10
)

sample_records = []

print("=" * 70)
print("CREATING SAMPLE IMAGES")
print("=" * 70)

for i, class_name in enumerate(selected_classes, start=1):

    class_folder = os.path.join(
        VAL_DIR, class_name
    )

    if not os.path.exists(class_folder):
        print(f"WARNING: Folder not found: {class_name}")
        continue

    images = [
        file for file in os.listdir(class_folder)
        if file.lower().endswith(
            (".jpg", ".jpeg", ".png")
        )
    ]

    if not images:
        print(f"WARNING: No images found: {class_name}")
        continue

    image_file = random.choice(images)

    source = os.path.join(
        class_folder, image_file
    )

    # Give simple names to sample images
    output_name = f"sample_{i:02d}.jpg"

    destination = os.path.join(
        OUTPUT_DIR, output_name
    )

    shutil.copy2(
        source,
        destination
    )

    sample_records.append({
        "sample_id": i,
        "image": output_name,
        "expected_label": class_name,
        "source": source
    })

    print(f"\nSample {i}")
    print(f"Expected label: {class_name}")
    print(f"Saved as: {output_name}")

# Save labels
labels_path = os.path.join(
    OUTPUT_DIR,
    "sample_labels.json"
)

with open(labels_path, "w") as f:
    json.dump(
        sample_records,
        f,
        indent=4
    )

print("\n" + "=" * 70)
print("SAMPLE IMAGES CREATED")
print("=" * 70)

print(f"\nNumber of samples: {len(sample_records)}")

print("\nFolder:")
print(OUTPUT_DIR)

print("\nLabel file:")
print(labels_path)

print("\n✓ Ready for backend testing!")