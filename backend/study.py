"""Pure tools shared by the API and the offline benchmark."""

import math
import re
from collections import Counter
from datetime import date, timedelta

from pydantic import BaseModel, Field


class Criteria(BaseModel):
    lowest_price: bool = False
    budget: int = Field(1500, ge=0, le=1000000)
    days: int = Field(30, ge=1, le=365)
    hours: float = Field(1, ge=0.25, le=16)
    certificate: bool = True
    projects: bool = True
    beginner: bool = True
    topic: str = Field("Machine learning", max_length=80)


# Synthetic catalog. No network prices or endorsements.
CATALOG = [
    ("Machine learning lab", "Juniper", 1199, 24, True, True, True),
    ("Machine learning in a weekend", "Atlas", 0, 9, False, True, True),
    ("Machine learning foundations", "Cedar", 849, 30, True, True, True),
    ("Machine learning bootcamp", "Atlas", 1899, 42, True, True, False),
    ("Machine learning theory", "Quartz", 499, 12, True, False, True),
    ("SQL and DBMS basics", "Cedar", 399, 8, True, True, True),
    ("Python projects", "Juniper", 599, 15, True, True, True),
    ("Python reference book", "Quartz", 0, 6, False, False, True),
]


def rank(c: Criteria, catalog=CATALOG):
    results = {}
    for title, provider, price, hours, cert, projects, beginner in catalog:
        key = (title.casefold().strip(), provider.casefold().strip())
        if not words(c.topic).intersection(words(title)):
            continue
        reasons = []
        capacity = c.days * c.hours
        if price is None or hours is None:
            reasons.append("Unknown price or duration")
        else:
            if price > c.budget:
                reasons.append("Over budget")
            if hours > capacity:
                reasons.append("Too long")
        for required, actual, label in [
            (c.certificate, cert, "Certificate"),
            (c.projects, projects, "Projects"),
            (c.beginner, beginner, "Beginner level"),
        ]:
            if required and not actual:
                reasons.append(
                    label + (" unverified" if actual is None else " missing")
                )
        score = (
            None
            if reasons
            else round(
                50 * (1 - price / max(1, c.budget))
                + 30 * (1 - hours / capacity)
                + 10 * bool(cert)
                + 10 * bool(projects),
                2,
            )
        )
        results[key] = dict(
            title=title,
            provider=provider,
            price=price,
            hours=hours,
            certificate=cert,
            projects=projects,
            beginner=beginner,
            reasons=reasons,
            score=score,
            remaining=None if reasons else c.budget - price,
            days=math.ceil(hours / c.hours) if hours else None,
        )
    return sorted(
        results.values(),
        key=lambda r: (r["score"] is None, -(r["score"] or 0), r["title"]),
    )


def parse_goal(q, defaults):
    text = q.lower().replace(",", "")
    for n, s in enumerate(
        [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
        ]
    ):
        text = re.sub(r"\b" + s + r"\b", str(n), text)
    data = defaults.model_dump()
    if re.search(r"\b(cheapest|lowest price|least expensive|best price)\b", text):
        data["lowest_price"] = True
    for field, pattern in [
        ("budget", r"(?:₹|rs\.?|inr|budget|under)\s*(\d+)"),
        ("hours", r"(\d+(?:\.\d+)?)\s*(?:hour|hr)"),
        ("days", r"(\d+)\s*days?"),
    ]:
        m = re.search(pattern, text)
        if m:
            data[field] = float(m[1])
    for k in ("certificate", "projects", "beginner"):
        if k.rstrip("s") in text:
            data[k] = True
    for topic in ("python", "machine learning", "sql", "dbms", "generative ai"):
        if topic in text:
            data["topic"] = topic
    return Criteria(**data)


def schedule(topics, days, hours, blocked=(), start=None):
    start = start or date.today()
    dates = [
        str(start + timedelta(days=i))
        for i in range(days)
        if str(start + timedelta(days=i)) not in blocked
    ]
    if not topics or not dates or len(topics) > len(dates) * int(hours * 4):
        raise ValueError("Allow at least 15 minutes per topic and one available day.")
    slots = max(len(topics), len(dates))
    tasks = []
    for i, d in enumerate(dates):
        group = range(i, slots, len(dates))
        for j in group:
            tasks.append(
                dict(
                    date=d,
                    topic=topics[j % len(topics)],
                    minutes=int(hours * 60) // len(group),
                    done=False,
                )
            )
    return tasks


def words(text):
    return set(re.findall(r"\w{2,}", text.casefold())) - set(
        [
            "the",
            "in",
            "an",
            "to",
            "of",
            "these",
            "this",
            "and",
            "please",
            "what",
            "where",
            "when",
            "why",
            "how",
            "does",
            "do",
            "are",
            "was",
            "for",
            "is",
            "me",
            "my",
            "from",
            "about",
            "explain",
            "notes",
            "summarize",
            "compare",
            "quiz",
            "flashcards",
            "on",
            "give",
            "it",
        ]
    )


def search(query, chunks, limit=5, hybrid=False):
    terms = words(query)
    if not chunks:
        return []
    counts = [Counter(re.findall(r"\w+", x["text"].lower())) for x in chunks]
    avg = sum(map(lambda x: sum(x.values()), counts)) / len(counts) or 1
    df = Counter(t for c in counts for t in c if t in terms)

    def score(c):
        return sum(
            math.log(1 + (len(counts) - df[t] + 0.5) / (df[t] + 0.5))
            * c[t]
            * 2.2
            / (c[t] + 1.2 * (0.25 + 0.75 * sum(c.values()) / avg))
            for t in terms
            if t in c
        )

    scores = list(map(score, counts))
    ids = sorted(
        (i for i, v in enumerate(scores) if v), key=scores.__getitem__, reverse=True
    )
    if hybrid:
        from rag import get_embedder, get_reranker

        vectors = list(get_embedder().embed([query] + [c["text"] for c in chunks]))
        dense = sorted(
            range(len(chunks)),
            key=lambda i: float(vectors[0] @ vectors[i + 1]),
            reverse=True,
        )
        fusion = Counter()
        for ranking in (dense, ids):
            for pos, i in enumerate(ranking[:30]):
                fusion[i] += 1 / (61 + pos)
        pool = [i for i, _ in fusion.most_common(16)]
        reranked = get_reranker().rerank(query, [chunks[i]["text"] for i in pool])
        ids = [i for _, i in sorted(zip(reranked, pool), reverse=True)]
    return [chunks[i] for i in ids[:limit]]


def practice(chunks, count, kind, difficulty="Medium"):
    rows = []
    for chunk in chunks:
        for sentence in re.split(r"(?<=[.!?])\s+|\n", chunk["text"]):
            terms = sorted(words(sentence), key=lambda w: (-len(w), w))
            if not terms or len(sentence) < 15 or len(sentence) > 450:
                continue
            term = terms[0]
            blank = re.sub(
                r"\b" + re.escape(term) + r"\b", "____", sentence, flags=re.IGNORECASE
            )
            choices = list(
                dict.fromkeys(
                    terms[: {"Easy": 2, "Medium": 4, "Hard": 5}.get(difficulty, 4)]
                )
            )
            if kind == "True/false":
                choices = ["True", "False"]
                if len(rows) % 2 and len(terms) > 1:
                    blank = blank.replace("____", terms[1])
                    term = "False"
                else:
                    blank = sentence
                    term = "True"
            elif kind != "Choice":
                choices = []
            rows.append(
                dict(
                    front=blank,
                    back=term,
                    options=sorted(choices),
                    source=chunk["name"],
                    page=chunk["page"],
                    explanation=sentence,
                )
            )
    return rows[:count]
