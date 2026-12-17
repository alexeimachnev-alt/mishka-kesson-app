# Общая база на Timeweb и старые ссылки Render

Ветка `release/render` содержит весь сервер. Docker запускает `service_entry:app`.

* На Render старые ссылки открывают тот же путь на `https://rkbperovo.duckdns.org` с параметрами запроса. Корень открывает `/app`. Код 307 сохраняет метод и тело запроса. Render не запускает SQLite, обработчик Telegram или фоновые задания.
* На Timeweb работает `app:app` с общей базой на постоянном томе. Правила проверки диска, снимков и записей при запуске описаны в [TIMEWEB_SHARED.md](TIMEWEB_SHARED.md).
* Для Android и интеграций используйте непосредственно `https://rkbperovo.duckdns.org`. При переходе между доменами клиент может убрать Authorization или отказаться повторять POST. Для меню бота используйте `https://rkbperovo.duckdns.org/app`.

## Как развернуть на Render

1. В сервисе mishka-kesson-app откройте Settings → Build & Deploy. Если нужен строго ручной запуск, сначала отключите Auto-Deploy.
2. Выберите Branch → `release/render`, Dockerfile → `./Dockerfile`. Оставьте Docker Command пустым. Сохранение ветки может запустить сборку автоматически.
3. Если сборка ещё не запущена, выберите Manual Deploy → Deploy latest commit.
4. Проверьте, что `/app` возвращает 307 на Timeweb. В ответе `/health` поле `source` должно быть `timeweb`. Счётчики относятся к Timeweb. При ошибке проверки возвращается 503. Render не принимает заказы в резервную базу при недоступности Timeweb.

Токен Telegram на Render для этого режима не нужен. Не запускайте старую версию из main с действующим токеном, она может изменить вебхук бота. Деплой Render не обновляет код на сервере Timeweb.
