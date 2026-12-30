FROM node:24-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
FROM python:3.13-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr poppler-utils && rm -rf /var/lib/apt/lists/* && useradd --create-home study
COPY backend/requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY backend/*.py backend/offers.json ./backend/
ENV CATALOG_PATH=/app/backend/offers.json
COPY backend/migrations ./backend/migrations
COPY alembic.ini .
COPY evaluation/report.json ./evaluation/report.json
COPY --from=ui /ui/dist ./public/
ENV PRODUCTION=1 COOKIE_SECURE=1 MANAGED_SCHEMA=1 WORKER_MODE=bundled OMP_THREAD_LIMIT=1
USER study
CMD ["python","backend/hosted.py"]
