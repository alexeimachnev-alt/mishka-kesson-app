"""Docker entry point. Render keeps old links usable without starting another writer."""
import os

if os.getenv("RENDER_SERVICE_ID") or os.getenv("RENDER", "").lower() in {"true", "1", "yes"}:
    from urllib.parse import quote
    from flask import Flask, redirect, request
    import requests

    TIMEWEB = "https://rkbperovo.duckdns.org"
    app = Flask(__name__, static_folder=None)
    print("[storage] Render forwards to Timeweb. No local database or bot.", flush=True)

    @app.get("/health")
    def health():
        try:
            response = requests.get(TIMEWEB + "/health", timeout=(3, 6), allow_redirects=False)
            data = response.json()
            if response.status_code == 200 and isinstance(data, dict):
                result = {key: data.get(key) for key in (
                    "status", "db_ok", "orders_count", "users_count", "last_backup_at"
                )}
                result["source"] = "timeweb"
                return result, 200 if result["status"] == "ok" and result["db_ok"] is True else 503
        except (requests.RequestException, ValueError):
            pass
        return {"source": "timeweb", "status": "unavailable", "db_ok": None}, 503

    @app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    @app.route("/<path:path>", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def forward(path):
        if path.split("/", 1)[0] in {"webhook", "telegram", "health"}:
            return "", 404
        target = TIMEWEB + "/" + quote(path or "app", safe="/")
        if request.query_string:
            target += "?" + quote(request.query_string, safe="=&%+/:;,?@")
        return redirect(target, code=307)
else:
    from app import app
