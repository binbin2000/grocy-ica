import re
from datetime import date, datetime
from decimal import Decimal
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Stockholm")
MONTHS = "januari februari mars april maj juni juli augusti september oktober november december".split()
RANK = {"confirmation": 1, "picking": 2, "final": 3, "correction": 4, "cancelled": 5}


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.data = ""
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.hidden += 1
        if tag in ("br", "p", "div", "tr", "li"):
            self.data += "\n"

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self.hidden = max(0, self.hidden - 1)
        if tag in ("td", "th"):
            self.data += " "

    def handle_data(self, data):
        if not self.hidden:
            self.data += data


def day(s: str) -> date:
    if m := re.fullmatch(r"(\d+) (\w+) (\d{4})", s.lower()):
        return date(int(m[3]), MONTHS.index(m[2]) + 1, int(m[1]))
    d = datetime.fromisoformat(s)
    return (d.astimezone(ZONE) if d.tzinfo else d).date()


def number(s: str) -> Decimal:
    if not re.fullmatch(r"(?:\d{1,3}(?: \d{3})+|\d+)(?:[,.]\d+)?", s):
        raise ValueError
    return Decimal(s.replace(" ", "").replace(",", "."))


def ore(s: str) -> int:
    n = number(s.removesuffix(" kr")) * 100
    if n != int(n) or n > 10**12:
        raise ValueError
    return int(n)


class Review(ValueError):
    pass


def parse(raw: bytes, store: str, sender: str = "") -> dict:
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    if sender and (
        len(msg.get_all("from", [])) != 1
        or [a.addr_spec.lower() for a in msg["from"].addresses] != [sender.lower()]
    ):
        raise Review("sender")
    subject = str(msg.get("subject", "")).lower()
    kinds = [
        k
        for label, k in [
            ("avbok", "cancelled"),
            ("korriger", "correction"),
            ("snart redo för upphämtning", "picking"),
            ("plockbesked", "picking"),
            ("orderbekräftelse", "confirmation"),
            ("kvitto", "final"),
        ]
        if label in subject
    ]
    if "correction" in kinds and "final" in kinds:
        kinds.remove("final")
    if len(set(kinds)) != 1:
        raise Review("subject")
    kind = kinds[0]
    part = msg.get_body(preferencelist=("plain", "html"))
    if not part:
        raise Review("body")
    body = part.get_content()
    if part.get_content_subtype() == "html":
        parser = Text()
        parser.feed(body)
        body = parser.data
    fields = {}
    lines = []
    for row in body.splitlines():
        row = " ".join(row.split())
        if not row:
            continue
        key, sep, value = row.partition(":")
        value = value.strip()
        key = key.lower()
        if key == "vara":
            fields_line = list(map(str.strip, value.split("|")))
            extra = {}
            if len(fields_line) == 6:
                ean = fields_line.pop()
                if not valid_ean(ean):
                    raise Review("ean")
                extra["ean"] = ean
            name, q, unit, price, discount = fields_line
            amount = number(q)
            if not name or not amount or unit not in ("st", "kg", "g", "l", "ml"):
                raise Review("line")
            gross = amount * ore(price)
            net = gross - ore(discount)
            if gross != int(gross) or net < 0:
                raise Review("line")
            lines.append(
                dict(
                    **extra,
                    name=name,
                    pack=pack_size(name),
                    source=q,
                    quantity=str(amount),
                    unit=unit,
                    price=ore(price),
                    discount=ore(discount),
                    net=int(net),
                )
            )
        elif (
            not sep
            or key not in ("order", "datum", "avgift", "bonus", "totalt", "att betala")
            or key in fields
        ):
            raise Review("layout")
        else:
            fields[key] = value
    if not re.fullmatch(r"[\w-]{1,80}", fields.get("order", "")):
        raise Review("reference")
    order = dict(
        store=store,
        ref=fields["order"],
        day=day(fields["datum"]).isoformat(),
        kind=kind,
        lines=lines,
    )
    if kind == "cancelled" and not lines and len(fields) == 2:
        return order
    if not lines:
        raise Review("lines")
    net = sum(x["net"] for x in lines)
    fee, bonus, total, due = (
        ore(fields[k]) for k in ("avgift", "bonus", "totalt", "att betala")
    )
    if net + fee != total or total - bonus != due:
        raise Review("totals")
    return dict(order, net=net, fee=fee, bonus=bonus, total=total, due=due)


def pack_size(name: str) -> dict | None:
    match = re.search(r"(?i)\b(\d+(?:[,.]\d+)?)\s*(ml|cl|l|g|kg)\b", name)
    if match:
        return {"quantity": str(number(match[1])), "unit": match[2].lower()}
    return None


def valid_ean(code: str) -> bool:
    return (
        bool(re.fullmatch(r"[0-9]{8}(?:[0-9]{5})?", code))
        and sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(reversed(code))) % 10
        == 0
    )
