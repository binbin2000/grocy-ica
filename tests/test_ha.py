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
