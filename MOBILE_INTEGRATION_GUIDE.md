# Гайд по интеграции Android (Kotlin / Jetpack Compose) и iOS с бэкендом ПК «МИШКА» (API v5)

Бэкенд полностью независим от Telegram (`TELEGRAM_DISABLED=1` поддерживается), работает на SQLite WAL и предоставляет единый REST API для Android-приложения, Android PWA (`/app` и `/staff`), iOS и Telegram Mini App.

## 1. Готовый Kotlin-пакет в репозитории (`android_client/`)

В папке `android_client/` лежат актуальные файлы, синхронизированные со всеми доработками бэкенда и дизайном Apple × Tesla:
* `android_client/MishkaApiModels.kt` — модели данных (4 роли, `canCreateClientOrder`, заказы, монтажные карточки, материалы/работы, Excel/PDF download link, 5-этапный фотоотчёт, наличные, модерация партнёров, склад).
* `android_client/MishkaApiService.kt` — полный Retrofit 2 интерфейс ко всем маршрутам API v5.
* `android_client/MishkaTheme.kt` — Material 3 Dark-First тема (`#090A0D`, `#14161B`, `#0A84FF`, `tnum` tabular numerals).
* `android_client/MishkaRoleNavigation.kt` — ролевая навигация (включая вкладку **«Новый заказ»** для администратора, чтобы админ мог оформлять заказы как клиент).

## 2. Матрица 4 ролей (контроль строго на сервере)

| Роль | Оформление заказа как клиент | Сборка на складе | Монтажные карточки (Excel/PDF) | Фотоотчёт и наличные | Финансы / Партнёры |
|---|:---:|:---:|:---:|:---:|:---:|
| **`admin`** | **Да** (`canCreateClientOrder=true`) | Да | Полная (админ + бригадир) | Просмотр + подтверждение | Полный доступ |
| **`warehouse`** | Нет | Да (без цен и сумм) | Нет | Нет | Нет |
| **`foreman`** | Нет | Нет | Только назначенные (комплектация + итог/безнал) | Загрузка 5 этапов + отчёт о наличных | Нет |
| **`partner`** | Да (после одобрения админом) | Нет | Нет | Нет | Только свои заказы |

## 3. Авторизация и безопасность

* **Регистрация B2B-партнёра:** `POST /api/auth/send_email_code` (6-значный код через Brevo в SQLite, кулдаун 45 сек., блокировка после 5 ошибок) → `POST /api/auth/verify_email_code` (всегда роль `partner`, статус `pending` до одобрения админом).
* **Вход:** `POST /api/auth/login` → возвращает `token` (`mk2_...`, хранится в `auth_sessions` в виде SHA-256 хеша).
* **Старт Android-приложения:** `GET /api/android/bootstrap` (с заголовком `Authorization: Bearer <token>`) возвращает актуальный профиль, права (`canCreateClientOrder`, `canManageOrders`, `canViewMountingCards`) и версию каталога.
* **Выход:** `POST /api/auth/logout` отзывает сессионный токен на сервере.

## 4. Ключевые эндпоинты Android API

| Метод | Маршрут | Назначение |
|---|---|---|
| `GET` | `/api/android/bootstrap` | Профиль, права, версии, флаги фич |
| `GET` | `/api/android/orders` | Список заказов с ролевой фильтрацией (цены вырезаны для `warehouse`/`foreman`) |
| `POST` | `/api/android/create_order` | Создание заказа (поддерживает `Idempotency-Key`; доступно `admin` как клиенту и одобренному `partner`) |
| `POST` | `/api/admin/confirm_warehouse` | Подтверждение заказа на складе (резерв) |
| `POST` | `/api/admin/toggle_item` | Атомарная отметка позиции при сборке (`_rev` + per-order lock) |
| `POST` | `/api/orders/<id>/pickup_collect_all` | Отметить все позиции собранными |
| `GET` | `/api/admin/stock` | Остатки склада (`admin` и `warehouse`) |
| `GET/POST` | `/api/v2/orders/<id>/mounting_card` | Монтажная карточка (отдельно `materials` и `works`, `is_cashless`, `to_collect_text`, `to_office_text`, `Оплата без нал`) |
| `GET` | `/api/v2/orders/<id>/mounting_card.xlsx` | Скачивание карточки в Excel (`?view=admin` или `?view=foreman`) |
| `GET` | `/api/v2/orders/<id>/mounting_card.pdf` | Скачивание карточки в PDF A4 (`?view=admin` или `?view=foreman`) |
| `POST` | `/api/v2/orders/<id>/mounting_card/download_link` | Временная ссылка `/api/v2/downloads/<token>` для сохранения файла на устройство |
| `GET` | `/api/v2/admin/foremen` | Список бригадиров (из `FOREMAN_TG_IDS` + БД) |
| `POST` | `/api/v2/orders/<id>/assign_foreman` | Назначение бригадира на заказ |
| `POST` | `/api/v2/media/upload` | Загрузка фотоотчёта (`multipart/form-data`: `file`, `order_id`, `stage`, `comment`) |
| `GET` | `/api/v2/orders/<id>/photos` | Список фотографий по заказу |
| `POST` | `/api/v2/orders/<id>/cash_report` | Фиксация наличных бригадиром (`pending_confirmation`) |
| `POST` | `/api/v2/orders/<id>/cash_report/<rid>/confirm` | Подтверждение получения наличных администратором |
| `GET/POST` | `/api/v2/admin/partners`, `.../<id>/approve`, `.../reject` | Модерация заявок B2B-партнёров |
| `POST` | `/api/android/register_device` | Регистрация FCM-токена Android для push-уведомлений |

## 5. Быстрый запуск на Android уже сейчас (PWA без Google Play)

В сервер добавлены `/manifest.json` и `/sw.js`:
1. Откройте `https://mishka-kesson-app.onrender.com/app` (для заказов) или `.../staff` (для склада/бригадира/админа) в Chrome на Android.
2. Нажмите **Меню (⋮) → Установить приложение** — появится иконка на рабочем столе в полноэкранной тёмной теме `#090A0D` с быстрыми ярлыками «Новый заказ» и «Кабинет».

## Старт заказа на Android

`MishkaOrderHome.kt` содержит экран выбора для действующего маршрута
`ROUTE_CONFIGURATOR`. Используйте его в проекте Android после существующей
проверки доступа к маршруту. Экран принимает количество строк из общей
корзины и вызывает обработчики приложения.

| Действие на экране | Обработчик в Android |
| --- | --- |
| Найти материал | Открыть каталог с фокусом на поиске |
| Материалы | Открыть каталог с текущей корзиной |
| Готовые сборки | Открыть подбор сборки с параметрами объекта |
| Монтажные работы | Открыть список работ с текущими объёмами |
| Материалы + монтаж | Открыть заказ с быстрым переходом к материалам, сборкам и работам |
| Продолжить заказ | Открыть текущую корзину |

Используйте одну модель корзины для всех переходов. Назначенные монтажи
бригады по-прежнему открываются через `ROUTE_FOREMAN_JOBS`.
