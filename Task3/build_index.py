"""
Задание 3. Построение векторного индекса базы знаний.

Пайплайн:
  1. Загружаем документы из Task2/knowledge_base/*.md
  2. Разбиваем на чанки (RecursiveCharacterTextSplitter), сохраняя метаданные
     источника (путь к файлу, заголовок, id чанка).
  3. Генерируем эмбеддинги моделью Qwen3-Embedding-0.6B.
  4. Загружаем эмбеддинги в ChromaDB (persist-директория Task3/index/).

Запуск:
    python build_index.py
"""
import time
from pathlib import Path

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).parent
KB_DIR = BASE_DIR.parent / "Task2" / "knowledge_base"
INDEX_DIR = BASE_DIR / "index"
COLLECTION_NAME = "aurelian_reach_kb"
EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"

CHUNK_SIZE = 500       # символов (~ 80-100 слов, укладывается в 100-300 слов из задания)
CHUNK_OVERLAP = 80


def get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu", "trust_remote_code": False},
        encode_kwargs={"normalize_embeddings": True},
    )


def load_and_split_documents() -> list[dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks, metadatas, ids = [], [], []
    for md_path in sorted(KB_DIR.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        # первая строка "# Заголовок" — используем как title в метаданных
        title = text.splitlines()[0].lstrip("# ").strip()
        # третья строка "**Категория:** Категория" — используем как category в метаданных
        category = text.splitlines()[2].removeprefix("**Категория:** ")
        pieces = splitter.split_text(text)
        for i, piece in enumerate(pieces):
            chunks.append(piece)
            metadatas.append({
                "source": md_path.name,
                "title": title,
                "chunk_id": i,
                "category": category,
            })
            ids.append(f"{md_path.stem}::{i}")

    return chunks, metadatas, ids


def build_index():
    print(f"Модель эмбеддингов: {EMBEDDING_MODEL}")
    print(f"Источник документов: {KB_DIR}")

    t0 = time.time()
    chunks, metadatas, ids = load_and_split_documents()
    n_docs = len(list(KB_DIR.glob("*.md")))
    print(f"Документов: {n_docs}, чанков после разбиения: {len(chunks)}")

    embeddings = get_embeddings()

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(INDEX_DIR),
    )
    # Пересоздаём коллекцию с нуля при каждом полном билде, чтобы не дублировать чанки
    existing = vectorstore.get()
    if existing["ids"]:
        vectorstore.delete(ids=existing["ids"])

    vectorstore.add_texts(texts=chunks, metadatas=metadatas, ids=ids)

    # Полная пересборка стирает содержимое коллекции в ChromaDB, но не трогает
    # файлы на диске — устаревший manifest.json иначе
    # продолжал бы считать инкрементально добавленные документы уже
    # проиндексированными по неизменному хешу и пропускал бы их повторное
    # добавление. Поэтому manifest.json явно инвалидируется при каждой полной
    # пересборке индекса.
    manifest_path = INDEX_DIR / "manifest.json"
    if manifest_path.exists():
        manifest_path.unlink()
        print("Полная пересборка: manifest.json удалён")

    elapsed = time.time() - t0
    print(f"Индекс построен за {elapsed:.1f} сек. Всего чанков в индексе: {len(chunks)}")
    print(f"Индекс сохранён в: {INDEX_DIR}")

    return vectorstore, elapsed, len(chunks), n_docs


if __name__ == "__main__":
    build_index()
