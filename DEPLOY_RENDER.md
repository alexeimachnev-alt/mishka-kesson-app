# Деплой Telegram на Render

Репозиторий: https://github.com/alexeimachnev-alt/mishka-kesson-app  
**Render деплоит ветку `main`** (не локальную `cursor/native-ios-smtp-rest-api`).

## Схема

| Сервис | Где | Как обновлять |
|--------|-----|----------------|
| Telegram + Mini App | Render | `git push origin main` → Manual Deploy (или автодеплой) |
| Android API (РФ) | Timeweb | `./scripts/sync-to-timeweb.sh` |

## Render Dashboard

1. [dashboard.render.com](https://dashboard.render.com) → сервис **mishka-kesson-app**
2. **Settings → Build & Deploy**
   - Repository: `alexeimachnev-alt/mishka-kesson-app`
   - Branch: **main**
   - Start: `gunicorn` (как в `Dockerfile` или Native: `gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 120 app:app`)
3. **Environment** (уже должно быть на проде):
   - `TELEGRAM_BOT_TOKEN`
   - `RENDER_EXTERNAL_URL` — подставляется Render автоматически
   - `USE_WEBHOOK=true`
   - `ADMIN_CHAT_IDS` или `ADMIN_CHAT_ID`
   - Brevo / каталог — как раньше
4. После push в GitHub: **Manual Deploy → Deploy latest commit**

## С Mac: выкатить `main`

```bash
cd /Users/administrator/Projects/mishka-kesson-main   # worktree на main
git checkout main
git pull origin main
# правки, commit…
git push origin main
```

Либо из основной папки проекта после merge в `main`.

## Какой файл смотреть в GitHub

| Файл | Назначение |
|------|------------|
| **`templates/app.html`** | **Telegram Mini App** (смета, цены на экране) — главный |
| `app.html` в корне | Копия для удобства; должна совпадать с `templates/` |
| `static/js/app_bundle.js` | Не подключается к `/app`; синхронизирован для IDE |

Сборки УТ-435: `well_bundle_items.py`, `calc_well.py`, `constants.py` (`WAREHOUSE_BASELINE_REVISION`).

## Проверка

```bash
curl -s https://mishka-kesson-app.onrender.com/health | python3 -m json.tool
# telegram_active: true, storage_engine: sqlite_wal
```

Новый заказ с товарами в Telegram → кнопка **«Подтвердить заказ на складе (резерв)»** до чек-листа.

Старые сообщения с заказом **не** обновляются — нужен **новый** заказ.

## Кабинеты сотрудников по Telegram ID (`/staff`)

Чтобы выдать доступ к рабочему кабинету склада или бригадира, сотрудник отправляет боту команду `/myid`, а владелец прописывает его ID в **Render → Environment**:

| Переменная | Назначение | Пример значения |
|---|---|---|
| `ADMIN_CHAT_ID` | Главный владелец (администратор) | `551209811` |
| `ADMIN_TG_IDS` | Дополнительные владельцы с теми же правами (формат `ID:Имя,ID:Имя`) | `111111111:Владелец 2,222222222:Владелец 3` |
| `SECOND_ADMIN_CHAT_ID` / `THIRD_ADMIN_CHAT_ID` | Альтернативные переменные ID второго и третьего владельца; при явном задании дают роль admin | Числовые Telegram ID |
| `WAREHOUSE_TG_IDS` | Складские сотрудники (через запятую, можно с именем через `:`) | `840231919:Кладовщик 1,840231920:Кладовщик 2` |
| `FOREMAN_TG_IDS` | Бригадиры (через запятую, можно с именем через `:`) | `111222333:Иван,444555666:Сергей` |
| `MEDIA_STORAGE_BACKEND` | Хранилище фотоотчётов (`telegram` / `local` / `gdrive`) | `telegram` |

После сохранения переменных сотрудник открывает кабинет в Telegram через `/start` или `/staff` (либо в браузере по адресу `/staff`).
