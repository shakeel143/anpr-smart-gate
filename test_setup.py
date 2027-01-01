import secrets
import pytest
from fastapi.testclient import TestClient
import server
import setup_gui


def test_password_validation():
    a, g = "a" * 12, "g" * 256
    assert not setup_gui.problem(a, a, g, g)
    for bad in ("a" * 11, "g" * 257, " " * 12, g):
        assert setup_gui.problem(bad, bad, g, g)
    assert setup_gui.problem(a, g, g, g)
    assert setup_gui.problem(a, a, g, a)


def test_first_run_and_restart(tmp_path, monkeypatch):
    db = server.database(tmp_path / "setup.sqlite3")
    monkeypatch.setattr(server, "db", db)
    try:
        assert not setup_gui.initialized()
        a, g = secrets.token_hex(12), secrets.token_hex(12)
        server.setup(a, g)
        db.dispose()
        assert setup_gui.main() == 0
        with pytest.raises(ValueError, match="Already initialized"):
            server.setup(g, a)
        for role, password in (("admin", a), ("guard", g)):
            with TestClient(server.app, headers={"X-Gate": "simulation"}) as c:
                assert c.post("/api/login", json=dict(role=role, password=password)).status_code == 200
    finally:
        db.dispose()
