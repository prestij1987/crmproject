from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_api_key
from ..models import Conversation, Message
from ..schemas import ConversationOut, MessageOut, LinkConversationRequest

router = APIRouter()


@router.get("/api/conversations", response_model=List[ConversationOut], dependencies=[Depends(require_api_key)])
def list_conversations(db: Session = Depends(get_db)):
    return db.query(Conversation).order_by(Conversation.created_at.desc()).all()


@router.get("/api/conversations/{conversation_id}/messages", response_model=List[MessageOut],
            dependencies=[Depends(require_api_key)])
def get_messages(conversation_id: int, db: Session = Depends(get_db)):
    conversation = db.query(Conversation).get(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Not found")
    return (
        db.query(Message)
        .filter_by(conversation_id=conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )


@router.post("/api/conversations/{conversation_id}/link", response_model=ConversationOut,
             dependencies=[Depends(require_api_key)])
def link_conversation(conversation_id: int, payload: LinkConversationRequest, db: Session = Depends(get_db)):
    """CRM вызывает этот метод, чтобы привязать диалог к своему контакту/сделке."""
    conversation = db.query(Conversation).get(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Not found")
    conversation.crm_contact_id = payload.crm_contact_id
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get("/api/conversations/by-contact/{crm_contact_id}", response_model=List[ConversationOut],
            dependencies=[Depends(require_api_key)])
def conversations_by_contact(crm_contact_id: str, db: Session = Depends(get_db)):
    """Виджет использует этот метод, чтобы найти чаты, привязанные к открытой в CRM карточке контакта."""
    return db.query(Conversation).filter_by(crm_contact_id=crm_contact_id).all()
