FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr poppler-utils && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && useradd --create-home study
COPY backend/*.py backend/offers.json ./backend/
ENV CATALOG_PATH=/app/backend/offers.json
COPY alembic.ini .
COPY backend/migrations ./backend/migrations
COPY evaluation/report.json ./evaluation/report.json
USER study
CMD ["python","-m","uvicorn","main:app","--app-dir","backend","--host","0.0.0.0","--port","8000"]
