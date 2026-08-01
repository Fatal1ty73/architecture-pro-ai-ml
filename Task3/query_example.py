"""
Пример запроса к построенному индексу — проверка качества поиска.

Запуск: python query_example.py
"""
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from build_index import INDEX_DIR, COLLECTION_NAME, EMBEDDING_MODEL

SAMPLE_QUERIES = [
    "Кто обучал Ренну Кест?",
    "Что такое станция Эшкрон и кто ей командовал?",
    "Какая планета является родиной вида дроммелей?",
]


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


def main():
    vectorstore = load_vectorstore()
    for query in SAMPLE_QUERIES:
        print(f"\n=== Запрос: {query} ===")
        results = vectorstore.similarity_search_with_relevance_scores(query, k=2)
        for doc, score in results:
            print(f"  score={score:.3f} | source={doc.metadata['source']} | title={doc.metadata['title']} | category={doc.metadata['category']}")
            print(f"  фрагмент: {doc.page_content[:160]}...")


if __name__ == "__main__":
    main()
