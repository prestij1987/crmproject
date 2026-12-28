from typing import Optional, Literal
from datetime import datetime
from pydantic import BaseModel


class SendMessageRequest(BaseModel):
    channel: Literal["telegram", "max"]
    chat_id: str                      # external_chat_id мессенджера
    text: Optional[str] = None
    file_url: Optional[str] = None    # ссылка на файл (jpg/png/docx/pdf), которую нужно скачать и отправить
    file_base64: Optional[str] = None  # файл, переданный прямо в теле запроса (для CRM без публичного хранилища файлов, например браузерных)
    file_name: Optional[str] = None    # имя файла при использовании file_base64
    file_type: Optional[Literal["image", "document"]] = None


class LinkConversationRequest(BaseModel):
    crm_contact_id: str


class ConversationOut(BaseModel):
    id: int
    channel: str
    external_chat_id: str
    external_user_name: Optional[str]
    crm_contact_id: Optional[str]

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    direction: str
    msg_type: str
    text: Optional[str]
    file_path: Optional[str]
    file_name: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
