# Задание 6. Автоматическое обновление базы знаний

## Источник данных

`Task6/incoming_docs/` — локальная папка, симулирующая поток новых документов
корпоративной базы знаний (в реальном продакшне на этом месте был бы S3-бакет,
Git-репозиторий wiki-экспорта или Confluence API — интерфейс скрипта
("папка с новыми/изменёнными файлами") не меняется от источника). «Подхват»
новых файлов — обычное сканирование каталога при каждом запуске задачи.

Для демонстрации в папку добавлены два новых документа вселенной «Аврелианский
Простор» (`varnis-kel.md`, `ashen-truce.md`) — они не входили в исходные 36
документов Task2 и появились "позже", как новые страницы вики.

## Логика `update_index.py`

1. Считает `sha256` каждого файла в `incoming_docs/`.
2. Сравнивает с `manifest.json` (хранится в `Task3/index/`, в той же
   persistent-директории, что и сам индекс — важно для Kubernetes, где это один PVC).
3. Для нового файла — чанкинг + эмбеддинги + добавление в коллекцию ChromaDB.
   Для изменившегося — сначала удаляются старые чанки этого файла (`vectorstore.delete`
   по метаданным `source`), затем добавляются новые. Неизменившиеся файлы пропускаются.
4. Пишет лог в двух форматах: `logs/update.log` (человекочитаемый, формат из
   задания: `index updated at <date>, N files added, 0 errors`) и
   `logs/update.jsonl` (структурированный — время начала/окончания, число файлов,
   число чанков, итоговый размер индекса, ошибки).

## Проверка (реальный прогон, не смоделировано)

```
$ python update_index.py
index updated at 2026-07-30, 2 files added, 0 errors
{
  "started_at": "2026-07-30T12:26:44...",
  "elapsed_sec": 6.01,
  "files_scanned": 2,
  "files_added": 2,
  "chunks_added": 2,
  "index_size_chunks": 40,
  "errors": []
}
```

Повторный запуск (идемпотентность):

```
$ python update_index.py
index updated at 2026-07-30, 0 files added, 0 errors
```

Бот (Task4) сразу же отвечает на вопросы про новые сущности:

```
Q: Кто такой Варнис Кел?
A: Варнис Кел — новобранец Вольного Союза Систем... (источник: varnis-kel.md)

Q: Что такое Пепельное перемирие?
A: Пепельное перемирие — соглашение о временном прекращении огня... (источник: ashen-truce.md)
```

## Периодический запуск: Kubernetes CronJob

Задеплоено в реальный локальный кластер (`minikube`), не только как манифест
"на бумаге":

- **Расписание:** `0 6 * * *` — каждый день в 06:00.
- **Как запускается:** `kubectl apply -f Task6/k8s/` создаёт `CronJob`
  `rag-index-updater`; Kubernetes сам создаёт `Job` → `Pod` по расписанию.
  `concurrencyPolicy: Forbid` не даёт двум циклам обновления пересекаться.
- **При ошибке:** `backoffLimit: 2` — под перезапускается до двух раз,
  `restartPolicy: OnFailure`; если все попытки провалились, Job помечается
  `Failed` — видно в `kubectl get jobs` и `kubectl logs job/<name>`.
- **Персистентность:** `chroma-index-pvc` хранит `Task3/index/` (включая
  `manifest.json`) между запусками; `hf-cache-pvc` хранит веса моделей, чтобы
  Job не скачивал их заново при каждом запуске.

Ручной запуск вне расписания (использовался для демонстрации в этом задании):

```bash
kubectl apply -f Task6/k8s/
kubectl create job --from=cronjob/rag-index-updater manual-verification-run
kubectl logs job/manual-verification-run -f
```

Подробный лог реального запуска в кластере — `Task6/k8s/manual-run.log`.

## Диаграмма архитектуры

`Task6/diagram.puml` (PlantUML) → `Task6/Task6_index_update_architecture.png`.
Показывает: источник → под CronJob'а → чанкинг → эмбеддинги → индекс,
где хранятся логи и как под общается с PVC ChromaDB/HF-кеша, и что тот же
индекс читает уже работающий RAG-бот.
![Task6_index_update_architecture.png](Task6_index_update_architecture.png)
## Как воспроизвести локально

```bash
cd Task6
python update_index.py
```
