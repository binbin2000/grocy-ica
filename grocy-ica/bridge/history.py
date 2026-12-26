import hashlib
import json
import sqlite3
from datetime import date

from .mail import RANK, Review, parse


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def connect(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    if db.execute("pragma user_version").fetchone()[0] == 0:
        db.executescript("""
        BEGIN IMMEDIATE;
        CREATE TABLE IF NOT EXISTS cursor(scope TEXT PRIMARY KEY, validity TEXT, uid INTEGER);
        CREATE TABLE IF NOT EXISTS messages(scope TEXT,validity TEXT,uid TEXT,hash TEXT,outcome TEXT,PRIMARY KEY(scope,validity,uid));
        CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY,store TEXT,ref TEXT,hash TEXT UNIQUE,rank INTEGER,body TEXT);
        CREATE TABLE IF NOT EXISTS history(store TEXT,ref TEXT,active INTEGER,PRIMARY KEY(store,ref));
        PRAGMA user_version=1;
        COMMIT;
        """)
    return db


def record(db: sqlite3.Connection, order: dict) -> str:
    body = json.dumps(order, sort_keys=True)
    rank = RANK[order["kind"]]
    store, ref = order["store"], order["ref"]
    cur = db.execute(
        "INSERT OR IGNORE INTO revisions(store,ref,hash,rank,body) VALUES(?,?,?,?,?)",
        (store, ref, digest(body.encode()), rank, body),
    )
    if not cur.rowcount:
        return "duplicate"
    old = db.execute(
        "SELECT rank FROM history JOIN revisions ON active=id WHERE history.store=? AND history.ref=?",
        (store, ref),
    ).fetchone()
    if old and old[0] == rank and rank == 3:
        return "review:conflicting-final"
    if not old or old[0] <= rank:
        db.execute("REPLACE INTO history VALUES(?,?,?)", (store, ref, cur.lastrowid))
    return order["kind"]


def ingest(
    db: sqlite3.Connection,
    raw: bytes,
    start: date,
    end: date,
    store: str,
    sender: str = "",
    scope: str = "local",
    validity: str = "",
    uid: int = 0,
    reprocess: bool = False,
) -> dict:
    h = digest(raw)
    key = (scope, validity, str(uid or h))
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT outcome FROM messages WHERE scope=? AND validity=? AND uid=?", key
        ).fetchone()
        result = {}
        if row and not reprocess and validity:
            outcome = "duplicate"
        else:
            try:
                order = parse(raw, store, sender)
            except Review as err:
                outcome = "review:" + str(err)
            except Exception:
                outcome = "review:invalid"
            else:
                if start <= date.fromisoformat(order["day"]) <= end:
                    outcome = record(db, order)
                    result = {
                        k: v
                        for k, v in order.items()
                        if k in ("net", "total", "due", "fee", "bonus")
                    }
                else:
                    outcome = "outside"
            db.execute("REPLACE INTO messages VALUES(?,?,?,?,?)", (*key, h, outcome))
        if validity:
            db.execute(
                """INSERT INTO cursor VALUES(?,?,?) ON CONFLICT(scope) DO UPDATE SET
            uid=CASE WHEN validity=excluded.validity THEN max(uid,excluded.uid) ELSE excluded.uid END,validity=excluded.validity""",
                (scope, validity, uid),
            )
    return dict(outcome=outcome, **result)


def effective(
    db: sqlite3.Connection, start: date, end: date, provisional: bool = False
) -> list[dict]:
    orders = [
        json.loads(r[0])
        for r in db.execute("SELECT body FROM history JOIN revisions ON active=id")
    ]
    return [
        o
        for o in orders
        if start.isoformat() <= o["day"] <= end.isoformat()
        and (1 if provisional else 3) <= RANK[o["kind"]] < 5
    ]
