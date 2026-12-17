"""Exercise both order routes against a disposable SQLite DB, then restart Python."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch


def exercise(stage):
    from flask import Flask
    from importlib import import_module
    from db_layer import db_load_all_orders, db_session
    api = import_module("blueprints.orders_bp")
    app = Flask(__name__)
    app.register_blueprint(api.orders_bp)
    client = app.test_client()
    if stage == "write":
        with db_session() as db:
            db.execute("INSERT INTO account_links(link_id,telegram_id,ios_user_id) VALUES ('link','101','202')")
        with patch("calc_module.sync_to_google_sheet"), patch.object(api, "resolve_authenticated_actor", return_value=None), \
                patch("ios_push.send_push_to_emails"), patch("ios_push.send_push_to_email"):
            for route, qty in [("/api/miniapp_order", 55), ("/api/android/create_order", 60)]:
                response = client.post(route, json=dict(equip_type="adapter", depth=qty, distance=0, user_id=101 if qty == 55 else 202,
                    items=[dict(item_key="pipe_pnd_32", qty=qty)]))
                assert response.status_code == 200, response.status_code
                assert len(db_load_all_orders()) == (1 if qty == 55 else 2)
    else:
        records = db_load_all_orders()
        assert len(records) == 2 and set(records) == set(api.ACTIVE_ORDERS)
        assert sorted(v["items"][0]["qty"] for v in records.values()) == [55,60]
        for role in ("manager","auditor"):
            with patch.object(api, "resolve_authenticated_actor", return_value=dict(role=role,id="404")):
                rows = client.get("/api/android/orders").json["data"]
                assert {row["id"] for row in rows} == set(records)
                assert all("totalSum" in row for row in rows)
        with patch.object(api, "resolve_authenticated_actor", return_value=dict(role="admin",id="100")):
            response = client.get("/api/android/orders")
            assert response.status_code == 200
            assert {str(row["id"]) for row in response.json["data"]} == set(records)
        for uid in ("101","202","303"):
            with patch.object(api, "resolve_authenticated_actor", return_value=dict(role="partner",id=uid)):
                expected = set(records) if uid != "303" else set()
                history = client.get("/api/user_orders")
                assert history.status_code == 200
                assert {row["order_id"] for row in history.json["orders"]} == expected
                assert {row["id"] for row in client.get("/api/android/orders").json["data"]} == expected
        with patch.object(api, "resolve_authenticated_actor", return_value=None):
            assert client.get("/api/user_orders").status_code == 401
            assert client.get("/api/android/orders").status_code == 401


if __name__ == "__main__":
    if len(sys.argv) == 1:
        with tempfile.TemporaryDirectory() as folder:
            env = dict(PYTHONPATH=os.environ.get("PYTHONPATH", "."), MISHKA_DATA_DIR=folder,
                       MISHKA_DB_PATH=str(Path(folder)/"test.db"), TELEGRAM_DISABLED="1",
                       ACTIVE_ORDERS_PATH=str(Path(folder)/"active_orders.json"))
            for stage in ("write","read"):
                subprocess.run([sys.executable, __file__, stage], env=env, check=True)
                if stage == "write":
                    Path(env["ACTIVE_ORDERS_PATH"]).unlink()
        print("Shared orders OK")
    elif os.environ.get("TELEGRAM_DISABLED") == "1" and Path(os.environ["MISHKA_DB_PATH"]).name == "test.db":
        exercise(sys.argv[1])
