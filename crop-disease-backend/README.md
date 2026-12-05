# Crop Disease Detection — Backend & Inference API (Member 2)

REST API for multi-crop plant leaf disease diagnosis using PyTorch ResNet-18, automated Grad-CAM visual explanations, and expert agronomic treatment recommendations.

---

## 1. Overview & Architecture

This service acts as the core inference engine and backend for the Crop Disease Detection project. It exposes clean REST endpoints consumed by the frontend (Member 3).

### Key Responsibilities (Member 2)
1. **Inference Pipeline**: Loads trained ResNet-18 model checkpoint (`model_best.pth`) and label mappings (`label_map.json`), processes leaf images with exact ImageNet normalization, and runs real-time inference with softmax confidence scores.
2. **Grad-CAM Visualization**: Computes gradient-weighted class activation mapping from `model.layer4`, applies a JET color map (blue to red), overlays it onto the original leaf image, and saves it to `/static/heatmaps/`.
3. **Treatment Knowledge Base**: Maintains local curated DB (`data/treatments.json`) for all 38 classes + coastal crops (Paddy, Coconut, Arecanut) containing cultural, chemical, biological, and preventive guidance.
4. **FastAPI REST API**: Serves `POST /predict`, `/health`, `/model-status`, `/supported-classes`, and `/treatments/{class_key}` with CORS and static file delivery.
5. **Deployment & Containerization**: Dockerfile, Docker Compose (backend + optional Nginx), and local/server hosting guides.

---

## 2. Project Structure

```text
crop-disease-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI application, routes, and static mounting
│   ├── inference.py             # ResNet-18 inference pipeline & Grad-CAM generation
│   ├── schemas.py               # Pydantic response models (API contract)
│   ├── treatment_service.py     # Treatment lookup & key normalization service
│   └── utils.py                 # Leaf image validation (PIL integrity & size check)
├── data/
│   └── treatments.json          # Curated treatment records for all supported classes
├── models/
│   ├── label_map.json           # Class index to condition mapping (38 classes)
│   ├── model_best.pth           # Trained PyTorch ResNet-18 weights (99.18% acc)
│   └── model_config.json        # Preprocessing & training metadata
├── scripts/
│   ├── populate_treatments.py   # Script to update/sync treatments.json
│   └── validate_backend_data.py # Ensures every class has a matching treatment record
├── static/
│   └── heatmaps/                # Directory where generated Grad-CAM images are saved
├── tests/
│   └── test_api.py              # Automated Pytest suite covering all endpoints
├── Dockerfile                   # Production-ready container image
├── docker-compose.yml           # Multi-container orchestration (backend + nginx)
├── nginx.conf                   # Reverse proxy configuration
├── requirements.txt             # Backend dependencies
├── .env.example                 # Sample environment variables
└── README.md                    # Documentation
```

---

## 3. Running Locally

### Prerequisites
- Python 3.10+ (tested on Python 3.12)
- Git

### Step-by-Step Setup

1. **Navigate to the backend directory**:
   ```bash
   cd crop-disease-backend
   ```

2. **Create and activate a virtual environment**:
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS**:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Verify backend data consistency**:
   ```bash
   python scripts/validate_backend_data.py
   ```
   *Expected output: `VALIDATION PASSED`*

5. **Start the FastAPI server**:
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

6. **Verify the server is running**:
   - Health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
   - Interactive Swagger Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - Alternative Redoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 4. Running with Docker & Docker Compose

### Option A: Standalone Docker Container

1. **Build the Docker image**:
   ```bash
   docker build -t crop-disease-backend .
   ```

2. **Run the container**:
   ```bash
   docker run -d -p 8000:8000 --name crop-backend crop-disease-backend
   ```

3. **Check container health**:
   ```bash
   curl http://localhost:8000/health
   ```

### Option B: Docker Compose with Nginx Reverse Proxy

1. **Start all services**:
   ```bash
   docker compose up -d --build
   ```

2. **Access endpoints**:
   - Direct Backend: `http://localhost:8000`
   - Via Nginx Reverse Proxy: `http://localhost` (Port 80)
   - Static Heatmaps: `http://localhost/static/heatmaps/<filename>.png`

3. **Stop services**:
   ```bash
   docker compose down
   ```

---

## 5. Deploying on a Remote Server (Render / Railway / VPS)

### Deploying to Render / Railway
1. Set the **Root Directory** to `crop-disease-backend`.
2. Set the **Build Command**:
   ```bash
   pip install --upgrade pip && pip install -r requirements.txt
   ```
3. Set the **Start Command**:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
4. Set Health Check path to `/health`.

### Deploying to a Linux VPS (Ubuntu / Debian)
1. **Clone repository and set up environment**:
   ```bash
   git clone <repo_url>
   cd crop-disease-backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Create systemd service** (`/etc/systemd/system/crop-backend.service`):
   ```ini
   [Unit]
   Description=Crop Disease FastAPI Service
   After=network.target

   [Service]
   User=ubuntu
   WorkingDirectory=/home/ubuntu/crop-disease-backend
   ExecStart=/home/ubuntu/crop-disease-backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
3. **Start and enable the service**:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable crop-backend
   sudo systemctl start crop-backend
   ```
4. **Configure Nginx**:
   Copy `nginx.conf` rules to `/etc/nginx/sites-available/crop-backend` and enable with SSL via Certbot (`certbot --nginx`).

---

## 6. API Specification & JSON Contract (For Member 3)

### Base URL: `http://127.0.0.1:8000`

### 1. `GET /`
- **Description**: Verifies service status.
- **Response**: `{"message": "Crop Disease Diagnosis API is running."}`

### 2. `GET /health`
- **Description**: Liveness and readiness probe.
- **Response**: `{"status": "ok", "message": "Backend is healthy."}`

### 3. `GET /model-status`
- **Description**: Returns PyTorch model load state and mode.
- **Response**:
  ```json
  {
    "prediction_mode": "real",
    "model_loaded": true,
    "model_name": "ResNet18",
    "message": "Real ResNet18 model loaded successfully."
  }
  ```

### 4. `GET /supported-classes`
- **Description**: Returns all 38 supported plant disease classes.
- **Response**:
  ```json
  {
    "total_supported_classes": 38,
    "classes": [
      {
        "disease_id": 0,
        "class_key": "Apple___Apple_scab",
        "disease_name": "Apple – Apple scab",
        "crop": "Apple",
        "disease": "Apple scab"
      }
    ]
  }
  ```

### 5. `GET /treatments/{class_key}`
- **Description**: Returns treatment recommendations for a given class key.
- **Response**:
  ```json
  {
    "class_key": "Tomato___Early_blight",
    "treatment": {
      "cultural": ["Stake plants...", "Mulch heavily..."],
      "chemical": ["Apply Chlorothalonil..."],
      "biological": ["Apply Bacillus subtilis..."],
      "prevention": ["Practice 3-year crop rotation..."]
    }
  }
  ```

### 6. `POST /predict` (Primary Inference Endpoint)
- **Description**: Accepts a leaf image file and performs classification + Grad-CAM generation + treatment lookup.
- **Request Format**: `multipart/form-data`
- **Field Name**: `file` (accepted MIME types: `image/jpeg`, `image/png`, `image/webp`)
- **Example cURL**:
  ```bash
  curl -X POST "http://127.0.0.1:8000/predict" \
    -F "file=@test_leaf.jpg;type=image/jpeg"
  ```
- **Response Schema** (`PredictionResponse`):
  ```json
  {
    "disease_id": 29,
    "class_key": "Tomato___Early_blight",
    "disease_name": "Tomato – Early blight",
    "crop": "Tomato",
    "disease": "Early blight",
    "confidence": 99.85,
    "prediction_mode": "real",
    "heatmap_url": "/static/heatmaps/heatmap_abc123.png",
    "heatmap_base64": "iVBORw0KGgoAAAANSUhEUgAA...",
    "treatment": {
      "cultural": [
        "Stake or cage indeterminate plants to keep foliage elevated off soil.",
        "Prune infected bottom leaves showing concentric 'bullseye' target patterns.",
        "Mulch heavily around plant bases to prevent soil splash."
      ],
      "chemical": [
        "Apply Chlorothalonil @ 2 g/L or Mancozeb @ 2.5 g/L at first sign of lower leaf yellowing/spots.",
        "Rotate with Difenoconazole or Azoxystrobin every 7-10 days under wet conditions."
      ],
      "biological": [
        "Apply Bacillus subtilis or Trichoderma-based bio-fungicides."
      ],
      "prevention": [
        "Practice a 3-year crop rotation with non-solanaceous crops.",
        "Destroy all crop debris and volunteer plants after the final harvest."
      ]
    },
    "warning": ""
  }
  ```

---

## 7. Testing & Quality Assurance

Run the automated test suite using Pytest:

```powershell
python -m pytest tests/test_api.py -v
```

All 11 tests verify:
- Root, health, and status endpoints
- Model loading state (`prediction_mode: real`, `model_loaded: true`)
- Total supported classes count (38 classes)
- Treatment retrieval for both standard and coastal crops
- 404 handling on non-existent treatments
- Full inference pass returning valid classes, confidence scores, and Grad-CAM
- Static file serving of the generated Grad-CAM heatmap URL
- 400 Bad Request on corrupted images
- 415 Unsupported Media Type on invalid file formats
