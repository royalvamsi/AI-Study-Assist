"""Single-instance free portfolio deployment behind the Render TLS edge."""

import os
import threading
import time
from contextlib import asynccontextmanager

import uvicorn
from alembic import command
from alembic.config import Config
from fastapi.staticfiles import StaticFiles


def serve():
    url = os.environ["DATABASE_URL"].replace(
        "postgresql://", "postgresql+psycopg://", 1
    )
    if not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("PostgreSQL required")
    os.environ["DATABASE_URL"] = url
    command.upgrade(Config("alembic.ini"), "head")
    from catalog import read_catalog
    from jobs import process, wake
    from main import app
    from merchant import refresh
    from storage import shared

    stop = threading.Event()
    app.state.worker_tick = time.monotonic()

    def prices():
        entries = read_catalog(os.environ["CATALOG_PATH"])
        while not stop.is_set():
            refresh(entries, shared, stop)
            stop.wait(3600)

    def worker():
        while not stop.is_set():
            try:
                shared.set("study:worker", "alive", ex=180)
                processed = process()
                app.state.worker_tick = time.monotonic()
                if not processed:
                    wake.wait(60)
                    wake.clear()
            except Exception:
                print("Background processing unavailable. Retrying.", flush=True)
                stop.wait(10)

    @asynccontextmanager
    async def lifespan(_):
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        threading.Thread(target=prices, daemon=True).start()
        try:
            yield
        finally:
            stop.set()
            wake.set()
            thread.join(timeout=5)

    app.router.lifespan_context = lifespan
    app.mount("/", StaticFiles(directory="public", html=True))

    @app.middleware("http")
    async def edge(request, call_next):
        if request.url.path == "/api/login":
            # Conservative instance-wide quota. Never trust a caller-supplied IP.
            request.scope["headers"] = [
                (k, v)
                for k, v in request.scope["headers"]
                if k.lower() != b"x-study-client"
            ] + [(b"x-study-client", b"portfolio")]
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "font-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'self'"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Strict-Transport-Security"] = "max-age=86400"
        return response

    uvicorn.run(
        app, host="0.0.0.0", port=int(os.getenv("PORT", "10000")), proxy_headers=False
    )


if __name__ == "__main__":
    serve()
