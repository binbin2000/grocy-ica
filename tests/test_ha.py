from datetime import datetime
from email.message import EmailMessage

import pytest
from fastapi.testclient import TestClient

from bridge.api import app
from bridge.ha import Options
from bridge.history import connect
from bridge.mail import ZONE


@pytest.fixture
def supervisor(monkeypatch, tmp_path):
    path = tmp_path / "history.sqlite"
    monkeypatch.setenv("DATABASE", str(path))
    app.state.options = Options(
        imap_host="example.invalid",
        imap_alias="test",
        imap_user="demo",
        imap_password="synthetic",
        grocy_url="https://example.invalid",
        grocy_key="synthetic",
    )
    try:
        with TestClient(app, client=("172.30.32.2", 443)) as client:
            yield client, path
    finally:
        del app.state.options


headers = {"X-Grocy-ICA": "1"}


def test_ingress(supervisor):
    c, path = supervisor
    with TestClient(app) as rogue:
        for route in ["/", "/healthz", "/api/v1/overview"]:
            assert (
                rogue.get(route, headers={"X-Forwarded-For": "172.30.32.2"}).status_code
                == 403
            )
    assert "fetch('./api/v1/" in c.get("/").text
    assert "synthetic" not in c.get("/api/v1/overview").text
    assert c.post("/api/v1/save").status_code == 403
    assert (
        c.post("/api/v1/save", headers=headers, content=b"x" * 2000001).status_code
        == 413
    )


def test_local(supervisor):
    c, path = supervisor
    msg = EmailMessage()
    msg["Subject"] = "Kvitto"
    msg.set_content(f"""Order: TEST
Datum: {datetime.now(ZONE).date()}
Vara: Ost | 1 | st | 10 | 0
Avgift: 0
Bonus: 0
Totalt: 10
Att betala: 10""")

    def send(action):
        return c.post(
            "/api/v1/" + action, content=msg.as_bytes(), headers=headers
        ).json()

    assert send("preview")["new"] == 1
    assert not path.exists()
    assert send("save")["new"] == 1
    assert send("save")["new"] == 0
    assert c.get("/api/v1/overview").json()["net"] == 1000
    assert connect(str(path)).execute("SELECT COUNT(*) FROM history").fetchone()[0] == 1


def test_imap(supervisor, monkeypatch):
    c, path = supervisor

    def fake(db, config, **opts):
        assert config["IMAP_ALIAS"] == "test"
        assert opts["folder"] == "INBOX"
        yield {"outcome": "review:layout"}

    monkeypatch.setattr("bridge.api.mailbox", fake)
    assert c.post("/api/v1/imap", headers=headers).json()["review"] == 1
    assert not path.exists()
    assert c.post("/api/v1/sync", headers=headers).status_code == 200
    assert path.exists()


def test_grocy(supervisor, monkeypatch):
    c, _ = supervisor

    def mock(self):
        assert self.client.headers["GROCY-API-KEY"] == "synthetic"
        return {"1": "l"}

    monkeypatch.setattr("bridge.api.GrocyHTTP.products", mock)
    assert c.post("/api/v1/grocy", headers=headers).json() == {"products": 1}
    app.state.options.grocy_url = "http://example.invalid"
    response = c.post("/api/v1/grocy", headers=headers)
    assert response.status_code == 502 and "synthetic" not in response.text


def test_standalone(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "test")
    with TestClient(app, client=("172.30.32.2", 443)) as client:
        assert client.get("/").status_code == 401
        assert (
            client.post(
                "/api/v1/save", headers=headers, auth=("admin", "test")
            ).status_code
            == 404
        )


def test_demo(supervisor):
    c, _ = supervisor
    for name, value in [
        ("receipt", 5000),
        ("receipt", 5000),
        ("correction", 5200),
        ("review", 5200),
    ]:
        res = c.get(f"/examples/{name}.eml")
        assert (
            res.status_code == 200
            and "attachment" in res.headers["content-disposition"]
        )
        assert (
            c.post("/api/v1/save", headers=headers, content=res.content).status_code
            == 200
        )
        summary = c.get("/api/v1/overview").json()
        assert (summary["orders"], summary["net"]) == (1, value)
    assert summary["reviews"] == 1
    assert c.get("/examples/unknown.eml").status_code == 404


def test_hierarchy_and_mapping(supervisor, monkeypatch):
    import httpx

    from bridge.domain import GrocyHTTP

    c, path = supervisor
    products = [
        dict(id=1, name="Mjölk", qu_id_stock=1),
        dict(id=2, name="Mellanmjölk", qu_id_stock="1", parent_product_id="1"),
        dict(id=3, name="Borttagen", qu_id_stock=1, active=0),
        dict(id=4, name="Fel", qu_id_stock=1, parent_product_id=4),
        dict(id=5, name="Smör", qu_id_stock=1),
    ]

    def handle(req):
        assert req.method == "GET" and req.url.scheme == "https"
        return httpx.Response(
            200,
            json=products
            if req.url.path.endswith("/products")
            else [{"id": 1, "name": "liter"}],
        )

    monkeypatch.setattr(
        "bridge.api.GrocyHTTP",
        lambda url, key: GrocyHTTP(url, key, httpx.MockTransport(handle)),
    )

    def post(action, data):
        return c.post("/api/v1/" + action, json=data, headers=headers)

    catalog = post("catalog", {}).json()
    assert set(catalog) == {"1", "2", "5"}
    assert catalog["1"]["group"] and not catalog["5"]["group"]
    assert catalog["2"]["name"] == "Mjölk › Mellanmjölk"
    raw = c.get("/examples/receipt.eml").content
    c.post("/api/v1/save", headers=headers, content=raw)

    def link(key):
        return post(
            "map",
            dict(
                name="Testmjölk 1,5 L",
                source="st",
                factor="1,5",
                product=key,
                expected=catalog[key],
            ),
        )

    assert link("1").status_code != 200
    assert link("2").status_code == 200
    products[1]["name"] = "Annan"
    assert link("2").status_code != 200
    assert len(c.get("/api/v1/mappings").json()) == 1
    assert float(c.get("/api/v1/prices").json()[0]["amount"]) == 3
    assert len(c.get("/api/v1/receipts").json()) == 1
    assert not connect(str(path)).execute("SELECT * FROM operations").fetchall()


def test_cleanup(supervisor):
    c, path = supervisor
    raw = c.get("/examples/receipt.eml").content
    for data in (
        raw,
        raw.replace(b"DEMO-", b"KEEP-"),
        c.get("/examples/review.eml").content,
        b"unknown",
    ):
        c.post("/api/v1/save", headers=headers, content=data)
    assert c.post(
        "/api/v1/clear-demo", headers=headers, content="clear-demo"
    ).json() == {"removed": 1}
    summary = c.get("/api/v1/overview").json()
    assert summary["reviews"] == 1 and summary["orders"] == 1
    assert c.get("/api/v1/receipts").json()[0]["ref"].startswith("KEEP-")


def test_alias_receipt(supervisor, monkeypatch):
    c, path = supervisor
    monkeypatch.setattr(
        "bridge.api.GrocyHTTP.catalog",
        lambda self: {"7": dict(name="Mjölk", unit="l", parent=None, group=False)},
    )
    catalog = c.post("/api/v1/catalog", headers=headers).json()
    raw = c.get("/examples/aliases.eml").content
    assert c.post("/api/v1/save", headers=headers, content=raw).json()["new"] == 1
    lines = c.get("/api/v1/receipts").json()[0]["lines"]
    for i in [0, 2, 3, 4]:
        l = lines[i]
        res = c.post(
            "/api/v1/map",
            headers=headers,
            json=dict(
                product="7",
                factor="1,5" if i == 0 else "1",
                source="st",
                name=l["name"],
                ean=l.get("ean"),
                expected=catalog["7"],
            ),
        )
        assert res.status_code == 200
    prices = c.get("/api/v1/prices").json()
    assert [float(p["amount"]) for p in prices] == [1.5, 1.5, 1, 1, 1]
    assert c.post(
        "/api/v1/clear-demo", headers=headers, content="clear-demo"
    ).json() == {"removed": 1}
    assert len(c.get("/api/v1/mappings").json()) == 4


def test_isolated_demo(supervisor, monkeypatch):
    from bridge.ha import Options

    c, path = supervisor
    normal = app.state.options

    def forbidden(*args, **kwargs):
        pytest.fail("No network clients in demo mode")

    monkeypatch.setattr("bridge.api.GrocyHTTP", forbidden)
    monkeypatch.setattr("bridge.api.mailbox", forbidden)
    app.state.options = normal.model_copy(update={"demo_mode": True})
    demo = {**headers, "X-Grocy-Mode": "demo"}
    info = c.get("/api/v1/overview").json()
    assert info["demo"] and not info["imap"] and not path.exists()
    for action in ("sync", "imap"):
        assert c.post("/api/v1/" + action, headers=demo).status_code == 403
    assert c.post("/api/v1/catalog", headers=headers).status_code == 409
    raw = c.get("/examples/aliases.eml").content
    assert c.post("/api/v1/save", headers=demo, content=raw).json()["new"] == 1
    app.state.options = Options(demo_mode=True)
    catalog = c.post("/api/v1/catalog", headers=demo).json()
    assert catalog["demo-2"]["name"] == "Mjölk › Mellanmjölk"
    line = c.get("/api/v1/receipts").json()[0]["lines"][0]
    mapping = dict(
        name=line["name"],
        source="st",
        ean=line["ean"],
        factor="1,5",
        product="demo-2",
        expected=catalog["demo-2"],
    )
    assert c.post("/api/v1/map", headers=demo, json=mapping).json()["saved"]
    assert c.get("/api/v1/prices").json()[0]["ore_per_unit"] in (
        "1600",
        "1.60E+3",
        1600,
    )
    assert not path.exists()
    app.state.options = normal
    assert c.post("/api/v1/save", headers=demo, content=raw).status_code == 409
    assert c.get("/api/v1/overview").json()["orders"] == 0
    assert c.get("/api/v1/mappings").json() == []
    app.state.options = Options(demo_mode=True)
    assert c.get("/api/v1/overview").json()["net"] == 9900


def test_family_isolation(supervisor):
    c, path = supervisor
    token = "fictional-family-key-" * 2
    auth = {"Authorization": "Bearer " + token}
    assert c.get("/family/v1", headers=auth).status_code == 401
    app.state.options = Options(family_token=token, demo_mode=True)
    with TestClient(app, client=("172.30.32.1", 123)) as ha:
        assert ha.get("/api/v1/receipts", headers=auth).status_code == 403
        assert ha.get("/family/v1").status_code == 401
        assert ha.get("/family/v1", headers=auth).json()["items"] == []

        def change(data):
            return ha.post("/family/v1", headers=auth, json=data)

        assert change(dict(action="add", demo=False, name="Test")).status_code == 409
        assert (
            change(dict(action="simulate", demo=True, name="Test")).status_code == 409
        )
        row = change(dict(action="add", demo=True, name="Mjölk")).json()["items"][0]
        edit = dict(row, action="update", done=True, demo=True)
        assert change(edit).json()["items"][0]["done"]
        assert change(edit).status_code == 409
        assert token not in ha.get("/family/v1", headers=auth).text
    app.state.options = Options(family_token=token)
    assert c.get("/family/v1", headers=auth).json()["items"] == []


def test_simulated_cycle(supervisor):
    c, _ = supervisor
    app.state.options = Options(demo_mode=True)

    def post(route, **data):
        return c.post(
            "/api/v1/" + route, headers={**headers, "X-Grocy-Mode": "demo"}, json=data
        )

    def read():
        return c.get("/api/v1/shopping").json()

    assert read()["demo"]["packs"] == 7
    assert post("shopping", action_="add").status_code != 200
    assert (
        post("shopping", action="add", name="Mellanmjölk 1,5 L", count=2).status_code
        == 200
    )
    assert read()["demo"]["packs"] == 5
    for target in ("cart", "list"):
        pid = post("simulate", action="preview", target=target).json()["pid"]
        assert (
            post("simulate", action="apply", pid=pid, target=target).json()["status"]
            == "applied"
        )
        assert not post("simulate", action="preview", target=target).json()["delta"]
        assert (
            post("simulate", action="apply", pid=pid, target=target).status_code != 200
        )
    receipt = dict(
        action="receive", expected={"demo-milk": 2}, received={"demo-milk": 1}
    )
    assert post("simulate", **receipt).json()["stock"] == {"demo-milk": 1}
    assert post("simulate", **receipt).status_code != 200
    assert read()["items"][0]["count"] == 1
    assert c.get("/api/v1/overview").json()["orders"] == 0
    app.state.options = Options()
    assert (
        c.post(
            "/api/v1/simulate", headers=headers, json={"action": "state"}
        ).status_code
        != 200
    )
