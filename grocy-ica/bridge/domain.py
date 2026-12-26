import sqlite3
from datetime import date, timedelta
from decimal import ROUND_CEILING
from decimal import Decimal as D
from statistics import median
from typing import Protocol

from .history import effective
from .mail import valid_ean


class GrocyRead(Protocol):
    def products(self) -> dict[str, str]: ...
    def stock(self) -> dict[str, D]: ...


def migrate(db: sqlite3.Connection):
    if db.execute("pragma user_version").fetchone()[0] == 1:
        db.executescript("""
        BEGIN IMMEDIATE;
        CREATE TABLE IF NOT EXISTS mappings(id INTEGER PRIMARY KEY, store TEXT,name TEXT,source TEXT,product TEXT,unit TEXT,factor TEXT,variant TEXT);
        CREATE TABLE IF NOT EXISTS suggestions(id INTEGER PRIMARY KEY,body TEXT,feedback TEXT,packs INTEGER);
        CREATE TABLE IF NOT EXISTS operations(intent TEXT PRIMARY KEY,state TEXT,payload TEXT,remote TEXT);
        CREATE TABLE IF NOT EXISTS live(store TEXT,ref TEXT,body TEXT,status TEXT,PRIMARY KEY(store,ref));
        CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY,body TEXT,used INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
        PRAGMA user_version=2;
        COMMIT;
        """)

    if db.execute("pragma user_version").fetchone()[0] == 2:
        with db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("pragma user_version").fetchone()[0] == 2:
                db.execute("ALTER TABLE mappings ADD COLUMN ean TEXT")
                db.execute("CREATE INDEX mapping_code ON mappings(store,source,ean)")
                db.execute("PRAGMA user_version=3")


def approve(
    db: sqlite3.Connection,
    grocy: GrocyRead | dict[str, str],
    store: str,
    name: str,
    source: str,
    product: str,
    factor: D,
    variant: str,
    ean: str | None = None,
):
    if ean is not None and not valid_ean(ean):
        raise ValueError
    unit = (grocy if isinstance(grocy, dict) else grocy.products())[product]
    if (
        not factor.is_finite()
        or factor <= 0
        or (
            source == "st"
            and unit.strip().casefold() in {"kg", "kilo", "kilogram", "g", "gram"}
        )
    ):
        raise ValueError
    with db:
        db.execute(
            "INSERT INTO mappings VALUES(NULL,?,?,?,?,?,?,?,?)",
            (store, name, source, product, unit, str(factor), variant, ean),
        )


def convert(db: sqlite3.Connection, store: str, line: dict) -> dict:
    if line.get("ean"):
        m = db.execute(
            "SELECT * FROM mappings WHERE store=? AND source=? AND ean=? ORDER BY id DESC LIMIT 1",
            (store, line["unit"], line["ean"]),
        ).fetchone()
    else:
        matches = db.execute(
            """SELECT * FROM mappings WHERE store=? AND name=? AND source=?
            ORDER BY id DESC""",
            (store, line["name"], line["unit"]),
        ).fetchall()
        m = next((x for x in matches if x["ean"] is None), None)
        if m and any(
            x["ean"]
            and (x["product"], x["unit"], D(x["factor"]))
            != (m["product"], m["unit"], D(m["factor"]))
            for x in matches
        ):
            return {"review": line["name"]}
    if not m:
        return {"review": line["name"]}
    qty = D(line["quantity"]) * D(m["factor"])
    return dict(
        product=m["product"],
        unit=m["unit"],
        amount=qty,
        ore_per_unit=D(line["net"]) / qty,
        mapping=m["id"],
    )


def prices(db: sqlite3.Connection, start: date, end: date) -> list[dict]:
    return [
        dict(day=o["day"], store=o["store"], **convert(db, o["store"], line))
        for o in effective(db, start, end)
        for line in o["lines"]
    ]


def packs(demand: D, safety: D, available: D, incoming: D, listed: D, size: D) -> int:
    if size <= 0 or min(demand, safety, incoming, listed) < 0:
        raise ValueError
    return max(
        0,
        int(
            (
                (demand + safety - available - incoming - listed) / size
            ).to_integral_value(rounding=ROUND_CEILING)
        ),
    )


def forecast(
    events: dict[date, D],
    start: date,
    cutoff: date,
    mode: str,
    size: D,
    stock: D | None = None,
    safety: D = D(0),
    incoming: D = D(0),
    listed: D = D(0),
    horizon: int = 1,
    complete: bool = True,
) -> dict:
    days = sorted(d for d in events if start <= d < cutoff and events[d] > 0)
    weeks = (cutoff - start).days // 7
    if mode not in ("confirmed", "estimated", "interval") or horizon < 1:
        raise ValueError
    rates = {
        n: sum((events[d] for d in days if (cutoff - d).days <= 7 * n), D(0)) / n
        for n in (4, 8, 12)
        if weeks >= n
    }
    gap = (
        median([(b - a).days for a, b in zip(days, days[1:])])
        if len(days) > 1
        else None
    )
    info = dict(
        mode=mode,
        weeks=weeks,
        rates=rates,
        last=days[-1] if days else None,
        interval=gap,
        complete=complete,
        packs=None,
    )
    if not complete or len(days) < 3 or not rates:
        return info
    if mode == "interval":
        demand = (
            D(median([events[d] for d in days]))
            if (cutoff - days[-1]).days + 7 * horizon > gap
            else D(0)
        )
        stock = D(0)
    else:
        if stock is None:
            return info
        demand = sum(rates.values()) / len(rates) * horizon
    return dict(
        info, demand=demand, packs=packs(demand, safety, stock, incoming, listed, size)
    )


def backtest(series: dict[str, dict[date, D]], start: date, end: date) -> dict:
    result = {}
    for product, events in series.items():
        scores = {
            key: dict(error=D(0), missed=0, weeks=0) for key in ("model", "baseline")
        }
        cutoff = start + timedelta(weeks=12)
        while cutoff + timedelta(weeks=1) <= end:
            f = forecast(events, start, cutoff, "confirmed", D(1), D(0))
            actual = sum(
                (
                    v
                    for d, v in events.items()
                    if cutoff <= d < cutoff + timedelta(weeks=1)
                ),
                D(0),
            )
            for key, estimate in (
                ("model", f.get("demand", 0)),
                ("baseline", f["rates"][4]),
            ):
                s = scores[key]
                s["error"] += abs(estimate - actual)
                s["missed"] += int(actual > 0 and estimate == 0)
                s["weeks"] += 1
            cutoff += timedelta(weeks=1)
        result[product] = scores
    return result


class GrocyHTTP:
    """Read-only Grocy endpoints. Transport can be replaced in tests."""

    def __init__(self, url: str, key: str, transport=None):
        import httpx

        if not url.startswith("https://"):
            raise ValueError
        self.client = httpx.Client(
            base_url=url.rstrip("/") + "/api/",
            headers={"GROCY-API-KEY": key},
            transport=transport,
            follow_redirects=False,
        )

    def catalog(self) -> dict[str, dict]:
        units = {
            str(r["id"]): r["name"]
            for r in self.client.get("objects/quantity_units").raise_for_status().json()
        }
        rows = self.client.get("objects/products").raise_for_status().json()
        active = {
            str(r["id"]): r for r in rows if r.get("active", 1) not in (0, "0", False)
        }
        parents = {
            key: str(row["parent_product_id"])
            for key, row in active.items()
            if row.get("parent_product_id") not in (None, "", 0, "0")
        }
        groups = set(parents.values())
        catalog = {}
        for key, row in active.items():
            path = []
            seen = set()
            current = key
            while current in active and current not in seen:
                seen.add(current)
                path.append(active[current].get("name") or current)
                if current not in parents:
                    catalog[key] = dict(
                        name=" › ".join(reversed(path)),
                        unit=units[str(row["qu_id_stock"])],
                        parent=parents.get(key),
                        group=key in groups,
                    )
                    break
                current = parents[current]
        return catalog

    def products(self) -> dict[str, str]:
        return {
            key: item["unit"]
            for key, item in self.catalog().items()
            if not item["group"]
        }

    def stock(self) -> dict[str, D]:
        return {
            str(r["product_id"]): D(str(r["amount"]))
            for r in self.client.get("stock").raise_for_status().json()
        }
