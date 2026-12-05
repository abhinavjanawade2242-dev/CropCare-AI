# CropCare AI — Multi-Crop Leaf Disease Diagnosis System

End-to-end computer-vision web application for crop leaf disease identification, Grad-CAM visual explainability, severity estimation, and multilingual agronomic decision support (**English**, **ಕನ್ನಡ**, **हिन्दी**).

---

## System Architecture

```text
+-----------------------------------+        HTTP / JSON (CORS + Rate Limit)        +-------------------------------------+
|   Frontend (React + Vite + TW)    |  ----------------------------------------->  |     Backend (FastAPI + Uvicorn)     |
|  - 3D Interactive UI & Cursor     |                                               |  - Image Validation (MIME & 10MB)   |
|  - Single & Multi-Leaf Upload     |  <-----------------------------------------  |  - PyTorch ResNet-18 (38 Classes)   |
|  - Live Camera + Sample Tester    |   Diagnosis + Grad-CAM + EN/KN/HI Advice      |  - Temperature Calibration (T=1.0008)|
|  - Grad-CAM Slider & PDF Export   |                                               |  - Non-Leaf / OOD Gate + Severity   |
|  - Disease Library & History DB   |                                               |  - SQLite Scan History & Analytics  |
+-----------------------------------+                                               +-------------------------------------+
```

---

## Project Structure

- `crop-disease-data model traning/` — PyTorch training, evaluation, Grad-CAM testing, and temperature calibration scripts
- `crop-disease-backend/` — FastAPI inference microservice, SQLite scan history, curated treatment DB, tests, Dockerfile
- `Crop-Disease-Frontend-main/` — React + Tailwind + Framer Motion 3D UI, EN/KN/HI i18n, PWA support, Dockerfile
- `docs/` — Detailed technical docs ([dataset.md](docs/dataset.md), [api.md](docs/api.md), [frontend.md](docs/frontend.md))
- `docker-compose.yml` — Unified full-stack orchestration
- `.github/workflows/ci.yml` — Automated backend pytest & frontend lint/build CI

---

## Quick Start (Local Development)

### 1. Backend (Port 8000)
```powershell
cd crop-disease-backend
.\.venv\Scripts\Activate.ps1
python scripts/validate_backend_data.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend (Port 5173)
```powershell
cd Crop-Disease-Frontend-main
npm install
npm run dev
```

Configure `VITE_API_URL` in `Crop-Disease-Frontend-main/.env` (see `.env.example`, defaults to `http://127.0.0.1:8000`).

---

## Full-Stack Docker Deployment

```bash
docker compose up -d --build
```
- **Frontend:** `http://localhost:8080`
- **Backend API & Docs:** `http://localhost:8000/docs`

### Cloud Deployment Guide
- **Backend (Render / Railway / VPS):** Deploy `crop-disease-backend` via `Dockerfile` or `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Set `ALLOWED_ORIGINS` to your deployed frontend URL and `RATE_LIMIT_PER_MIN=120`.
- **Frontend (Vercel / Netlify):** Deploy `Crop-Disease-Frontend-main` (`npm run build`, output `dist/`) with environment variable `VITE_API_URL=https://<your-backend-url>`.

---

## Testing & Verification
- **Backend Tests:** `cd crop-disease-backend && python -m pytest tests/test_api.py -v`
- **Data Validation:** `cd crop-disease-backend && python scripts/validate_backend_data.py`
- **Frontend Lint & Build:** `cd Crop-Disease-Frontend-main && npm run lint && npm run build`
