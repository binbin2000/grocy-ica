from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from bridge.domain import approve, backtest, convert, forecast, migrate
from bridge.history import connect


class Catalog:
    def products(self):
        return {"milk": "l", "fruit": "kg"}

    def stock(self):
        return {"milk": D(3)}


@pytest.fixture
def db(tmp_path):
    c = connect(str(tmp_path / "db"))
    migrate(c)
    return c


def test_prices(db):
    line = dict(name="large", quantity="2", unit="st", net=4800)
    assert "review" in convert(db, "s", line)
    for name, size in [("large", "1.5"), ("small", "1")]:
        approve(db, Catalog(), "s", name, "st", "milk", D(size), name)
        assert convert(db, "s", dict(line, name=name))["amount"] == 2 * D(size)
    assert convert(db, "s", line)["ore_per_unit"] == 1600
    with pytest.raises(ValueError):
        approve(db, Catalog(), "s", "fruit", "st", "fruit", D(1), "x")


def test_forecast():
    a = date(2025, 1, 1)
    events = {a + timedelta(weeks=i): D(12) for i in range(13)}
    end = a + timedelta(weeks=12)

    def predict(mode, **kw):
        return forecast(events, a, end, mode, D("1.5"), safety=D("1.5"), **kw)

    assert predict("confirmed", stock=D(3))["packs"] == 7
    assert predict("estimated", stock=D(3), listed=D(3))["packs"] == 5
    assert predict("confirmed")["packs"] is None
    assert predict("interval")["interval"] == 7
    events[end] = D(100)
    assert predict("confirmed", stock=D(3))["packs"] == 7
    scores = backtest({"milk": events}, a, end + timedelta(weeks=1))
    assert scores["milk"]["model"]["error"] == 88


from bridge.actions import apply, confirm, cutover, decide, plan, propose, stage
from bridge.history import record


class Fake:
    def __init__(self):
        self.items = {"other": 3}
        self.calls = []
        self.expired = False
        self.fail = False

    def snapshot(self, store):
        if self.expired:
            raise PermissionError
        return dict(items=self.items.copy(), available={"abc": "1L"})

    def send(self, payload):
        self.calls.append(payload)
        for k, n in payload.get("delta", {}).items():
            self.items[k] = self.items.get(k, 0) + n
        if self.fail:
            raise TimeoutError
        return "fake"


def test_approval(db):
    client = Fake()
    sid = propose(db, "milk", dict(packs=5))
    for _ in range(2):
        assert decide(db, sid, "edit", client, 4, enabled=True) == "applied"
    assert len(client.calls) == 1
    assert client.calls[0]["packs"] == 4


def test_stock(db):
    client = Fake()
    cutover(db, "2025-01-01")
    line = dict(name="large", quantity="2", unit="st", net=4800)
    order = dict(
        day="2025-01-01",
        store="s",
        ref="x",
        kind="final",
        lines=[line, dict(line, name="replacement")],
    )
    for d in ("2024-12-31", ""):
        with pytest.raises(ValueError):
            stage(db, dict(order, day=d))
    with db:
        record(db, dict(order, ref="old"))
    with pytest.raises(ValueError):
        stage(db, dict(order, ref="old"))
    stage(db, order)
    approve(db, Catalog(), "s", "large", "st", "milk", D("1.5"), "a")
    client.fail = True
    for _ in range(2):
        assert confirm(db, ("s", "x"), {0: D(1), 1: D(0)}, client, enabled=True) == [
            "uncertain"
        ]
    assert len(client.calls) == 1 and client.calls[0]["amount"] == D("1.5")
    stage(db, dict(order, kind="correction"))
    with pytest.raises(ValueError):
        confirm(db, ("s", "x"), {}, client, enabled=True)


@pytest.mark.parametrize("target", ["list", "cart"])
def test_exports(db, target):
    clients = {"list": Fake(), "cart": Fake()}
    c = clients[target]
    key = "abc" if target == "cart" else "milk"
    rows = [dict(name="milk", count=4, cart_id="abc", pack="1L")]
    pid, _ = plan(db, target, "s", rows, c)
    c.items[key] = 1
    with pytest.raises(ValueError):
        apply(db, pid, rows, clients, enabled=True)
    pid, body = plan(db, target, "s", rows, c)
    assert body["delta"] == {key: 3}
    with pytest.raises(PermissionError):
        apply(db, pid, rows, clients)
    assert apply(db, pid, rows, clients, enabled=True) == "applied"
    with pytest.raises(ValueError):
        apply(db, pid, rows, clients, enabled=True)
    pid, _ = plan(db, target, "s", rows, c)
    assert apply(db, pid, rows, clients, enabled=True) == "unchanged"
    assert c.items == {"other": 3, key: 4}
    c.expired = True
    with pytest.raises(PermissionError):
        plan(db, target, "s", rows, c)
    if target == "cart":
        c.expired = False
        with pytest.raises(ValueError):
            plan(db, target, "s", [dict(rows[0], cart_id="unknown")], c)


def test_read():
    import httpx

    from bridge.domain import GrocyHTTP

    def handler(req):
        assert req.method == "GET"
        data = {
            "quantity_units": [dict(id=1, name="l")],
            "products": [dict(id=2, qu_id_stock=1)],
            "stock": [dict(product_id=2, amount="3.5")],
        }
        return httpx.Response(200, json=data[req.url.path.split("/")[-1]])

    g = GrocyHTTP("https://test.invalid", "fake", httpx.MockTransport(handler))
    assert g.products() == {"2": "l"} and g.stock() == {"2": D("3.5")}


def test_reconcile_first(db):
    c = Fake()
    c.fail = True
    rows = [dict(name="milk", count=2)]

    def export():
        pid, _ = plan(db, "list", "s", rows, c)
        return apply(db, pid, rows, {"list": c}, enabled=True)

    assert export() == "uncertain"
    with pytest.raises(ValueError):
        export()
    assert len(c.calls) == 1


def test_crash_after_success(tmp_path):
    path = str(tmp_path / "db")
    db = connect(path)
    migrate(db)

    class Crash(Fake):
        def send(self, payload):
            super().send(payload)
            raise SystemExit

    client = Crash()
    sid = propose(db, "milk", dict(packs=2))
    with pytest.raises(SystemExit):
        decide(db, sid, "accept", client, enabled=True)
    db.close()
    assert decide(connect(path), sid, "accept", client, enabled=True) == "pending"
    assert len(client.calls) == 1


def test_many_aliases_and_eans(db):
    line = dict(name="Mjölk", quantity="2", unit="st", net=4800)
    for alias in ("Mjölk", "MELLANMJÖLK"):
        approve(db, Catalog(), "s", alias, "st", "milk", D("1.5"), alias)
        assert convert(db, "s", dict(line, name=alias))["amount"] == 3
    assert "review" in convert(db, "s", dict(line, name="Okänd"))
    a, b = "9520000000011", "9520000000028"
    assert "review" in convert(db, "s", dict(line, ean=a))
    approve(db, Catalog(), "s", "Mjölk", "st", "milk", D("1.5"), "a", ean=a)
    approve(db, Catalog(), "s", "Mjölk", "st", "milk", D("1"), "b", ean=b)
    assert convert(db, "s", dict(line, name="Ny text", ean=a))["amount"] == 3
    assert convert(db, "s", dict(line, ean=b))["amount"] == 2
    assert "review" in convert(db, "s", line)
    assert "review" in convert(db, "other", dict(line, ean=b))
