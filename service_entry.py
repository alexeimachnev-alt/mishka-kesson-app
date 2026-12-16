"""Gunicorn entry point for Docker. Run checks before SQLite initialization on Render."""
import os

if os.getenv("RENDER_SERVICE_ID") or os.getenv("RENDER", "").lower() in {"true", "1", "yes"}:
    from render_storage import prepare
    startup = prepare()
else:
    startup = None

from app import app

if startup:
    from calc_module import ACTIVE_ORDERS
    startup.verify(ACTIVE_ORDERS)
    del startup
