"""Run from repo root with PYTHONPATH=. python scripts/verify_render_storage.py."""
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from unittest.mock import patch

from scripts.check_backup import verify
from zipfile import ZipFile
from render_storage import check_paths, inspect_database, prepare


def must_fail(operation):
    try:
        operation()
    except (RuntimeError, sqlite3.DatabaseError):
        return
    raise AssertionError("unsafe startup accepted")


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    db = root / "mishka.db"
    env = dict(MISHKA_DB_PATH=str(db), MISHKA_DATA_DIR=temp,
               ACTIVE_ORDERS_PATH=str(root / "active_orders.json"), MISHKA_MEDIA_DIR=str(root / "media"),
               TELEGRAM_DISABLED="1", DISABLE_KEEPALIVE="1", DISABLE_RETENTION_WORKER="1",
               DISABLE_DB_BACKUP="1", GOOGLE_SHEET_WEBHOOK="", MISHKA_SHARED_DB="1",
               MISHKA_MIN_ORDERS="1", MISHKA_MIN_USERS="1")
    with patch.dict(os.environ, env):
        must_fail(check_paths)
        with patch("render_storage.check_paths", return_value=(root, db)):
            must_fail(prepare)
            assert not db.exists()
            conn = sqlite3.connect(db)
            conn.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE orders(order_id TEXT PRIMARY KEY, payload_json TEXT);
                CREATE TABLE users(email TEXT PRIMARY KEY, payload_json TEXT);
            """)
            must_fail(prepare)
            conn.execute("INSERT INTO users VALUES ('a', '{}')")
            conn.execute("INSERT INTO orders VALUES ('a', '{}')")
            conn.commit()
            guard = prepare()
            guard.verify({'a': {}})
            archive = root / "test.zip"
            with ZipFile(archive, "w") as z:
                z.write(next(guard.folder.glob("*.db")), "mishka.db")
            verify(archive, 1, 1)
            must_fail(lambda: verify(archive, 2, 1))
            conn.execute("UPDATE orders SET payload_json = '{\"qty\":2}'")
            conn.commit()
            must_fail(lambda: guard.verify({'a': {}}))
            conn.execute("UPDATE orders SET order_id = 'b'")
            conn.commit()
            must_fail(prepare)
            conn.close()
    # Separate empty test directory and fresh interpreter for each container boot.
    with tempfile.TemporaryDirectory() as data:
        store = Path(data)
        file = store / "mishka.db"
        env.update(MISHKA_DATA_DIR=data, MISHKA_DB_PATH=str(file),
                   ACTIVE_ORDERS_PATH=str(store / "active_orders.json"), MISHKA_MEDIA_DIR=str(store / "media"))
        def run(code):
            subprocess.run([sys.executable, "-c", code], check=True,
                           env={**os.environ, **env}, timeout=30)
        run("""from db_layer import db_save_single_order, db_save_all_users
db_save_single_order('one', {'status':'paid','total_sum':5500,'items':[{'qty':1,'price':5500}]})
db_save_all_users({'test@example.invalid': {'role':'partner'}})""")
        for i in range(2):
            run("""from pathlib import Path
import os
from unittest.mock import patch
with patch('render_storage.check_paths', return_value=(Path(os.environ['MISHKA_DATA_DIR']), Path(os.environ['MISHKA_DB_PATH']))):
    from service_entry import app
from calc_module import ACTIVE_ORDERS
assert ACTIVE_ORDERS['one']['total_sum']==5500 and ACTIVE_ORDERS['one']['status']=='paid'
from db_layer import db_save_single_order
db_save_single_order('two', {'status':'active','items':[]})""")
        orders, users = inspect_database(file)
        assert set(orders) == {'one','two'} and 'test@example.invalid' in users
        print("OK: two starts, orders, users, WAL snapshot, missing mount, empty DB, missing IDs")
