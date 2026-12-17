# Общая база на Timeweb и старые ссылки Render

Ветка `release/render` содержит весь сервер. Docker запускает `service_entry:app`.

* Render отдаёт страницы и статику на своём домене. Запросы /api/ передаются по HTTPS на Timeweb с телом запроса и заголовками авторизации. Render не запускает SQLite, обработчик Telegram или фоновые задания.
* На Timeweb работает `app:app` с общей базой на постоянном томе. Правила проверки диска, снимков и записей при запуске описаны в [TIMEWEB_SHARED.md](TIMEWEB_SHARED.md).
* Для Android используйте `https://rkbperovo.duckdns.org`. Для кнопки «Оформить заказ» в Telegram используйте `https://mishka.alexeimachnev.workers.dev/app?v=menu2`. Вебхук остаётся на Timeweb.

## Как развернуть на Render

1. В сервисе mishka-kesson-app откройте Settings → Build & Deploy. Если нужен строго ручной запуск, сначала отключите Auto-Deploy.
2. Выберите Branch → `release/render`, Dockerfile → `./Dockerfile`. Оставьте Docker Command пустым. Сохранение ветки может запустить сборку автоматически.
3. Если сборка ещё не запущена, выберите Manual Deploy → Deploy latest commit.
4. Проверьте, что `/app` возвращает 200 без перенаправления. В ответе `/health` поле `source` должно быть `timeweb`. Счётчики относятся к Timeweb. При ошибке проверки возвращается 503. Render не принимает заказы в резервную базу при недоступности Timeweb.

Если на Render уже задан TELEGRAM_BOT_TOKEN, сервис проверяет глобальную кнопку бота и переводит прежний адрес на `https://mishka.alexeimachnev.workers.dev/app?v=menu2`. Вебхук не меняется. Не запускайте старую версию из main с действующим токеном, она может изменить вебхук бота. Деплой Render не обновляет код на сервере Timeweb.
