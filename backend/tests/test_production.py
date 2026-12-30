import json
from datetime import date

import httpx
import pytest

from catalog import read_catalog
from monitor import Monitor


def test_alert_retry_and_recovery():
    statuses = iter([503, 503, 503, 503, 503, 200, 200])
    sent = []

    def respond(request):
        if request.method == "GET":
            return httpx.Response(next(statuses), json={"status": "ok"})
        sent.append(json.loads(request.content)["text"])
        return httpx.Response(502 if len(sent) == 1 else 204)

    monitor = Monitor()
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        for i in range(7):
            monitor.poll(client, "https://service.test/status", "https://hook.test")
            if i < 2:
                assert not sent
    assert sent == ["AI Study Assist degraded"] * 2 + ["AI Study Assist recovered"]


@pytest.mark.parametrize(
    "source", ["http://example.test", "https://name@example.test", None]
)
def test_production_catalog_rejects_unsafe_or_empty(tmp_path, monkeypatch, source):
    monkeypatch.setenv("PRODUCTION", "1")
    path = tmp_path / "catalog.json"
    path.write_text(
        json.dumps(
            [
                {
                    "title": "Course",
                    "provider": "Test",
                    "source": source,
                    "verified": str(date.today()),
                }
            ]
            if source
            else []
        )
    )
    with pytest.raises(ValueError):
        read_catalog(path)
