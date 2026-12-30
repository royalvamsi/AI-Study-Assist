import json
import time
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import update, select
from storage import db, jobs, get, remove
import jobs as worker
from catalog import compare_catalog
from study import Criteria
from telemetry import summarize


def test_leases_and_recovery():
    key = worker.enqueue(
        "fixture",
        {"name": "demo.txt", "status": "Uploaded"},
        b"An example sentence for study.",
        "txt",
    )
    with db.begin() as con:
        con.execute(update(jobs).where(jobs.c.id == key).values(lease=time.time() + 60))
    assert not worker.process(key)
    with db.begin() as con:
        con.execute(update(jobs).where(jobs.c.id == key).values(lease=time.time() - 1))
    with ThreadPoolExecutor(4) as pool:
        assert sum(pool.map(worker.process, [key] * 4)) == 1
    assert get("fixture", key)["status"] == "Ready"
    remove("fixture", key)
    db.dispose()


def test_deleted_job():
    key = worker.enqueue("fixture", {"name": "delete.txt"}, b"Remove this input", "txt")
    remove("fixture", key)
    assert not worker.process(key)
    with db.connect() as con:
        assert not con.scalar(select(jobs.c.id).where(jobs.c.id == key))


def test_snapshot(tmp_path, monkeypatch):
    x = dict(
        title="Machine learning",
        provider="Sample",
        source="https://example.org",
        verified=str(date.today()),
        hours=10,
        price=100,
        projects=True,
        certificate=True,
        beginner=True,
    )
    path = tmp_path / "catalog.json"
    path.write_text(
        json.dumps(
            [
                x,
                dict(
                    x,
                    title="Machine learning A",
                    verified=str(date.today() - timedelta(days=31)),
                ),
                dict(x, title="Machine learning B", currency="USD"),
                dict(x, title="Machine learning C"),
                dict(x, title="Machine learning C", price=200),
            ]
        )
    )
    monkeypatch.setenv("CATALOG_PATH", str(path))
    result = compare_catalog(Criteria())
    assert len(result) == 4
    assert [r["title"] for r in result if r["score"] is not None] == [
        "Machine learning"
    ]


def test_cost(monkeypatch):
    monkeypatch.setenv("INPUT_USD_PER_MILLION", "1")
    monkeypatch.setenv("OUTPUT_USD_PER_MILLION", "2")
    assert "estimated_usd" not in summarize([None])
    assert summarize([{"input": 100, "output": 200}])["estimated_usd"] == 0.0005
