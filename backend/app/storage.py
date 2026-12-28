import os
import uuid
import httpx

from .config import settings

os.makedirs(settings.FILES_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".doc", ".docx", ".pdf"}


def save_bytes(data: bytes, original_name: str) -> str:
    """Сохраняет файл на диск, возвращает путь к нему."""
    ext = os.path.splitext(original_name)[1].lower() or ".bin"
    fname = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(settings.FILES_DIR, fname)
    with open(path, "wb") as f:
        f.write(data)
    return path


def public_url_for(path: str) -> str:
    fname = os.path.basename(path)
    return f"{settings.PUBLIC_BASE_URL}/files/{fname}"


async def download_file(url: str) -> tuple[bytes, str]:
    """Скачивает файл по ссылке (например, из CRM) для дальнейшей пересылки в мессенджер."""
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        name = url.split("/")[-1].split("?")[0] or "file.bin"
        return resp.content, name
