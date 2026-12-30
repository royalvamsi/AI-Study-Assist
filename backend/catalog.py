"""Operator-provided snapshots. Never fetch a URL supplied by a model."""

import os
from datetime import date
from pathlib import Path

from pydantic import BaseModel, Field, HttpUrl, TypeAdapter, field_validator

from study import rank, words


class Coupon(BaseModel):
    code: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    minimum: int = Field(0, ge=0)
    discount: int = Field(gt=0)
    expires: date


class Listing(BaseModel):
    merchant_name: str | None = None
    refreshed: bool = False
    title: str = Field(min_length=2, max_length=180)
    provider: str = Field(min_length=1, max_length=100)
    price: int | None = Field(None, ge=0)
    fees: int = Field(0, ge=0)
    coupons: list[Coupon] = Field(default_factory=list, max_length=50)
    hours: float | None = Field(None, gt=0, allow_inf_nan=False)
    certificate: bool | None = None
    projects: bool | None = None
    beginner: bool | None = None
    currency: str = "INR"
    source: HttpUrl
    verified: date
    language: str = "English"
    topics: list[str] = Field(default_factory=list, max_length=30)
    prerequisites: str = ""

    @field_validator("title", "provider")
    @classmethod
    def normalize(cls, s):
        s = " ".join(s.split())
        if not s:
            raise ValueError("Missing label")
        return s


def read_catalog(path):
    entries = TypeAdapter(list[Listing]).validate_json(Path(path).read_bytes())
    if os.getenv("PRODUCTION") == "1":
        if not entries or any(
            x.source.scheme != "https" or x.source.username or x.source.password
            for x in entries
        ):
            raise ValueError("Provide a nonempty catalog with HTTPS sources.")
    return entries


def checkout(x, today):
    if x.price is None:
        return None, None
    offers = [o for o in x.coupons if o.minimum <= x.price and o.expires >= today]
    best = max(offers, key=lambda o: o.discount, default=None)
    return max(0, x.price - (best.discount if best else 0)) + x.fees, best


def compare_catalog(c):
    path = os.getenv("CATALOG_PATH")
    if not path:
        results = rank(c)
        return order_results(results, c)
    entries = read_catalog(path)
    if os.getenv("WORKER_MODE") == "bundled":
        from merchant import updated
        from storage import shared

        entries = updated(entries, shared)
    return evaluate_entries(c, entries)


def evaluate_entries(c, entries):
    latest = {}
    conflicts = set()
    for x in sorted(entries, key=lambda r: r.verified):
        key = (x.title.casefold(), x.provider.casefold())
        if key in latest and latest[key].verified == x.verified and latest[key] != x:
            conflicts.add((key, x.verified))
        latest[key] = x
    results = []
    for key, x in latest.items():
        if not words(c.topic) or not words(c.topic).issubset(
            words(" ".join([x.title, *x.topics]))
        ):
            continue
        total, offer = checkout(x, date.today())
        row = rank(
            c.model_copy(update={"topic": x.title}),
            [
                (
                    x.title,
                    x.provider,
                    total,
                    x.hours,
                    x.certificate,
                    x.projects,
                    x.beginner,
                )
            ],
        )
        if not row:
            continue
        r = row[0]
        r.update(
            advertised=bool(x.merchant_name),
            refreshed=x.refreshed,
            list_price=x.price,
            fees=x.fees,
            coupon=offer.code if offer else None,
            savings=min(x.price, offer.discount) if offer else 0,
            source=str(x.source),
            verified=str(x.verified),
            language=x.language,
            prerequisites=x.prerequisites,
            currency=x.currency,
        )
        if (key, x.verified) in conflicts:
            r["reasons"].append("Conflicting listings")
        if x.currency != "INR":
            r["reasons"].append("Currency mismatch")
        if not 0 <= (date.today() - x.verified).days <= 30:
            r["reasons"].append("Price needs verification")
        if r["reasons"]:
            r.update(score=None, remaining=None)
        results.append(r)
    return order_results(results, c)


def order_results(results, c):
    for row in results:
        row["lowest_price"] = c.lowest_price
    return sorted(
        results,
        key=lambda r: (
            r["score"] is None,
            (r["price"] or 0) if c.lowest_price else 0,
            -(r["score"] or 0),
            r["title"],
            r["provider"],
        ),
    )
