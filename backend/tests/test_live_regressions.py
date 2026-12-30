import json
from types import SimpleNamespace as NS
from unittest.mock import MagicMock

import pytest
from runtime import clean, choose
from grading import assess


def test_provider_citation():
    assert clean("December\u30101\u3011", [{}]) == "December[1]"
    assert clean("Unknown\u30104\u3011", [{}]) == "Unknown[invalid source]"


def test_resource_lookup_required(monkeypatch):
    fake = MagicMock()
    fake.with_options.return_value.chat.completions.create.return_value = NS(
        choices=[
            NS(message=NS(tool_calls=[NS(function=NS(name="Plan", arguments="{}"))]))
        ]
    )
    monkeypatch.setattr("runtime.get_groq_client", lambda: fake)
    assert choose("Find a Python course") == ["Explore", "Plan"]


def test_grading_quote_validation(monkeypatch):
    fake = MagicMock()
    create = fake.with_options.return_value.chat.completions.create
    monkeypatch.setattr("grading.get_groq_client", lambda: fake)
    q = {"front": "When?", "back": "December", "explanation": "Freezes in December."}
    create.return_value = NS(
        choices=[
            NS(
                message=NS(
                    content=json.dumps(
                        {
                            "score": 1,
                            "feedback": "Correct paraphrase.",
                            "quote": "Freezes in December.",
                        }
                    )
                )
            )
        ]
    )
    assert assess(q, "Twelfth month")["correct"]
    create.return_value.choices[0].message.content = json.dumps(
        {"score": 1, "feedback": "Correct.", "quote": "Invented evidence"}
    )
    with pytest.raises(ValueError):
        assess(q, "Never freezes")
