#!/usr/bin/env bash
set -euo pipefail

echo "=== Установка и запуск ПК «МИШКА» на Timeweb VPS ==="

if ! command -v docker >/dev/null 2>&1; then
  echo "[1/4] Устанавливаем Docker..."
  curl -fsSL https://get.docker.com | sh
  systemctl enable --now docker
else
  echo "[1/4] Docker уже установлен: $(docker --version)"
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "[2/4] Устанавливаем docker-compose-plugin..."
  apt-get update -y && apt-get install -y docker-compose-plugin
else
  echo "[2/4] Docker Compose доступен: $(docker compose version)"
fi

if [ ! -f ".env" ]; then
  if [ -f "env.timeweb.example" ]; then
    cp env.timeweb.example .env
    echo "⚠️  Создан шаблон .env из env.timeweb.example."
    echo "Отредактируйте .env (PUBLIC_BASE_URL, пароли, BREVO_API_KEY, AUTH_OTP_SECRET) и запустите скрипт снова."
    exit 1
  else
    echo "❌ Файл .env не найден."
    exit 1
  fi
fi

echo "[3/4] Сборка и запуск контейнера..."
docker compose up -d --build

echo "[4/4] Проверка /health..."
for i in $(seq 1 15); do
  if curl -fsS http://127.0.0.1:8080/health >/dev/null 2>&1; then
    echo "✅ Сервер запущен и отвечает:"
    curl -s http://127.0.0.1:8080/health
    echo ""
    exit 0
  fi
  sleep 2
done

echo "❌ Контейнер не ответил на http://127.0.0.1:8080/health. Последние логи:"
docker compose logs --tail=60
exit 1
