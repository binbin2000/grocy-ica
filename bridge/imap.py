import imaplib
import json
import sqlite3
import ssl
from datetime import date

from .history import digest, ingest


def ok(reply: tuple) -> list:
    if reply[0] != "OK":
        raise RuntimeError
    return reply[1]


def scan(
    db: sqlite3.Connection,
    client: imaplib.IMAP4,
    alias: str,
    folder: str,
    start: date,
    end: date,
    store: str,
    sender: str = "",
    reprocess: bool = False,
):
    if any(c in folder for c in '\r\n"\\'):
        raise ValueError
    ok(client.select('"' + folder + '"', readonly=True))
    validity = str(int(client.response("UIDVALIDITY")[1][0]))
    scope = digest(
        json.dumps([alias, folder, str(start), str(end), store, sender]).encode()
    )
    row = db.execute(
        "SELECT uid FROM cursor WHERE scope=? AND validity=?", (scope, validity)
    ).fetchone()
    last = row[0] if row and not reprocess else 0
    ids = ok(client.uid("SEARCH", None, "ALL"))[0].split()
    for uid in sorted(int(i) for i in ids if int(i) > last):
        parts = ok(client.uid("FETCH", str(uid), "(BODY.PEEK[])"))
        raw = next(x[1] for x in parts if isinstance(x, tuple))
        yield ingest(
            db, raw, start, end, store, sender, scope, validity, uid, reprocess
        )


def mailbox(db: sqlite3.Connection, config: dict, **options):
    with imaplib.IMAP4_SSL(
        config["IMAP_HOST"], ssl_context=ssl.create_default_context(), timeout=30
    ) as client:
        client.login(config["IMAP_USER"], config["IMAP_PASSWORD"])
        yield from scan(db, client, config["IMAP_ALIAS"], **options)
