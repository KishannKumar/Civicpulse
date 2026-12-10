FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    OMP_NUM_THREADS=2 \
    OPENBLAS_NUM_THREADS=2 \
    COMPLAINT_UPLOAD_DIR=/var/lib/civicpulse/complaints \
    HF_HOME=/var/lib/civicpulse/huggingface

WORKDIR /app
RUN apt-get update \
    && apt-get install --no-install-recommends -y ca-certificates libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --create-home civicpulse \
    && mkdir -p "$COMPLAINT_UPLOAD_DIR" "$HF_HOME" \
    && chown -R civicpulse:civicpulse /var/lib/civicpulse

COPY requirements.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch>=2,<3" "torchvision>=0.19,<1" \
    && pip install --no-cache-dir -r requirements.txt

COPY analytics analytics
COPY backend backend
COPY complaint_intelligence complaint_intelligence
COPY datasets/knowledge datasets/knowledge
COPY docs/nyc_statistics.json docs/priority_evidence.json docs/
COPY models models
COPY photo_ai photo_ai
COPY shared shared

USER civicpulse
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port \"${PORT}\" --workers 1"]
