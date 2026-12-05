import os
import shutil

BASE_DIR = r"C:\PlantDiseaseProject"

VAL_DIR = os.path.join(
    BASE_DIR,
    "data",
    "PlantVillage",
    "val"
)

OUTPUT_IMAGE = os.path.join(
    BASE_DIR,
    "test_leaf.jpg"
)

# Choose a class for testing
TEST_CLASS = "Tomato___Early_blight"

class_folder = os.path.join(
    VAL_DIR,
    TEST_CLASS
)

if not os.path.exists(class_folder):
    print("ERROR: Class folder not found!")
    print(class_folder)
    raise SystemExit

# Find first image
image_extensions = (
    ".jpg",
    ".jpeg",
    ".png",
    ".JPG",
    ".JPEG",
    ".PNG"
)

image_file = None

for filename in os.listdir(class_folder):
    if filename.endswith(image_extensions):
        image_file = os.path.join(
            class_folder,
            filename
        )
        break

if image_file is None:
    print("ERROR: No image found!")
    raise SystemExit

# Copy image
shutil.copy2(
    image_file,
    OUTPUT_IMAGE
)

print("=" * 60)
print("TEST IMAGE READY")
print("=" * 60)

print(f"\nExpected class:")
print(TEST_CLASS)

print("\nImage copied from:")
print(image_file)

print("\nImage copied to:")
print(OUTPUT_IMAGE)

print("\n✓ Ready for Grad-CAM!")