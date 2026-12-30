import json
from datetime import date
from types import SimpleNamespace

import pytest

import main
from catalog import Listing
from merchant import parse_price, updated


def markup(*prices):
    course = {
        "@type": "Course",
        "name": "SQL",
        "hasCourseInstance": [
            {
                "offers": [
                    {"@type": "Offer", "priceCurrency": "INR", "price": x}
                    for x in prices
                ]
            }
        ],
    }
    return '<script type="application/ld+json">' + json.dumps(course) + "</script>"


def test_merchant_identity_currency_conflicts():
    assert parse_price(markup(0), "SQL") == 0
    assert parse_price(markup(749), "SQL") == 749
    for page in [
        markup(0, 749),
        markup(499).replace("INR", "USD"),
        markup(199).replace("SQL", "Python"),
    ]:
        with pytest.raises(ValueError):
            parse_price(page, "SQL")


def test_cache_and_fallback():
    x = Listing(
        title="SQL",
        provider="Test",
        source="https://example.test",
        verified=date.today(),
        price=100,
    )

    def cached(value):
        return updated([x], SimpleNamespace(mget=lambda keys: [value]))[0]

    assert cached(None).price == 100
    assert cached(json.dumps([50, str(date.today())])).price == 50
    assert cached(json.dumps([10, "2020-01-01"])).price == 100
    assert cached("broken").price == 100


def test_worker_alert(monkeypatch):
    monkeypatch.setattr(
        main.app.state, "worker_tick", main.time.monotonic() - 301, raising=False
    )
    assert main.health().status_code == 503
    main.app.state.worker_tick = main.time.monotonic()
    assert main.health()["status"] == "online"
