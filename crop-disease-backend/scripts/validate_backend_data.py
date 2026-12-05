import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

LABEL_MAP_FILE = PROJECT_ROOT / "models" / "label_map.json"
REGIONAL_LABEL_MAP_FILE = PROJECT_ROOT / "models" / "regional_label_map.json"
TREATMENTS_FILE = PROJECT_ROOT / "data" / "treatments.json"


def load_json(file_path: Path) -> dict:
    if not file_path.exists():
        print(f"ERROR: File not found: {file_path}")
        sys.exit(1)

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)

    except json.JSONDecodeError as error:
        print(f"ERROR: Invalid JSON in {file_path}")
        print(error)
        sys.exit(1)


def main():
    label_map = load_json(LABEL_MAP_FILE)
    treatments = load_json(TREATMENTS_FILE)

    label_keys = list(label_map.values())
    regional_keys = (
        list(load_json(REGIONAL_LABEL_MAP_FILE).values())
        if REGIONAL_LABEL_MAP_FILE.exists()
        else []
    )
    all_model_keys = label_keys + regional_keys
    treatment_keys = list(treatments.keys())

    duplicate_labels = sorted(
        {
            class_key
            for class_key in all_model_keys
            if all_model_keys.count(class_key) > 1
        }
    )

    missing_treatments = sorted(
        class_key
        for class_key in all_model_keys
        if class_key not in treatments
    )

    unused_treatments = sorted(
        class_key
        for class_key in treatment_keys
        if class_key not in all_model_keys
    )

    print("\n--- Backend Data Validation ---")
    print(f"PlantVillage classes: {len(label_keys)} | Regional classes: {len(regional_keys)}")
    print(f"Total active model classes: {len(all_model_keys)}")
    print(f"Treatment records: {len(treatment_keys)}")

    if duplicate_labels:
        print("\nERROR: Duplicate class keys in label_map.json:")
        for class_key in duplicate_labels:
            print(f"  - {class_key}")

    if missing_treatments:
        print("\nERROR: Model classes missing treatment records:")
        for class_key in missing_treatments:
            print(f"  - {class_key}")

    if unused_treatments:
        print("\nWARNING: Treatment records not present in label_map.json:")
        for class_key in unused_treatments:
            print(f"  - {class_key}")

    if duplicate_labels or missing_treatments:
        print("\nVALIDATION FAILED")
        sys.exit(1)

    print("\nVALIDATION PASSED")
    print("Every model class has a matching treatment record.")


if __name__ == "__main__":
    main()