FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PORT=8080 \
    MISHKA_DATA_DIR=/app/data \
    MISHKA_DB_PATH=/app/data/mishka.db

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py ./
COPY blueprints/ ./blueprints/
COPY templates/ ./templates/
COPY static/ ./static/
COPY scripts/ ./scripts/

RUN mkdir -p /app/data

EXPOSE 8080

# Один worker: заказы в памяти (ACTIVE_ORDERS) + SQLite WAL, иначе «Заказ не найден» при чередовании запросов.
CMD exec gunicorn --bind 0.0.0.0:${PORT} --workers 1 --threads 8 --timeout 120 service_entry:app
