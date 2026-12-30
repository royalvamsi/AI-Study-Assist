"""Opt-in synthetic Groq check. Can incur provider charges."""

import os, sys, tempfile, json
from pathlib import Path
from dotenv import load_dotenv

root = Path(__file__).resolve().parents[1]
load_dotenv(root / ".env")
if not os.getenv("GROQ_API_KEY") or "--run-live" not in sys.argv:
    sys.exit(
        "Configure GROQ_API_KEY locally and pass --run-live to authorize requests."
    )
sys.path.insert(0, str(root / "backend"))
with tempfile.TemporaryDirectory() as d:
    os.environ.update(
        DATABASE_URL="sqlite:///" + Path(d, "test.db").as_posix(),
        HYBRID="0",
        MANAGED_SCHEMA="0",
        REDIS_URL="",
        OTEL_EXPORTER_OTLP_ENDPOINT="",
    )
    from storage import put, db
    from runtime import Goal, run

    results = []
    try:
        put(
            "probe",
            "document",
            dict(
                status="Ready",
                name="Field notes",
                chunks=[
                    dict(
                        text="Lake Aster freezes in December. Lake Birch remains warm.",
                        ref="a",
                        page=1,
                    )
                ],
            ),
        )
        for prompt in [
            "When does Lake Aster freeze?",
            "Create a quiz about Lake Aster",
            "Find a beginner machine learning course under 1500 in 30 days",
            "What is the population of Mars?",
        ]:
            events = list(run("probe", Goal(question=prompt, count=1)))
            assert events[-1].startswith("event: done")
            turn = json.loads(events[-1].split("data: ", 1)[1])
            assert not any("unavailable" in e or "local practice" in e for e in events)
            if "quiz" in prompt:
                assert any(x["kind"] == "quiz" for x in turn["results"])
            elif "freeze" in prompt:
                assert "december" in turn["answer"].lower() and "[1]" in turn["answer"], turn["answer"]
            elif "course" in prompt:
                assert any(x["kind"] == "comparison" for x in turn["results"])
            else:
                assert not turn["sources"] and "supporting evidence" in turn["answer"]
            results.append(
                dict(
                    task=prompt,
                    passed=True,
                    model=turn["model"],
                    duration_ms=turn["duration_ms"],
                    usage=turn["usage"],
                )
            )
            print("Passed:", prompt, turn["usage"])
        from grading import assess

        question = {
            "front": "When does Aster freeze?",
            "back": "December",
            "explanation": "Lake Aster freezes in December.",
        }
        for answer, expected in [
            ("It freezes in the twelfth month of the year.", True),
            ("It never freezes.", False),
        ]:
            result = assess(question, answer)
            assert result["correct"] == expected
            results.append(
                dict(
                    task="Rubric assessment",
                    passed=True,
                    expected=expected,
                    score=result["score"],
                    usage=result["usage"],
                )
            )
            print("Rubric passed", expected, result["score"])
        (root / "evaluation" / "live-report.json").write_text(
            json.dumps(
                {
                    "scope": "Synthetic free-tier checks, no user documents",
                    "cases": results,
                },
                indent=2,
            )
        )
    finally:
        db.dispose()
