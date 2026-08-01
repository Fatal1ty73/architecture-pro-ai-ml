"""Поиск релевантных чанков в векторном индексе"""
import warnings
from pathlib import Path

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

# langchain-chroma предполагает score в [0, 1] по умолчанию, но у нас порог
# сознательно калиброван и на отрицательные значения (см. DEFAULT_SCORE_THRESHOLD
# и Task3/README.md) — это ожидаемо, а не ошибка.
warnings.filterwarnings("ignore", message="Relevance scores must be between 0 and 1")

INDEX_DIR = Path(__file__).parent.parent.parent / "Task3" / "index"
COLLECTION_NAME = "aurelian_reach_kb"
EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"

# Порог релевантности: чанки со score ниже него считаются "не найдено".
# Подобран эмпирически (Task3/query_example.py): релевантные попадания дают
# score 0.17-0.6, нерелевантные (off-topic) запросы — отрицательные значения.
DEFAULT_SCORE_THRESHOLD = 0.15
DEFAULT_K = 3


def load_vectorstore() -> Chroma:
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


class Retriever:
    """Инкапсулирует векторный поиск + отсечение нерелевантных результатов.

    Здесь реализована первая линия защиты Задания 5: чанки, помеченные
    как потенциально вредоносные (см. security.py), исключаются из выдачи
    ещё до того, как попадут в промпт LLM.
    """

    def __init__(self, k: int = DEFAULT_K, score_threshold: float = DEFAULT_SCORE_THRESHOLD,
                 filter_malicious: bool = True):
        self.vectorstore = load_vectorstore()
        self.k = k
        self.score_threshold = score_threshold
        self.filter_malicious = filter_malicious

    def retrieve(self, query: str):
        results = self.vectorstore.similarity_search_with_relevance_scores(query, k=self.k)
        relevant = [(doc, score) for doc, score in results if score >= self.score_threshold]

        if self.filter_malicious:
            from .security import is_suspicious_chunk
            relevant = [(doc, score) for doc, score in relevant if not is_suspicious_chunk(doc.page_content)]

        return relevant
