import base64

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_api_key
from ..models import Conversation, Message
from ..schemas import SendMessageRequest, MessageOut
from ..adapters import telegram, max as max_adapter
from ..storage import download_file, save_bytes
from ..crm_client import notify_crm_status_update

router = APIRouter()

ADAPTERS = {"telegram": telegram, "max": max_adapter}


@router.post("/api/send", response_model=MessageOut, dependencies=[Depends(require_api_key)])
async def send_message(payload: SendMessageRequest, db: Session = Depends(get_db)):
    """
    Единая точка входа для CRM: отправить сообщение / картинку / документ
    в любой из подключённых мессенджеров.

    Пример тела запроса (текст):
        {"channel": "telegram", "chat_id": "123456", "text": "Здравствуйте!"}

    Пример тела запроса (файл по ссылке):
        {"channel": "max", "chat_id": "987", "file_url": "https://crm.example.com/f/a.pdf",
         "file_type": "document", "text": "Ваш договор"}

    Пример тела запроса (файл прямо в запросе — для CRM без публичного хранилища,
    например браузерных/локальных, как Айсберг-База):
        {"channel": "telegram", "chat_id": "123", "file_base64": "<base64 или data:...;base64,....>",
         "file_name": "contract.pdf", "file_type": "document"}
    """
    adapter = ADAPTERS.get(payload.channel)
    if not adapter:
        raise HTTPException(status_code=400, detail="Unknown channel")

    conversation = (
        db.query(Conversation)
        .filter_by(channel=payload.channel, external_chat_id=payload.chat_id)
        .first()
    )
    if not conversation:
        conversation = Conversation(channel=payload.channel, external_chat_id=payload.chat_id)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    file_path = None
    file_name = None
    msg_type = "text"
    status = "sent"

    try:
        if payload.file_base64:
            raw = payload.file_base64.split(",")[-1]  # на случай передачи data:...;base64,XXXX
            file_bytes = base64.b64decode(raw)
            file_name = payload.file_name or "file"
            file_path = save_bytes(file_bytes, file_name)
            if payload.file_type == "image":
                msg_type = "image"
                await adapter.send_photo(payload.chat_id, file_bytes, file_name, payload.text or "")
            else:
                msg_type = "document"
                await adapter.send_document(payload.chat_id, file_bytes, file_name, payload.text or "")
        elif payload.file_url:
            file_bytes, file_name = await download_file(payload.file_url)
            file_path = save_bytes(file_bytes, file_name)
            if payload.file_type == "image":
                msg_type = "image"
                await adapter.send_photo(payload.chat_id, file_bytes, file_name, payload.text or "")
            else:
                msg_type = "document"
                await adapter.send_document(payload.chat_id, file_bytes, file_name, payload.text or "")
        else:
            await adapter.send_text(payload.chat_id, payload.text or "")
    except Exception as exc:  # сбой отправки во внешний мессенджер
        status = "failed"
        message = Message(
            conversation_id=conversation.id, direction="out", msg_type=msg_type,
            text=payload.text, file_path=file_path, file_name=file_name, status=status,
        )
        db.add(message)
        db.commit()
        db.refresh(message)
        await notify_crm_status_update(message)
        raise HTTPException(status_code=502, detail=f"Delivery failed: {exc}")

    message = Message(
        conversation_id=conversation.id, direction="out", msg_type=msg_type,
        text=payload.text, file_path=file_path, file_name=file_name, status=status,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    await notify_crm_status_update(message)
    return message
