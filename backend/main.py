import json
import os
import secrets
import time
from pathlib import Path
from typing import Annotated, Literal

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, text

from catalog import compare_catalog, read_catalog
from guardrails import check_input_guardrails
from jobs import check_format, enqueue, process
from runs import execute as execute_run
from runtime import Goal
from storage import (
    auth,
    check_generation,
    db,
    digest,
    get,
    items,
    jobs,
    login,
    put,
    records,
    remove,
    sessions,
    shared,
    throttle,
    users,
)
from study import Criteria
from telemetry import instrument

os.environ.setdefault("CATALOG_PATH", str(Path(__file__).with_name("offers.json")))
production = os.getenv("PRODUCTION") == "1"
if production:
    if shared is None or os.getenv("COOKIE_SECURE") != "1":
        raise RuntimeError("Production requires Redis and secure cookies.")
    read_catalog(os.environ["CATALOG_PATH"])
app = FastAPI(
    title="AI Study Assist",
    version="2.0",
    openapi_url=None if production else "/openapi.json",
)
User = Annotated[str, Depends(auth)]
app.post("/api/login")(login)


@app.middleware("http")
async def boundary(request: Request, call_next):
    if request.method != "GET" and request.headers.get("x-study") != "1":
        return JSONResponse({"detail": "Unsupported request"}, 403)
    length = request.headers.get("content-length", "0")
    if not length.isdecimal() or len(length) > 12:
        return JSONResponse({"detail": "Invalid request size."}, 400)
    if int(length) > 11000000:
        return JSONResponse({"detail": "Maximum size is 10 MB."}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/api/health")
def health():
    tick = getattr(app.state, "worker_tick", None)
    if tick is not None and time.monotonic() - tick > 300:
        return JSONResponse({"status": "worker unavailable"}, 503)
    return {"status": "online"}


@app.get("/api/status")
def status():
    """Public uptime probe. Keep operational details and user data private."""
    try:
        ready()
        if production:
            if not shared.exists("study:worker"):
                raise RuntimeError("Worker heartbeat expired")
            with db.connect() as con:
                if con.scalar(
                    text(
                        "select 1 from ingestion_jobs j join records r on r.id=j.id "
                        "where r.created < :cutoff limit 1"
                    ),
                    {"cutoff": time.time() - 1800},
                ):
                    raise RuntimeError("Queue stalled")
    except Exception:
        return JSONResponse({"status": "degraded"}, 503)
    return {"status": "ok"}


@app.get("/api/ready")
def ready():
    with db.connect() as con:
        con.execute(text("select 1 from ingestion_jobs limit 1"))
    if shared is not None:
        shared.ping()
    return {"storage": "online", "generation": bool(os.getenv("GROQ_API_KEY"))}


@app.post("/api/logout")
def logout(request: Request, response: Response, user: User):
    with db.begin() as con:
        con.execute(
            delete(sessions).where(sessions.c.token == digest(request.cookies["sid"]))
        )
    response.delete_cookie("sid")
    return {}


@app.delete("/api/account")
def erase(user: User, response: Response):
    response.delete_cookie("sid")
    with db.begin() as con:
        check_generation(con, user)
        for table in (sessions, jobs, records):
            con.execute(delete(table).where(table.c.owner == user))
        con.execute(delete(users).where(users.c.email == user))
    return {}


def public(row):
    if row["kind"] == "quiz":
        row["questions"] = [
            dict(front=q["front"], options=q["options"]) for q in row["questions"]
        ]
    return row


@app.get("/api/state")
def state(user: User):
    rows = items(user)
    for row in rows:
        if row["kind"] == "document":
            row["count"] = len(row.pop("chunks", []))
    return dict(
        email=user, live=bool(os.getenv("GROQ_API_KEY")), rows=list(map(public, rows))
    )


@app.get("/api/export")
def export(user: User):
    return list(map(public, items(user)))


@app.get("/api/document/{id}")
def preview(id: str, user: User):
    return get(user, id, "document")


@app.delete("/api/item/{id}")
def discard(id: str, user: User):
    get(user, id)
    remove(user, id)
    return {}


@app.post("/api/upload")
def upload(user: User, file: UploadFile, tasks: BackgroundTasks):
    throttle("upload:" + user, 25)
    name = Path(file.filename or "").name[:180]
    ext = name.rsplit(".", 1)[-1].lower()
    if ext not in ("pdf", "docx", "pptx", "txt", "md", "jpg", "jpeg", "png"):
        raise HTTPException(415, "Unsupported file.")
    raw = file.file.read(10000001)
    if not raw or len(raw) > 10000000:
        raise HTTPException(413, "Choose a nonempty file under 10 MB.")
    check_format(raw, ext)
    signature = digest_bytes(raw)
    for row in items(user, "document"):
        if row["signature"] == signature and not row["status"].startswith("Failed"):
            return {"id": row["id"]}
    data = dict(name=name, signature=signature, status="Uploaded")
    id = enqueue(user, data, raw, ext)
    if os.getenv("WORKER_MODE") == "bundled":
        from jobs import wake

        wake.set()
    elif os.getenv("WORKER_MODE") != "external":
        tasks.add_task(process, id)
    return {"id": id}


def digest_bytes(raw):
    import hashlib

    return hashlib.sha256(raw).hexdigest()


@app.post("/api/run")
def execute(goal: Goal, user: User):
    throttle("run:" + user, 30)
    check = check_input_guardrails(goal.question)
    if not check["safe"]:
        raise HTTPException(422, check["reason"])
    for id in goal.documents:
        get(user, id, "document")
    return StreamingResponse(
        instrument(execute_run(user, goal)),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no"},
    )


@app.post("/api/compare")
def compare(criteria: Criteria, user: User):
    return compare_catalog(criteria)


class Edit(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=180)
    favorite: bool | None = None
    feedback: Literal["helpful", "unhelpful"] | None = None
    index: int | None = Field(None, ge=0)
    answer: str | None = Field(None, max_length=500)
    rating: Literal["Again", "Hard", "Good", "Easy"] | None = None
    front: str | None = Field(None, max_length=500)
    back: str | None = Field(None, max_length=500)
    date: str | None = Field(None, pattern=r"^\d{4}-\d\d-\d\d$")


@app.patch("/api/item/{id}")
def edit(id: str, e: Edit, user: User):
    row = get(user, id)
    kind = row["kind"]
    row.update(
        e.model_dump(exclude_none=True, include={"name", "favorite", "feedback"})
    )
    if e.index is not None:
        values = row.get("questions", row.get("tasks", []))
        if e.index >= len(values):
            raise HTTPException(422, "Invalid item.")
        q = values[e.index]
        if kind == "quiz" and e.answer is not None:
            result = dict(
                correct=e.answer.strip().casefold() == q["back"].casefold(),
                topic=q["source"],
                quiz=id,
                index=e.index,
                answer=e.answer,
            )
            if q.get("rubric"):
                from study import words

                keywords = set(q["rubric"])
                missing = keywords - words(e.answer)
                coverage = round(1 - len(missing) / len(keywords), 2)
                result.update(
                    coverage=coverage, missing=sorted(missing), correct=coverage >= 0.75
                )
            if q.get("rubric") and os.getenv("GROQ_API_KEY") and e.answer.strip():
                from grading import assess

                throttle("grade:" + user, 20)
                try:
                    result.update(assess(q, e.answer))
                except Exception:
                    result["assessment"] = "Term coverage fallback"
            put(user, "attempt", result)
            return dict(result, **q)
        if kind == "plan":
            if e.date:
                from datetime import date

                try:
                    date.fromisoformat(e.date)
                except ValueError:
                    raise HTTPException(422, "Invalid date.")
                if e.date not in {t["date"] for t in values} or e.date in row.get(
                    "blocked", []
                ):
                    raise HTTPException(
                        422, "Choose an available study day in the plan."
                    )
                used = sum(
                    t["minutes"] for t in values if t is not q and t["date"] == e.date
                )
                if used + q["minutes"] > row.get("capacity", 0):
                    swap = next(
                        (
                            t
                            for t in values
                            if t["date"] == e.date
                            and t["minutes"] == q["minutes"]
                            and not t["done"]
                        ),
                        None,
                    )
                    if swap:
                        swap["date"] = q["date"]
                        used -= swap["minutes"]
                if used + q["minutes"] > row.get("capacity", 0):
                    raise HTTPException(422, "That day is already full.")
                q["date"] = e.date
            else:
                q["done"] = not q["done"]
        if kind == "deck":
            if e.front and e.back:
                q.update(front=e.front, back=e.back)
            if e.rating:
                factor = {"Again": 0, "Hard": 1.2, "Good": 2, "Easy": 4}[e.rating]
                q["interval"] = (
                    max(1, round(q.get("interval", 1) * factor)) if factor else 0
                )
                q["due"] = time.time() + (q["interval"] * 86400 or 60)
                put(user, "review", dict(deck=id, index=e.index, rating=e.rating))
    put(user, kind, row, id)
    return public(row)


class Profile(BaseModel):
    personalize: bool = True
    reminders: bool = False
    name: str = Field("", max_length=60)
    goals: str = Field("", max_length=400)
    style: str = Field("", max_length=100)
    exam: str = Field("", max_length=20)


@app.post("/api/profile")
def profile(p: Profile, user: User):
    if p.exam:
        from datetime import date

        try:
            date.fromisoformat(p.exam)
        except ValueError:
            raise HTTPException(422, "Invalid exam date.")
    previous = items(user, "profile")
    return put(user, "profile", p.model_dump(), previous[0]["id"] if previous else None)


@app.delete("/api/history/{kind}")
def clear_history(kind: Literal["turn", "review", "attempt", "profile"], user: User):
    with db.begin() as con:
        check_generation(con, user)
        con.execute(
            delete(records).where(
                records.c.owner == user,
                records.c.kind.in_([kind, "run"] if kind == "turn" else [kind]),
            )
        )
    return {}


@app.post("/api/card")
def card(e: Edit, user: User):
    if not e.front or not e.back:
        raise HTTPException(422, "Both sides required.")
    return put(
        user,
        "deck",
        dict(name=e.name or e.front[:60], questions=[dict(front=e.front, back=e.back)]),
    )


@app.get("/api/evaluation")
def evaluation(request: Request, user: User):
    secret = os.getenv("ADMIN_TOKEN", "")
    if len(secret) < 24 or not secrets.compare_digest(
        secret, request.headers.get("x-admin", "")
    ):
        raise HTTPException(403, "Administrator only.")
    path = Path(__file__).resolve().parents[1] / "evaluation" / "report.json"
    return json.loads(path.read_text()) if path.exists() else {}
