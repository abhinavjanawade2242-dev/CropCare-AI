# Project Brain — Multi-Crop Leaf Disease Diagnosis System

> **Note:** The unified full-stack project brain is maintained at the repository root: `../brain.md`.
> Keep both files aligned whenever the model, label map, API contract, or dataset catalogue changes.

## 1. Project Goal

Build a responsive web system that accepts a crop-leaf image from desktop upload, mobile upload, or device camera and returns:

1. **Crop name**
2. **Specific disease / pest / healthy-class name** — not a generic stage label
3. **Confidence percentage**
4. **Grad-CAM heatmap** showing image regions used by the CV model
5. **Verified disease-specific care / management advice**

The project does **not** use an LLM. The computer-vision model performs the diagnosis; curated JSON records provide treatment information.

## 2. Dataset Plan

The intended combined dataset is:

| Dataset | Main crop coverage | Intended use |
|---|---|---|
| Paddy Doctor | Paddy / rice | India-relevant paddy diseases and pests |
| Coconut Tree Disease Dataset | Coconut | Coconut disease coverage relevant to coastal Karnataka |
| Arecanut dataset | Arecanut | Arecanut disease/pest coverage relevant to Mangalore area |
| PlantVillage | Multiple crops | Broad multi-crop disease baseline |

### Important data rules

- A model class must be a unique **crop + condition** combination, for example `Paddy_Blast`, `Coconut_Gray_Leaf_Spot`, or `Tomato_Early_Blight`.
- Never merge a disease across crops merely because it has the same disease name. `Potato_Early_Blight` and `Tomato_Early_Blight` are separate classes.
- Keep pests/damage categories truthfully labelled as pest/damage; do not falsely describe every category as a pathogen-caused disease.
- The selected arecanut source may include non-leaf parts such as nut, trunk, foot, or bud. For a strict leaf-only web app, either filter such images out or add a plant-part validation/detection decision before classification.
- The final training split must avoid duplicate or augmented versions of the same original image leaking between train, validation, and test sets.

## 3. Team Responsibilities

| Member | Responsibility | Deliverable |
|---|---|---|
| Member 1 | Data and model engineering | Trained model, exact preprocessing settings, model architecture, `label_map.json`, evaluation report |
| **Member 2 (Abhinav)** | Backend and inference engineering | FastAPI API, model integration, confidence calculation, Grad-CAM, treatment lookup, tests |
| Member 3 | Frontend | Dynamic animated website, upload, mobile camera capture, API result display |
| Member 4 | DevOps, testing, documentation | Repository setup, CI/CD, deployment support, project documentation |

## 4. Backend Owner: Member 2

### Local development environment

- OS: Windows
- Project folder: `D:\Abhinav\Projects\Crop Disease Detection\crop-disease-backend`
- Python: **3.12.4**
- Virtual environment: `.venv`
- Framework: FastAPI
- Current mode: **Real ResNet-18 inference (`prediction_mode: "real"`, 38 PlantVillage classes, `T = 1.0008`)**

### Activate and run

```powershell
cd D:\Abhinav\crop-disease-backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Useful local URLs:

```text
http://127.0.0.1:8000/
http://127.0.0.1:8000/health
http://127.0.0.1:8000/docs
```

Run tests:

```powershell
python -m pytest -v
```

Validate label/treatment consistency:

```powershell
python scripts\validate_backend_data.py
```

## 5. Current Backend Structure

```text
crop-disease-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI routes
│   ├── schemas.py               # Pydantic API response schemas
│   ├── inference.py             # Mock now; real CV inference later
│   ├── treatment_service.py     # Treatment JSON loading and lookup
│   └── utils.py                 # Uploaded-image validation
├── data/
│   └── treatments.json          # Curated class_key → advice records
├── models/
│   └── label_map.json           # Mock now; final map from Member 1 later
├── scripts/
│   └── validate_backend_data.py # Ensures every model class has treatment data
├── tests/
│   └── test_api.py              # Automated FastAPI tests
├── .venv/
└── requirements.txt
```

## 6. Current API Contract

### Implemented endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Basic API running response |
| `GET` | `/health` | Backend health check |
| `GET` | `/model-status` | Current mode (`mock` now; `real_model` later) |
| `GET` | `/supported-classes` | List currently supported class keys |
| `GET` | `/treatments/{class_key}` | Fetch one exact treatment record; return 404 if missing |
| `POST` | `/predict` | Receive a leaf image and return prediction + treatment |

### `POST /predict` request

- Content type: `multipart/form-data`
- Required field name: `file`
- Current accepted MIME types: `image/jpeg`, `image/png`, `image/webp`
- Invalid/corrupted images must return HTTP 400.
- Unsupported file types must return HTTP 415.

### Target prediction response

```json
{
  "disease_id": 0,
  "class_key": "Paddy_Blast",
  "disease_name": "Paddy – Blast",
  "crop": "Paddy",
  "disease": "Blast",
  "confidence": 91.47,
  "prediction_mode": "mock",
  "heatmap_base64": null,
  "treatment": {
    "cultural": [],
    "chemical": [],
    "biological": [],
    "prevention": []
  },
  "warning": "Temporary mock prediction only."
}
```

### Current mock-only classes

These are for API/testing development only. They are **not** the final trained-model class set.

```text
Paddy_Blast
Coconut_Gray_Leaf_Spot
Arecanut_Mahali
Tomato_Early_Blight
```

## 7. Backend Rules

1. Never present mock output as real diagnosis. While mocks are active, return `prediction_mode: "mock"` and a clear warning.
2. The `class_key` must match exactly in all places:
   - model `label_map.json`
   - API response
   - `treatments.json`
   - Grad-CAM target/prediction metadata
3. Use the exact preprocessing supplied by Member 1. Wrong image size, normalization, class order, or architecture can create incorrect diagnoses.
4. Confidence is the top probability after softmax, expressed as a percentage:

   ```text
   confidence = max(softmax(logits)) × 100
   ```

5. Add a low-confidence fallback after real-model integration. Suggested initial threshold: below 60%.
6. Heatmap must be generated for the **predicted class** only, using the final convolutional target layer supplied/verified for the chosen model.
7. Keep pesticide guidance cautious. Do not invent chemical names, dosage, dilution, or spray interval. Verified local guidance is required before adding such information.
8. If a class has no treatment record, return safe default advice and flag it during validation.

## 8. Treatment Database Format

`data/treatments.json` is keyed by `class_key`:

```json
{
  "Paddy_Blast": {
    "cultural": [
      "Use locally recommended resistant paddy varieties."
    ],
    "chemical": [
      "Use only products approved in the relevant locality and follow the label."
    ],
    "biological": [],
    "prevention": [
      "Use healthy seed and monitor fields regularly."
    ]
  }
}
```

For each final model class, create one record. The validation script must pass before release.

## 9. Validation and Tests

### Existing checks

- Real readable image upload returns HTTP 200 in mock mode.
- Fake text renamed as `.jpg` returns HTTP 400.
- Missing treatment record endpoint returns HTTP 404.
- Automated FastAPI tests previously passed: **7 passed** before the model-status endpoint was added.

### Required next verification

After adding `/model-status` and `prediction_mode`, update `tests/test_api.py` and run:

```powershell
python -m pytest -v
```

Expected result after the additional model-status test:

```text
8 passed
```

If an import/deprecation warning appears, inspect it; do not suppress warnings blindly.

## 10. What Member 1 Must Deliver

Before replacing mock inference, request all of these exact artifacts:

```text
1. Trained model file: model_best.pth / model_best.pt / model_best.h5
2. Framework: PyTorch or TensorFlow/Keras
3. Exact architecture: e.g., ResNet50, EfficientNet-B3, MobileNetV3
4. Exact number of output classes
5. Final label_map.json with the training class order
6. Input dimensions: e.g., 224 × 224
7. Normalization mean and standard deviation
8. Full transform/preprocessing code or specification
9. Final convolutional Grad-CAM target layer
10. Sample images and expected class outputs
11. Evaluation metrics: per-class precision/recall/F1 and confusion matrix
```

### Critical integration warning

Do not load the final model until the model architecture and exact label order are known. A mismatch between output index and `label_map.json` can display the wrong disease name and wrong cure information.

## 11. Real Model Integration Plan

After receiving Member 1's artifacts:

1. Install the required framework and model dependencies.
2. Put the model file and final label map under `models/` (model weights should normally be excluded from Git).
3. Replace `MOCK_PREDICTIONS` and `predict_image()` in `app/inference.py`.
4. Load model once at application startup, not once per request.
5. Convert image to RGB; resize and normalize exactly as trained.
6. Run inference in evaluation / no-gradient mode.
7. Apply softmax; select the highest-probability class.
8. Read the final class key from `label_map.json`.
9. Derive crop and disease metadata from a class catalogue or explicit mapping.
10. Generate Grad-CAM for the predicted class.
11. Convert heatmap overlay to Base64 or save it safely and return a URL.
12. Change model status:

    ```json
    {
      "prediction_mode": "real_model",
      "model_loaded": true
    }
    ```

13. Add low-confidence handling and tests.
14. Run the dataset/model treatment validator and all API tests.

## 12. Pending Work

### Backend (Member 2 - Abhinav) — COMPLETED
- [x] Integrate real trained ResNet-18 PyTorch model and `label_map.json` (38 classes).
- [x] Confirm `/model-status` endpoint works (`prediction_mode: "real"`, `model_loaded: true`).
- [x] Verify `POST /predict` handles leaf images with ImageNet preprocessing and returns top class + confidence score.
- [x] Implement Grad-CAM visualization with JET colormap overlay on original leaf images.
- [x] Save generated heatmaps to `static/heatmaps/` and mount `/static` in FastAPI to return `heatmap_url`.
- [x] Maintain backwards-compatible `heatmap_base64` for seamless rendering in Member 3's frontend.
- [x] Expand `data/treatments.json` with comprehensive agronomic guidance for all 38 classes plus coastal crops (Paddy, Coconut, Arecanut).
- [x] Implement low-confidence warning for predictions under 60%.
- [x] Run `scripts/validate_backend_data.py` (Validation passed).
- [x] Add CORS middleware for frontend communication (`localhost:5173`, etc.).
- [x] Dockerize backend (`Dockerfile`, `docker-compose.yml`, `nginx.conf`).
- [x] Write complete backend documentation (`README.md`) detailing setup, deployment, and API schema contract.
- [x] Implement and pass automated test suite in `tests/test_api.py` (11/11 passed).

### Frontend (Member 3) — COMPLETED

- [x] Animated 3D dark-botanical responsive interface (`Home.jsx`, `Detect.jsx`, `Library.jsx`, `History.jsx`, `Guide.jsx`).
- [x] Desktop upload, drag-drop, clipboard `Ctrl+V`, sample leaves, and mobile rear/front camera capture with live quality/framing assistant.
- [x] Preview + client-side validation before upload.
- [x] Call `POST /predict` & `POST /predict-batch` with EXIF auto-orient & offline triage/sync queue.
- [x] Display disease name, calibrated confidence, Top-3, Grad-CAM comparison, treatment checklist/PPE/dosage calculator, weather spray advisory, warnings, and EN/KN/HI voice UX.
- [x] Respect `prediction_mode`; never present mock result as a real diagnosis.

### Data/model (Member 1) — LEAF-ONLY REGIONAL MULTI-CROP COMPLETED

- [x] Filter dataset strictly to leaf images only (`Paddy` [8 leaf], `Coconut` [2 leaf], `Arecanut` [2 leaf]; all stems, panicles, buds, nuts, feet & trunks excluded) with `_original_<id>` grouping & duplicate filtering.
- [x] Train and evaluate Leaf-Only Regional ResNet-18 via `crop-disease-data model traning/src/train_regional.py` (`89.91%` grouped val accuracy across 12 leaf classes; Paddy `86.75%`, Coconut `100.0%`, Arecanut `97.14%`).
- [x] Deliver `regional_model_best.pth`, `regional_label_map.json`, `regional_model_config.json` (`T = 1.2025`) & `regional_model_best.onnx` + EN/KN/HI treatment records (`66` records covering all 50 leaf classes).
- [ ] Optional future expansion: add `PlantDoc` outdoor field dataset to adapt the 38 PlantVillage classes beyond lab backgrounds.

## 13. Change Log

| Date | Change |
|---|---|
| 2026-08-21 | FastAPI project initialized; root, health, mock prediction endpoints created. |
| 2026-08-26 | Image validation, treatment JSON lookup, class listing, individual treatment endpoint, label-treatment validator, and automated API tests added. |
| 2026-08-30 | `brain.md` created to maintain project context and prevent integration mistakes. |
| 2026-12-03 | Real ResNet-18 (`model_best.pth`, T=1.0008), Grad-CAM, OOD gate, batch predict, SQLite `scans.db`, EN/KN/HI treatments, weather/timeline/radar/webhooks, EXIF/feedback APIs, and 3D React PWA frontend completed. |
| 2026-12-04 | Root `../brain.md` created and `crop-disease-backend/brain.md` synced to real implementation state (20/20 pytest passing). |

## 14. Project Demo Checklist

Before final demonstration:

- [x] API server starts with one command (`uvicorn app.main:app --host 127.0.0.1 --port 8000`).
- [x] `/docs` works.
- [x] Upload a valid paddy, coconut, arecanut, and PlantVillage-crop image (verified across all 62 active model classes in `test_api.py`).
- [x] Output crop and specific condition name, not only “disease detected.”
- [x] Show confidence percentage (plus Top-3 differential candidates).
- [x] Show Grad-CAM heatmap (slider / side-by-side / PNG download).
- [x] Show correct class-specific advice (Cultural / Chemical / Biological / Prevention + citations + dosage calculator).
- [x] Test a non-image and a corrupted image (`test_api.py` passes HTTP 400/415/413).
- [x] Test a low-confidence/unknown image (`test_predict_non_leaf_laptop_image` passes OOD gate).
- [x] Run `python -m pytest -v` successfully (21/21 passed).
- [x] Run `python scripts\validate_backend_data.py` successfully (`VALIDATION PASSED`).
- [x] Clearly state that the system is a decision-support tool, not a replacement for a local agricultural expert.
