"""Fail closed before importing modules that can create a blank SQLite DB."""
from contextlib import closing
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time


def require(condition, message):
    if not condition:
        raise RuntimeError(f"[storage] {message}")


def check_paths():
    root = Path(os.environ["MISHKA_DATA_DIR"]).resolve()
    database = Path(os.environ["MISHKA_DB_PATH"]).resolve()
    # A directory created by Docker is not a volume. Also handle bind mounts.
    mounts = {line.split()[4]: line.split(" - ")[1].split()[0]
              for line in Path("/proc/self/mountinfo").read_text().splitlines()}
    require(root != Path("/") and str(root) in mounts and
            mounts[str(root)] not in {"tmpfs", "ramfs", "overlay"},
            "Attach the persistent disk at MISHKA_DATA_DIR before starting the service.")
    for path in (database, root / "deploy_snapshots", root / "db_backups",
                 Path(os.getenv("ACTIVE_ORDERS_PATH") or root / "active_orders.json"),
                 Path(os.getenv("MISHKA_MEDIA_DIR") or root / "media")):
        require(root in path.resolve().parents, "Data path outside the mounted disk.")
    return root, database


def inspect_database(path):
    require(path.is_file() and path.stat().st_size > 0, "Missing database. Restore the verified backup first.")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=15)) as db:
        require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "SQLite check failed.")
        orders = dict(db.execute("SELECT order_id, payload_json FROM orders"))
        users = dict(db.execute("SELECT email, payload_json FROM users"))
        for entries in (orders, users):
            for payload in entries.values():
                require(isinstance(json.loads(payload), dict), "Invalid stored record.")
        return orders, set(users)


@dataclass
class Startup:
    database: Path
    folder: Path
    orders: dict
    users: set

    def verify(self, loaded):
        orders, users = inspect_database(self.database)
        require(self.orders.items() <= orders.items(), "Existing orders changed during startup.")
        require(self.users <= users, "Users disappeared during startup.")
        require(self.orders.keys() <= loaded.keys(), "Not all saved orders were loaded.")
        print(f"[storage] verified {len(orders)} orders, {len(users)} users after startup", flush=True)
        # Only rotate deployment snapshots after successful verification.
        for old in sorted(self.folder.glob("startup-*.db"), reverse=True)[3:]:
            old.unlink()


def prepare():
    root, database = check_paths()
    orders, users = inspect_database(database)
    require(len(orders) >= int(os.getenv("MISHKA_MIN_ORDERS", "1")), "Too few orders. Check backup.")
    require(len(users) >= int(os.getenv("MISHKA_MIN_USERS", "1")), "Too few users. Check backup.")
    folder = root / "deploy_snapshots"
    folder.mkdir(mode=0o700, exist_ok=True)
    previous = sorted(folder.glob("startup-*.db"))
    if previous:
        old_orders, old_users = inspect_database(previous[-1])
        require(old_orders.keys() <= orders.keys(), "Orders missing since previous startup.")
        require(old_users <= users, "Users missing since previous startup.")
    mirror = Path(os.getenv("ACTIVE_ORDERS_PATH") or root / "active_orders.json")
    if mirror.is_file():
        saved = json.loads(mirror.read_text(encoding="utf-8"))
        require(isinstance(saved, dict) and saved.keys() <= orders.keys(),
                "Orders in JSON missing from SQLite. Reconcile before starting.")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        snapshot = Path(tmp) / "copy.db"
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as src, \
             closing(sqlite3.connect(snapshot)) as dst:
            src.backup(dst)
            dst.execute("PRAGMA journal_mode=DELETE")
        require(inspect_database(snapshot) == (orders, users), "Snapshot verification failed.")
        snapshot.replace(folder / f"startup-{time.time_ns()}.db")
    return Startup(database, folder, orders, users)
