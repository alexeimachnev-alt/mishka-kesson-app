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

COPY app.py bot_handlers.py brevo_mail.py calc_module.py calc_well.py calc_extras.py delivery_module.py \
    warehouse_items.py ios_push.py admin_config.py ios_auth_helpers.py repo_constants.py constants.py \
    storage_utils.py audit_store.py excel_catalog.py kp_pdf.py \
    db_layer.py db_backup.py qr_utils.py stock_service.py account_linking.py retention_worker.py \
    referral_wallet.py dispatch_board.py margin_guard.py ./
COPY blueprints/ ./blueprints/
COPY templates/ ./templates/
COPY static/ ./static/

RUN mkdir -p /app/data

EXPOSE 8080

# Один worker: заказы в памяти (ACTIVE_ORDERS) + SQLite WAL, иначе «Заказ не найден» при чередовании запросов.
CMD exec gunicorn --bind 0.0.0.0:${PORT} --workers 1 --threads 8 --timeout 120 app:app
