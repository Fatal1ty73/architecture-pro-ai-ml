"""
Telegram-интерфейс к RAG-боту (Задание 4).

Интерфейс вторичен — рабочей и проверяемой частью является цепочка RAG (см.
rag_bot/). Этот модуль подключает её к Telegram Bot API через long polling.
Для запуска нужен реальный токен бота:

    export TELEGRAM_BOT_TOKEN="<токен от @BotFather>"
    python telegram_bot.py

Без переменной окружения модуль не запускается — для демонстрации без Telegram используйте
cli.py.
"""
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from rag_bot.pipeline import RAGPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

pipeline: RAGPipeline | None = None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Привет! Я корпоративный RAG-бот QuantumForge Software (тестовая база "
        "«Аврелианский Простор»). Задайте вопрос по базе знаний."
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global pipeline
    if pipeline is None:
        pipeline = RAGPipeline()

    result = pipeline.answer(update.message.text)
    reply = result["answer"]
    if result["sources"]:
        reply += f"\n\nИсточники: {', '.join(result['sources'])}"
    await update.message.reply_text(reply)


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN не установлен. Получите токен у @BotFather и "
            "экспортируйте переменную окружения, либо используйте cli.py для "
            "демонстрации без Telegram."
        )

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Запуск Telegram-бота (long polling)...")
    app.run_polling()


if __name__ == "__main__":
    main()
