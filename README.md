# RAG-бот для QuantumForge Software

Проектная работа: RAG-бот на локальном стеке (Qwen3-4B-Instruct-2507 +
Qwen3-Embedding-0.6B + ChromaDB) поверх синтетической базы знаний, с
few-shot/Chain-of-Thought промптингом, защитой от prompt injection,
автообновлением индекса через Kubernetes CronJob и аналитикой покрытия базы.

Краткая сводка ключевых решений по каждому направлению работы —
`Project_template.md`.

## Структура

| Директория | Задание |
|---|---|
| `Task1/` | Исследование моделей и инфраструктуры |
| `Task2/` | Синтетическая база знаний «Аврелианский Простор» |
| `Task3/` | Векторный индекс (ChromaDB) |
| `Task4/` | RAG-бот (few-shot + CoT), CLI/Telegram/API |
| `Task5/` | Защита от prompt injection |
| `Task6/` | Автообновление индекса + Kubernetes CronJob |
| `Task7/` | Аналитика покрытия базы знаний |
| `screenshots/` | Скриншоты работы бота (успешные ответы и честные отказы) |

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1. Собрать базу знаний (уже сгенерирована, но воспроизводима)
python Task2/generate_kb.py

# 2. Построить индекс
python Task3/build_index.py

# 3. (опционально) применить инкрементальное обновление
python Task6/update_index.py

# 4. Запустить бота
cd Task4 && python cli.py
```

## Docker

```bash
docker compose up --build
# бот доступен на http://localhost:8000, эндпоинт POST /ask
```

## Kubernetes (автообновление индекса)

```bash
kubectl apply -f Task6/k8s/
kubectl create job --from=cronjob/rag-index-updater manual-run
kubectl logs job/manual-run -f
```
