from fastapi import Header, HTTPException

from .config import settings


def require_api_key(x_api_key: str = Header(default="")):
    """
    Простая защита API модуля: любая CRM, которая делает запросы к модулю
    (отправка сообщений, привязка диалогов), должна передавать заголовок
    X-API-Key со значением из .env (API_KEY).
    """
    if x_api_key != settings.API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
