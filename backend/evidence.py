"""Mechanical citation checks. These do not decide semantic entailment."""

import re


def inspect_answer(answer, sources):
    markers = list(re.finditer(r"\[(\d+)\]", answer))
    refs = {int(m[1]) for m in markers if 0 < int(m[1]) <= len(sources)}
    claims = []
    for sentence in re.split(r"\n+|(?<=[.!?])\s+(?!\[)", answer):
        cited = [
            int(n)
            for n in re.findall(r"\[(\d+)\]", sentence)
            if 0 < int(n) <= len(sources)
        ]
        if not cited:
            continue
        evidence = " ".join(sources[i - 1]["text"] for i in cited)
        numeric = r"(?<!\w)\d+(?:\.\d+)?(?!\w)"
        values = set(re.findall(numeric, re.sub(r"\[\d+\]", "", sentence)))
        missing = sorted(values - set(re.findall(numeric, evidence)))
        if missing:
            claims.extend(missing)
    return {
        "referenced": sorted(refs),
        "invalid": answer.count("[invalid source]"),
        "unmatched_numbers": sorted(set(claims))[:10],
    }
