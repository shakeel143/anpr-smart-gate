"""Loopback-only simulator. No hardware integration."""

from pathlib import Path
import time, secrets, hashlib, re, getpass
from typing import Literal
from contextlib import contextmanager
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import create_engine, URL
from starlette.middleware.trustedhost import TrustedHostMiddleware

ROOT = Path(__file__).resolve().parent


def database(path):
    return create_engine(
        URL.create("sqlite", database=str(path)),
        connect_args={"check_same_thread": False},
    )


DATA = Path.home() / ".anpr-smart-gate"
DATA.mkdir(mode=0o700, exist_ok=True)
db = database(DATA / "gate.sqlite3")
ph = PasswordHasher()
app = FastAPI(title="ANPR Smart Gate · Alpha 3 simulation")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


def now():
    return int(time.time() * 1000)


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


@contextmanager
def transaction():
    with db.begin() as c:
        c.exec_driver_sql("BEGIN IMMEDIATE")
        yield c.exec_driver_sql


def setup(admin, guard):
    if min(len(admin), len(guard)) < 12 or admin == guard:
        raise ValueError("Choose different passwords of at least 12 characters.")
    with transaction() as q:
        for ddl in [
            "users(role TEXT PRIMARY KEY, password TEXT NOT NULL)",
            "sessions(token TEXT PRIMARY KEY, role TEXT, expires INTEGER)",
            "vehicles(plate TEXT PRIMARY KEY, owner TEXT, desig TEXT, status TEXT)",
            "passes(plate TEXT PRIMARY KEY, owner TEXT, expires INTEGER)",
            "reviews(id TEXT PRIMARY KEY, token TEXT, plate TEXT, candidate TEXT, expires INTEGER)",
            "events(id INTEGER PRIMARY KEY, t INTEGER, plate TEXT, decision TEXT, who TEXT, actor TEXT)",
        ]:
            q("CREATE TABLE IF NOT EXISTS " + ddl)
        if q("SELECT count(*) FROM users").scalar():
            raise ValueError("Already initialized. Start the server directly.")
        for role, pw in [("admin", admin), ("guard", guard)]:
            q("INSERT INTO users VALUES (?,?)", (role, ph.hash(pw)))
        for plate, owner in [
            ("ABC123", "Demo faculty"),
            ("AKL456", "Demo lecturer"),
            ("BTR7890", "Demo staff"),
            ("KHI2024", "Demo bus"),
            ("LEA999", "Blocked vendor"),
        ]:
            q(
                "INSERT INTO vehicles VALUES (?,?,?,?)",
                (plate, owner, "", "blocked" if plate == "LEA999" else "active"),
            )


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method != "GET" and (
        request.headers.get("X-Gate") != "simulation"
        or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
    ):
        return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "dashboard.html")


@app.get("/monitor.css", include_in_schema=False)
def css():
    return FileResponse(ROOT / "monitor.css")


@app.get("/policy.js", include_in_schema=False)
def policy():
    return FileResponse(ROOT / "policy.js")


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Body):
    role: Literal["admin", "guard"]
    password: str = Field(max_length=256)


class Plate(Body):
    plate: str = Field(min_length=1, max_length=15)


class Vehicle(Plate):
    owner: str = Field(max_length=80)
    desig: str = Field(default="", max_length=80)
    status: Literal["active", "blocked"] = "active"


class Review(Body):
    id: str
    action: Literal["confirm", "once", "temp", "reject"]
    owner: str = Field(default="", max_length=80)


def auth(q, r, admin=False):
    token = digest(r.cookies.get("gate", ""))
    role = q(
        "SELECT role FROM sessions WHERE token=? AND expires>?", (token, now())
    ).scalar()
    if not role:
        raise HTTPException(401, "Sign in again.")
    if admin and role != "admin":
        raise HTTPException(403, "Admin only.")
    return token, role


@app.post("/api/login")
def login(data: Login, r: Request, response: Response):
    with db.connect() as c:
        password = c.exec_driver_sql(
            "SELECT password FROM users WHERE role=?", (data.role,)
        ).scalar()
    try:
        ph.verify(password, data.password)
    except VerificationError:
        raise HTTPException(401, "Incorrect credentials.")
    token = secrets.token_urlsafe(32)
    with transaction() as q:
        q(
            "DELETE FROM sessions WHERE expires<=? OR token=?",
            (now(), digest(r.cookies.get("gate", ""))),
        )
        q(
            "INSERT INTO sessions VALUES (?,?,?)",
            (digest(token), data.role, now() + 28800000),
        )
    response.set_cookie("gate", token, httponly=True, samesite="strict", max_age=28800)
    return {"role": data.role}


@app.post("/api/logout")
def logout(r: Request, response: Response):
    with transaction() as q:
        q("DELETE FROM sessions WHERE token=?", (digest(r.cookies.get("gate", "")),))
    response.delete_cookie("gate")
    return {"ok": True}


@app.get("/api/state")
def state(r: Request):
    with transaction() as q:
        _, role = auth(q, r)

        def rows(sql, args=()):
            return [dict(x) for x in q(sql, args).mappings()]

        counts = dict(
            q("""SELECT count(*) AS total,
   count(CASE WHEN decision IN ('auto_open','guard_confirm','verified_once','verified_temp') THEN 1 END) AS allowed,
   count(CASE WHEN decision='blocked' THEN 1 END) AS blocks
   FROM events WHERE date(t/1000,'unixepoch','localtime')=date('now','localtime')""")
            .mappings()
            .one()
        )
        return dict(
            role=role,
            counts=counts,
            vehicles=rows("SELECT * FROM vehicles ORDER BY plate"),
            temps=rows("SELECT * FROM passes WHERE expires>?", (now(),)),
            events=rows("SELECT * FROM events ORDER BY id DESC LIMIT 100"),
        )


def normalize(raw):
    p = re.sub("[ -]", "", raw.upper())
    if not raw.isascii() or not re.fullmatch("(?=.*[A-Z])(?=.*[0-9])[A-Z0-9]{5,9}", p):
        return ""
    return p


def near(a, b):
    fold = str.maketrans("OQDILBSZ", "00011852")
    if a.translate(fold) == b.translate(fold):
        return True
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    if len(a) < len(b):
        a, b = b, a
    return any(a[:i] + a[i + 1 :] == b for i in range(len(a)))


def classify(q, p):
    if not p:
        return "invalid", "", ""
    rows = q("SELECT * FROM vehicles").mappings().all()
    for v in rows:
        if v.plate == p:
            return ("auto_open" if v.status == "active" else "blocked"), "", v.owner
    similar = [v for v in rows if near(p, v.plate)]
    if len(similar) > 1 or any(v.status != "active" for v in similar):
        return "conflict", "", ""
    if similar:
        return "fuzzy", similar[0].plate, similar[0].owner
    owner = q(
        "SELECT owner FROM passes WHERE plate=? AND expires>?", (p, now())
    ).scalar()
    return ("auto_open", "", owner) if owner else ("unknown", "", "")


def record(q, role, p, decision, who):
    q(
        "INSERT INTO events(t,plate,decision,who,actor) VALUES(?,?,?,?,?)",
        (now(), p, decision, who, role),
    )
    return dict(decision=decision, who=who, plate=p)


@app.post("/api/check")
def check(data: Plate, r: Request):
    with transaction() as q:
        token, role = auth(q, r)
        q("DELETE FROM reviews WHERE token=? OR expires<=?", (token, now()))
        p = normalize(data.plate)
        decision, candidate, who = classify(q, p)
        if decision in ("fuzzy", "unknown"):
            key = secrets.token_urlsafe(20)
            q(
                "INSERT INTO reviews VALUES(?,?,?,?,?)",
                (key, token, p, candidate, now() + 120000),
            )
            return dict(
                plate=p, decision=decision, id=key, candidate=candidate, who=who
            )
        return record(q, role, p or "INVALID", decision, who)


@app.post("/api/review")
def review(data: Review, r: Request):
    with transaction() as q:
        token, role = auth(q, r)
        row = (
            q(
                "SELECT * FROM reviews WHERE id=? AND token=? AND expires>?",
                (data.id, token, now()),
            )
            .mappings()
            .first()
        )
        if not row:
            raise HTTPException(409, "Review expired. Check again.")
        p = row.plate
        kind, candidate, who = classify(q, p)
        if candidate != row.candidate or kind not in ("unknown", "fuzzy"):
            raise HTTPException(409, "Registry changed. Check again.")
        if data.action == "reject":
            decision = "reject"
        elif data.action == "confirm" and kind == "fuzzy":
            decision = "guard_confirm"
        elif (
            data.action in ("once", "temp") and kind == "unknown" and data.owner.strip()
        ):
            who = data.owner.strip()
            decision = "verified_" + data.action
            if data.action == "temp":
                q(
                    "INSERT OR REPLACE INTO passes VALUES(?,?,?)",
                    (p, who, now() + 86400000),
                )
        else:
            raise HTTPException(
                422, "Invalid review. Check the plate and visitor name."
            )
        q("DELETE FROM reviews WHERE id=?", (row.id,))
        return record(q, role, p, decision, who)


@app.post("/api/vehicles")
def register(data: Vehicle, r: Request):
    with transaction() as q:
        auth(q, r, True)
        p = normalize(data.plate)
        if not p or not data.owner.strip():
            raise HTTPException(422, "Check plate and owner.")
        if q("SELECT 1 FROM vehicles WHERE plate=?", (p,)).scalar():
            raise HTTPException(409, "Already registered.")
        q("DELETE FROM passes WHERE plate=?", (p,))
        q(
            "INSERT INTO vehicles VALUES (?,?,?,?)",
            (p, data.owner.strip(), data.desig, data.status),
        )
    return {"ok": True}


@app.post("/api/toggle")
def toggle(data: Vehicle, r: Request):
    with transaction() as q:
        auth(q, r, True)
        p = normalize(data.plate)
        q("UPDATE vehicles SET status=? WHERE plate=?", (data.status, p))
        q("DELETE FROM passes WHERE plate=?", (p,))
    return {"ok": True}


@app.post("/api/revoke")
def revoke(data: Plate, r: Request):
    with transaction() as q:
        auth(q, r)
        q("DELETE FROM passes WHERE plate=?", (normalize(data.plate),))
    return {"ok": True}


if __name__ == "__main__":

    def prompt(role):
        pw = getpass.getpass(f"New {role} password (12-256 characters): ")
        if len(pw) > 256 or pw != getpass.getpass("Confirm password: "):
            raise SystemExit("Invalid length or mismatch.")
        return pw

    setup(prompt("admin"), prompt("guard"))
    print("Demo database initialized.")
