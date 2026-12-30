from types import SimpleNamespace
from unittest.mock import MagicMock
from telemetry import usage_of
from jobs import enqueue, process
from storage import remove, get


def test_usage_metadata():
    assert usage_of(
        SimpleNamespace(
            x_groq=SimpleNamespace(
                usage=SimpleNamespace(prompt_tokens=13, completion_tokens=2)
            )
        )
    ) == {"input": 13, "output": 2}
    assert usage_of(SimpleNamespace()) is None


def test_object_storage_adapter(monkeypatch):
    client = MagicMock()
    client.get_object.return_value = {"Body": MagicMock()}
    client.get_object.return_value[
        "Body"
    ].read.return_value = b"Active recall improves learning."
    monkeypatch.setenv("UPLOAD_BUCKET", "test-bucket")
    monkeypatch.setattr("jobs.objects", lambda: client)
    key = enqueue(
        "local",
        {"name": "test.txt", "status": "Uploaded"},
        b"Active recall improves learning.",
        "txt",
    )
    assert process(key)
    assert get("local", key)["status"] == "Ready"
    client.delete_object.assert_called_once_with(
        Bucket="test-bucket", Key="pending/" + key
    )
    remove("local", key)


def test_citation_check():
    from evidence import inspect_answer

    result = inspect_answer("It is 23 km long [1].", [{"text": "Length: 15 km"}])
    assert result["unmatched_numbers"] == ["23"]


def test_stale_account():
    import pytest
    from fastapi import HTTPException
    from storage import Account, put

    with pytest.raises(HTTPException):
        put(
            Account("deleted@example.test", "old-generation"),
            "turn",
            {"answer": "old reply"},
        )
