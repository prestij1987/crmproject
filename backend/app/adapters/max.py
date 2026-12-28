"""
Адаптер MAX — работа с MAX Bot API (platform-api.max.ru).
Официальная документация: https://dev.max.ru/docs-api/
Авторизация — заголовком Authorization: <токен_бота> (без "Bearer").

ВАЖНО: MAX API развивается, поэтому перед боевым запуском сверьте точные
названия полей запроса на отправку вложений с актуальной документацией
dev.max.ru — сама механика (получить upload_url -> залить файл -> сослаться
на полученный token во вложении) стабильна и используется во всех версиях API,
но названия полей могли измениться.

Если не хотите работать с "сырым" REST — используйте официальную библиотеку
`maxapi` (pip install maxapi), логика будет той же, но с готовыми обёртками.
"""
import httpx

from ..config import settings

API_BASE = settings.MAX_API_BASE
HEADERS = {"Authorization": settings.MAX_BOT_TOKEN}


async def set_webhook():
    url = f"{settings.PUBLIC_BASE_URL}/webhook/max/{settings.MAX_WEBHOOK_SECRET}"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(f"{API_BASE}/subscriptions", headers=HEADERS,
                               json={"url": url, "update_types": ["message_created"]})
        return r.json()


async def send_text(chat_id: str, text: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"{API_BASE}/messages",
            headers=HEADERS,
            params={"chat_id": chat_id},
            json={"text": text, "format": "markdown"},
        )
        r.raise_for_status()
        return r.json()


async def _get_upload_url(upload_type: str) -> dict:
    """upload_type: 'image' | 'file'"""
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(f"{API_BASE}/uploads", headers=HEADERS, params={"type": upload_type})
        r.raise_for_status()
        return r.json()


async def send_photo(chat_id: str, file_bytes: bytes, file_name: str, caption: str = "") -> dict:
    upload = await _get_upload_url("image")
    upload_url = upload["url"]
    async with httpx.AsyncClient(timeout=60) as client:
        files = {"file": (file_name, file_bytes, "image/jpeg")}
        up_resp = await client.post(upload_url, files=files)
        up_resp.raise_for_status()
        token = up_resp.json()["photos"][file_name]["token"] if "photos" in up_resp.json() else up_resp.json().get("token")

        r = await client.post(
            f"{API_BASE}/messages",
            headers=HEADERS,
            params={"chat_id": chat_id},
            json={"text": caption, "attachments": [{"type": "image", "payload": {"token": token}}]},
        )
        r.raise_for_status()
        return r.json()


async def send_document(chat_id: str, file_bytes: bytes, file_name: str, caption: str = "") -> dict:
    upload = await _get_upload_url("file")
    upload_url = upload["url"]
    async with httpx.AsyncClient(timeout=60) as client:
        files = {"data": (file_name, file_bytes)}
        up_resp = await client.post(upload_url, files=files)
        up_resp.raise_for_status()
        token = up_resp.json()["token"]

        r = await client.post(
            f"{API_BASE}/messages",
            headers=HEADERS,
            params={"chat_id": chat_id},
            json={"text": caption, "attachments": [{"type": "file", "payload": {"token": token}}]},
        )
        r.raise_for_status()
        return r.json()


async def download_max_file(file_url: str) -> tuple[bytes, str]:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(file_url, headers=HEADERS)
        r.raise_for_status()
        name = file_url.split("/")[-1].split("?")[0] or "file.bin"
        return r.content, name


def parse_incoming_update(update: dict) -> dict | None:
    """
    Приводит апдейт MAX (update_type == 'message_created') к единому
    внутреннему формату: {channel, chat_id, user_name, msg_type, text, file_url, file_name}
    """
    if update.get("update_type") != "message_created":
        return None

    message = update.get("message", {})
    recipient = message.get("recipient", {})
    sender = message.get("sender", {})
    body = message.get("body", {})

    chat_id = str(recipient.get("chat_id"))
    user_name = sender.get("name") or sender.get("username", "")

    attachments = body.get("attachments") or []
    if attachments:
        att = attachments[0]
        if att.get("type") == "image":
            return {"channel": "max", "chat_id": chat_id, "user_name": user_name,
                    "msg_type": "image", "text": body.get("text", ""),
                    "file_url": att.get("payload", {}).get("url"), "file_name": "photo.jpg"}
        if att.get("type") == "file":
            return {"channel": "max", "chat_id": chat_id, "user_name": user_name,
                    "msg_type": "document", "text": body.get("text", ""),
                    "file_url": att.get("payload", {}).get("url"),
                    "file_name": att.get("filename", "document")}

    if body.get("text"):
        return {"channel": "max", "chat_id": chat_id, "user_name": user_name,
                "msg_type": "text", "text": body["text"], "file_url": None, "file_name": None}

    return None
