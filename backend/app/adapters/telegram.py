"""
Адаптер Telegram — вся работа с Telegram Bot API в одном месте.
Используется официальный HTTP Bot API (без сторонних SDK), чтобы не тянуть лишние зависимости.
Документация: https://core.telegram.org/bots/api
"""
import httpx

from ..config import settings

API_BASE = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"


async def set_webhook():
    url = f"{settings.PUBLIC_BASE_URL}/webhook/telegram/{settings.TELEGRAM_WEBHOOK_SECRET}"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(f"{API_BASE}/setWebhook", params={"url": url})
        return r.json()


async def send_text(chat_id: str, text: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{API_BASE}/sendMessage", json={"chat_id": chat_id, "text": text})
        r.raise_for_status()
        return r.json()


async def send_photo(chat_id: str, file_bytes: bytes, file_name: str, caption: str = "") -> dict:
    async with httpx.AsyncClient(timeout=60) as client:
        files = {"photo": (file_name, file_bytes, "image/jpeg")}
        data = {"chat_id": chat_id, "caption": caption}
        r = await client.post(f"{API_BASE}/sendPhoto", data=data, files=files)
        r.raise_for_status()
        return r.json()


async def send_document(chat_id: str, file_bytes: bytes, file_name: str, caption: str = "") -> dict:
    async with httpx.AsyncClient(timeout=60) as client:
        files = {"document": (file_name, file_bytes)}
        data = {"chat_id": chat_id, "caption": caption}
        r = await client.post(f"{API_BASE}/sendDocument", data=data, files=files)
        r.raise_for_status()
        return r.json()


async def download_telegram_file(file_id: str) -> tuple[bytes, str]:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(f"{API_BASE}/getFile", params={"file_id": file_id})
        r.raise_for_status()
        file_path = r.json()["result"]["file_path"]
        file_url = f"https://api.telegram.org/file/bot{settings.TELEGRAM_BOT_TOKEN}/{file_path}"
        file_resp = await client.get(file_url)
        file_resp.raise_for_status()
        return file_resp.content, file_path.split("/")[-1]


def parse_incoming_update(update: dict) -> dict | None:
    """
    Приводит апдейт Telegram к единому внутреннему формату:
    {channel, chat_id, user_name, msg_type, text, file_id, file_name}
    Возвращает None, если апдейт не содержит сообщения (например, это просто статус).
    """
    msg = update.get("message")
    if not msg:
        return None

    chat_id = str(msg["chat"]["id"])
    user_name = msg["chat"].get("username") or msg["chat"].get("first_name", "")

    if "text" in msg:
        return {"channel": "telegram", "chat_id": chat_id, "user_name": user_name,
                "msg_type": "text", "text": msg["text"], "file_id": None, "file_name": None}

    if "photo" in msg:
        largest = msg["photo"][-1]
        return {"channel": "telegram", "chat_id": chat_id, "user_name": user_name,
                "msg_type": "image", "text": msg.get("caption", ""),
                "file_id": largest["file_id"], "file_name": "photo.jpg"}

    if "document" in msg:
        doc = msg["document"]
        return {"channel": "telegram", "chat_id": chat_id, "user_name": user_name,
                "msg_type": "document", "text": msg.get("caption", ""),
                "file_id": doc["file_id"], "file_name": doc.get("file_name", "document")}

    return None
