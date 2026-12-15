# Развёртывание ПК «МИШКА» на Timeweb Cloud (ПК-версия `/desk` + Android/iOS + LTE в РФ)

## Шаг 1 — Сервер Timeweb (~5 мин)

1. [timeweb.cloud](https://timeweb.cloud) → **Облачные серверы** → **Создать**
2. **Ubuntu 22.04 / 24.04**, регион **Россия**, минимум 1 CPU / 1–2 GB RAM
3. Запишите **IPv4** и пароль `root`
4. Направьте A-запись домена (например `api.ваш-домен.ru`) на IPv4 сервера

---

## Шаг 2 — Загрузка проекта и `.env`

На компьютере (Mac/Linux):

```bash
cd /путь/к/mishka-kesson-app-main
cp env.timeweb.example .env
nano .env
```

Обязательно заполните в `.env`:
- `PUBLIC_BASE_URL=https://api.ваш-домен.ru`
- `OWNER_PASSWORD`, `ALEXEI_ICLOUD_PASSWORD`, `SKLAD1_PASSWORD`, `SKLAD2_PASSWORD`
- `AUTH_OTP_SECRET` (случайная строка)
- `BREVO_API_KEY` и `BREVO_SENDER_EMAIL` (добавьте IPv4 VPS в **Brevo → Security → Authorized IPs**)
- `IOS_API_ONLY=1` (или `0` + `TELEGRAM_BOT_TOKEN`, если на переходный период оставляете Telegram-бота)

Залейте проект на сервер:

```bash
scp -r . root@ВАШ_IP:/opt/mishka
```

---

## Шаг 3 — Установка и запуск Docker на VPS

```bash
ssh root@ВАШ_IP
cd /opt/mishka
bash scripts/vps-install.sh
```

Проверка: `curl -s http://127.0.0.1:8080/health` должен вернуть JSON с `"status": "ok"`, `"public_base_url"` и `"desktop_url": "/desk"`.

---

## Шаг 4 — Nginx + HTTPS (Certbot)

```bash
apt-get update && apt-get install -y nginx certbot python3-certbot-nginx
```

Создайте `/etc/nginx/sites-available/mishka`:

```nginx
server {
    listen 80;
    server_name api.ВАШ-ДОМЕН.ru;

    client_max_body_size 25M;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;
    }
}
```

Активируйте конфиг и получите SSL-сертификат:

```bash
ln -sf /etc/nginx/sites-available/mishka /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
certbot --nginx -d api.ВАШ-ДОМЕН.ru
```

---

## Шаг 5 — Проверка ПК-версии, Email-входа и мобильного LTE

1. `https://api.ВАШ-ДОМЕН.ru/health` — статус `"ok"`, `"brevo_auth_ok": true`.
2. `https://api.ВАШ-ДОМЕН.ru/desk` — открывается на весь экран в браузере, вход по Email/паролю, регистрация по 6-значному OTP-коду и сброс пароля.
3. Перенос данных с Render (при необходимости): скопируйте `mishka.db` или `catalog_config.json` в Docker volume `/var/lib/docker/volumes/mishka_mishka-data/_data/` и выполните `docker compose restart`.
