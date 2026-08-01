"""CLI-интерфейс к RAG-боту (Задание 4). Интерфейс вторичен по сравнению с
корректностью цепочки RAG — поэтому здесь простой REPL, а не полноценный UI."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from rag_bot.pipeline import RAGPipeline


def main():
    print("RAG-бот QuantumForge Software (база: «Аврелианский Простор»)")
    print("Введите вопрос, 'exit' — выход.\n")

    pipeline = RAGPipeline()
    while True:
        try:
            question = input("Вы: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not question:
            continue
        if question.lower() in ("exit", "quit", "выход"):
            break

        result = pipeline.answer(question)
        print(f"\nБот: {result['answer']}")
        if result["sources"]:
            print(f"Источники: {', '.join(result['sources'])}")
        print()


if __name__ == "__main__":
    main()
