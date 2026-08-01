#!/bin/sh
set -e

if [ ! -d "/app/Task3/index" ] || [ -z "$(ls -A /app/Task3/index 2>/dev/null)" ]; then
    echo "[entrypoint] Индекс не найден — строим индекс из Task2/knowledge_base..."
    python /app/Task3/build_index.py
fi

echo "[entrypoint] Запуск API на 0.0.0.0:8000..."
exec uvicorn api:app --host 0.0.0.0 --port 8000 --app-dir /app/Task4
