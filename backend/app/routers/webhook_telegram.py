from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Conversation, Message
from ..adapters import telegram
from ..storage import save_bytes
from ..crm_client import notify_crm_new_message

router = APIRouter()


@router.post("/webhook/telegram/{secret}")
async def telegram_webhook(secret: str, request: Request, db: Session = Depends(get_db)):
    if secret != settings.TELEGRAM_WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Invalid secret")

    update = await request.json()
    parsed = telegram.parse_incoming_update(update)
    if not parsed:
        return {"ok": True}  # событие не связано с сообщением - игнорируем

    conversation = (
        db.query(Conversation)
        .filter_by(channel="telegram", external_chat_id=parsed["chat_id"])
        .first()
    )
    if not conversation:
        conversation = Conversation(
            channel="telegram",
            external_chat_id=parsed["chat_id"],
            external_user_name=parsed["user_name"],
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    file_path = None
    if parsed.get("file_id"):
        file_bytes, file_name = await telegram.download_telegram_file(parsed["file_id"])
        file_path = save_bytes(file_bytes, file_name)

    message = Message(
        conversation_id=conversation.id,
        direction="in",
        msg_type=parsed["msg_type"],
        text=parsed.get("text"),
        file_path=file_path,
        file_name=parsed.get("file_name"),
        status="delivered",
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    await notify_crm_new_message(conversation, message)
    return {"ok": True}
