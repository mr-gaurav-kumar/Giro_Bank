# GIRO Bank: one container = Vue frontend (built) + Flask backend (serves both)

# ---- 1. Build the Vue frontend ----
FROM node:20-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json frontend/.npmrc ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- 2. Flask backend ----
FROM python:3.12-slim
# tesseract: reads Aadhaar/PAN numbers in KYC; poppler: PDF -> image
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr poppler-utils \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist /app/frontend/dist

ENV PYTHONUNBUFFERED=1 FRONTEND_DIST=/app/frontend/dist FLASK_DEBUG=0
EXPOSE 10000
# 1 worker: the app uses SQLite; threads handle parallel requests
CMD gunicorn app:app --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 4 --timeout 120
