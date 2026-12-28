"""From what Patram said to accept / review / abstain, and why, in a clerk's words.

An answer is accepted when Patram's own doubt is under one limit (shipped.json). The rule frozen first
(frozen.json) also held an answer whatever its score when the label question or a check that costs no call
spoke against it. It did worse on the first test and is kept here only so that result can be repeated.
The limit is the largest coverage whose error on accepted answers stays under the target with a one-sided
95 % Clopper-Pearson bound.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from .normalise import clean

FROZEN = Path(__file__).with_name("frozen.json")       # limits set on practice pages, before any test
SHIPPED = Path(__file__).with_name("shipped.json")     # which of the rules in it Parchi uses

# Used only until `evaluate.py --freeze` has written frozen.json from calibration data.
DEFAULT_CONFIG = {
    "fitted": False,
    "target_error": 0.02,
    "reads": ["r1", "r8"],
    "score": "min",            # least sure token; "entropy" or "logistic" are the other forms
    "label": True,             # a label that names another field holds the answer
    "rules": "all",            # checks that need no call: "none", "gstin" or "all"
    "repeat": False,           # a repeated ask with another answer holds it too
    "threshold": 0.05,         # the limit on the doubt, for any paper that has none of its own in "limits"
    "limits": {},              # kind of paper -> its own limit
}


def load_config(path: str | Path | None = None) -> dict:
    p = Path(path) if path else SHIPPED if SHIPPED.is_file() else FROZEN
    if not p.is_file():
        return json.loads(json.dumps(DEFAULT_CONFIG))
    config = json.loads(p.read_text(encoding="utf-8"))
    if "based_on" not in config:
        return config
    first = json.loads(p.with_name(config["based_on"]).read_text(encoding="utf-8"))
    limit = first["baselines"][config["baseline"]]          # never typed again: it stays as it was frozen
    return {**{k: first[k] for k in ("fitted", "target_error", "frozen_at", "baselines", "calibration_docs",
                                     "calibration_rows")},
            **config["method"], "threshold": limit["threshold"], "calibration": limit["calibration"],
            **{k: config[k] for k in ("name", "based_on", "baseline", "chosen_at", "chosen_because")},
            "first_method": {k: v for k, v in first.items() if k not in ("baselines", "candidates")}}


# ------------------------------------------------------------------ logistic regression

def _sigmoid(z: float) -> float:
    z = max(-35.0, min(35.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def _solve(a: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    m = [row + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        m[col], m[pivot] = m[pivot], m[col]
        if abs(m[col][col]) < 1e-12:
            m[col][col] = 1e-12
        for r in range(n):
            if r != col and m[r][col]:
                f = m[r][col] / m[col][col]
                m[r] = [x - f * y for x, y in zip(m[r], m[col])]
    return [m[i][n] / m[i][i] for i in range(n)]


def fit_logistic(rows: list[dict], labels: list[int], features: list[str], l2: float = 1.0) -> dict:
    """Newton's method with a ridge penalty (not on the bias). Returns {bias, weights}."""
    x = [[1.0] + [float(r[f]) for f in features] for r in rows]
    d = len(features) + 1
    w = [0.0] * d
    for _ in range(40):
        grad = [0.0] + [l2 * w[j] for j in range(1, d)]
        hess = [[(l2 if i == j and i else 0.0) + (1e-6 if i == j else 0.0) for j in range(d)] for i in range(d)]
        for xi, yi in zip(x, labels):
            p = _sigmoid(sum(a * b for a, b in zip(w, xi)))
            v = p * (1 - p)
            for i in range(d):
                if not xi[i]:
                    continue
                grad[i] += (p - yi) * xi[i]
                for j in range(d):
                    hess[i][j] += v * xi[i] * xi[j]
        step = _solve(hess, grad)
        size = max(abs(s) for s in step)
        damp = min(1.0, 3.0 / size) if size else 1.0
        w = [a - damp * s for a, s in zip(w, step)]
        if size < 1e-8:
            break
    return {"bias": round(w[0], 6), "weights": {f: round(w[i + 1], 6) for i, f in enumerate(features)}}


def risk_of(model: dict, sig: dict) -> float:
    z = model["bias"] + sum(w * float(sig.get(f, 0)) for f, w in model["weights"].items())
    return round(1.0 - _sigmoid(z), 6)


# ------------------------------------------------------------------ threshold

def cp_upper(k: int, n: int, alpha: float = 0.05) -> float:
    """One-sided Clopper-Pearson upper bound on an error rate after k errors in n."""
    if n <= 0 or k >= n:
        return 1.0
    logc = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) for i in range(k + 1)]
    lo, hi = k / n, 1.0
    for _ in range(60):
        p = (lo + hi) / 2
        lp, lq = math.log(max(p, 1e-300)), math.log(max(1 - p, 1e-300))
        cdf = sum(math.exp(c + i * lp + (n - i) * lq) for i, c in enumerate(logc))
        lo, hi = (p, hi) if cdf > alpha else (lo, p)
    return hi


def choose_threshold(risks: list[float], wrong: list[int], target: float) -> dict:
    """Largest set of lowest-risk answers that meets the target.

    First choice: the 95 % upper bound meets the target. If the calibration data
    cannot prove that, fall back to the observed error meeting it, and say so.
    """
    pairs = sorted(zip(risks, wrong))
    proven = observed = None
    n = k = 0
    for i, (risk, bad) in enumerate(pairs):
        n, k = n + 1, k + bad
        if i + 1 < len(pairs) and pairs[i + 1][0] == risk:
            continue                      # equal risks are accepted together
        point = (risk, n, k)
        if k / n <= target:
            observed = point
            if cp_upper(k, n) <= target:
                proven = point
    best = proven or observed
    if best is None:
        return {"threshold": -1.0, "accepted": 0, "wrong": 0, "upper95": 1.0,
                "bound_met": False, "pool": len(pairs)}
    risk, n, k = best
    return {"threshold": risk, "accepted": n, "wrong": k, "upper95": round(cp_upper(k, n), 6),
            "bound_met": proven is not None, "pool": len(pairs)}


# ------------------------------------------------------------------ Patram's own doubt

TOKEN_STATS = ("min", "mean", "first", "entropy_mean", "entropy")      # five ways to say how sure it was


def doubt(logprobs: list, entropies: list, stat: str) -> float:
    """0 = every token of the answer was certain, towards 1 = a guess. min: the least sure token."""
    if stat.startswith("entropy"):
        if not entropies:
            return 1.0
        x = max(entropies) if stat == "entropy" else sum(entropies) / len(entropies)
    else:
        if not logprobs:
            return 1.0
        x = {"min": -min(logprobs), "first": -logprobs[0], "mean": -sum(logprobs) / len(logprobs)}[stat]
    return round(1 - math.exp(-x), 6)


# ------------------------------------------------------------------ decision

SCORE_FEATURES = ["doubt_min", "doubt_entropy", "label_other"]         # of the logistic form


SURE = 0.05            # only for the wording of the reason


def score(sig: dict, config: dict) -> float:
    if config["score"] == "logistic":
        return risk_of(config["model"], sig) if config.get("model") else 1.0
    return sig["doubt_min"] if config["score"] == "min" else sig["doubt_entropy"]


def on_one_scale(risk: float, limit: float, common: float) -> float:
    """The doubt moved so that `limit` lands on `common`. Then one number says "accept" for every kind of
    paper. The order within a kind stays. Moved in odds, so 0 stays 0 and 1 stays 1."""
    if limit == common:
        return risk
    if 0 < limit < 1 and 0 < common < 1:
        if risk >= 1:
            return 1.0
        odds = risk / (1 - risk) * (1 - limit) / limit * common / (1 - common)
        moved = round(odds / (1 + odds), 9)
    else:
        moved = round(risk - limit + common, 9)
    return min(moved, common) if risk <= limit else max(moved, round(common + 1e-6, 6))


def limit_for(sig: dict, config: dict) -> float:
    return config.get("limits", {}).get(sig.get("kind"), config["threshold"])


def sure_percent(doubt_now: float, limit: float) -> tuple[int, int]:
    """(how sure, the limit) in whole percent, for a reader. How sure is rounded down and the limit up, so an
    answer over the limit on doubt never seems to reach it; one within the limit never seems to miss it."""
    sure, needed = 1_000_000 - round(doubt_now * 1e6), 1_000_000 - round(limit * 1e6)
    needed = -(-needed // 10_000)
    return (max(sure // 10_000, needed) if doubt_now <= limit else sure // 10_000), needed


def decide(value: str | None, sig: dict, config: dict) -> tuple[str, float, bool, list[str]]:
    """(status, risk, held whatever the score, reasons)."""
    if sig["refused"]:
        return "review", 1.0, True, ["Patram could not read this view"]
    if value is None:
        return "abstain", 1.0, False, ["Patram says this is not on the page or cannot be read"]
    doubt_now = score(sig, config)
    limit = limit_for(sig, config)
    risk = on_one_scale(doubt_now, limit, config["threshold"])
    held = []
    if sig["label_other"] and config["score"] != "logistic":
        held.append(f"asked backwards, Patram named another field: {clean(sig['label'])}")
    held += sig["rule_failures"]
    if sig["repeat_differs"] is not None:
        held.append(f"asked again, Patram gave another answer: {clean(sig['repeat_differs'])[:60]}")
    if held:
        return "review", risk, True, held
    if doubt_now <= limit:
        why = ["Patram was sure of every character it wrote" if doubt_now <= SURE else
               "Patram was a little unsure, but within the limit set on the practice pages"]
        if sig["label"] and not sig["label_other"]:
            why.append(f"asked backwards, Patram names the label: {clean(sig['label'])}")
        return "accept", risk, False, why
    why = ["Patram was not sure of every character it wrote"]
    if sig["label_other"]:
        why.append(f"asked backwards, Patram named another field: {clean(sig['label'])}")
    return "review", risk, False, why
