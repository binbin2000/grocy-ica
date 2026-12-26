"""Write boundaries. Only simulated clients are supplied."""

import json
import sqlite3
from decimal import Decimal as D
from typing import Protocol

from .domain import convert
from .history import digest
from .mail import day


class Writer(Protocol):
    def send(self, payload: dict) -> str: ...


def encode(obj: object) -> str:
    return json.dumps(obj, sort_keys=True, default=str)


def dispatch(
    db: sqlite3.Connection,
    intent: str,
    payload: dict,
    client: Writer,
    *,
    enabled: bool = False,
) -> str:
    if not enabled:
        raise PermissionError
    with db:
        inserted = db.execute(
            "INSERT OR IGNORE INTO operations VALUES(?,?,?,NULL)",
            (intent, "pending", encode(payload)),
        )
        if not inserted.rowcount:
            row = db.execute(
                "SELECT * FROM operations WHERE intent=?", (intent,)
            ).fetchone()
            if row["payload"] != encode(payload):
                raise ValueError("review changed intent")
            return row["state"]
    return deliver(db, intent, payload, client)


def deliver(db: sqlite3.Connection, intent: str, payload: dict, client: Writer) -> str:
    try:
        remote = client.send(payload)
        if not remote:
            raise ValueError
    except Exception:
        with db:
            db.execute(
                "UPDATE operations SET state='uncertain' WHERE intent=?", (intent,)
            )
        return "uncertain"
    with db:
        db.execute(
            "UPDATE operations SET state='applied',remote=? WHERE intent=?",
            (remote, intent),
        )
    return "applied"


def propose(db: sqlite3.Connection, product: str, forecast: dict) -> int:
    with db:
        return db.execute(
            "INSERT INTO suggestions(body) VALUES(?)",
            (encode(dict(forecast, product=product)),),
        ).lastrowid


def decide(
    db: sqlite3.Connection,
    sid: int,
    action: str,
    client: Writer,
    count: int | None = None,
    *,
    enabled: bool = False,
):
    if action not in ("accept", "edit", "skip", "home"):
        raise ValueError
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM suggestions WHERE id=?", (sid,)).fetchone()
        f = json.loads(row["body"])
        qty = count if action == "edit" else f["packs"]
        if row["feedback"] and (row["feedback"], row["packs"]) != (action, qty):
            raise ValueError
        if action in ("accept", "edit") and (not qty or qty < 1):
            raise ValueError
        db.execute(
            "UPDATE suggestions SET feedback=?,packs=? WHERE id=?", (action, qty, sid)
        )
    if action in ("accept", "edit"):
        return dispatch(
            db,
            f"shopping:{sid}",
            dict(product=f["product"], packs=qty),
            client,
            enabled=enabled,
        )


def cutover(db: sqlite3.Connection, start: str):
    with db:
        db.execute(
            "INSERT INTO settings VALUES('cutover',?)", (day(start).isoformat(),)
        )


def eligible(db: sqlite3.Connection, key: tuple, order: dict):
    limit = db.execute("SELECT value FROM settings WHERE key='cutover'").fetchone()
    if (
        not limit
        or day(order["day"]) < day(limit[0])
        or db.execute("SELECT 1 FROM history WHERE store=? AND ref=?", key).fetchone()
    ):
        raise ValueError("ineligible")


def stage(db: sqlite3.Connection, order: dict):
    key = (order["store"], order["ref"])
    eligible(db, key, order)
    if order["kind"] not in ("final", "correction"):
        raise ValueError
    with db:
        db.execute(
            """INSERT INTO live VALUES(?,?,?,?) ON CONFLICT(store,ref) DO UPDATE SET status='review'
        WHERE body<>excluded.body""",
            (*key, encode(order), "ready" if order["kind"] == "final" else "review"),
        )


def confirm(
    db: sqlite3.Connection,
    key: tuple,
    received: dict[int, D],
    client: Writer,
    *,
    enabled: bool = False,
    automatic: bool = False,
) -> list[str]:
    row = db.execute("SELECT * FROM live WHERE store=? AND ref=?", key).fetchone()
    if not row or row["status"] != "ready":
        raise ValueError
    order = json.loads(row["body"])
    eligible(db, key, order)
    lines = order["lines"]
    if set(received) != set(range(len(lines))):
        raise ValueError
    tasks = []
    for i, line in enumerate(lines):
        actual = received[i]
        qty = D(line["quantity"])
        if actual < 0 or actual > qty or (automatic and actual != qty):
            raise ValueError
        if not actual:
            continue
        mapping = convert(db, key[0], line)
        if "review" in mapping:
            raise ValueError
        mapping["amount"] = mapping["amount"] * actual / qty
        tasks.append(
            (
                "stock:" + digest(encode([*key, i]).encode()),
                dict(mapping, date=order["day"]),
            )
        )
    states = []
    for intent, payload in tasks:
        states.append(dispatch(db, intent, payload, client, enabled=enabled))
        if states[-1] != "applied":
            break
    return states


class Destination(Protocol):
    def snapshot(self, store: str) -> dict: ...


def plan(
    db: sqlite3.Connection,
    target: str,
    store: str,
    selected: list[dict],
    reader: Destination,
) -> tuple[int, dict]:
    if target not in ("list", "cart"):
        raise ValueError
    snapshot = reader.snapshot(store)
    desired = {}
    for line in selected:
        item = line["name"]
        if target == "cart":
            item = line.get("cart_id")
            if (
                not item
                or snapshot["available"].get(item) != (line.get("pack"))
                or not line.get("pack")
            ):
                raise ValueError("review availability or pack")
        if not item or type(line["count"]) is not int or line["count"] <= 0:
            raise ValueError
        desired[item] = desired.get(item, 0) + line["count"]
    delta = {
        k: v - snapshot["items"].get(k, 0)
        for k, v in desired.items()
        if v > snapshot["items"].get(k, 0)
    }
    body = dict(
        target=target, store=store, delta=delta, snapshot=snapshot, selected=selected
    )
    with db:
        pid = db.execute("INSERT INTO plans(body) VALUES(?)", (encode(body),)).lastrowid
    return pid, body


def apply(
    db: sqlite3.Connection,
    pid: int,
    selected: list[dict],
    clients: dict,
    *,
    enabled: bool = False,
):
    if not enabled:
        raise PermissionError
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM plans WHERE id=?", (pid,)).fetchone()
        if not row or row["used"]:
            raise ValueError
        body = json.loads(row["body"])
        target = body["target"]
        client = clients[target]
        if db.execute(
            "SELECT 1 FROM operations WHERE intent LIKE ? AND state IN ('pending','uncertain')",
            (f"export:{target}:%",),
        ).fetchone():
            raise ValueError("reconcile first")
        if (
            encode(client.snapshot(body["store"])) != encode(body["snapshot"])
            or body["selected"] != selected
        ):
            raise ValueError("stale")
        db.execute("UPDATE plans SET used=1 WHERE id=?", (pid,))
        if not body["delta"]:
            return "unchanged"
        intent = f"export:{target}:{pid}"
        payload = dict(store=body["store"], delta=body["delta"])
        db.execute(
            "INSERT INTO operations VALUES(?,?,?,NULL)",
            (intent, "pending", encode(payload)),
        )
    return deliver(db, intent, payload, client)
