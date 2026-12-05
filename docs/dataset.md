# Dataset & Model Documentation

## 1. Consolidated Datasets Location (`crop-disease-data model traning/data/`)

All training and validation datasets are stored inside `crop-disease-data model traning/data/`:
- `crop-disease-data model traning/data/PlantVillage/` (`train/` & `val/` — 38 leaf classes)
- `crop-disease-data model traning/data/Paddy/` (`train_images/`, `test_images/`, `train.csv`)
- `crop-disease-data model traning/data/Coconut Tree Disease Dataset/` (`Gray Leaf Spot/`, `Leaf Rot/`, etc.)
- `crop-disease-data model traning/data/Arecanut/` (`train/`, `test/`)

---

## 2. Strictly Leaf-Only Dual-Specialist Architecture (50 Total Classes)

Both models diagnose **strictly leaf images only**. Non-leaf plant parts (nuts, stems, trunks, buds, panicles) and background objects are rejected by the leaf-only OOD gate.

| Model Artifact | Scope | Leaf Classes | Architecture & Calibration |
|---|---|---:|---|
| `crop-disease-backend/models/model_best.pth` (+ `model_best.onnx`) | **PlantVillage (Global Crops)** | 38 | ResNet-18 (`512 -> 38`), `T = 1.0008` (`ECE 0.005543 -> 0.005551`), `99.18%` val accuracy |
| `crop-disease-backend/models/regional_model_best.pth` (+ `regional_model_best.onnx`) | **Regional Leaf Specialist (Paddy, Coconut, Arecanut)** | 12 | ResNet-18 (`512 -> 12`, botanical backbone initialized from `model_best.pth`, `layer4 + fc` fine-tuned 12 epochs), `T = 1.2025` (`ECE 0.029243 -> 0.018112`), **`89.91%` grouped validation accuracy** (`535` val images) |

---

## 2. Regional Leaf-Only Per-Crop Metrics (`crop-disease-data model traning/results/regional_evaluation_summary.json`)
- **Paddy (8 leaf classes):** `86.75%` validation accuracy
  - `Bacterial Leaf Blight`, `Bacterial Leaf Streak`, `Blast`, `Brown Spot`, `Downy Mildew`, `Hispa`, `Healthy`, `Tungro` *(panicle blight & dead heart stem excluded)*
- **Coconut (2 leaf classes):** `100.0%` validation accuracy
  - `Gray Leaf Spot`, `Leaf Rot` *(bud rot, bud root dropping & stem bleeding excluded)*
- **Arecanut (2 leaf classes):** `97.14%` grouped validation accuracy
  - `Healthy Leaf`, `Yellow Leaf Disease` *(healthy foot/nut/trunk, mahali nut rot, bud borer, stem cracking & stem bleeding excluded; grouped by `_original_<id>` to avoid leakage)*

---

## 3. Leaf-Only Coverage Table
| Crop | In Active Leaf Model Weights | Non-Leaf Parts Excluded? | In EN/KN/HI Treatments (`treatments.json` / `treatments_i18n.json`) |
|---|:---:|:---:|:---:|
| PlantVillage (14 crops / 38 leaf classes) | ✅ `model_best.pth` & `.onnx` | ✅ Yes | ✅ Yes |
| Paddy (8 leaf classes) | ✅ `regional_model_best.pth` & `.onnx` | ✅ Yes | ✅ Yes |
| Coconut (2 leaf classes) | ✅ `regional_model_best.pth` & `.onnx` | ✅ Yes | ✅ Yes |
| Arecanut (2 leaf classes) | ✅ `regional_model_best.pth` & `.onnx` | ✅ Yes | ✅ Yes |

---

## 4. Re-Training & ONNX Export Commands
```powershell
# 1. Re-train Strictly Leaf-Only Regional Specialist ResNet-18
.\crop-disease-backend\.venv\Scripts\python.exe -u "crop-disease-data model traning\src\train_regional.py"

# 2. Export ONNX models + verify parity, then copy to PWA public/models/
Set-Location "crop-disease-backend"
$env:PYTHONPATH="."
.\.venv\Scripts\python.exe scripts\export_onnx.py
.\.venv\Scripts\python.exe scripts\validate_backend_data.py
```
