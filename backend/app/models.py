import datetime as dt

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


class Conversation(Base):
    """
    Один диалог = один человек в одном мессенджере.
    crm_contact_id заполняется, когда CRM сообщает модулю, какому контакту/сделке
    соответствует этот чат (см. POST /api/conversations/{id}/link).
    """
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    channel = Column(String(20), nullable=False)          # "telegram" | "max"
    external_chat_id = Column(String(128), nullable=False)  # chat_id в Telegram/MAX
    external_user_name = Column(String(255), nullable=True)
    crm_contact_id = Column(String(128), nullable=True, index=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    messages = relationship("Message", back_populates="conversation")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    direction = Column(String(3), nullable=False)   # "in" | "out"
    msg_type = Column(String(20), nullable=False)    # "text" | "image" | "document"
    text = Column(Text, nullable=True)
    file_path = Column(String(512), nullable=True)
    file_name = Column(String(255), nullable=True)
    external_message_id = Column(String(128), nullable=True)
    status = Column(String(20), default="sent")       # sent | delivered | read | failed
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")
