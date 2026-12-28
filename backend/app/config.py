"""
Конфигурация модуля.
Все настройки задаются через переменные окружения (файл .env).
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # --- Общие ---
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    PUBLIC_BASE_URL: str = os.getenv("PUBLIC_BASE_URL", "https://your-domain.example.com")
    API_KEY: str = os.getenv("API_KEY", "change-me")  # ключ, которым CRM подписывает свои запросы к модулю

    # --- База данных ---
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./connector.db")

    # --- Файлы ---
    FILES_DIR: str = os.getenv("FILES_DIR", "./files")
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "50"))

    # --- Telegram ---
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_WEBHOOK_SECRET: str = os.getenv("TELEGRAM_WEBHOOK_SECRET", "tg-secret")

    # --- MAX ---
    MAX_BOT_TOKEN: str = os.getenv("MAX_BOT_TOKEN", "")
    MAX_API_BASE: str = os.getenv("MAX_API_BASE", "https://platform-api.max.ru")
    MAX_WEBHOOK_SECRET: str = os.getenv("MAX_WEBHOOK_SECRET", "max-secret")

    # --- CRM ---
    # URL, на который модуль будет пересылать входящие сообщения из мессенджеров
    CRM_WEBHOOK_URL: str = os.getenv("CRM_WEBHOOK_URL", "")
    CRM_WEBHOOK_TOKEN: str = os.getenv("CRM_WEBHOOK_TOKEN", "")


settings = Settings()
