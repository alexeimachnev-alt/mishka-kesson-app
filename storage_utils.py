# -*- coding: utf-8 -*-
"""
Единый потокобезопасный слой хранения локальных JSON-файлов.
1. Хранит все runtime-данные в постоянном каталоге (MISHKA_DATA_DIR / /app/data),
   который подключён к Docker volume (mishka-data:/app/data) и не стирается при редеплое.
2. Записывает файлы атомарно (temp + os.replace под RLock), исключая повреждение JSON
   при одновременных запросах из Telegram-бота, Mini App и iOS/Android приложений.
"""
import json
import os
import shutil
import threading

_FILE_LOCK = threading.RLock()
_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))


def get_data_dir() -> str:
    env_dir = (os.getenv("MISHKA_DATA_DIR") or "").strip()
    if env_dir:
        try:
            os.makedirs(env_dir, exist_ok=True)
            return env_dir
        except Exception:
            pass
    default_docker_dir = "/app/data"
    if os.path.isdir(default_docker_dir) and os.access(default_docker_dir, os.W_OK):
        return default_docker_dir
    return _PROJECT_DIR


def resolve_data_file(filename: str, legacy_dir: str = None) -> str:
    data_dir = get_data_dir()
    target = os.path.join(data_dir, filename)
    src_dir = legacy_dir or _PROJECT_DIR
    legacy_path = os.path.join(src_dir, filename)
    if target != legacy_path and not os.path.exists(target) and os.path.isfile(legacy_path):
        try:
            os.makedirs(data_dir, exist_ok=True)
            shutil.copy2(legacy_path, target)
            print(f"[STORAGE] Мигрирован файл {filename} -> {target}")
        except Exception as e:
            print(f"[STORAGE MIGRATE WARN] {filename}: {e}")
    return target


def read_json_safe(path: str, default):
    with _FILE_LOCK:
        if not os.path.isfile(path):
            return default
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[STORAGE READ ERR] {path}: {e}")
            return default


def atomic_write_json(path: str, data) -> bool:
    with _FILE_LOCK:
        tmp_path = f"{path}.tmp.{os.getpid()}.{threading.get_ident()}"
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                try:
                    os.fsync(f.fileno())
                except Exception:
                    pass
            os.replace(tmp_path, path)
            return True
        except Exception as e:
            print(f"[STORAGE WRITE ERR] {path}: {e}")
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass
            return False


def get_public_base_url(request_url_root: str = "", default: str = "https://mishka-kesson-app.onrender.com") -> str:
    """Возвращает публичный базовый URL сервиса (приоритет: PUBLIC_BASE_URL -> TIMEWEB_PUBLIC_URL -> RENDER_EXTERNAL_URL -> request_url_root)."""
    for env_name in ("PUBLIC_BASE_URL", "TIMEWEB_PUBLIC_URL", "RENDER_EXTERNAL_URL"):
        val = (os.getenv(env_name) or "").strip().rstrip("/")
        if val:
            return val
    req = str(request_url_root or "").strip().rstrip("/")
    if req:
        return req
    return str(default or "").strip().rstrip("/")
