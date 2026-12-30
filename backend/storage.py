import hashlib
import os
import secrets
import time
from collections import defaultdict, deque
from pathlib import Path
from threading import Lock

from dotenv import load_dotenv
from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import (
    JSON,
    Column,
    Float,
    Integer,
    LargeBinary,
    MetaData,
    String,
    Table,
    create_engine,
    delete,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
db = create_engine(os.getenv("DATABASE_URL", "sqlite:///study.db"), pool_pre_ping=True)
meta = MetaData()
users = Table(
    "accounts",
    meta,
    Column("email", String, primary_key=True),
    Column("password", String),
)
sessions = Table(
    "sessions",
    meta,
    Column("token", String, primary_key=True),
    Column("owner", String, index=True),
    Column("expires", Float),
)
records = Table(
    "records",
    meta,
    Column("id", String, primary_key=True),
    Column("owner", String, index=True),
    Column("kind", String),
    Column("created", Float),
    Column("data", JSON),
)
jobs = Table(
    "ingestion_jobs",
    meta,
    Column("id", String, primary_key=True),
    Column("owner", String, index=True),
    Column("payload", LargeBinary),
    Column("bucket", String),
    Column("extension", String),
    Column("lease", Float, index=True),
    Column("attempts", Integer),
)
if os.getenv("MANAGED_SCHEMA") != "1":
    meta.create_all(db)
shared = None
if os.getenv("REDIS_URL"):
    import redis

    shared = redis.Redis.from_url(
        os.environ["REDIS_URL"], socket_timeout=2, socket_connect_timeout=2
    )
hits = defaultdict(deque)
lock = Lock()


def throttle(key, limit):
    if shared is not None:
        counter = "study:quota:" + digest(key)
        count = shared.eval(
            "local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return n",
            1,
            counter,
        )
        if count > limit:
            raise HTTPException(429, "Try again in a minute.")
        return
    with lock:
        q = hits[key]
        now = time.monotonic()
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, "Try again in a minute.")
        q.append(now)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


class Account(str):
    """Carry the generation of this account through streamed work."""

    def __new__(cls, email, generation):
        obj = super().__new__(cls, email)
        obj.generation = generation
        return obj


def check_generation(con, owner):
    if isinstance(owner, Account):
        saved = con.scalar(
            select(users.c.password).where(users.c.email == owner).with_for_update()
        )
        if not saved or not secrets.compare_digest(owner.generation, saved[:32]):
            raise HTTPException(401, "Session expired.")


def auth(request: Request):
    with db.connect() as con:
        row = con.execute(
            select(sessions.c.owner, users.c.password)
            .join(users, users.c.email == sessions.c.owner)
            .where(
                sessions.c.token == digest(request.cookies.get("sid", "")),
                sessions.c.expires > time.time(),
            )
        ).first()
    if not row:
        raise HTTPException(401, "Please sign in.")
    return Account(row.owner, row.password[:32])


class Credentials(BaseModel):
    email: str = Field(max_length=180, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=10, max_length=128)
    signup: bool = Field(False, alias="register")


def login(body: Credentials, request: Request, response: Response):
    client = request.client.host
    if os.getenv("PRODUCTION") == "1":
        # Production publishes only Nginx, which replaces this header.
        client = request.headers.get("x-study-client")
        if not client:
            raise HTTPException(403, "Use the HTTPS gateway.")
    throttle("login:" + client, 20)
    email = body.email.strip().lower()
    with db.begin() as con:
        saved = con.scalar(select(users.c.password).where(users.c.email == email))
        salt = saved[:32] if saved else secrets.token_hex(16)
        encoded = (
            salt
            + hashlib.scrypt(
                body.password.encode(),
                salt=bytes.fromhex(salt),
                n=2**15,
                r=8,
                p=3,
                maxmem=67108864,
            ).hex()
        )
        if body.signup:
            try:
                con.execute(users.insert().values(email=email, password=encoded))
            except IntegrityError:
                raise HTTPException(409, "Unable to register. Try signing in.")
        elif not saved or not secrets.compare_digest(encoded, saved):
            raise HTTPException(401, "Invalid email or password.")
        token = secrets.token_urlsafe(36)
        con.execute(delete(sessions).where(sessions.c.expires <= time.time()))
        con.execute(
            sessions.insert().values(
                token=digest(token), owner=email, expires=time.time() + 86400
            )
        )
    response.set_cookie(
        "sid",
        token,
        httponly=True,
        samesite="strict",
        secure=os.getenv("COOKIE_SECURE") == "1",
        max_age=86400,
    )
    return {"email": email}


def put(owner, kind, data, id=None):
    with db.begin() as con:
        check_generation(con, owner)
        if id:
            result = con.execute(
                update(records)
                .where(
                    records.c.owner == owner, records.c.id == id, records.c.kind == kind
                )
                .values(data=data)
            )
            if not result.rowcount:
                raise HTTPException(404, "Record unavailable.")
        else:
            id = secrets.token_hex(16)
            con.execute(
                records.insert().values(
                    owner=owner, kind=kind, id=id, data=data, created=time.time()
                )
            )
    return id


def items(owner, kind=None, id=None):
    q = select(records).where(records.c.owner == owner)
    if kind:
        q = q.where(records.c.kind == kind)
    if id:
        q = q.where(records.c.id == id)
    with db.connect() as con:
        check_generation(con, owner)
        return [
            dict(r.data, id=r.id, kind=r.kind, created=r.created)
            for r in con.execute(q.order_by(records.c.created.desc()))
        ]


def get(owner, id, kind=None):
    rows = items(owner, kind, id)
    if not rows:
        raise HTTPException(404, "Record unavailable.")
    return rows[0]


def remove(owner, id):
    with db.begin() as con:
        check_generation(con, owner)
        con.execute(delete(jobs).where(jobs.c.owner == owner, jobs.c.id == id))
        con.execute(delete(records).where(records.c.owner == owner, records.c.id == id))
