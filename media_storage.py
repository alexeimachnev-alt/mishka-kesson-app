# -*- coding: utf-8 -*-
"""
Абстракция хранения медиафайлов (фото монтажа, чеки покупок вне склада, фото каталога).
Переключается через MEDIA_STORAGE_BACKEND: telegram | local | gdrive.
Каждый файл запоминает свой storage_backend в SQLite, поэтому переезд с Telegram
на сервер или Google Диск не ломает старые загруженные фотографии.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import mimetypes
import os
import re
import uuid
from typing import Optional

import requests

from db_layer import init_db_and_migrate, db_session
from storage_utils import get_data_dir

MAX_MEDIA_BYTES = int(os.getenv("MISHKA_MAX_MEDIA_MB", "15")) * 1024 * 1024
ALLOWED_MIME_PREFIXES = ("image/", "application/pdf")


def get_active_storage_backend() -> str:
    raw = (os.getenv("MEDIA_STORAGE_BACKEND") or "local").strip().lower()
    return raw if raw in ("telegram", "local", "gdrive") else "local"


def get_local_media_dir() -> str:
    custom = (os.getenv("MISHKA_MEDIA_DIR") or "").strip()
    path = custom or os.path.join(get_data_dir(), "media")
    os.makedirs(path, exist_ok=True)
    return path


def _safe_filename(name: str, default_ext: str = ".jpg") -> str:
    base = os.path.basename(str(name or "").strip())
    clean = re.sub(r"[^a-zA-Z0-9._-]+", "_", base).strip("._")
    return (clean or f"file{default_ext}")[:120]


def _gdrive_access_token() -> Optional[str]:
    sa_path = (os.getenv("GDRIVE_SERVICE_ACCOUNT_PATH") or "").strip()
    if not sa_path or not os.path.isfile(sa_path):
        return None
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request as GoogleAuthRequest

        creds = service_account.Credentials.from_service_account_file(
            sa_path,
            scopes=["https://www.googleapis.com/auth/drive.file"],
        )
        creds.refresh(GoogleAuthRequest())
        return creds.token
    except Exception as e:
        print(f"[MEDIA GDRIVE AUTH ERR] {e}")
        return None


def _upload_gdrive(data: bytes, filename: str, mime_type: str) -> tuple[bool, str]:
    token = _gdrive_access_token()
    folder_id = (os.getenv("GDRIVE_MEDIA_FOLDER_ID") or "").strip()
    if not token or not folder_id:
        return False, "Google Drive не настроен (нужны GDRIVE_SERVICE_ACCOUNT_PATH и GDRIVE_MEDIA_FOLDER_ID)"
    boundary = f"mishka_{uuid.uuid4().hex}"
    meta = json.dumps({"name": filename, "parents": [folder_id]}, ensure_ascii=False).encode("utf-8")
    crlf = "\r\n"
    body = (
        f"--{boundary}{crlf}Content-Type: application/json; charset=UTF-8{crlf}{crlf}".encode("utf-8")
        + meta
        + f"{crlf}--{boundary}{crlf}Content-Type: {mime_type}{crlf}{crlf}".encode("utf-8")
        + data
        + f"{crlf}--{boundary}--{crlf}".encode("utf-8")
    )
    try:
        resp = requests.post(
            "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id",
            headers={"Authorization": f"Bearer {token}", "Content-Type": f"multipart/related; boundary={boundary}"},
            data=body,
            timeout=30,
        )
        resp.raise_for_status()
        fid = (resp.json() or {}).get("id")
        return (True, str(fid)) if fid else (False, "Google Drive не вернул file id")
    except Exception as e:
        return False, f"Ошибка загрузки в Google Drive: {e}"


def _download_gdrive(file_id: str) -> tuple[bool, bytes | str]:
    token = _gdrive_access_token()
    if not token:
        return False, "Google Drive не настроен на сервере"
    try:
        resp = requests.get(
            f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        resp.raise_for_status()
        return True, resp.content
    except Exception as e:
        return False, f"Ошибка скачивания из Google Drive: {e}"


def save_media_file(
    data: bytes,
    filename: str,
    *,
    mime_type: str = "",
    uploaded_by: str = "",
    order_id: str = "",
    mounting_job_id: str = "",
    stage: str = "",
    comment: str = "",
    backend_override: str = "",
) -> dict:
    if not data:
        raise ValueError("Пустой файл")
    if len(data) > MAX_MEDIA_BYTES:
        raise ValueError(f"Файл превышает допустимый размер ({MAX_MEDIA_BYTES // (1024 * 1024)} МБ)")

    safe_name = _safe_filename(filename)
    guessed_mime = mime_type or mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
    if not any(guessed_mime.lower().startswith(p) for p in ALLOWED_MIME_PREFIXES):
        raise ValueError("Разрешены только изображения (JPG/PNG/WEBP/HEIC) и PDF-чеки")

    media_id = f"med_{uuid.uuid4().hex[:12]}"
    sha256_hex = hashlib.sha256(data).hexdigest()
    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    backend = (backend_override or get_active_storage_backend()).strip().lower()
    storage_ref = ""

    if backend == "telegram":
        from telegram_gateway import upload_file_to_telegram
        caption = f"MEDIA {media_id} | order={order_id or '-'} | job={mounting_job_id or '-'} | stage={stage or '-'}"
        ok, ref_or_err = upload_file_to_telegram(data, f"{media_id}_{safe_name}", caption=caption)
        if ok:
            storage_ref = ref_or_err
        else:
            backend = "local"
            print(f"[MEDIA WARN] Telegram fallback to local: {ref_or_err}")

    if backend == "gdrive":
        ok, ref_or_err = _upload_gdrive(data, f"{media_id}_{safe_name}", guessed_mime)
        if ok:
            storage_ref = ref_or_err
        else:
            raise RuntimeError(ref_or_err)

    if backend == "local":
        sub = datetime.datetime.now().strftime("%Y-%m")
        dest_dir = os.path.join(get_local_media_dir(), sub)
        os.makedirs(dest_dir, exist_ok=True)
        rel_path = os.path.join(sub, f"{media_id}_{safe_name}")
        with open(os.path.join(get_local_media_dir(), rel_path), "wb") as f:
            f.write(data)
        storage_ref = rel_path

    init_db_and_migrate()
    with db_session() as conn:
        conn.execute(
            """INSERT INTO media_files
               (media_id, storage_backend, storage_ref, filename, mime_type, size_bytes,
                sha256, uploaded_by, order_id, mounting_job_id, stage, comment, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                media_id, backend, storage_ref, safe_name, guessed_mime, len(data),
                sha256_hex, str(uploaded_by or ""), str(order_id or ""),
                str(mounting_job_id or ""), str(stage or ""), str(comment or ""), created_at,
            ),
        )

    return {
        "media_id": media_id,
        "url": f"/api/v2/media/{media_id}",
        "storage_backend": backend,
        "filename": safe_name,
        "mime_type": guessed_mime,
        "size_bytes": len(data),
        "uploaded_by": str(uploaded_by or ""),
        "order_id": str(order_id or ""),
        "mounting_job_id": str(mounting_job_id or ""),
        "stage": str(stage or ""),
        "comment": str(comment or ""),
        "created_at": created_at,
    }


def get_media_meta(media_id: str) -> Optional[dict]:
    mid = re.sub(r"[^a-zA-Z0-9_-]", "", str(media_id or ""))
    if not mid:
        return None
    init_db_and_migrate()
    with db_session() as conn:
        r = conn.execute("SELECT * FROM media_files WHERE media_id = ?", (mid,)).fetchone()
        return dict(r) if r else None


def read_media_bytes(media_id: str) -> tuple[bool, Optional[dict], bytes | str]:
    meta = get_media_meta(media_id)
    if not meta:
        return False, None, "Файл не найден"
    backend = meta["storage_backend"]
    ref = meta["storage_ref"]
    if backend == "local":
        abs_path = os.path.join(get_local_media_dir(), ref)
        if not os.path.isfile(abs_path):
            return False, meta, "Файл отсутствует на диске сервера"
        with open(abs_path, "rb") as f:
            return True, meta, f.read()
    if backend == "telegram":
        from telegram_gateway import download_file_from_telegram
        ok, content = download_file_from_telegram(ref)
        return ok, meta, content
    if backend == "gdrive":
        ok, content = _download_gdrive(ref)
        return ok, meta, content
    return False, meta, f"Неизвестный backend хранения: {backend}"
