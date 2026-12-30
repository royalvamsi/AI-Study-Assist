"""Paired synthetic decisions, scored against hand-labelled checkout totals."""

import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from catalog import Coupon, Listing, evaluate_entries
from study import Criteria, parse_goal


def evaluate():
    today = date.today()
    a = Listing(
        title="Python",
        provider="A",
        price=700,
        hours=10,
        certificate=True,
        projects=True,
        beginner=True,
        verified=today,
        source="https://a.test",
    )
    b = a.model_copy(update={"provider": "B", "price": 800})
    sale = Coupon(code="SAVE200", discount=200, expires=today)
    cases = [
        ("plain", {}, ("A", 700)),
        ("coupon", {"coupons": [sale]}, ("B", 600)),
        ("fees", {"price": 600, "fees": 150}, ("A", 700)),
        (
            "expired",
            {
                "coupons": [
                    sale.model_copy(update={"expires": today - timedelta(days=1)})
                ]
            },
            ("A", 700),
        ),
        (
            "minimum",
            {"coupons": [sale.model_copy(update={"minimum": 801})]},
            ("A", 700),
        ),
        (
            "no stacking",
            {"coupons": [sale, Coupon(code="MORE", discount=250, expires=today)]},
            ("B", 550),
        ),
        ("time constraint", {"price": 100, "hours": 40}, ("A", 700)),
        ("price vs speed", {"price": 750, "hours": 1}, ("A", 700)),
        ("stale", {"price": 100, "verified": today - timedelta(days=31)}, ("A", 700)),
    ]
    c = parse_goal("Cheapest Python course under ₹900", Criteria())
    scores = [0, 0]
    for name, data, expected in cases:
        entries = [a, b.model_copy(update=data)]
        for i in range(2):
            rows = evaluate_entries(
                c if i else Criteria(topic="python", budget=900),
                entries
                if i
                else [x.model_copy(update={"coupons": [], "fees": 0}) for x in entries],
            )
            choice = rows[0]
            correct = (choice["provider"], choice["price"]) == expected and not choice[
                "reasons"
            ]
            scores[i] += int(correct)
            if i and not correct:
                raise AssertionError(name)
    print(
        f"Synthetic checkout decisions: baseline {scores[0]}/{len(cases)}, candidate {scores[1]}/{len(cases)}"
    )


if __name__ == "__main__":
    evaluate()
