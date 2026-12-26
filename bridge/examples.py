"""Generate fictional messages on demand so the demo stays inside today's window."""

from datetime import datetime
from email.message import EmailMessage
from .mail import ZONE


def example(kind: str) -> bytes:
    msg = EmailMessage()
    msg["From"] = "demo@example.invalid"
    msg["Subject"] = {
        "receipt": "Kvitto",
        "correction": "Korrigerat kvitto",
        "review": "Kvitto",
    }[kind]
    today = datetime.now(ZONE).date().isoformat()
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
