"""Render serves the Mini App at its original origin. Timeweb alone owns the data."""
import os

if os.getenv("RENDER_SERVICE_ID") or os.getenv("RENDER", "").lower() in {"true", "1", "yes"}:
    from urllib.parse import quote
    from flask import Flask, Response, render_template, request
    import requests
    from constants import WAREHOUSE_BASELINE_REVISION

    TIMEWEB = "https://rkbperovo.duckdns.org"
    from render_miniapp import install
    app = Flask(__name__)
    install(app)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024
    print("[storage] Render serves UI; Timeweb API only. No local database or bot.", flush=True)

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/")
    @app.get("/app")
    @app.get("/app.html")
    @app.get("/webapp")
    def miniapp():
        return render_template("app.html", bundle_spec_revision=WAREHOUSE_BASELINE_REVISION)

    @app.get("/staff")
    @app.get("/staff.html")
    def staff():
        return render_template("staff.html")

    @app.get("/desk")
    @app.get("/desktop")
    @app.get("/pc")
    def desk():
        return render_template("desktop.html", asset_version=os.getenv("RENDER_GIT_COMMIT", "1"))

    @app.get("/sw.js")
    @app.get("/manifest.json")
    def pwa():
        return app.send_static_file(request.path[1:])

    @app.get("/health")
    def health():
        try:
            response = requests.get(TIMEWEB + "/health", timeout=(5, 20), allow_redirects=False)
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

    @app.route("/api/<path:path>", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def api(path):
        # No client-controlled destination, cookies, forwarding headers or automatic retries.
        if any(part in {".", ".."} for part in path.split("/")):
            return "", 404
        url = TIMEWEB + "/api/" + quote(path, safe="/")
        headers = {key: request.headers[key] for key in (
            "Content-Type", "Accept", "Authorization", "X-Telegram-Init-Data", "Range"
        ) if key in request.headers}
        try:
            upstream = requests.request(
                request.method, url, params=request.query_string, data=request.get_data(),
                headers=headers, timeout=(6, 75), allow_redirects=False, stream=True
            )
        except requests.RequestException:
            return {"status": "error", "error": "Нет ответа от сервера. Проверьте историю заказов перед повтором."}, 503
        if 300 <= upstream.status_code < 400:
            upstream.close()
            return {"status": "error", "error": "Неожиданный ответ сервера"}, 502
        if path == "desk/browser_handoff" and upstream.status_code == 200:
            from desk_links import public_handoff
            try:
                payload = upstream.json()
                payload["url"] = public_handoff(payload["url"])
                return payload
            except (ValueError, TypeError, KeyError, requests.RequestException):
                return {"status": "error", "message": "Не удалось получить ссылку на кабинет"}, 502
            finally:
                upstream.close()
        response = Response(upstream.iter_content(65536), status=upstream.status_code,
                            headers={k: upstream.headers[k] for k in (
                                "Content-Type", "Content-Disposition", "Content-Range", "Accept-Ranges"
                            ) if k in upstream.headers})
        response.call_on_close(upstream.close)
        return response
else:
    from app import app
