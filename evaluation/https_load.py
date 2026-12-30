"""Run only on the disposable HTTPS stack with the documented synthetic catalog."""

import json
import os
import secrets
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import quantiles

import httpx


def journey(context):
    samples = []
    with httpx.Client(
        base_url="https://127.0.0.1:8443/api/",
        verify=context,
        trust_env=False,
        timeout=20,
    ) as client:
        assert client.get("status").raise_for_status().json()["status"] == "ok"
        assert client.get("state").status_code == 401
        assert client.post("login", json={}).status_code == 403
        client.headers["x-study"] = "1"
        res = client.post(
            "login",
            json={
                "register": True,
                "email": secrets.token_hex(16) + "@example.test",
                "password": secrets.token_urlsafe(32),
            },
        ).raise_for_status()
        try:
            cookie = res.headers["set-cookie"].lower()
            assert all(x in cookie for x in ("secure", "httponly", "samesite=strict"))
            assert res.headers["strict-transport-security"]
            assert res.headers["cache-control"] == "no-store"
            for i in range(25):
                start = time.perf_counter()
                if i % 3 == 0:
                    client.get("state").raise_for_status()
                else:
                    budget = 800 if i % 2 else 400
                    (row,) = (
                        client.post("compare", json={"budget": budget})
                        .raise_for_status()
                        .json()
                    )
                    assert row["provider"] == "Fixture"
                    if budget == 800:
                        assert row["remaining"] == 300 and row["score"] is not None
                    else:
                        assert row["score"] is None and "Over budget" in row["reasons"]
                samples.append((time.perf_counter() - start) * 1000)
        finally:
            client.delete("account").raise_for_status()
        assert client.get("state").status_code == 401
    return samples


if __name__ == "__main__":
    context = ssl.create_default_context(
        cafile=str(Path(os.environ["TLS_DIR"]) / "fullchain.pem")
    )
    start = time.perf_counter()
    with ThreadPoolExecutor(8) as pool:
        times = [ms for batch in pool.map(journey, [context] * 8) for ms in batch]
    pct = quantiles(times, n=100)
    print(
        json.dumps(
            {
                "clients": 8,
                "requests": len(times),
                "p50_ms": round(pct[49], 2),
                "p95_ms": round(pct[94], 2),
                "p99_ms": round(pct[98], 2),
                "total_seconds_including_auth": round(time.perf_counter() - start, 2),
            }
        )
    )
