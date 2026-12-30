"""Paired offline comparisons on auditable subsets of the fixture collection."""

from evaluate import corpus, names, search, db, scratch, rank, Criteria, route, ROOT
import json
from statistics import mean
from time import perf_counter
from retrieval_cache import lookup


def trial(name, fixtures, baseline, candidate):
    results = {"experiment": name, "cases": len(fixtures)}
    for label, fn in (("baseline", baseline), ("candidate", candidate)):
        start = perf_counter()
        hits = [fn(case) == expected for case, expected in fixtures]
        results[label] = dict(
            success=mean(hits),
            ms_per_case=round(1000 * (perf_counter() - start) / len(hits), 4),
            misses=[str(x) for (x, _), ok in zip(fixtures, hits) if not ok],
        )
    return results


queries = [
    ("Compare " + names[i] + " and " + names[i + 5], sorted([str(i), str(i + 5)]))
    for i in range(20)
]
budgets = [
    (b, "Machine learning foundations" if b >= 849 else None)
    for b in [0, 300, 500, 848, 849, 900, 1000, 1200, 1500]
]
workflow = [("Quiz me and plan revision for " + s, ["Quiz", "Plan"]) for s in names]
memory = [(s, [str(i)]) for i, s in enumerate(names)]


def refs(rows):
    return sorted(c["ref"] for c in rows)


def recommendation(b, strict):
    c = Criteria(budget=b, certificate=strict, projects=strict)
    return next((x["title"] for x in rank(c) if not x["reasons"]), None)


if __name__ == "__main__":
    for q, _ in memory:
        lookup("fixture", q, corpus, False)
    rows = [
        trial(
            "top one versus top two on paired subjects",
            queries,
            lambda q: refs(search(q, corpus, 1)),
            lambda q: refs(search(q, corpus, 2)),
        ),
        trial(
            "single tool versus multi-tool local routing",
            workflow,
            lambda q: route(q)[:1],
            route,
        ),
        trial(
            "standalone versus context-expanded follow-up",
            memory,
            lambda q: refs(search("explain it", corpus, 1)),
            lambda q: refs(search(q + " explain it", corpus, 1)),
        ),
        trial(
            "unconstrained versus certificate and project filters",
            budgets,
            lambda b: recommendation(b, False),
            lambda b: recommendation(b, True),
        ),
        trial(
            "uncached versus warm retrieval",
            memory,
            lambda q: refs(search(q, corpus, 6)),
            lambda q: refs(lookup("fixture", q, corpus, False)[0]),
        ),
    ]
    (ROOT / "evaluation" / "comparisons.json").write_text(json.dumps(rows, indent=2))
    for r in rows:
        print(r["experiment"], r["baseline"]["success"], r["candidate"]["success"])
    db.dispose()
    scratch.cleanup()
