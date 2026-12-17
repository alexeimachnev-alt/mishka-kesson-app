"""Run in a fresh Python process with PYTHONPATH=."""
import os
import sys
from unittest.mock import patch
import requests

os.environ["RENDER"] = "true"
from service_entry import app, TIMEWEB

client = app.test_client()
for path in ("/app?v=2&ref=a%2Bb", "/staff", "/desk", "/static/js/app_bundle.js"):
    response = client.get(path)
    assert response.status_code == 307 and response.location == TIMEWEB + path
assert client.get("/").location == TIMEWEB + "/app"
for path in ("/api/miniapp_order", "/api/android/create_order", "/api/ios/create_order"):
    response = client.post(path, json={"distance": 0})
    assert response.status_code == 307 and response.location == TIMEWEB + path
assert client.post("/telegram/updates").status_code == 404
assert client.post("/webhook/example").status_code == 404
with patch("service_entry.requests.get") as get:
    get.return_value.status_code = 200
    get.return_value.json.return_value = dict(status="ok", db_ok=True, orders_count=10, private="ignore")
    response = client.get("/health")
    assert response.status_code == 200 and response.json["orders_count"] == 10
    assert response.json["source"] == "timeweb" and "private" not in response.json
    get.side_effect = requests.Timeout()
    assert client.get("/health").status_code == 503
assert not {"app", "db_layer", "bot_handlers"} & sys.modules.keys()
print("OK Render redirects, health, no local writer or bot")
