import subprocess
import sys
from datetime import date
from email.message import EmailMessage

import pytest

from bridge.history import connect, effective, ingest
from bridge.imap import scan
from bridge.mail import parse

START, END = date(2025, 1, 1), date(2025, 12, 31)
ARGS = (START, END, "1004219")


def mime(subject="Kvitto", when="1 januari 2025", html=False, price=30, ref="A"):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = "test@example.invalid"
    body = f"""Order: {ref}
Datum: {when}
Vara: Mjölk 1,5 L | 1,0 | st | {price},00 kr | 5
Vara: Mjölk 1,5 L | 1,0 | st | {price},00 kr | 5
Avgift: 5
Bonus: 15
Totalt: {2 * price - 5}
Att betala: {2 * price - 20}"""
    if not html:
        msg.set_content(body)
    msg.add_alternative(
        "<script>bad</script>" + "<br>".join(body.splitlines()), subtype="html"
    )
    return msg.as_bytes()


@pytest.mark.parametrize("html", [True, False])
def test_money(html):
    o = parse(mime(html=html), "s")
    assert len(o["lines"]) == 2 and (o["net"], o["total"], o["due"]) == (
        5000,
        5500,
        4000,
    )


def test_revisions(tmp_path):
    path = str(tmp_path / "db")
    db = connect(path)

    def add(raw):
        return ingest(db, raw, *ARGS)["outcome"]

    assert add(b"bad").startswith("review")
    assert add(mime("Orderbekräftelse")) == "confirmation"
    assert add(mime("Din beställning är snart redo för upphämtning")) == "picking"
    assert not effective(db, START, END)
    assert len(effective(db, START, END, True)) == 1
    assert add(mime()) == "final"
    assert add(mime("Korrigerat kvitto", price=31)) == "correction"
    db.close()
    db = connect(path)
    assert add(mime()) == "duplicate"
    assert [o["net"] for o in effective(db, START, END)] == [5200]
    assert add(mime("Avbokning")) == "cancelled"
    assert not effective(db, START, END)


def test_preview(tmp_path):
    f = tmp_path / "mail"
    f.write_bytes(mime(when="2024-12-31T23:00:00Z"))
    path = tmp_path / "db"
    cmd = [
        sys.executable,
        "-m",
        "bridge",
        "local",
        str(f),
        "--year",
        "2025",
        "--db",
        str(path),
    ]
    assert b'"orders": 1' in subprocess.check_output(cmd + ["--preview"])
    assert not path.exists()
    subprocess.check_call(cmd)
    assert not connect(str(path)).execute("select * from cursor").fetchall()
    assert (
        ingest(connect(":memory:"), mime(when="2024-12-31T22:59:59Z"), *ARGS)["outcome"]
        == "outside"
    )


class Fake:
    validity = b"1"
    fail = True

    def select(self, name, readonly):
        assert readonly
        return "OK", []

    def response(self, name):
        return name, [self.validity]

    def uid(self, op, *args):
        if op == "SEARCH":
            assert args == (None, "ALL")
            return "OK", [b"1 2 3"]
        assert op == "FETCH" and args[1] == "(BODY.PEEK[])"
        if args[0] == "2" and self.fail:
            raise TimeoutError
        return "OK", [(b"", mime() if args[0] != "2" else b"bad")]


def test_resume(tmp_path):
    path = str(tmp_path / "db")
    db = connect(path)
    client = Fake()

    def run():
        return [r["outcome"] for r in scan(db, client, "test", "INBOX", *ARGS)]

    with pytest.raises(TimeoutError):
        run()
    db.close()
    db = connect(path)
    client.fail = False
    assert run() == ["review:subject", "duplicate"]
    assert run() == []
    client.validity = b"2"
    assert len(run()) == 3
    assert len(effective(db, START, END)) == 1


def test_quarantine():
    db = connect(":memory:")
    assert parse(mime(), "s")["lines"][0]["pack"] == {"quantity": "1.5", "unit": "l"}
    assert (
        ingest(db, mime(), *ARGS, sender="other@example.invalid")["outcome"]
        == "review:sender"
    )
    msg = EmailMessage()
    msg["Subject"] = "Kvitto"
    msg.set_content(
        "Order: abc\nDatum: 2025-01-01\nVara: mat | 1 | st | 10 | 0\nAvgift: 0\nBonus: 0\nTotalt: 11\nAtt betala: 11"
    )
    assert ingest(db, msg.as_bytes(), *ARGS)["outcome"] == "review:totals"
    assert not effective(db, START, END)


def test_barcode():
    from bridge.mail import Review

    msg = EmailMessage()
    msg["Subject"] = "Kvitto"

    def build(code):
        msg.set_content(
            f"Order: test\nDatum: 2025-01-01\nVara: mat | 1 | st | 10 | 0 | {code}\nAvgift: 0\nBonus: 0\nTotalt: 10\nAtt betala: 10"
        )
        return parse(msg.as_bytes(), "s")

    assert build("9520000000011")["lines"][0]["ean"] == "9520000000011"
    with pytest.raises(Review):
        build("9520000000012")
