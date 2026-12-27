"""Generate fictional messages on demand so the demo stays inside today's window."""

from datetime import datetime
from email.message import EmailMessage

from .mail import ZONE


def example(kind: str, day: str | None = None) -> bytes:
    msg = EmailMessage()
    msg["From"] = "demo@example.invalid"
    msg["Subject"] = {
        "receipt": "Kvitto",
        "correction": "Korrigerat kvitto",
        "review": "Kvitto",
        "aliases": "Kvitto",
    }[kind]
    today = day or datetime.now(ZONE).date().isoformat()
    if kind == "aliases":
        msg.set_content(f"""Order: ALIAS-{today}
Datum: {today}
Vara: Testmjölk A 1,5 L | 1 | st | 24 | 0 | 9520000000011
Vara: Mjölk A mellan | 1 | st | 24 | 0 | 9520000000011
Vara: Testmjölk B 1 L | 1 | st | 17 | 0 | 9520000000028
Vara: MELLANMJÖLK 1 L | 1 | st | 17 | 0
Vara: Mjölk mellan 1 L | 1 | st | 17 | 0
Avgift: 0
Bonus: 0
Totalt: 99
Att betala: 99""")
        return msg.as_bytes()
    price = 31 if kind == "correction" else 30
    total = price * 2 - 5
    msg.set_content(f"""Order: DEMO-{today}
Datum: {today}
Vara: Testmjölk 1,5 L | 2 | st | {price},00 kr | 10 kr
Avgift: 5 kr
Bonus: 15 kr
Totalt: {total} kr
Att betala: {total - 15 if kind != "review" else 999} kr""")
    return msg.as_bytes()


def clear_examples(db, store: str) -> int:
    """Only remove exact local samples. Keep mixed orders and all mailbox records."""
    import json
    from datetime import date

    from .history import digest
    from .mail import parse

    removed = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        refs = db.execute(
            "SELECT ref FROM history WHERE store=? AND (ref LIKE 'DEMO-%' OR ref LIKE 'ALIAS-%')",
            (store,),
        ).fetchall()
        days = {datetime.now(ZONE).date().isoformat()}
        for row in refs:
            ref = row["ref"]
            prefix, _, stamp = ref.partition("-")
            try:
                day = date.fromisoformat(stamp).isoformat()
            except ValueError:
                continue
            if prefix not in ("DEMO", "ALIAS") or stamp != day:
                continue
            samples = [example(k, day) for k in ("receipt", "correction")]
            if prefix == "ALIAS":
                samples = [example("aliases", day)] * 2
            expected = [parse(raw, store) for raw in samples]
            versions = db.execute(
                "SELECT body FROM revisions WHERE store=? AND ref=?", (store, ref)
            ).fetchall()
            if not versions or any(
                json.loads(v["body"]) not in expected for v in versions
            ):
                continue
            hashes = [digest(raw) for raw in samples]
            if not db.execute(
                "SELECT 1 FROM messages WHERE scope='local' AND hash IN (?,?)", hashes
            ).fetchone():
                continue
            if db.execute(
                "SELECT 1 FROM messages WHERE scope!='local' AND hash IN (?,?)", hashes
            ).fetchone():
                continue
            db.execute("DELETE FROM history WHERE store=? AND ref=?", (store, ref))
            db.execute("DELETE FROM revisions WHERE store=? AND ref=?", (store, ref))
            db.execute(
                "DELETE FROM messages WHERE scope='local' AND hash IN (?,?)", hashes
            )
            removed += 1
            days.add(day)
        for day in days:
            db.execute(
                "DELETE FROM messages WHERE scope='local' AND hash=?",
                (digest(example("review", day)),),
            )
    return removed


def demo_catalog() -> dict[str, dict]:
    """Fictional Grocy hierarchy, with IDs outside the numeric Grocy namespace."""
    items = {}
    for group, children, unit in (
        ("Mjölk", ("Mellanmjölk", "Laktosfri mjölk"), "liter"),
        ("Smör", ("Normalsaltat", "Osaltat"), "gram"),
        ("Grädde", ("Vispgrädde", "Matlagningsgrädde"), "liter"),
    ):
        key = f"demo-{len(items) + 1}"
        items[key] = dict(name=group, unit=unit, parent=None, group=True)
        for child in children:
            items[f"demo-{len(items) + 1}"] = dict(
                name=f"{group} › {child}", unit=unit, parent=key, group=False
            )
    return items
