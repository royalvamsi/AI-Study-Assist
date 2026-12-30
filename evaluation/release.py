"""Independent fixture set and concurrent ASGI checks. No production records or network."""

import sys
import os
import tempfile
import json
import math
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from statistics import mean, median
from fastapi.testclient import TestClient

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
tmp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + Path(tmp.name, "probe.db").as_posix(),
    GROQ_API_KEY="",
    HYBRID="0",
    REDIS_URL="",
    COOKIE_SECURE="0",
    CATALOG_PATH="",
    UPLOAD_BUCKET="",
    MANAGED_SCHEMA="0",
    WORKER_MODE="",
    OTEL_EXPORTER_OTLP_ENDPOINT="",
)
from main import app
from storage import db
from study import search

sources = [
    "Lake Aster has a depth of 42 metres. It freezes in December.",
    "Lake Birch has a depth of 17 metres and contains freshwater.",
    "Research site Cedar records wind speed at noon.",
    "Research site Delta records rainfall each morning.",
    "Survey teams must wear helmets near the cliffs.",
    "The coastal relay transmits observations on channel 14.",
    "Solar panels power the relay during daylight.",
    "Reserve batteries power the station for twelve hours.",
]
cases = [
    ("What freezes in December?", [0]),
    ("Which lake contains freshwater?", [1]),
    ("Compare depth of Aster and Birch", [0, 1]),
    ("Which site records wind speed?", [2]),
    ("Where is morning rainfall measured?", [3]),
    ("What do teams wear near cliffs?", [4]),
    ("Which channel transmits observations?", [5]),
    ("What powers the relay during daylight?", [6]),
    ("How long can reserve batteries power the station?", [7]),
    ("What is the salinity of the ocean?", []),
    ("What is the orbital period of Mars?", []),
    ("Who founded the university?", []),
]


def benchmark():
    chunks = [{"text": text, "ref": i} for i, text in enumerate(sources)]
    rows = []
    for question, expected in cases:
        actual = [c["ref"] for c in search(question, chunks, 3)]
        hits = [i for i, item in enumerate(actual) if item in expected]
        rows.append(
            dict(
                question=question,
                expected=expected,
                actual=actual,
                recall=len(hits) / len(expected) if expected else None,
                precision=len(hits) / len(actual) if actual else 0,
                rr=1 / (1 + hits[0]) if hits else 0,
                ndcg=sum(1 / math.log2(i + 2) for i in hits)
                / sum(1 / math.log2(i + 2) for i in range(len(expected)))
                if expected
                else None,
            )
        )
    scores = {
        metric: mean(row[metric] for row in rows if row["expected"])
        for metric in ("precision", "recall", "rr", "ndcg")
    }
    scores["abstention"] = mean(
        not row["actual"] for row in rows if not row["expected"]
    )
    return dict(scores=scores, cases=rows, documents=sources)


def client(i):
    c = TestClient(app, headers={"x-study": "1"})
    c.post(
        "/api/login",
        json=dict(email=f"qa{i}@example.test", password="local-qa-only", register=True),
    ).raise_for_status()
    c.post(
        "/api/upload",
        files={
            "file": ("field.txt", f"Field notes for observer number {i} in research.")
        },
    ).raise_for_status()
    times = []
    for _ in range(10):
        start = time.perf_counter()
        response = c.post(
            "/api/run", json={"mode": "Ask", "question": "Field notes"}
        ).raise_for_status()
        last = json.loads(response.text.split("event: done\ndata: ")[-1])
        assert (
            len(last["sources"]) == 1 and f"number {i} " in last["sources"][0]["text"]
        )
        times.append((time.perf_counter() - start) * 1000)
    c.delete("/api/account").raise_for_status()
    c.close()
    return times


if __name__ == "__main__":
    try:
        result = benchmark()
        with ThreadPoolExecutor(6) as pool:
            times = sorted(t for batch in pool.map(client, range(6)) for t in batch)
        result["local_asgi"] = dict(
            concurrency=6,
            requests=len(times),
            p50_ms=median(times),
            p95_ms=times[math.ceil(len(times) * 0.95) - 1],
        )
        print(result["scores"], result["local_asgi"])
        (root / "evaluation" / "release.json").write_text(json.dumps(result, indent=2))
    finally:
        db.dispose()
        tmp.cleanup()
