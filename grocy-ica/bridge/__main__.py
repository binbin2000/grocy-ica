import argparse
import json
import os
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from .history import connect, effective, ingest
from .imap import mailbox
from .mail import ZONE


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["local", "imap", "summary", "backup"])
    p.add_argument("paths", nargs="*", type=Path)
    p.add_argument("--db", default=os.getenv("DATABASE", "history.sqlite"))
    p.add_argument("--year", type=int)
    p.add_argument("--start", type=date.fromisoformat)
    p.add_argument("--end", type=date.fromisoformat)
    p.add_argument("--store", default=os.getenv("STORE", "1004219"))
    p.add_argument("--folder", default="INBOX")
    p.add_argument("--sender", default="")
    for flag in ("preview", "reprocess", "provisional"):
        p.add_argument("--" + flag, action="store_true")
    a = p.parse_args()
    today = datetime.now(ZONE).date()
    if a.year and (a.start or a.end):
        p.error("choose year or range")
    end = a.end or (date(a.year, 12, 31) if a.year else today)
    start = a.start or date(end.year, 1, 1)
    if start > end:
        p.error("invalid range")
    db = connect(":memory:" if a.preview else a.db)
    if a.command == "backup":
        if len(a.paths) != 1 or a.preview:
            p.error("specify one new backup path")
        a.paths[0].touch(mode=0o600, exist_ok=False)
        db.backup(connect(str(a.paths[0])))
        return
    opts = dict(start=start, end=end, store=a.store, sender=a.sender)
    results = ()
    if a.command == "local":
        if not a.paths:
            p.error("provide MIME files")
        results = (ingest(db, f.read_bytes(), **opts) for f in a.paths)
    if a.command == "imap":
        results = mailbox(
            db, os.environ, folder=a.folder, reprocess=a.reprocess, **opts
        )
    counts = Counter()
    for r in results:
        counts[r["outcome"]] += 1
        if a.preview:
            print(json.dumps(r))
    orders = effective(db, start, end, a.provisional)
    print(
        json.dumps(
            dict(
                preview=a.preview,
                processed=counts,
                orders=len(orders),
                provisional=sum(
                    o["kind"] in ("confirmation", "picking") for o in orders
                ),
                merchandise_ore=sum(o["net"] for o in orders),
            )
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Operation failed. Check configuration, files and connectivity.")
