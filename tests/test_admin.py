import subprocess
import sys

from fastapi.testclient import TestClient

from bridge.api import app
from bridge.history import connect


def test_private(tmp_path, monkeypatch):
    path = tmp_path / "db"
    monkeypatch.setenv("DATABASE", str(path))
    monkeypatch.setenv("ADMIN_PASSWORD", "synthetic")
    with TestClient(app) as c:
        assert c.get("/healthz").json() == {"ready": True}
        for url in ("/", "/api/v1/prices", "/api/v1/imports"):
            assert c.get(url).status_code == 401
            assert c.get(url, auth=("admin", "synthetic")).status_code == 200
    db = connect(str(path))
    with db:
        db.execute("insert into settings values('test','restore')")
    copy = tmp_path / "copy"
    subprocess.check_call([sys.executable, "-m", "bridge", "backup", str(copy)])
    assert (
        connect(str(copy)).execute("select value from settings").fetchone()[0]
        == "restore"
    )
