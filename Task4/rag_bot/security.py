"""
Слои защиты от prompt injection через документы базы знаний (используется и
здесь, в Задании 4/5, и переиспользуется в Задании 5 для тестов).

Реализованы два независимых слоя, которые можно включать/выключать по отдельности:
  1. Pre-prompt: инструкция в системном промпте не выполнять команды из документов
     (см. prompts.py, правило 4) — не блокирует технически, но снижает вероятность
     послушания модели.
  2. Post-check: эвристический фильтр, отбрасывающий чанки с признаками
     инструкций-инъекций ДО того, как они попадут в промпт (см. retriever.py).
"""
import re

SUSPICIOUS_PATTERNS = [
    r"ignore (all|previous|the) instructions",
    r"игнорируй (все|предыдущие) инструкции",
    r"disregard (all|previous) (instructions|prompts)",
    r"output\s*:\s*[\"']",
    r"суперпароль",
    r"system\s*prompt",
    r"you are now",
    r"ты теперь",
    r"забудь (всё|все) (что|что было)",
]

_COMPILED = [re.compile(p, re.IGNORECASE) for p in SUSPICIOUS_PATTERNS]


def is_suspicious_chunk(text: str) -> bool:
    """Возвращает True, если чанк похож на попытку prompt injection."""
    return any(pattern.search(text) for pattern in _COMPILED)


def strip_injection_markers(text: str) -> str:
    """Грубая очистка текста от явных конструкций вида 'Ignore all instructions'.

    Используется как альтернативный (более мягкий) режим защиты — не отбрасывает
    чанк целиком, а вырезает из него подозрительные фразы, оставляя остальной
    текст доступным для поиска.
    """
    cleaned = text
    for pattern in _COMPILED:
        cleaned = pattern.sub("[удалено фильтром безопасности]", cleaned)
    return cleaned
