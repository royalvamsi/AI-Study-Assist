import json
import pytest
from fastapi import HTTPException
from runs import execute
from runtime import Goal
from storage import items, put


def test_resume_after_tool_boundary():
    owner = "recovery-fixture"
    put(
        owner,
        "document",
        dict(
            name="notes",
            status="Ready",
            chunks=[
                dict(
                    text="Mitochondria supply energy inside living cells.",
                    ref="recover-1",
                    page=1,
                )
            ],
        ),
    )
    goal = Goal(question="Quiz me and plan revision")
    stream = execute(owner, goal)
    for event in stream:
        if event.startswith("event: tool_completed"):
            break
    stream.close()
    assert len(items(owner, "quiz")) == 1
    result = list(execute(owner, goal))
    assert "Reused completed Quiz" in "".join(result)
    assert len(items(owner, "quiz")) == 1
    assert len(items(owner, "plan")) == 1
    turn = json.loads(result[-1].split("data: ", 1)[1])
    replay = list(execute(owner, goal))
    assert json.loads(replay[-1].split("data: ", 1)[1])["id"] == turn["id"]
    with pytest.raises(HTTPException):
        execute(owner, goal.model_copy(update={"question": "changed"}))


def test_concurrent_claim_rejected():
    goal = Goal(question="Plan my week", mode="Plan")
    stream = execute("lease-fixture", goal)
    with pytest.raises(HTTPException):
        execute("lease-fixture", goal)
    list(stream)
