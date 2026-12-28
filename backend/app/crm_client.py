"""
Универсальный "выход" модуля в CRM.
Любая CRM подключается одним способом: указывает CRM_WEBHOOK_URL, на который
модуль будет POST-ить JSON при каждом новом входящем сообщении/статусе.

Формат, который получает CRM, всегда одинаковый — независимо от того,
Telegram это или MAX (см. build_inbound_payload). Так CRM пишется один раз
и дальше не зависит от конкретного мессенджера.
"""
import httpx

from .config import settings
from .models import Conversation, Message


async def notify_crm_new_message(conversation: Conversation, message: Message):
    if not settings.CRM_WEBHOOK_URL:
        return  # CRM ещё не подключена — просто копим сообщения в БД

    payload = {
        "event": "message.inbound",
        "conversation_id": conversation.id,
        "channel": conversation.channel,
        "chat_id": conversation.external_chat_id,
        "user_name": conversation.external_user_name,
        "crm_contact_id": conversation.crm_contact_id,
        "message": {
            "id": message.id,
            "type": message.msg_type,
            "text": message.text,
            "file_url": f"{settings.PUBLIC_BASE_URL}/files/{message.file_path.split('/')[-1]}" if message.file_path else None,
            "file_name": message.file_name,
            "created_at": message.created_at.isoformat(),
        },
    }
    headers = {"Authorization": f"Bearer {settings.CRM_WEBHOOK_TOKEN}"} if settings.CRM_WEBHOOK_TOKEN else {}

    async with httpx.AsyncClient(timeout=15) as client:
        try:
            await client.post(settings.CRM_WEBHOOK_URL, json=payload, headers=headers)
        except httpx.HTTPError:
            # В проде тут нужна очередь с повторными попытками (retry/backoff).
            pass


async def notify_crm_status_update(message: Message):
    if not settings.CRM_WEBHOOK_URL:
        return
    payload = {
        "event": "message.status",
        "message_id": message.id,
        "status": message.status,
    }
    headers = {"Authorization": f"Bearer {settings.CRM_WEBHOOK_TOKEN}"} if settings.CRM_WEBHOOK_TOKEN else {}
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            await client.post(settings.CRM_WEBHOOK_URL, json=payload, headers=headers)
        except httpx.HTTPError:
            pass
