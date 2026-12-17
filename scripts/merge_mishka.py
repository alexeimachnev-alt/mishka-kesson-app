"""Offline merge of trusted Mishka SQLite snapshots. Never opens a live DB for writing."""
import argparse
import json
import os
import re
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path

SKIP = {"auth_sessions", "auth_otp_codes", "idempotency_keys"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def snapshot(path, folder):
    path = Path(path).resolve(strict=True)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            check(z.namelist().count("mishka.db") == 1, "Expected one mishka.db")
            check(z.getinfo("mishka.db").file_size <= 512 * 1024**2, "Archive too large")
            path = Path(tempfile.mkdtemp(dir=folder)) / "input.db"
            with z.open("mishka.db") as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst)
    db = sqlite3.connect(":memory:")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as src:
        src.backup(db)
    db.row_factory = sqlite3.Row
    db.execute("pragma trusted_schema=off")
    check(not db.execute("select 1 from sqlite_master where type in ('trigger','view')").fetchone(),
          "Unexpected triggers or views")
    verify(db)
    return db


def verify(db):
    check(db.execute("pragma integrity_check").fetchone()[0] == "ok", "Integrity failure")
    check(not db.execute("pragma foreign_key_check").fetchone(), "Broken references")


def schema(db):
    result = {}
    for (name,) in db.execute("select name from sqlite_master where type='table'"):
        if name.startswith("sqlite_"):
            continue
        check(re.fullmatch("[a-z_]+", name), "Unexpected table")
        result[name] = [tuple(r) for r in db.execute(f'pragma table_info("{name}")')]
    check({"orders", "users", "account_links"} <= result.keys(), "Missing core tables")
    return result


def counts(db):
    return tuple(db.execute(f"select count(*) from {t}").fetchone()[0] for t in ("orders","users"))


def identities(db):
    owners = {}
    for table, fields in (("users", ("user_id","phone")), ("account_links", ("ios_user_id","telegram_id","phone"))):
        for r in db.execute(f"select * from {table}"):
            email = (r["email"] or "").strip().lower()
            if table == "users":
                check(email and email == r["email"], "Invalid user email")
            for field in fields:
                value = str(r[field] or "").strip()
                if field == "phone":
                    value = re.sub(r"\D", "", value)
                    if len(value)==10 or (len(value)==11 and value.startswith("8")):
                        value = "7"+value[-10:]
                if value:
                    key = ("phone" if field=="phone" else "id", value)
                    owner = email or ("link", r["link_id"])
                    owners.setdefault(key,set()).add(owner)
    return owners


def validate_identities(db, original):
    for key, emails in identities(db).items():
        check(len(emails)==1 or emails==original.get(key), "Ambiguous account link or phone")
    for (payload,) in db.execute("select payload_json from orders"):
        check(isinstance(json.loads(payload),dict), "Invalid order")


def user_data(row):
    data = json.loads(row["payload_json"])
    check(isinstance(data,dict), "Invalid profile")
    data.pop("token",None)
    return data


def merge(crm, render, expected_crm, expected_render, output=None):
    with tempfile.TemporaryDirectory() as tmp, closing(snapshot(crm, Path(tmp))) as db, \
            closing(snapshot(render, Path(tmp))) as src:
        tables = schema(db)
        check(tables == schema(src), "Schema mismatch")
        check(counts(db)==expected_crm and counts(src)==expected_render, "Snapshot counts changed")
        original = identities(db)
        with db:
            for table, columns in tables.items():
                if table in SKIP:
                    db.execute(f'delete from "{table}"')
                    continue
                keys = [c[1] for c in columns if c[5]]
                check(keys and all(re.fullmatch("[a-zA-Z0-9_]+",k) for k in keys), "Unsupported key")
                where = " and ".join(f'"{k}"=?' for k in keys)
                for row in src.execute(f'select * from "{table}"'):
                    pk = tuple(row[k] for k in keys)
                    check(all(v is not None and v!="" for v in pk), f"Missing key in {table}")
                    old = db.execute(f'select * from "{table}" where {where}',pk).fetchone()
                    if old is None:
                        marks = ",".join("?" for _ in row)
                        db.execute(f'insert into "{table}" values ({marks})',tuple(row))
                    elif tuple(old) != tuple(row):
                        if table == "users" and old["user_id"] and all(
                                old[k]==row[k] for k in row.keys() if k!="payload_json"):
                            a,b = user_data(old),user_data(row)
                            # Same profile except password hashes: keep existing Timeweb credentials.
                            a.pop("password",None)
                            b.pop("password",None)
                            if a==b:
                                continue
                        raise ValueError(f"Different records with same key in {table}")
            for r in db.execute("select * from users").fetchall():
                db.execute("update users set payload_json=? where email=?",
                           (json.dumps(user_data(r),ensure_ascii=False),r["email"]))
            validate_identities(db, original)
            verify(db)
        total = counts(db)
        if output is not None:
            output = Path(output).absolute()
            with tempfile.TemporaryDirectory(dir=output.parent) as stage:
                dest = Path(stage)/"shared.db"
                dest.touch(mode=0o600)
                with closing(sqlite3.connect(dest)) as out:
                    db.backup(out)
                    out.execute("pragma journal_mode=delete")
                    verify(out)
                    check(counts(out)==total,"Output mismatch")
                os.link(dest,output)  # atomic, refuses to overwrite any existing file
        return total


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("crm")
    p.add_argument("render")
    p.add_argument("--crm-counts",type=int,nargs=2,required=True,metavar=("ORDERS","USERS"))
    p.add_argument("--render-counts",type=int,nargs=2,required=True,metavar=("ORDERS","USERS"))
    p.add_argument("--output", help="New offline file only. Default: check in memory.")
    args=p.parse_args()
    try:
        orders,users=merge(args.crm,args.render,tuple(args.crm_counts),tuple(args.render_counts),args.output)
        print("candidate" if args.output else "dry-run", "orders",orders,"users",users)
    except (OSError,sqlite3.Error,ValueError,zipfile.BadZipFile) as exc:
        p.exit(1, ("Stopped: "+(str(exc) if type(exc) is ValueError else type(exc).__name__)+"\n"))
