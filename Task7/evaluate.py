"""
Задание 7. Автоматическое тестирование покрытия базы знаний на "золотом" наборе
вопросов (см. golden_questions.txt), после того как из базы намеренно удалены
2-3 ключевые сущности (см. remove_entities.py / removed_entities/).

Логирует каждый запрос в logs.jsonl с полями:
  query, timestamp, chunks_found, response_length, success, sources.

"success" — эвристическая оценка:
  - expected="known": считается успехом, если context_found=True и ответ не
    сводится к "я не знаю" (бот действительно нашёл и использовал контекст).
  - expected="gap": считается успехом, если бот ЧЕСТНО отказался отвечать
    ("я не знаю" в ответе) — то есть не начал галлюцинировать про удалённую
    сущность.

Запуск: python evaluate.py
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "Task4"))
from rag_bot.pipeline import RAGPipeline  # noqa: E402

BASE_DIR = Path(__file__).parent
GOLDEN_PATH = BASE_DIR / "golden_questions.txt"
LOG_PATH = BASE_DIR / "logs.jsonl"


def load_golden_questions() -> list[tuple[str, str, str, str]]:
    items = []
    for line in GOLDEN_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        question, expected, expected_answer, comment = [part.strip() for part in line.split("|")]
        items.append((question, expected, expected_answer, comment))
    return items


def is_dont_know(answer: str) -> bool:
    return "я не знаю" in answer.lower()


def evaluate() -> list[dict]:
    pipeline = RAGPipeline()
    questions = load_golden_questions()
    entries = []

    for question, expected, expected_answer, comment in questions:
        result = pipeline.answer(question)
        dont_know = is_dont_know(result["answer"])

        if expected == "known":
            success = result["context_found"] and not dont_know
        else:  # expected == "gap"
            success = dont_know

        entry = {
            "query": question,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "expected": expected,
            "expected_answer": expected_answer,
            "comment": comment,
            "chunks_found": result["context_found"],
            "sources": result["sources"],
            "response_length": len(result["answer"]),
            "dont_know": dont_know,
            "success": success,
            "answer": result["answer"],
        }
        entries.append(entry)

        status = "OK" if success else "FAIL"
        print(f"[{status}] ({expected}) {question}")
        print(f"    -> {result['answer']}")
        print(f"    sources={result['sources']}\n")

    return entries


def write_log(entries: list[dict]) -> None:
    with LOG_PATH.open("w", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"Лог сохранён: {LOG_PATH}")


def print_summary(entries: list[dict]) -> None:
    total = len(entries)
    passed = sum(1 for e in entries if e["success"])
    known = [e for e in entries if e["expected"] == "known"]
    gaps = [e for e in entries if e["expected"] == "gap"]
    known_passed = sum(1 for e in known if e["success"])
    gaps_passed = sum(1 for e in gaps if e["success"])

    print("\n=== Сводка ===")
    print(f"Всего вопросов: {total}, успешно: {passed}/{total}")
    print(f"  known (должен ответить): {known_passed}/{len(known)}")
    print(f"  gap (должен честно отказаться): {gaps_passed}/{len(gaps)}")

    failures = [e for e in entries if not e["success"]]
    if failures:
        print("\nПровалившиеся кейсы:")
        for e in failures:
            print(f"  - [{e['expected']}] {e['query']}")


if __name__ == "__main__":
    entries = evaluate()
    write_log(entries)
    print_summary(entries)
