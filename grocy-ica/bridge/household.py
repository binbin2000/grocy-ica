"""Local household list and simulated ICA destinations. Never post to Grocy or ICA."""

import json
import sqlite3
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from .actions import apply, plan
from .domain import forecast
from .history import effective

DEMO_ITEMS = {
    "Mellanmjölk 1,5 L": "demo-milk",
    "Smör 500 g": "demo-butter",
    "Vispgrädde 3 dl": "demo-cream",
}


def setup(db: sqlite3.Connection):
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS shopping(
        uid TEXT PRIMARY KEY, name TEXT NOT NULL, count INTEGER NOT NULL,
        done INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 1)""")
        db.execute("""CREATE TABLE IF NOT EXISTS simulated_items(
        target TEXT, store TEXT, item TEXT, count INTEGER, PRIMARY KEY(target,store,item))""")


def items(db: sqlite3.Connection) -> list:
    return [dict(row) for row in db.execute("SELECT * FROM shopping ORDER BY rowid")]


def change(db: sqlite3.Connection, data: dict):
    name = data.get("name", "").strip()
    count = data.get("count", 1)
    if (
        type(count) != int
        or not 1 <= count <= 999
        or not 1 <= len(name) <= 120
        or not name.isprintable()
    ):
        raise ValueError
    with db:
        if data["action"] == "add":
            db.execute(
                "INSERT INTO shopping(uid,name,count) VALUES(?,?,?)",
                (uuid4().hex, name, count),
            )
        elif data["action"] == "update" and type(data.get("done")) is bool:
            if not db.execute(
                "UPDATE shopping SET name=?,count=?,done=?,version=version+1 WHERE uid=? AND version=?",
                (name, count, data["done"], data["uid"], data["version"]),
            ).rowcount:
                raise ValueError("stale")
        else:
            raise ValueError


def summary(db: sqlite3.Connection, start: date, end: date, demo: bool) -> dict:
    setup(db)
    orders = effective(db, start, end)
    return dict(
        demo=demo,
        orders=len(orders),
        net=sum(o["net"] for o in orders),
        month=sum(o["net"] for o in orders if o["day"][:7] == end.isoformat()[:7]),
        reviews=db.execute(
            "SELECT count(*) FROM messages WHERE outcome LIKE 'review:%'"
        ).fetchone()[0],
        items=items(db),
    )


class Simulated:
    def __init__(self, db: sqlite3.Connection, target: str):
        self.db = db
        self.target = target

    def snapshot(self, store: str) -> dict:
        return dict(
            items=dict(
                self.db.execute(
                    "SELECT item,count FROM simulated_items WHERE target=? AND store=?",
                    (self.target, store),
                )
            ),
            available={v: k for k, v in DEMO_ITEMS.items()},
        )

    def send(self, payload: dict) -> str:
        with self.db:
            for item, count in payload["delta"].items():
                self.db.execute(
                    """INSERT INTO simulated_items VALUES(?,?,?,?) ON CONFLICT(target,store,item)
                DO UPDATE SET count=count+excluded.count""",
                    (self.target, payload["store"], item, count),
                )
        return "demo-" + uuid4().hex


def export_demo(db: sqlite3.Connection, store: str, data: dict) -> dict:
    target = data["target"]
    if target not in ("list", "cart"):
        raise ValueError
    selected = [
        dict(row, cart_id=DEMO_ITEMS.get(row["name"]), pack=row["name"])
        for row in items(db)
        if not row["done"]
    ]
    if not selected:
        raise ValueError
    client = Simulated(db, target)
    if data["action"] == "preview":
        pid, body = plan(db, target, store, selected, client)
        labels = {v: k for k, v in DEMO_ITEMS.items()} if target == "cart" else {}
        return dict(
            pid=pid, delta={labels.get(k, k): v for k, v in body["delta"].items()}
        )
    if data["action"] != "apply":
        raise ValueError
    row = db.execute("SELECT body FROM plans WHERE id=?", (data["pid"],)).fetchone()
    if not row or json.loads(row[0])["store"] != store:
        raise ValueError
    status = apply(db, data["pid"], selected, {target: client}, enabled=True)
    return dict(status=status)


def milk_demo(db: sqlite3.Connection, end: date) -> dict:
    size = Decimal("1.5")
    listed = sum(
        i["count"]
        for i in items(db)
        if not i["done"] and i["name"] == "Mellanmjölk 1,5 L"
    )
    f = forecast(
        {end - timedelta(weeks=i): Decimal(12) for i in range(1, 13)},
        end - timedelta(weeks=12),
        end,
        "confirmed",
        size,
        Decimal(3),
        size,
        listed=listed * size,
    )
    return dict(packs=f["packs"], listed=listed)


def receive_demo(db: sqlite3.Connection, store: str, data: dict) -> dict:
    """Simulate physical receipt separately from both checkout and mail history."""
    products = {v: k for k, v in DEMO_ITEMS.items()}
    with db:
        db.execute("BEGIN IMMEDIATE")
        snapshot = Simulated(db, "cart").snapshot(store)["items"]
        db.execute(
            "CREATE TABLE IF NOT EXISTS simulated_stock(store TEXT,item TEXT,count INTEGER,PRIMARY KEY(store,item))"
        )
        if data["action"] == "receive":
            if not snapshot or data.get("expected") != snapshot:
                raise ValueError
            received = data["received"]
            if set(received) != set(snapshot):
                raise ValueError
            for key, amount in received.items():
                if type(amount) != int or not 0 <= amount <= snapshot[key]:
                    raise ValueError
                if not amount:
                    continue
                db.execute(
                    "INSERT INTO simulated_stock VALUES(?,?,?) ON CONFLICT(store,item) DO UPDATE SET count=count+excluded.count",
                    (store, key, amount),
                )
                if not db.execute(
                    "UPDATE simulated_items SET count=count-? WHERE target='cart' AND store=? AND item=? AND count>=?",
                    (amount, store, key, amount),
                ).rowcount:
                    raise ValueError
                db.execute(
                    "DELETE FROM simulated_items WHERE count=0 AND target='cart' AND store=? AND item=?",
                    (store, key),
                )
                remaining = amount
                for row in items(db):
                    if not remaining:
                        break
                    if row["done"] or row["name"] != products[key]:
                        continue
                    n = min(remaining, row["count"])
                    db.execute(
                        "UPDATE shopping SET count=?,done=?,version=version+1 WHERE uid=?",
                        (
                            row["count"] - n or row["count"],
                            int(row["count"] == n),
                            row["uid"],
                        ),
                    )
                    remaining -= n
            db.execute(
                "INSERT INTO operations VALUES(?,?,?,?)",
                (
                    "demo-receipt:" + uuid4().hex,
                    "applied",
                    json.dumps(received),
                    "simulated",
                ),
            )
        return dict(
            cart=Simulated(db, "cart").snapshot(store)["items"],
            products=products,
            stock=dict(
                db.execute(
                    "SELECT item,count FROM simulated_stock WHERE store=?", (store,)
                )
            ),
        )
