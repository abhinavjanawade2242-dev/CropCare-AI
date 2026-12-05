# CropCare AI — Project Brain & Feature Registry

> **Read this file first in any new session** instead of scanning the entire workspace.
> Update this file whenever routes, schemas, model weights, or major frontend modules change.
> Last verified: `2026-12-04`

---

## 1. Repository Layout

```text
Crop Disease Detection/
├── brain.md                              # THIS FILE — single source of truth
├── README.md                             # Project overview & setup
├── docker-compose.yml                    # Full-stack Docker orchestration
├── PROJECT_AUDIT_CHECKLIST_REPORT.md     # 7-module technical & dataset audit
├── .github/workflows/ci.yml              # CI pipeline
├── docs/                                 # dataset.md, api.md, frontend.md
├── crop-disease-data model traning/      # PyTorch training, consolidated datasets, calibration & Grad-CAM scripts
│   ├── data/                             # Consolidated PlantVillage, Paddy, Coconut & Arecanut datasets
│   ├── models/label_map.json
│   ├── results/                          # Metrics, confusion matrix, sample images
│   └── src/                              # train_model.py, train_multicrop.py, calibrate_temperature.py, gradcam.py
├── crop-disease-backend/                 # FastAPI + PyTorch ResNet-18 + SQLite
│   ├── app/
│   │   ├── main.py                       # REST endpoints, rate limiter, CORS, webhooks
│   │   ├── inference.py                  # ResNet-18, Grad-CAM, OOD gate, severity, T-scaling
│   │   ├── database.py                   # SQLite scans.db CRUD, users, farms, spray_logs, consultations, timelines, geo-radar, analytics
│   │   ├── auth_service.py               # PBKDF2-HMAC-SHA256 hashing, HMAC bearer tokens & RBAC dependencies
│   │   ├── agronomy_service.py           # FRAC/IRAC lookup, growth-stage yield-risk, soil NPK/pH advisor, symptom triage, due reminders, KVK locator
│   │   ├── weather_service.py            # Open-Meteo + offline spray-window & outbreak risk
│   │   ├── treatment_service.py          # EN/KN/HI treatments, regional guides, nutrient triage
│   │   ├── schemas.py                    # Pydantic request/response models
│   │   └── utils.py                      # EXIF transpose, min-32px & image verification
│   ├── data/
│   │   ├── treatments.json               # 66 classes (38 PlantVillage + 24 Regional + 4 aliases)
│   │   ├── treatments_i18n.json          # Full EN / KN / HI localized bundle
│   │   └── scans.db                      # Persistent SQLite scan/plot/geo/feedback store
│   ├── models/
│   │   ├── model_best.pth                # PlantVillage ResNet-18 (38 leaf classes, 99.18% val)
│   │   ├── model_best.onnx               # PlantVillage ONNX
│   │   ├── label_map.json & model_config.json (T = 1.0008)
│   │   ├── regional_model_best.pth       # Regional Leaf ResNet-18 (12 leaf classes, 89.91% val)
│   │   ├── regional_model_best.onnx      # Regional Leaf ONNX
│   │   └── regional_label_map.json & regional_model_config.json (T = 1.2025)
│   ├── scripts/                          # populate_treatments.py, populate_i18n_treatments.py, validate_backend_data.py, export_onnx.py
│   ├── static/                           # /static/heatmaps/ + /static/samples/
│   └── tests/test_api.py                 # 21 automated pytest tests
└── Crop-Disease-Frontend-main/           # React 19 + Vite + Tailwind + Framer Motion + PWA + ORT-Web
    ├── public/                           # manifest.webmanifest (#02120c), sw.js (v3), models/*.onnx, ort/*.wasm
    └── src/
        ├── App.jsx                       # ErrorBoundary, OfflineStatusBanner, React.lazy Routes (/, /detect, /library, /history, /guide, *)
        ├── api/client.js                 # Backend API client
        ├── context/                      # LanguageContext.jsx (EN/KN/HI), FarmContext.jsx (Farm Profiles & Role Mode)
        ├── i18n/translations.js          # Full EN / KN / HI UI strings
        ├── __tests__/                    # Vitest setup + app.test.jsx (6 tests)
        ├── components/                   # Ambient3DBackground, Hero3DStage, Tilt3DCard, CustomCursor, Navbar,
        │                                 # ConditionSummary, ConfidenceGauge, HeatmapViewer, TreatmentCard,
        │                                 # DosageCalculator, WeatherAdvisoryCard, OutbreakRadar, PlotQrModal,
        │                                 # LeafCropperModal, DifferentialWizard, SprayCalendarCard,
        │                                 # SoilHealthAdvisor, KrishiDirectoryPanel, FieldZoneMap,
        │                                 # VoiceInputButton, ErrorBoundary
        ├── pages/                        # Home, Detect, Library, History, Guide, NotFound
        └── utils/                        # history.js, leafQuality.js, offlineQueue.js, offlineOnnx.js, reportExport.js, icsCalendar.js
```

---

## 2. Active Model & Reality Constraints (Do Not Misstate)

- **Strict Leaf-Only Scope (50 Total Active Classes):** Both models diagnose **leaf images strictly**; non-leaf plant parts (nuts, stems, trunks, buds) and objects are rejected by the leaf-only OOD gate (`evaluate_out_of_distribution`).
- **PlantVillage Global Model (`crop-disease-backend/models/model_best.pth` + `.onnx`):** PyTorch `ResNet-18` (`prediction_mode: "real"`, **38 PlantVillage leaf classes**, `99.18%` validation accuracy, `T = 1.0008`).
- **Regional Leaf Specialist Model (`crop-disease-backend/models/regional_model_best.pth` + `.onnx`):** PyTorch `ResNet-18` (**12 leaf-only classes: Paddy [8], Coconut [2], Arecanut [2]**, trained via `src/train_regional.py` with grouped deduplicated splitting, **`89.91%` grouped validation accuracy**, `Paddy 86.75%`, `Coconut 100.0%`, `Arecanut 97.14%`, `T = 1.2025`).
- **ONNX (Backend + Dual-Scope In-Browser Edge AI):** Both `.onnx` models run via `USE_ONNX=1` in backend AND offline in browser via `onnxruntime-web/wasm` ([offlineOnnx.js](Crop-Disease-Frontend-main/src/utils/offlineOnnx.js)).
- **Messaging Bots:** Webhook endpoints exist and work locally; live Telegram/WhatsApp delivery requires setting `TELEGRAM_BOT_TOKEN` (optional `TELEGRAM_SECRET_TOKEN`) or Twilio WhatsApp webhook URL over HTTPS.

---

## 3. Implemented Backend Features & Endpoints (`crop-disease-backend/app/main.py`)

| Route | Purpose |
|---|---|
| `GET /`, `GET /health`, `GET /model-status` | Liveness, health check, ResNet-18 status, temperature & backend mode |
| `GET /supported-classes?lang=` | 38 localized PlantVillage classes (`en`, `kn`, `hi`) |
| `GET /regional-crops?lang=` | Regional advisory guides (`Paddy_Blast`, `Coconut_Gray_Leaf_Spot`, `Arecanut_Mahali`) |
| `GET /sample-leaves?lang=` | Quick-test sample leaf images served from `/static/samples/` |
| `GET /treatments/{class_key}?lang=` | Curated Cultural / Chemical / Biological / Prevention advice + citations |
| `GET /weather-advisory` | Open-Meteo forecast (plus offline fallback/manual overrides) → Spray Window (`safe`/`caution`/`avoid`) & Outbreak Risk (`low`/`moderate`/`high`) |
| `POST /predict` | Single-leaf ResNet-18 inference, EXIF auto-orient, min 32px & 10 MB guards, OOD gate, Top-3, Grad-CAM, severity %, `diagnostic_triage`, SQLite persistence (`plot_tag`, `latitude`, `longitude`, `leaf_quality_score`) |
| `POST /predict-batch` | 1–5 leaf multi-image consensus diagnosis + per-image breakdown |
| `GET /scans`, `PATCH /scans/{scan_id}`, `DELETE /scans/{scan_id}` | Server SQLite scan history & field notes CRUD |
| `POST /scans/{scan_id}/feedback` | Human-in-the-loop accuracy feedback (`accurate` / `inaccurate` + `corrected_label`) |
| `GET /scans/plots`, `GET /scans/timeline/{plot_tag}` | Plot-grouped **Before vs. After Recovery Timeline** (`severity_delta`, `improving`/`stable`/`worsening`) |
| `GET /analytics/summary`, `GET /analytics/radar` | Totals, avg confidence, avg latency, verified accuracy, top diseases, by-crop counts, and ~1 km spatial geo-radar clusters |
| `GET/POST /farms`, `GET/POST /spray-logs`, `GET/POST/PATCH /consultations`, `POST /soil-advisory`, `GET /krishi-directory` | Farm profiles & role mode, FRAC rotation tracking, agronomist ticket queue, Soil NPK/pH advisor, and Haversine ICAR/KVK directory |
| `POST /auth/request-otp`, `/auth/verify-email-otp`, `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/reset-password`, `GET /auth/me`, `GET /auth/hash-table-stats` | Two-step Email OTP signup & Forgot-Password reset, direct login with `HttpOnly` cookie + CSRF / Bearer JWT, server-side logout revocation, Admin-gated hash-table stats, and non-password `UserHashTable` |
| `GET /admin/agronomists/{user_id}/document`, `GET/POST /admin/agronomists/{user_id}/verify`, `DELETE /admin/agronomists/{user_id}` | Strictly scoped Admin-only endpoints (`require_admin`) to inspect private uploaded documents, confirm (`is_verified=1`), or permanently remove registered Agronomist accounts (syncing `USER_HASH_TABLE`) |
| `POST /symptom-triage`, `GET /reminders/due`, `GET /agmarket-reference`, `GET /admin/feedback-export` | Nutrient/pest visual key, follow-up rescan alerts paired with spray window, Agmarknet key hook, active-learning export |
| `POST /integrations/telegram/webhook`, `POST /integrations/whatsapp/webhook` | Bot photo ingestion (base64, URL, or Telegram `file_id`) returning text / TwiML XML diagnosis |

- **Middleware & Hardening:** Sliding-window IP rate limiter (`RATE_LIMIT_PER_MIN=120` → `HTTP 429`), persistent SQLite login & OTP lockouts (`auth_rate_limits`), immutable `audit_logs`, password strength check + `HttpOnly` cookie & CSRF double-submit + session revocation (`token_version` on `/auth/logout` & `/auth/reset-password`), anti-email-enumeration OTP responses, decompression-bomb max `4096px` / `25MP` image checks + EXIF/GPS stripping, private Admin-only credential storage (`data/credentials/` + HTTP `403` on `/static/credentials/*`), SSRF IP/redirect protection on webhooks, OWASP + Frontend Nginx CSP headers, `ENVIRONMENT=production` / `REQUIRE_AUTH=1` strict enforcement, and scan ownership checks (`PATCH`/`DELETE`/`POST feedback` on `/scans/{id}`).

---

## 4. Implemented Frontend Features (`Crop-Disease-Frontend-main/`)

- **3D Dark-Botanical Theme & Multilingual UX (`Home.jsx`, `Navbar.jsx`, `Translations`):**
  - WebGL/CSS 3D Fibonacci wireframe sphere (`Hero3DStage`), particle/grid canvas (`Ambient3DBackground`), `Tilt3DCard`, custom desktop reticle cursor (`CustomCursor`), live AI Online/Offline indicator, persistent **English / Kannada (`kn`) / Hindi (`hi`)** site-wide switching.
- **Leaf Capture & Diagnosis (`Detect.jsx`):**
  - Single & Multi-Leaf Batch (2–5 images), drag-and-drop, **Ctrl+V clipboard paste**, client-side MIME & 10 MB guard, 1-click sample leaves.
  - **Mobile Rear/Front Camera Switcher** (`environment` default) + **Live Pre-Capture Leaf Quality & Framing Assistant** (`leafQuality.js`: Laplacian blur, luminance, glare, center foliage framing `0–100`).
  - **Offline Edge-AI & ONNX Inference** (`offlineOnnx.js`, `offlineQueue.js`): Preloads & runs real `model_best.onnx` (`onnxruntime-web/wasm`) in-browser completely offline, alongside on-device HSV/RGB lesion estimation and 1-click queue sync when back online.
  - **Plot Tagging, QR Pre-fill (`?plot=&crop=`), & Opt-in GPS Tagging**.
  - **Diagnosis Output:** Urgency banner, *"In Simple Words"* summary + **Web Speech TTS** (`ConditionSummary`), animated confidence gauge + Top-3 (`ConfidenceGauge`), Grad-CAM interactive Slider / Side-by-Side / Overlay + PNG download (`HeatmapViewer`), **Pathogen vs. Nutrient Look-Alike Check**, **Weather Spray Window & Outbreak Risk** (`WeatherAdvisoryCard`), **Checkable Treatment Plan + Sprayer PPE & Pollinator Safety Card + Tank-Mix Dosage Calculator** (`TreatmentCard`, `DosageCalculator`), PDF print, Share/Copy, KVK Escalation Drawer, QR Marker Modal (`PlotQrModal`), and Accuracy Feedback Bar.
- **Disease Library (`Library.jsx`):** Searchable 38 classes + **Voice Search** (`VoiceInputButton`) + Regional Crop Advisory section.
- **History, Recovery & Radar (`History.jsx`):**
  - Analytics dashboard (`total_scans`, `avg_confidence`, `severe_cases`, `confirmed_accurate` / `avg_latency_ms`, Top Diseases & By-Crop bars).
  - **Scan Records tab** (SQLite-synced + `localStorage` fallback, **Voice Note dictation**, QR tag generator, **CSV & JSON Backup** exports).
  - **Recovery Timeline tab** (Before vs. After severity comparison per `plot_tag`).
  - **Outbreak Radar tab** (`OutbreakRadar` spatial cluster scope).
- **Resilience & Guide:** `ErrorBoundary`, `NotFound` (`*`), live browser offline banner (`App.jsx`), and Field Capture & Safety Guide (`/guide`).

---

## 5. Standard Run & Verification Commands

**Run Backend API (from repo root):**
```powershell
Set-Location "crop-disease-backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Run Frontend Dev Server (from repo root):**
```powershell
Set-Location "Crop-Disease-Frontend-main"
npm run dev
```

**Verification Suite (latest verified status):**
- `crop-disease-backend`: `$env:USE_ONNX="1"; .\.venv\Scripts\python.exe -m pytest tests/test_api.py -v` → **23 passed**
- `crop-disease-backend`: `.\.venv\Scripts\python.exe scripts\validate_backend_data.py` → `VALIDATION PASSED` (50 strictly leaf-only active model classes: 38 PlantVillage + 12 Regional; 66 treatment records)
- `Crop-Disease-Frontend-main`: `npm run lint` → **0 errors, 0 warnings**
- `Crop-Disease-Frontend-main`: `npm test` → **7 / 7 Vitest unit tests passed**
- `Crop-Disease-Frontend-main`: `npm run build` → **494 modules transformed**, built in **1.07s** (route code-split, 0 chunk-size warnings)
