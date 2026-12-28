"""Scoring. One rule everywhere: exact match after type normalisation.

A row is one question under one method:
{"doc", "status", "value", "type", "gold": [..] or None, "tier", "risk"}
tier 0 = ranked by score, 1 = sent to a person by a hard rule, 2 = abstained.
"""

from __future__ import annotations

import random

from .normalise import canonical, clean
from .policy import cp_upper

BOOTSTRAP = 2000


def is_correct(value, gold, type_: str) -> bool:
    """A value on a question whose gold is null is wrong, however confident."""
    if value is None or gold is None:
        return False
    golds = gold if isinstance(gold, list) else [gold]
    mine = canonical(value, type_)
    if mine is None:                      # e.g. a date that cannot be parsed: compare as text
        mine, type_ = canonical(value, "text"), "text"
    if mine is None:
        return False
    if any((canonical(g, type_) or canonical(g, "text")) == mine for g in golds):
        return True
    if type_ != "text":
        return False
    # A name followed by its printed address is the name; a stray space inside a name is no error.
    first = canonical(str(value).split(",")[0], "text")
    joined = "".join(mine.split())
    return any(first is not None and canonical(g, "text") == first or
               "".join((canonical(g, "text") or "").split()) == joined for g in golds)


def anls(value, golds, threshold: float = 0.5) -> float:
    """Average Normalised Levenshtein Similarity, the DocVQA family's own metric."""
    if golds is None:
        return 1.0 if value is None else 0.0
    if value is None:
        return 0.0
    a = clean(value).casefold()
    best = 0.0
    for g in golds:
        b = clean(g).casefold()
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            row = [i]
            for j, cb in enumerate(b, 1):
                row.append(min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (ca != cb)))
            prev = row
        sim = 1.0 - prev[-1] / max(len(a), len(b), 1)
        best = max(best, sim if sim >= threshold else 0.0)
    return best


def _right_if_taken(r: dict) -> bool:
    """Is it right to take this row's answer (a blank is right only when gold is null)?"""
    if r["value"] is None:
        return r["gold"] is None
    return is_correct(r["value"], r["gold"], r["type"])


def risk_coverage(rows: list[dict]) -> list[tuple[float, float]]:
    """(coverage, error) as answers are taken from safest to riskiest. Ties are
    averaged, so a method with no score at all gets a flat line."""
    ordered = sorted(rows, key=lambda r: (r["tier"], r["risk"]))
    n, out, taken, errors, i = len(ordered), [], 0, 0.0, 0
    while i < n:
        j = i
        key = (ordered[i]["tier"], ordered[i]["risk"])
        wrong = 0
        while j < n and (ordered[j]["tier"], ordered[j]["risk"]) == key:
            wrong += not _right_if_taken(ordered[j])
            j += 1
        rate = wrong / (j - i)
        for _ in range(i, j):
            taken, errors = taken + 1, errors + rate
            out.append((taken / n, errors / taken))
        i = j
    return out


def aurc(rows: list[dict]) -> float | None:
    curve = risk_coverage(rows)
    return sum(e for _, e in curve) / len(curve) if curve else None


def coverage_at(rows: list[dict], error: float) -> float:
    """Largest coverage whose observed error stays at or under `error` (read off the curve)."""
    ordered = sorted(rows, key=lambda r: (r["tier"], r["risk"]))
    n, best, wrong = len(ordered), 0.0, 0
    for i, r in enumerate(ordered):
        wrong += not _right_if_taken(r)
        last = i + 1 == n or (ordered[i + 1]["tier"], ordered[i + 1]["risk"]) != (r["tier"], r["risk"])
        if last and r["tier"] == 0 and wrong / (i + 1) <= error:
            best = (i + 1) / n
    return best


def _counts(rows: list[dict]) -> dict:
    c = {"n": 0, "accepted": 0, "wrong": 0, "review": 0, "abstain": 0, "abstain_right": 0,
         "unanswerable": 0, "value_right": 0, "answerable": 0}
    for r in rows:
        c["n"] += 1
        null = r["gold"] is None
        c["unanswerable"] += null
        c["answerable"] += not null
        c["value_right"] += not null and is_correct(r["value"], r["gold"], r["type"])
        if r["status"] == "accept":
            c["accepted"] += 1
            c["wrong"] += not is_correct(r["value"], r["gold"], r["type"])
        elif r["status"] == "abstain":
            c["abstain"] += 1
            c["abstain_right"] += null
        else:
            c["review"] += 1
    return c


def _ratio(a: float, b: float) -> float | None:
    return a / b if b else None


def _rates(c: dict) -> dict:
    return {"coverage": _ratio(c["accepted"], c["n"]), "silent_error": _ratio(c["wrong"], c["accepted"]),
            "to_person": _ratio(c["review"] + c["abstain"], c["n"]),
            "abstain_precision": _ratio(c["abstain_right"], c["abstain"]),
            "abstain_recall": _ratio(c["abstain_right"], c["unanswerable"]),
            "value_accuracy": _ratio(c["value_right"], c["answerable"])}


def _interval(samples: list[float]) -> list[float] | None:
    if not samples:
        return None
    s = sorted(samples)
    return [s[int(0.025 * (len(s) - 1))], s[int(round(0.975 * (len(s) - 1)))]]


def _by_doc(rows: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in rows:
        out.setdefault(r["doc"], []).append(r)
    return out


def _resamples(docs: list[str], n: int, seed: int = 20261228):
    rng = random.Random(seed)
    for _ in range(n):
        yield [docs[rng.randrange(len(docs))] for _ in docs]


def summarise(rows: list[dict], bootstrap: int = BOOTSTRAP, with_aurc: bool = True) -> dict:
    """All headline metrics, with 95 % intervals from resampling whole documents."""
    if not rows:
        return {"n": 0, "n_docs": 0}
    by_doc = _by_doc(rows)
    docs = sorted(by_doc)
    c = _counts(rows)
    out = {**c, "n_docs": len(docs), **_rates(c)}
    out["silent_error_upper95"] = cp_upper(c["wrong"], c["accepted"]) if c["accepted"] else None
    per_doc = {d: _counts(by_doc[d]) for d in docs}
    samples: dict[str, list] = {k: [] for k in ("coverage", "silent_error", "to_person",
                                                "abstain_precision", "abstain_recall")}
    for pick in _resamples(docs, bootstrap):
        total = dict.fromkeys(c, 0)
        for d in pick:
            for k, v in per_doc[d].items():
                total[k] += v
        rates = _rates(total)
        for k in samples:
            if rates[k] is not None:
                samples[k].append(rates[k])
    out["ci95"] = {k: _interval(v) for k, v in samples.items()}
    if with_aurc:
        out["aurc"] = aurc(rows)
        out["ci95"]["aurc"] = _interval([aurc([r for d in pick for r in by_doc[d]])
                                         for pick in _resamples(docs, min(bootstrap, 500))])
        for e in (1, 2, 5):
            out[f"coverage_at_{e}pct"] = coverage_at(rows, e / 100)
    return out


def paired_difference(ours: list[dict], theirs: list[dict], bootstrap: int = 1000) -> dict:
    """ours minus theirs on the same questions, resampling documents."""
    a, b = _by_doc(ours), _by_doc(theirs)
    docs = sorted(a)

    def diff(pick):
        x = [r for d in pick for r in a[d]]
        y = [r for d in pick for r in b[d]]
        rx, ry = _rates(_counts(x)), _rates(_counts(y))
        out = {"aurc": aurc(x) - aurc(y)}
        for k in ("coverage", "silent_error"):
            out[k] = None if rx[k] is None or ry[k] is None else rx[k] - ry[k]
        return out

    point = diff(docs)
    samples = [diff(p) for p in _resamples(docs, bootstrap)]
    return {k: {"diff": v, "ci95": _interval([s[k] for s in samples if s[k] is not None])}
            for k, v in point.items()}
