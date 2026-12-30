import os
import sys
import tempfile
from pathlib import Path


tmp = tempfile.TemporaryDirectory()
os.environ.update(
    PRODUCTION="0",
    DATABASE_URL="sqlite:///" + Path(tmp.name, "test.db").as_posix(),
    GROQ_API_KEY="",
    COOKIE_SECURE="0",
    HYBRID="0",
    REDIS_URL="",
    UPLOAD_BUCKET="",
    WORKER_MODE="",
    MANAGED_SCHEMA="0",
    CATALOG_PATH="",
    OTEL_EXPORTER_OTLP_ENDPOINT="",
)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def pytest_sessionfinish(session, exitstatus):
    from storage import db

    db.dispose()
    tmp.cleanup()
