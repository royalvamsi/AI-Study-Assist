"""Run the production build and isolated API with explicit process lifetimes."""

import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

base = Path(__file__).resolve().parent


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return str(s.getsockname()[1])


def ready(url):
    for _ in range(50):
        try:
            with urlopen(url, timeout=1) as res:
                if res.status == 200:
                    return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError(url + " did not start")


def test():
    api, web = free_port(), free_port()
    with tempfile.TemporaryDirectory() as d:
        env = dict(
            os.environ,
            DEV_API="http://127.0.0.1:" + api,
            PREVIEW="http://127.0.0.1:" + web,
            DATABASE_URL=os.getenv("STUDY_DISPOSABLE_DB")
            or "sqlite:///" + Path(d, "test.db").as_posix(),
            REDIS_URL="",
            UPLOAD_BUCKET="",
            MANAGED_SCHEMA="0",
            WORKER_MODE="",
            CATALOG_PATH="",
            OTEL_EXPORTER_OTLP_ENDPOINT="",
            GROQ_API_KEY="",
            COOKIE_SECURE="0",
            HYBRID="0",
            ADMIN_TOKEN="",
        )
        processes = []
        try:
            for cmd in (
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "main:app",
                    "--app-dir",
                    "../backend",
                    "--port",
                    api,
                ],
                [
                    "node",
                    "node_modules/vite/bin/vite.js",
                    "preview",
                    "--port",
                    web,
                    "--host",
                    "127.0.0.1",
                    "--strictPort",
                ],
            ):
                processes.append(subprocess.Popen(cmd, cwd=base, env=env))
            ready(env["DEV_API"] + "/api/health")
            ready(env["PREVIEW"])
            subprocess.run(
                [
                    "node",
                    "node_modules/@playwright/test/cli.js",
                    "test",
                    "--reporter=list",
                    "--output=" + str(Path(d, "results")),
                ],
                cwd=base,
                env=env,
                check=True,
                timeout=120,
            )
        finally:
            for p in processes:
                if p.poll() is None:
                    p.terminate()
                p.wait(timeout=10)


if __name__ == "__main__":
    test()
