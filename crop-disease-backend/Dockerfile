FROM python:3.12-slim

# Prevent python from buffering stdout/stderr, keep ONNX low-memory mode default
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    USE_ONNX=1

WORKDIR /app

# Install minimal OS dependencies for network & healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install PyTorch CPU-only wheels first to keep image lightweight
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch torchvision

# Install remaining backend requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code, model artifacts, and knowledge base
COPY app/ ./app/
COPY data/ ./data/
COPY models/ ./models/
COPY scripts/ ./scripts/

# Ensure static/heatmaps directory exists
RUN mkdir -p static/heatmaps

# Expose backend port
EXPOSE 8000

# Container healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD sh -c 'curl -f http://localhost:${PORT:-8000}/health || exit 1'

# Start FastAPI server via Uvicorn bound cleanly to Render's dynamic $PORT
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
