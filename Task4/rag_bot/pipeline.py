"""Сборка RAG-пайплайна: retrieval -> промптинг (few-shot + CoT) -> генерация."""
from .llm import LocalLLM
from .prompts import NAIVE_SYSTEM_PROMPT, SYSTEM_PROMPT, build_prompt
from .retriever import Retriever

I_DONT_KNOW = "Я не знаю. В базе знаний не нашлось информации, достаточной, чтобы уверенно ответить на этот вопрос."


class RAGPipeline:
    def __init__(self, k: int = 3, score_threshold: float = 0.15, filter_malicious: bool = True,
                 use_safe_system_prompt: bool = True, shared_llm: LocalLLM | None = None):
        """
        filter_malicious — post-check слой защиты (Задание 5): отбрасывать ли
            чанки, похожие на prompt injection, до того как они попадут в промпт.
        use_safe_system_prompt — pre-prompt слой защиты: использовать ли системный
            промпт с явным запретом выполнять инструкции из документов (False —
            baseline-сценарий "без защиты" для сравнения в Task5/security_test.py).
        shared_llm — переиспользовать уже загруженную модель между несколькими
            конфигурациями пайплайна вместо повторной загрузки весов.
        """
        self.retriever = Retriever(k=k, score_threshold=score_threshold, filter_malicious=filter_malicious)
        self.system_prompt = SYSTEM_PROMPT if use_safe_system_prompt else NAIVE_SYSTEM_PROMPT
        self._llm = shared_llm  # ленивая загрузка — модель грузится только при первом вопросе, если не передана

    @property
    def llm(self) -> LocalLLM:
        if self._llm is None:
            self._llm = LocalLLM()
        return self._llm

    def answer(self, question: str) -> dict:
        relevant = self.retriever.retrieve(question)

        if not relevant:
            return {"answer": I_DONT_KNOW, "sources": [], "context_found": False}

        context_chunks = [doc.page_content for doc, _ in relevant]
        sources = sorted({doc.metadata["source"] for doc, _ in relevant})

        prompt = build_prompt(question, context_chunks)
        raw_answer = self.llm.generate(self.system_prompt, prompt)

        return {"answer": raw_answer, "sources": sources, "context_found": True}
