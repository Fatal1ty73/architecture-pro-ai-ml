"""
Задание 6. Автоматическое обновление векторного индекса.

Источник данных: локальная папка Task6/incoming_docs/ — симулирует поток новых
документов корпоративной базы знаний (в реальном проде на этом месте мог бы
быть S3-бакет, Git-репозиторий или Confluence-экспорт; для скрипта важен только
интерфейс "папка с файлами", остальное — вопрос конфигурации источника).

Логика:
  1. Сканируем incoming_docs/*.md, считаем sha256 каждого файла.
  2. Сравниваем с manifest.json (хранится в Task3/index/ вместе с самим индексом,
     чтобы жить в одном persistent volume при деплое в Kubernetes).
  3. Для новых или изменившихся файлов: если файл уже был проиндексирован ранее —
     удаляем его старые чанки; разбиваем на чанки, генерируем эмбеддинги,
     добавляем в ту же коллекцию ChromaDB, которой пользуется бот (Task4).
  4. Логируем: время начала/окончания, число обработанных файлов, итоговый
     размер индекса, ошибки — в Task6/logs/update.log (человекочитаемо) и
     Task6/logs/update.jsonl (структурировано).

Запуск: python update_index.py
"""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "Task3"))
from build_index import CHUNK_OVERLAP, CHUNK_SIZE, COLLECTION_NAME, EMBEDDING_MODEL, INDEX_DIR  # noqa: E402

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).parent
SOURCE_DIR = BASE_DIR / "incoming_docs"
MANIFEST_PATH = INDEX_DIR / "manifest.json"
LOG_DIR = BASE_DIR / "logs"
LOG_TXT = LOG_DIR / "update.log"
LOG_JSONL = LOG_DIR / "update.jsonl"


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {}


def save_manifest(manifest: dict) -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def get_vectorstore() -> Chroma:
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(INDEX_DIR),
    )


def chunk_file(path: Path) -> tuple[list[str], list[dict], list[str]]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    text = path.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ").strip()
    category = text.splitlines()[2].removeprefix("**Категория:** ")
    pieces = splitter.split_text(text)

    texts, metadatas, ids = [], [], []
    for i, piece in enumerate(pieces):
        texts.append(piece)
        metadatas.append({"source": path.name, "title": title, "chunk_id": i, "category": category })
        ids.append(f"{path.stem}::{i}")
    return texts, metadatas, ids


def delete_existing_chunks(vectorstore: Chroma, filename: str) -> int:
    existing = vectorstore.get(where={"source": filename})
    ids = existing.get("ids", [])
    if ids:
        vectorstore.delete(ids=ids)
    return len(ids)


def run_update() -> dict:
    start = datetime.now(timezone.utc)
    t0 = time.time()
    errors = []
    files_added, files_updated, chunks_added = 0, 0, 0

    manifest = load_manifest()
    vectorstore = get_vectorstore()

    source_files = sorted(SOURCE_DIR.glob("*.md"))
    for path in source_files:
        try:
            file_hash = sha256_of(path)
            previous_hash = manifest.get(path.name)

            if previous_hash == file_hash:
                continue  # файл не менялся с прошлого запуска

            if previous_hash is not None:
                removed = delete_existing_chunks(vectorstore, path.name)
                files_updated += 1
            else:
                removed = 0
                files_added += 1

            texts, metadatas, ids = chunk_file(path)
            vectorstore.add_texts(texts=texts, metadatas=metadatas, ids=ids)
            chunks_added += len(texts)
            manifest[path.name] = file_hash

        except Exception as exc:  # noqa: BLE001 — логируем и продолжаем со следующим файлом
            errors.append({"file": path.name, "error": str(exc)})

    save_manifest(manifest)
    elapsed = time.time() - t0
    total_chunks = len(vectorstore.get()["ids"])

    result = {
        "started_at": start.isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_sec": round(elapsed, 2),
        "files_scanned": len(source_files),
        "files_added": files_added,
        "files_updated": files_updated,
        "chunks_added": chunks_added,
        "index_size_chunks": total_chunks,
        "errors": errors,
    }
    write_logs(result)
    return result


def write_logs(result: dict) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    date_str = result["finished_at"][:10]
    n_files = result["files_added"] + result["files_updated"]
    n_errors = len(result["errors"])
    line = f"index updated at {date_str}, {n_files} files added, {n_errors} errors"

    with LOG_TXT.open("a", encoding="utf-8") as f:
        f.write(line + "\n")

    with LOG_JSONL.open("a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")

    print(line)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_update()
