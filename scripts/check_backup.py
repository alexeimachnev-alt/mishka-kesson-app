"""Offline validation of the Telegram backup. Does not extract to the live database."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from render_storage import inspect_database, require


def verify(archive, min_orders, min_users):
    with ZipFile(archive) as z, tempfile.TemporaryDirectory() as tmp:
        require(z.namelist().count("mishka.db") == 1, "Expected one mishka.db")
        db = Path(tmp) / "mishka.db"
        with z.open("mishka.db") as source, db.open("xb") as dest:
            shutil.copyfileobj(source, dest)
        orders, users = inspect_database(db)
        require(len(orders) >= min_orders and len(users) >= min_users, "Unexpected record count")
        config = "catalog_config.json" in z.namelist()
        if config:
            require(isinstance(json.loads(z.read("catalog_config.json")), dict), "Invalid catalog")
        print(f"SQLite OK. Orders: {len(orders)}, users: {len(users)}, catalog: {config}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("--min-orders", type=int, required=True)
    parser.add_argument("--min-users", type=int, required=True)
    args = parser.parse_args()
    verify(args.archive, args.min_orders, args.min_users)
