#!/bin/sh
set -e

echo "[entrypoint] applying migrations…"
alembic upgrade head

echo "[entrypoint] starting uvicorn…"
exec uvicorn app.main:app --host "${APP_HOST:-0.0.0.0}" --port "${APP_PORT:-8000}"
