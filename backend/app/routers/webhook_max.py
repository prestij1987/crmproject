from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Conversation, Message
from ..adapters import max as max_adapter
from ..storage import save_bytes
from ..crm_client import notify_crm_new_message

router = APIRouter()


@router.post("/webhook/max/{secret}")
async def max_webhook(secret: str, request: Request, db: Session = Depends(get_db)):
    if secret != settings.MAX_WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Invalid secret")

    update = await request.json()
    parsed = max_adapter.parse_incoming_update(update)
    if not parsed:
        return {"ok": True}

    conversation = (
        db.query(Conversation)
        .filter_by(channel="max", external_chat_id=parsed["chat_id"])
        .first()
    )
    if not conversation:
        conversation = Conversation(
            channel="max",
            external_chat_id=parsed["chat_id"],
            external_user_name=parsed["user_name"],
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    file_path = None
    if parsed.get("file_url"):
        file_bytes, file_name = await max_adapter.download_max_file(parsed["file_url"])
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
