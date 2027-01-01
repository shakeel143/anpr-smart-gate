import pytest
from fastapi.testclient import TestClient
import server as s


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = s.database(tmp_path / "demo.db")
    monkeypatch.setattr(s, "db", engine)
    s.setup("admin-test-only", "guard-test-only")
    with TestClient(s.app, headers={"X-Gate": "simulation"}) as c:
        yield c
    engine.dispose()


def login(c, role="guard"):
    assert (
        c.post(
            "/api/login", json=dict(role=role, password=role + "-test-only")
        ).status_code
        == 200
    )


def check(c, plate):
    r = c.post("/api/check", json=dict(plate=plate))
    assert r.status_code == 200
    return r.json()


def test_access(client):
    c = client
    assert c.get("/api/state").status_code == 401
    assert (
        c.post("/api/login", json=dict(role="admin", password="wrong")).status_code
        == 401
    )
    login(c)
    assert (
        c.post("/api/vehicles", json=dict(plate="TST123", owner="demo")).status_code
        == 403
    )
    assert c.post("/api/logout", json={}).is_success
    assert c.get("/api/state").status_code == 401


def test_policy(client):
    login(client)
    for p, d in [
        ("ABC-123", "auto_open"),
        ("ABC124", "fuzzy"),
        ("LEA999", "blocked"),
        ("LEA998", "conflict"),
        ("ABC!123", "invalid"),
    ]:
        assert check(client, p)["decision"] == d


def test_pass(client):
    login(client)
    key = check(client, "XYZ987")["id"]
    payload = dict(id=key, action="temp", owner="Demo")
    assert client.post("/api/review", json=payload).is_success
    assert client.post("/api/review", json=payload).status_code == 409
    s.db.dispose()
    assert check(client, "XYZ987")["decision"] == "auto_open"
    assert client.post("/api/revoke", json=dict(plate="XYZ987")).is_success
    assert check(client, "XYZ987")["decision"] == "unknown"


def test_admin(client):
    login(client, "admin")
    data = dict(plate="TST123", owner="Demo")
    assert client.post("/api/vehicles", json=data).is_success
    assert client.post("/api/vehicles", json=data).status_code == 409
    assert client.post("/api/toggle", json=dict(**data, status="blocked")).is_success
    assert check(client, "TST123")["decision"] == "blocked"


def test_review_change(client):
    login(client, "admin")
    key = check(client, "XYZ987")["id"]
    client.post(
        "/api/vehicles", json=dict(plate="XYZ987", owner="demo", status="blocked")
    )
    assert (
        client.post(
            "/api/review", json=dict(id=key, action="once", owner="demo")
        ).status_code
        == 409
    )


def test_totals(client):
    login(client)
    for i in range(101):
        check(client, "ABC123")
    state = client.get("/api/state").json()
    assert len(state["events"]) == 100 and state["counts"]["allowed"] == 101
