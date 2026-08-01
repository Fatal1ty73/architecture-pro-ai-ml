"""
Минимальный HTTP-эндпоинт к RAG-боту — для тестирования через Postman/curl
и для запуска в Docker (docker-compose поднимает бот+ChromaDB одним образом).
"""
from fastapi import FastAPI
from pydantic import BaseModel

from rag_bot.pipeline import RAGPipeline

app = FastAPI(title="QuantumForge RAG Bot")
pipeline: RAGPipeline | None = None


class Question(BaseModel):
    question: str


@app.on_event("startup")
def load_pipeline() -> None:
    global pipeline
    pipeline = RAGPipeline()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(payload: Question):
    result = pipeline.answer(payload.question)
    return result
