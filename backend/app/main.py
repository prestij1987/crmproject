from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import Base, engine
from .routers import webhook_telegram, webhook_max, api_send, api_conversations
from .adapters import telegram, max as max_adapter

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CRM Messenger Connector",
    description="Универсальный модуль интеграции CRM с Telegram и MAX",
    version="1.0.0",
)

# Разрешаем встраивание виджета (JS) с доменов CRM. В проде замените "*" на конкретные домены.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/files", StaticFiles(directory=settings.FILES_DIR), name="files")

app.include_router(webhook_telegram.router, tags=["webhooks"])
app.include_router(webhook_max.router, tags=["webhooks"])
app.include_router(api_send.router, tags=["api"])
app.include_router(api_conversations.router, tags=["api"])


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/setup/register-webhooks")
async def register_webhooks():
    """
    Разовый вызов после деплоя: регистрирует webhook-адреса модуля
    в Telegram и в MAX, чтобы входящие сообщения начали приходить.
    """
    result = {}
    if settings.TELEGRAM_BOT_TOKEN:
        result["telegram"] = await telegram.set_webhook()
    if settings.MAX_BOT_TOKEN:
        result["max"] = await max_adapter.set_webhook()
    return result
