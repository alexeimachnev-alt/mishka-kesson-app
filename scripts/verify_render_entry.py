"""Run in a fresh Python process with PYTHONPATH=."""
import os
import sys
from unittest.mock import patch
import requests

os.environ["RENDER"] = "true"
from service_entry import app, TIMEWEB

client = app.test_client()
for path in ("/", "/app?v=2&ref=a%2Bb", "/staff", "/desk", "/static/js/order-lines.js", "/manifest.json", "/sw.js"):
    response = client.get(path)
    assert response.status_code == 200 and not response.location, path
html = client.get("/app").text
assert html.index("uiTitle") < html.index("telegram-web-app.js")
assert 'name="mishka-bundle-spec" content="8"' in html
assert client.post("/telegram/updates").status_code == 404
assert client.post("/webhook/example").status_code == 404
with patch("service_entry.requests.request") as send:
    send.return_value.status_code = 201
    send.return_value.headers = {"Content-Type":"application/json"}
    send.return_value.iter_content.return_value = [b'{"ok":true}']
    for path in ("/api/miniapp_order", "/api/android/create_order", "/api/ios/create_order"):
        response = client.post(path + "?a=1%2B2", data=b'{"distance":0}', headers={
            "Content-Type":"application/json", "X-Telegram-Init-Data":"sample", "Authorization":"Bearer test",
            "X-Forwarded-Host":"other.invalid"
        })
        assert response.status_code == 201 and response.json["ok"]
        args, kw = send.call_args
        assert args == ("POST", TIMEWEB + path) and kw["params"] == b"a=1%2B2"
        assert kw["data"] == b'{"distance":0}' and not kw["allow_redirects"]
        assert kw["headers"]["X-Telegram-Init-Data"] == "sample"
        assert kw["headers"]["Authorization"] == "Bearer test"
        assert "X-Forwarded-Host" not in kw["headers"]
    send.side_effect = requests.Timeout()
    assert client.post("/api/miniapp_order").status_code == 503
    assert send.call_count == 4
with patch("service_entry.requests.get") as get:
    get.return_value.status_code = 200
    get.return_value.json.return_value = dict(status="ok", db_ok=True, orders_count=10, private="ignore")
    response = client.get("/health")
    assert response.status_code == 200 and response.json["orders_count"] == 10
    assert response.json["source"] == "timeweb" and "private" not in response.json
    get.side_effect = requests.Timeout()
    assert client.get("/health").status_code == 503
assert not {"app", "db_layer", "bot_handlers"} & sys.modules.keys()
print("OK Render UI, API, health, no local writer or bot")

from render_miniapp import migrate_menu, RENDER_MENU, TARGET
assert 'src="/telegram-web-app.js"' in html
with patch('render_miniapp.requests.post') as post, patch('render_miniapp.sleep'):
    post.return_value.json.side_effect = [
        dict(ok=True, result=dict(username='mishka_kesson_bot')),
        dict(ok=True, result=dict(web_app=dict(url=RENDER_MENU))),
        dict(ok=True, result=True),
        dict(ok=True, result=dict(web_app=dict(url=TARGET))),
    ]
    migrate_menu('test')
    assert post.call_count == 4
    assert post.call_args_list[2].kwargs['json']['menu_button']['web_app']['url'] == TARGET
    assert all("Webhook" not in c.args[0] for c in post.call_args_list)

assert TARGET == "https://mishka.alexeimachnev.workers.dev/app?v=menu2"

from desk_links import DESK_ORIGIN, desktop_url
assert DESK_ORIGIN == RENDER_MENU.split("/app")[0]
for origin in (DESK_ORIGIN, TIMEWEB, "https://mishka.alexeimachnev.workers.dev"):
    assert desktop_url(origin, "mkh_example") == DESK_ORIGIN + "/desk#handoff=mkh_example"
with patch("service_entry.requests.request") as send:
    send.return_value.status_code = 200
    for origin, sep in [(TIMEWEB, "?"), (DESK_ORIGIN, "#")]:
        send.return_value.json.return_value = {"url":origin + "/desk" + sep + "handoff=mkh_example"}
        reply = client.post("/api/desk/browser_handoff", json={})
        assert reply.json["url"] == DESK_ORIGIN + "/desk#handoff=mkh_example"
    send.return_value.json.return_value = {"url": "https://example.invalid/"}
    assert client.post("/api/desk/browser_handoff", json={}).status_code == 502
print("OK desktop links")
