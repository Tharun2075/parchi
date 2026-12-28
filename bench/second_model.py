#!/usr/bin/env python3
"""Does a second open model help as a checker? The value stays Patram's; the second model agrees or not.

  python bench/second_model.py questions calib --out q.jsonl     what to ask: only fields where Patram gave a value
  python bench/second_model.py ask q.jsonl --server URL --out runs-checker/calib.jsonl
  python bench/second_model.py choose                             the rule, on practice pages only -> checker.json
  python bench/second_model.py score                              both tests, once, with that rule

`questions test` refuses to run until checker.json is committed.
"""

from __future__ import annotations

import argparse
import functools
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from parchi import checker, scoring                              # noqa: E402
from parchi.client import Cache, MissingCall, Model              # noqa: E402
from parchi.page import load_document                            # noqa: E402
from parchi.policy import cp_upper, load_config                  # noqa: E402
from parchi.reads import PROMPTS                                 # noqa: E402

PARTS = {"calib": ("data", "runs", "calib"), "test": ("data", "runs", "test"),
         "second": ("data-second", "runs-second", "test")}
RECORD = ROOT / "runs-checker"
OUT = ROOT / "results" / "second-model"
TARGET = 0.02
upper95 = functools.cache(cp_upper)


# ------------------------------------------------------------------ Patram's side, from its recorded replies

def patram_rows(part: str) -> list[dict]:
    """One row per question of the scored pages: Patram's value, its doubt, the right answer."""
    import evaluate as ev
    data, runs, split = (ROOT / p if i < 2 else p for i, p in enumerate(PARTS[part]))
    sample = ev.load_sample(data / "sample.json")
    keep = set(json.loads((runs / "scored_pages.json").read_text())[split]["pages"])
    rows = [r for r in ev.select_docs(ev.load_rows(data), sample) if r["split"] == split and r["image_key"] in keep]
    config = load_config()
    docs = ev.collect(rows, Model(None, Cache(runs / "cache.jsonl")), ev.Pages(runs / "images.json"), 1,
                      sample["reads"].get(split), sample["b3_samples"], None, None, split in sample["plain_ask"])
    out = []
    for d in docs:
        for p in ev.judge_page(d.reads, config):
            row = d.owner.get(p["field"])
            if row is not None:
                out.append({"id": row["id"], "doc": f"{part}/{d.key}", "set": row["set"], "template": row.get("template", ""), "field": row["field"],
                            "question": p["question"], "type": row["type"], "seen_type": p["type"], "gold": row["gold"],
                            "value": p["value"], "status": p["status"], "doubt": p["risk"], "page": d.reads.page,
                            "file": f"{data.name}/{d.key}"})
    return out


def with_second(rows: list[dict], record: Path) -> list[dict]:
    """Adds what the second model said, from its recorded replies; a reply that is not there stops the script."""
    model = Model(None, Cache(record), checker.CHECKER_ID)
    for r in rows:
        r["second"], r["second_doubt"], r["agreed"] = None, 1.0, False
        if r["value"] is not None:
            r["second"], r["second_doubt"] = checker.second_read(model, r["page"], r["question"])
            r["agreed"] = checker.agrees(r["value"], r["second"], r["seen_type"])
        r["bad"] = r["value"] is not None and not scoring.is_correct(r["value"], r["gold"], r["type"])
    return rows


def questions(args) -> None:
    if args.part != "calib":
        name = str(checker.RULE.relative_to(ROOT))
        clean = checker.RULE.is_file() and not subprocess.run(
            ["git", "status", "--porcelain", "--", name], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not clean:
            raise SystemExit("the rule must be committed before a test page is shown to the second model")
    n = 0
    with args.out.open("w", encoding="utf-8") as fh:
        for r in patram_rows(args.part):
            if r["value"] is not None:
                n += 1
                fh.write(json.dumps({"file": r["file"], "image": r["page"].ref.key, "question": r["question"]},
                                    ensure_ascii=False) + "\n")
    print(n, "questions ->", args.out)


def ask(args) -> None:
    """Needs only the questions file and the pictures. Prints counts, never a reply."""
    cache = Cache(args.out)
    cache.stamp = True
    model = Model(checker.CheckerBackend(args.server, args.served), cache, checker.CHECKER_ID)
    by_file: dict[str, list] = {}
    for line in args.questions.open(encoding="utf-8"):
        q = json.loads(line)
        by_file.setdefault(q["file"], []).append(q)
    began, calls = time.time(), 0

    def one(item):
        file, qs = item
        page = load_document(ROOT / file)[0]
        for q in qs:
            assert q["image"] == page.ref.key, f"{file} is not the picture Patram saw"
            checker.second_read(model, page, q["question"])
        return len(qs)

    with ThreadPoolExecutor(args.workers) as pool:
        for i, n in enumerate(pool.map(one, by_file.items()), 1):
            calls += n
            if i % 50 == 0 or i == len(by_file):
                print(f"{time.strftime('%H:%M:%SZ', time.gmtime())} {i}/{len(by_file)} pages, {calls} answers, "
                      f"{calls / (time.time() - began):.1f}/s, {model.refused_calls} refused", flush=True)


# ------------------------------------------------------------------ the rule, on practice pages

SHAPES = {      # simplest first: a tie goes to the first
    "B": "agreement required, and Patram's doubt under a looser limit",
    "A": "Patram's doubt under the present limit, or under a looser one when the second model agrees",
    "C": "as A, but a value the second model does not confirm needs a stricter limit than the present one",
    "D": "as C, and an agreement counts only when the second model is sure as well",
}


def best_limit(rows: list[dict], fixed: list[dict]) -> tuple | None:
    """The loosest limit on `rows` that keeps the 95 % upper bound of the wrong share under 2 %, with `fixed` accepted
    already. The same standard the present limit was set by."""
    n, k = len(fixed), sum(r["bad"] for r in fixed)
    best = (n, k, -1.0) if n and upper95(k, n) <= TARGET else None
    ordered = sorted(rows, key=lambda r: r["doubt"])
    for i, r in enumerate(ordered):
        n, k = n + 1, k + r["bad"]
        if i + 1 < len(ordered) and ordered[i + 1]["doubt"] == r["doubt"]:
            continue
        if k / n <= TARGET and upper95(k, n) <= TARGET:
            best = (n, k, r["doubt"])
    return best


def fit(rows: list[dict], shape: str, present: float) -> dict:
    given = [r for r in rows if r["value"] is not None]
    alone = {"A": [present], "B": [-1.0]}.get(shape) or \
        [-1.0] + [round(present * i / 20, 6) for i in range(20)]                  # 0 to just under the present limit
    seconds = [1.0] if shape != "D" else [0.02, 0.05, 0.1, 0.2, 0.3, 0.5]
    best = None
    for s in seconds:
        yes = [r for r in given if r["agreed"] and r["second_doubt"] <= s]
        no = [r for r in given if not (r["agreed"] and r["second_doubt"] <= s)]
        for a in alone:
            got = best_limit(yes, [r for r in no if r["doubt"] <= a])
            if got and (best is None or (got[0], -got[1]) > (best[0], -best[1])):
                best = (*got, a, s)
    if best is None:
        return {"shape": shape, "limit_agreed": -1.0, "limit_alone": -1.0, "accepted": 0, "wrong": 0}
    n, k, agreed, a, s = best
    return {"shape": shape, "limit_agreed": agreed, "limit_alone": a, "accepted": n, "wrong": k,
            **({"second_limit": s} if shape == "D" else {})}


def taken(rows: list[dict], rule: dict) -> list[dict]:
    return [r for r in rows if r["value"] is not None
            and checker.accepts(r["doubt"], r["agreed"], rule, r["second_doubt"])]


def choose(args) -> None:
    import evaluate as ev
    present = load_config()["threshold"]
    rows = with_second(patram_rows("calib"), RECORD / "calib.jsonl")
    folds = ev._folds(rows)
    pool = [r for r in rows if r["value"] is not None]
    now_ = [r for r in rows if r["status"] == "accept"]
    lines = ["# The second model as checker: rule chosen on practice pages", "",
             f"{len(rows)} questions, {len(pool)} answers by Patram, {sum(r['bad'] for r in pool)} of them wrong. "
             f"The second model agrees with {sum(r['agreed'] for r in pool)}, "
             f"{sum(r['agreed'] and r['bad'] for r in pool)} of those wrong.",
             f"Parchi today: {len(now_)} accepted, {sum(r['bad'] for r in now_)} wrong.", "",
             "| Rule | Limits | Accepted | Wrong | Held-out pages: accepted | Held-out pages: wrong |", "|---|---|---|---|---|---|"]
    table = {}
    for shape in SHAPES:
        rule = fit(rows, shape, present)
        held = []
        for f in sorted(set(folds.values())):
            part = fit([r for r in rows if folds[r["doc"]] != f], shape, present)
            held += taken([r for r in rows if folds[r["doc"]] == f], part)
        rule["held_out"] = {"accepted": len(held), "wrong": sum(r["bad"] for r in held)}
        table[shape] = rule
        limits = f"agreed {rule['limit_agreed']:.4f}, alone {rule['limit_alone']:.4f}" + \
            (f", second model {rule['second_limit']}" if "second_limit" in rule else "")
        lines.append(f"| {shape}: {SHAPES[shape]} | {limits} | {rule['accepted']} | {rule['wrong']} | {len(held)} | "
                     f"{rule['held_out']['wrong']} |")
    ok = [s for s in SHAPES if table[s]["held_out"]["accepted"]
          and table[s]["held_out"]["wrong"] / table[s]["held_out"]["accepted"] <= TARGET]
    if not ok:
        print("\n".join(lines))
        raise SystemExit("no rule keeps the wrong share under 2 % on held-out practice pages")
    pick = max(ok, key=lambda s: (table[s]["held_out"]["accepted"], -list(SHAPES).index(s)))
    lines += ["", f"Chosen: {pick}, the most accepted on held-out practice pages with at most 2 % wrong. "
              "Limits are set so that the 95 % upper bound of the wrong share is under 2 %, as for the present limit."]
    rule = {k: v for k, v in table[pick].items()}
    checker.RULE.write_text(json.dumps({"model": checker.CHECKER_ID, "revision": checker.CHECKER_REVISION,
                                        "chosen_at": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()),
                                        "chosen_on": "practice pages only", **rule}, indent=1) + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "choice.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


# ------------------------------------------------------------------ both tests

def same_number(rows: list[dict], key, n: int) -> list[dict]:
    return sorted(rows, key=lambda r: (key(r), r["id"]))[:n]


def compare(rows: list[dict], rule: dict) -> dict:
    """Counts and ranges for the new rule, Parchi today, and the rivals at the same number accepted."""
    pool = [r for r in rows if r["value"] is not None]
    new, old = taken(rows, rule), [r for r in rows if r["status"] == "accept"]
    n = len(new)
    second = []
    for r in pool:
        if r["second"] is not None:
            second.append({**r, "bad": not scoring.is_correct(r["second"], r["gold"], r["type"])})
    agreed = [r for r in pool if r["agreed"]]
    parts = {"new": new, "today": old,
             "patram_same_n": same_number(pool, lambda r: r["doubt"], n),
             "second_alone_same_n": same_number(second, lambda r: r["second_doubt"], n),
             "agreement_alone": agreed,
             "new_at_todays_n": None}
    del parts["new_at_todays_n"]
    out = {"questions": len(rows), "papers": len({r["doc"] for r in rows}), "answers": len(pool)}
    count: dict = {}
    for name, part in parts.items():
        out[name] = {"accepted": len(part), "wrong": sum(r["bad"] for r in part)}
        for r in part:
            c = count.setdefault(r["doc"], {}).setdefault(name, [0, 0])
            c[0], c[1] = c[0] + 1, c[1] + r["bad"]
    asked: dict = {}
    for r in rows:
        asked[r["doc"]] = asked.get(r["doc"], 0) + 1
    draws: dict = {k: [] for k in ("new_share", "new_rate", "today_rate", "more_accepted", "rate_change",
                                   "fewer_wrong_same_n")}
    for pick in scoring._resamples(sorted(asked), 2000):
        t = {name: [sum(count.get(d, {}).get(name, (0, 0))[i] for d in pick) for i in (0, 1)] for name in parts}
        q = sum(asked[d] for d in pick)
        rate = {name: w / a if a else 0.0 for name, (a, w) in t.items()}
        draws["new_share"].append(t["new"][0] / q)
        draws["new_rate"].append(rate["new"])
        draws["today_rate"].append(rate["today"])
        draws["more_accepted"].append((t["new"][0] - t["today"][0]) / q)
        draws["rate_change"].append(rate["new"] - rate["today"])
        draws["fewer_wrong_same_n"].append(t["patram_same_n"][1] - t["new"][1])
    out["ci95"] = {k: scoring._interval(v) for k, v in draws.items()}
    return out


def verdict(t1: dict, t2: dict, both: dict) -> tuple[bool, list[str]]:
    """GO or not. Written before any test page was shown to the second model."""
    def rate(x, m):
        return x[m]["wrong"] / max(1, x[m]["accepted"])

    def more(x):
        return (x["new"]["accepted"] - x["today"]["accepted"]) / x["questions"]

    wide = [more(x) > 0 and rate(x, "new") <= rate(x, "today") for x in (t1, t2, both)]
    form1 = all(wide) and more(both) >= 0.05 and both["ci95"]["more_accepted"][0] > 0
    fewer = [x["new"]["wrong"] < x["patram_same_n"]["wrong"] for x in (t1, t2)]
    form2 = all(fewer) and both["new"]["wrong"] <= 0.7 * both["patram_same_n"]["wrong"] \
        and both["ci95"]["fewer_wrong_same_n"][0] > 0
    return form1 or form2, [
        f"5 points more accepted, wrong share no higher: {'yes' if form1 else 'no'} "
        f"({100 * more(both):+.1f} points; wrong share {100 * rate(both, 'today'):.2f}% -> {100 * rate(both, 'new'):.2f}%)",
        f"30% fewer wrong at the same number accepted: {'yes' if form2 else 'no'} "
        f"({both['patram_same_n']['wrong']} -> {both['new']['wrong']} at {both['new']['accepted']})"]


NAMES = {"new": "Patram + a second open model as checker", "today": "Parchi today (Patram's own confidence)",
         "patram_same_n": "Patram's own confidence, as many accepted", "agreement_alone": "Plain agreement, no limit",
         "second_alone_same_n": "The second model alone, its own values and confidence"}


def report(rule: dict, parts: dict) -> str:
    lines = [f"Second model: {rule['model']}. The value handed over is always Patram's. This checker was added after both "
             "tests had been scored for Patram alone; its rule was fixed on practice pages before it saw a test page."]
    for title, x in parts.items():
        lines += ["", f"### {title}: {x['questions']} questions on {x['papers']} papers", "",
                  "| Method | Accepted | Wrong | Share wrong |", "|---|---|---|---|"]
        for m, name in NAMES.items():
            a, w = x[m]["accepted"], x[m]["wrong"]
            ci = x["ci95"].get({"new": "new_rate", "today": "today_rate"}.get(m))
            lines.append(f"| {name} | {a:,} ({100 * a / x['questions']:.1f}%) | {w} | {100 * w / max(a, 1):.1f}%"
                         + (f" ({100 * ci[0]:.1f} to {100 * ci[1]:.1f}%)" if ci else "") + " |")
        c = x["ci95"]
        lines.append("")
        lines.append(f"Against today: {100 * (x['new']['accepted'] - x['today']['accepted']) / x['questions']:+.1f} points accepted "
                     f"(95% range {100 * c['more_accepted'][0]:+.1f} to {100 * c['more_accepted'][1]:+.1f}); share wrong "
                     f"{100 * c['rate_change'][0]:+.2f} to {100 * c['rate_change'][1]:+.2f} points. At the same number accepted, "
                     f"{x['patram_same_n']['wrong'] - x['new']['wrong']} fewer wrong "
                     f"({c['fewer_wrong_same_n'][0]:+d} to {c['fewer_wrong_same_n'][1]:+d}).")
    return "\n".join(lines) + "\n"


def results(rule: dict) -> tuple[dict, dict]:
    rows = {p: with_second(patram_rows(p), RECORD / f"{p}.jsonl") for p in ("test", "second")}
    both = rows["test"] + rows["second"]
    parts = {"Test 1": rows["test"], "Test 2": rows["second"], "Both tests": both,
             "Both tests, public pages": [r for r in both if r["set"] != "stress"],
             "Both tests, our own papers": [r for r in both if r["set"] == "stress"],
             "Test 1, public pages": [r for r in rows["test"] if r["set"] != "stress"],
             "Test 2, public pages": [r for r in rows["second"] if r["set"] != "stress"]}
    return {name: compare(part, rule) for name, part in parts.items()}, rows


def score(args) -> None:
    rule = checker.load_rule()
    parts, rows = results(rule)
    go, why = verdict(parts["Test 1"], parts["Test 2"], parts["Both tests"])
    text = report(rule, parts)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "table.md").write_text(text)
    (OUT / "results.json").write_text(json.dumps({"rule": rule, "go": go, "why": why, "parts": parts}, indent=1) + "\n")
    with (OUT / "decisions.jsonl").open("w", encoding="utf-8") as fh:
        for part in rows:
            for r in rows[part]:
                fh.write(json.dumps({"id": r["id"], "part": part, "value": r["value"], "doubt": r["doubt"], "second": r["second"],
                                     "today": r["status"], "accepted": bool(taken([r], rule))}, ensure_ascii=False) + "\n")
    print(text)
    print("GO" if go else "NO GAIN", *why, sep="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    q = sub.add_parser("questions")
    q.add_argument("part", choices=list(PARTS))
    q.add_argument("--out", type=Path, required=True)
    a = sub.add_parser("ask")
    a.add_argument("questions", type=Path)
    a.add_argument("--server", required=True)
    a.add_argument("--served")
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--workers", type=int, default=24)
    sub.add_parser("choose")
    sub.add_parser("score")
    args = ap.parse_args()
    {"questions": questions, "ask": ask, "choose": choose, "score": score}[args.what](args)


if __name__ == "__main__":
    main()
