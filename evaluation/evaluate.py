"""Offline v2 component benchmark. Run from any directory with the API dependencies."""

import json
import os
import statistics
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
scratch = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + Path(scratch.name, "benchmark.db").as_posix(),
    GROQ_API_KEY="",
    HYBRID="0",
    MANAGED_SCHEMA="0",
    REDIS_URL="",
    CATALOG_PATH="",
    OTEL_EXPORTER_OTLP_ENDPOINT="",
)
from runtime import Goal, route, run
from storage import db, put
from study import Criteria, parse_goal, rank, schedule, search

facts = """mitochondria|supply cellular energy through respiration
ribosomes|assemble proteins
chloroplasts|capture sunlight for photosynthesis
osmosis|moves water across a selective barrier
enzymes|accelerate reactions
indexes|speed database lookups
transactions|group database operations
normalization|reduces redundancy
joins|combine records from related tables
deadlocks|involve circular waits
stacks|remove the latest arrival first
queues|serve the earliest arrival first
heaps|support priority retrieval
trees|represent hierarchies
graphs|connect vertices with edges
precision|measures relevance among retrieved items
recall|measures coverage of relevant items
regression|estimates continuous values
classification|predicts categories
clustering|groups similar examples
voltage|measures electric potential difference
resistance|opposes current
gravity|attracts masses
velocity|includes direction
acceleration|describes change in velocity""".splitlines()
corpus = [
    dict(
        ref=str(i), doc=str(i), page=1, name="Unit " + str(i), text=s.replace("|", " ")
    )
    for i, s in enumerate(facts)
]
names = [s.split("|")[0] for s in facts]
rows = []


def case(group, prompt, expected, fn):
    start = time.perf_counter()
    try:
        actual = fn()
        ok = actual == expected
    except Exception as e:
        actual = type(e).__name__
        ok = None
    rows.append(
        dict(
            id=f"v2-{len(rows) + 1:03}",
            category=group,
            prompt=prompt,
            expected=expected,
            actual=actual,
            passed=ok,
            ms=round((time.perf_counter() - start) * 1000, 3),
        )
    )


def bench():
    for i, name in enumerate(names):
        q = "What are " + name + "?"
        case(
            "direct retrieval",
            q,
            [str(i)],
            lambda: [v["ref"] for v in search(q, corpus, 1)],
        )
    for i in range(20):
        q = f"Compare {names[i]} and {names[i + 5]}"
        case(
            "two sources",
            q,
            sorted([str(i), str(i + 5)]),
            lambda: sorted(v["ref"] for v in search(q, corpus, 2)),
        )
    for noun in [
        "jupiter",
        "mozart",
        "whales",
        "architecture",
        "firewall",
        "auction",
        "inflation",
        "medieval",
        "calculus",
        "algebra",
        "matrix",
        "octopus",
        "architecture-design",
        "eclipses",
        "hydrogen",
        "compiler",
        "geology",
        "poetry",
        "meteorology",
        "chess",
    ]:
        q = "Explain " + noun
        case("abstention", q, [], lambda: search(q, corpus))
    for q, expected in [
        ("Teach calculus", "Ask"),
        ("Define a relationship", "Ask"),
        ("What is a cell?", "Ask"),
        ("Explain trees", "Explain"),
        ("Summarize chapter 2", "Summarize"),
        ("Summarise respiration", "Summarize"),
        ("Generate flashcards", "Flashcards"),
        ("One flashcard", "Flashcards"),
        ("Make a quiz", "Quiz"),
        ("Test me", "Quiz"),
        ("Assess my learning", "Quiz"),
        ("Plan this week", "Plan"),
        ("Revision schedule", "Plan"),
        ("Build a timetable", "Plan"),
        ("Compare two lectures", "Compare"),
        ("Compare notes", "Compare"),
        ("Course under ₹500", "Explore"),
        ("Find resources", "Explore"),
        ("Budget of 200", "Explore"),
        ("Any Python courses?", "Explore"),
    ]:
        case("routing", q, [expected], lambda: route(q))
    put("student", "document", dict(name="notes", chunks=corpus, status="Ready"))

    def events(goal):
        return [
            json.loads(v.split("data: ")[1])
            for v in run("student", goal)
            if v.startswith("event: done")
        ]

    for name in names[:20]:
        q = f"Quiz me on {name} and plan seven days at two hours per day"
        case(
            "workflow",
            q,
            ["quiz", "plan"],
            lambda: [x["kind"] for x in events(Goal(question=q))[0]["results"]],
        )
    for i, name in enumerate(names[:10]):
        thread = f"memory{i}"
        events(Goal(question=name, thread=thread))
        case(
            "memory",
            name + " → explain it",
            str(i),
            lambda: events(Goal(question="Explain it", thread=thread))[0]["sources"][0][
                "ref"
            ],
        )
    for budget in [500, 849, 1100, 1200, 1500]:
        for hours in [10, 24, 30]:
            q = f"Machine learning course ₹{budget} in {hours} days"
            expected = (
                "Machine learning foundations"
                if hours == 30 and budget >= 849
                else "Machine learning lab"
                if hours >= 24 and budget >= 1199
                else None
            )
            case(
                "ranking",
                q,
                expected,
                lambda: next(
                    (
                        x["title"]
                        for x in rank(parse_goal(q, Criteria()))
                        if not x["reasons"]
                    ),
                    None,
                ),
            )
    for n in range(1, 11):
        case(
            "constraints",
            f"{n} days, first day off",
            60 * n,
            lambda: sum(
                x["minutes"]
                for x in schedule(["SQL"], n + 1, 1, ["2026-01-01"], date(2026, 1, 1))
            ),
        )
    with (
        patch.dict(os.environ, {"GROQ_API_KEY": "fixture"}),
        patch("runtime.choose", side_effect=TimeoutError),
    ):
        for name in names[:10]:
            q = "Make flashcards about " + name
            case(
                "router timeout",
                q,
                "deck",
                lambda: events(Goal(question=q))[0]["results"][0]["kind"],
            )


if __name__ == "__main__":
    bench()
    report = dict(
        version="v2-offline",
        scope="Component fixtures, no live inference",
        git=os.getenv("GITHUB_SHA")
        or os.getenv("BUILD_REVISION", "local working tree"),
        total=len(rows),
        passed=sum(r["passed"] is True for r in rows),
        unavailable=sum(r["passed"] is None for r in rows),
        p50_ms=statistics.median(r["ms"] for r in rows),
        p95_ms=sorted(r["ms"] for r in rows)[int(0.95 * len(rows))],
    )
    print(report)
    for r in rows:
        if not r["passed"]:
            print(r)
    path = ROOT / "evaluation"
    (path / "report.json").write_text(json.dumps(dict(report, cases=rows), indent=2))
    with (path / "benchmark_history.jsonl").open("a") as out:
        out.write(json.dumps(report) + "\n")
    db.dispose()
    scratch.cleanup()
    sys.exit(report["passed"] != 150 or len(rows) != 150)
