"""Print a synthetic catalog for disposable HTTPS checks."""

import json
from datetime import date, timedelta

if __name__ == "__main__":
    print(
        json.dumps(
            [
                {
                    "title": "Machine learning",
                    "provider": "Fixture",
                    "price": 650,
                    "fees": 50,
                    "hours": 8,
                    "certificate": True,
                    "projects": True,
                    "beginner": True,
                    "source": "https://example.test/course",
                    "verified": str(date.today()),
                    "coupons": [
                        {
                            "code": "SAVE200",
                            "discount": 200,
                            "expires": str(date.today() + timedelta(days=2)),
                        }
                    ],
                }
            ]
        )
    )
