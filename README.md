# DimaTech Payments API

Тестовое задание DimaTech — async REST API для управления пользователями, счетами и платежами.

## Стек

- **Python 3.11+**
- **FastAPI** (асинхронный, рекомендованный ТЗ Sanic заменён на FastAPI — это разрешено условием «допускается альтернативный веб-фреймворк»; концепции async / dependency injection / OpenAPI идентичны)
- **SQLAlchemy 2.0** (async, с `asyncpg`)
- **PostgreSQL 16**
- **Alembic** — миграции (включая seed-данные)
- **Pydantic 2** — валидация
- **bcrypt + PyJWT** — аутентификация
- **Docker Compose**

## Структура

```
.
├── app/
│   ├── api/          # роуты FastAPI (auth, user, admin, webhook) + dependencies
│   ├── core/         # config, БД, security
│   ├── models/       # SQLAlchemy-модели
│   ├── schemas/      # Pydantic-схемы
│   ├── services/     # бизнес-логика
│   └── main.py       # app factory
├── alembic/          # миграции с тестовыми данными
├── tests/            # pytest
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh     # ждёт БД → миграции → uvicorn
├── requirements.txt
├── .env.example
└── README.md
```

## Запуск через Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

После запуска:
- API: <http://localhost:8000>
- OpenAPI (Swagger UI): <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- Health: <http://localhost:8000/healthz>

`docker compose up` поднимает PostgreSQL и приложение, дожидается готовности БД,
применяет миграции (вместе с seed-данными — тестовым пользователем и админом),
запускает uvicorn.

## Запуск без Docker

Требуется Python 3.11+ и доступный PostgreSQL.

```bash
# 1. Виртуальное окружение
python3 -m venv .venv
source .venv/bin/activate

# 2. Зависимости
pip install -r requirements.txt
# для тестов
pip install -r requirements-dev.txt

# 3. Конфиг
cp .env.example .env
# отредактируйте POSTGRES_HOST=localhost (или нужный)

# 4. Миграции (создание таблиц + тестовые данные)
alembic upgrade head

# 5. Запуск
uvicorn app.main:app --reload
```

## Тестовые учётные данные

Создаются миграцией `001_initial` из значений в `.env`:

| Роль       | Email                  | Пароль          |
| ---------- | ---------------------- | --------------- |
| Пользователь | `user@example.com`   | `user_password` |
| Администратор | `admin@example.com` | `admin_password` |

Пользователю автоматически создаётся счёт `id=1` с балансом `0.00`.

## API

Полная документация и интерактивная отладка — на `/docs`.

### Auth

```
POST /api/auth/login
{ "email": "user@example.com", "password": "user_password" }
→ { "access_token": "<jwt>", "token_type": "bearer" }
```

Эндпоинт общий для пользователя и админа — роль зашита в JWT (`is_admin`).
Защищённые ручки требуют `Authorization: Bearer <jwt>`.

### Пользователь

```
GET /api/users/me                  — {id, email, full_name}
GET /api/users/me/accounts         — список моих счетов
GET /api/users/me/payments         — список моих платежей
```

### Администратор

```
GET    /api/admin/me               — {id, email, full_name}
GET    /api/admin/users            — список пользователей + счета
POST   /api/admin/users            — создать пользователя
PATCH  /api/admin/users/{id}       — обновить пользователя (email/full_name/password)
DELETE /api/admin/users/{id}       — удалить пользователя
```

### Webhook платёжной системы

```
POST /api/webhook/payment
{
  "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
  "user_id": 1,
  "account_id": 1,
  "amount": 100,
  "signature": "7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"
}
```

Что делает обработчик:

1. **Проверяет подпись** — SHA256 от конкатенации значений в алфавитном порядке ключей с `secret_key` из конфига:
   `SHA256(account_id + amount + transaction_id + user_id + secret_key)`.
2. **Проверяет пользователя** — должен существовать.
3. **Проверяет идемпотентность** — если транзакция с таким `transaction_id` уже была, повторного зачисления не происходит.
4. **Создаёт счёт**, если его ещё нет у этого пользователя (с указанным `account_id`).
5. **Сохраняет транзакцию** и **зачисляет сумму** на счёт.

### Пример: получить токен и дёрнуть `/me`

```bash
# 1. Логин
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"user_password"}' \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# 2. /me
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/users/me
```

### Пример: webhook (с правильной подписью из ТЗ)

```bash
curl -X POST http://localhost:8000/api/webhook/payment \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
    "user_id": 1,
    "account_id": 1,
    "amount": 100,
    "signature": "7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"
  }'
```

Повторный вызов с тем же `transaction_id` вернёт `200`, но баланс **не увеличится** — так работает идемпотентность.

## Тесты

```bash
pip install -r requirements-dev.txt
pytest -v
```

Тесты используют SQLite in-memory, поэтому Postgres для них не нужен.

## Заметки по реализации

- **Sanic vs FastAPI.** ТЗ явно разрешает альтернативу. FastAPI взят как более популярный async-фреймворк с встроенной OpenAPI-документацией; миграция на Sanic при необходимости — это перенос роутов, бизнес-логика остаётся.
- **Один эндпоинт логина** вместо двух (отдельных для user и admin). Роль зашита в JWT-payload (`is_admin`). Защищает от дублирования кода и упрощает фронт. При необходимости легко разделить.
- **Подпись webhook'а** проверяется через `hmac.compare_digest` — защита от timing-атак.
- **Идемпотентность** транзакций обеспечивается **уникальным индексом** на `payments.transaction_id` + предварительная проверка перед записью.
- **Создание счёта внутри webhook'а** делается с явным `account_id` из payload'а — это нужно потому что ТЗ требует обработать вебхук с *произвольным* `account_id`, которого ещё нет в системе.
- **`cascade="all, delete-orphan"`** на связях User → Account/Payment — удаление пользователя чистит за собой данные.
