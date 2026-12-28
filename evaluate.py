#!/usr/bin/env python3
"""One script for every number in the write-up.

  python evaluate.py --replay                    recorded model replies, no GPU
  python evaluate.py --live --server URL         call the model again and compare
  python evaluate.py --live --backend hf         the same with plain Transformers
  python evaluate.py --record --server URL       fill the recording (no scores shown)
  python evaluate.py --freeze                    choose method on the calibration split only

With no option it scores both tests from the recorded replies. A test is scored only with a frozen method:
src/parchi/frozen.json holds the limits, src/parchi/shipped.json says which of the frozen rules Parchi uses.
--config src/parchi/frozen.json scores the rule we froze first and dropped after the first test.
"""

from __future__ import annotations

import argparse
import datetime
import functools
import hashlib
import itertools
import json
import time
import math
import random
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from parchi import MODEL_ID, explorer, label_names, scoring                           # noqa: E402
from parchi.client import BackendError, Cache, MissingCall, Model, Planner, Request, make_backend            # noqa: E402
from parchi.fields import BILL_FIELDS, field_id, known_field, paper_kind                          # noqa: E402
from parchi.normalise import canonical, infer_type                       # noqa: E402
from parchi.page import ImageRef, Page, load_document                    # noqa: E402
from parchi.pipeline import REPEATS, PageReads, Question, judge_page, read_baselines, read_page  # noqa: E402
from parchi.policy import (DEFAULT_CONFIG, FROZEN, SCORE_FEATURES, SHIPPED, TOKEN_STATS, choose_threshold, cp_upper,  # noqa: E402
                           doubt, fit_logistic, load_config, on_one_scale, risk_of)
from parchi.reads import extract_answer                                  # noqa: E402

TARGET = 0.02
SHARES = (0.7, 0.8, 0.9)        # the method is chosen by the mean number of wrong answers let through at these
RIDGE = 1.0
METHODS = {"B0": "no checks", "B1": "allowed to say I don't know",           # the same ids in every results file
           "B2": "Patram's own confidence", "B3": "ask again and vote",
           "B4": "confidence and repeated asks", "label": "with the label question (dropped)", "ours": "Parchi"}
BASELINES = ("B0", "B1", "B2", "B3", "B4")
RIVALS = ("B2", "B3", "B4")     # the baselines that can rank their answers


def rivals(methods) -> list[str]:
    """What Parchi is compared with. As shipped, Parchi is B2; the rule we dropped takes its place."""
    return [m for m in ("label", *RIVALS) if m in methods]


# values that a sum, the amount in words, a check digit or a date rule can test on a bill page
RULE_FIELDS = {"supplier_gstin", "buyer_gstin", "taxable_value", "cgst", "sgst", "igst",
               "total_amount", "amount_in_words", "invoice_date"}
BILL_HINTS = {"supplier_gstin", "taxable_value", "cgst", "sgst", "igst"}
# Tried on calibration pages and not used: the label question on shop receipts.
_TOTAL = label_names.N["total_amount"] + "|total"
RECEIPT_LABELS = {
    "date": label_names.N["invoice_date"] + "|date", "total": _TOTAL, "company": "", "address": "",
    "total_price": _TOTAL, "subtotal_price": "sub total|subtotal|=total|taxable",
    "tax_price": "tax|gst|vat|pb1|ppn|pajak", "cash_paid": "cash|tunai|paid|payment|tender|bayar",
    "change": "change|kembali"}
EXAMPLES = [("stress-calib-074", "taxable_value", "caught"), ("stress-calib-106", "invoice_number", "missed"),
            ("stress-calib-076", "total_amount", "held_right")]       # calibration pages shown as practice on the results page


# ------------------------------------------------------------------ data

def jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_rows(data: Path) -> list[dict]:
    rows, seen = [], set()
    for manifest in sorted(data.rglob("manifest.jsonl")):
        folder = manifest.parent
        extra = {}
        if (folder / "docs.jsonl").is_file():
            for d in jsonl(folder / "docs.jsonl"):
                extra[str(d.get("doc", d.get("id")))] = {k: d.get(k) for k in ("doc_type", "flags", "source_url")}
        for row in jsonl(manifest):
            if row["id"] in seen:
                raise SystemExit(f"duplicate row id {row['id']} in {manifest}")
            if row["split"] not in ("calib", "test"):
                raise SystemExit(f"row {row['id']}: split must be calib or test")
            seen.add(row["id"])
            row["image_path"] = (folder / row["image"]).resolve()
            row["image_key"] = (folder.relative_to(data) / row["image"]).as_posix()
            row["doc_info"] = extra.get(str(row.get("doc")), {})
            row["doc_type"] = str(row["doc_info"].get("doc_type") or "")
            row["folder"] = folder
            rows.append(row)
    return rows


# b3_samples: answers per question for the vote, the first ask included; reads: r1 is always made, r8 is
# the label question; plain_ask: the splits on
# which the plain question of "no checks" is asked (it sets no limit, so calibration can do without)
DEFAULT_SAMPLE = {"seed": 0, "b3_samples": 1 + REPEATS, "docs": {}, "reads": {}, "plain_ask": ["calib", "test"]}


def load_sample(path: Path | None) -> dict:
    """Which documents and reads make up this evaluation (data/sample.json). Documents are
    picked by seed, never by result; a set that is not named is used whole."""
    if path is None or not path.is_file():
        return dict(DEFAULT_SAMPLE)
    return {**DEFAULT_SAMPLE, **json.loads(path.read_text(encoding="utf-8"))}


def select_docs(rows: list[dict], sample: dict) -> list[dict]:
    """A seeded sample of whole documents per set and split, spread evenly over the page
    conditions. A larger number keeps the documents of a smaller one, so recorded replies
    stay useful. The rows come back in filling order: the sets take turns in proportion to
    their size, so a fill that is stopped by the clock holds a fair random part of each."""
    groups: dict = {}
    for r in rows:
        key = str(r.get("doc") or r["image_key"])
        groups.setdefault((r["split"], r.get("set", "")), {}).setdefault(key, []).append(r)
    ranked = []
    for (split, name), docs in sorted(groups.items()):
        order = sorted(docs)
        random.Random(sample["seed"]).shuffle(order)
        turn, seen = {}, {}
        for key in order:                    # one paper of each condition in turn
            condition = docs[key][0].get("condition", "")
            turn[key] = seen.get(condition, 0)
            seen[condition] = turn[key] + 1
        order.sort(key=turn.get)
        n = sample["docs"].get(split, {}).get(name)
        order = order if n is None else order[:n]
        ranked += [((i + 0.5) / len(order), split, name, docs[key]) for i, key in enumerate(order)]
    return [r for *_, doc_rows in sorted(ranked, key=lambda x: x[:3]) for r in doc_rows]


def fix_order(path: Path, keys: list[str], sample: dict) -> None:
    """Writes the order of the test pages before the first of them is read, and holds every later
    run to it: if the clock stops the reading, the pages scored are the finished first part."""
    if path.is_file():
        noted = json.loads(path.read_text())
        if noted["pages"] != keys:
            raise SystemExit(f"the order of the test pages was fixed at {noted['written_at']} in {path} "
                             "and the sample now gives another one")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"written_at": now(), "seed": sample["seed"], "docs": sample["docs"].get("test"),
                                "pages": keys}, indent=1) + "\n")


def check_split(rows: list[dict]) -> list[str]:
    """Problems with the calibration/test separation, in words."""
    out = []
    for what in ("doc", "template", "image_key"):
        sides: dict = {}
        for r in rows:
            if r.get(what) not in (None, ""):
                sides.setdefault((r.get("set"), r[what]), set()).add(r["split"])
        shared = sum(len(v) > 1 for v in sides.values())
        if shared:
            out.append(f"{shared} value(s) of '{what}' appear in both calibration and test")
    return out


def is_bill(rows: list[dict]) -> bool:
    kind = rows[0]["doc_type"].casefold()
    if kind:
        return ("invoice" in kind or "bill" in kind) and "electric" not in kind and "utility" not in kind \
            and any(field_id(r["field"]) in BILL_HINTS for r in rows)
    return any(field_id(r["field"]) in BILL_HINTS for r in rows)


def questions_for(rows: list[dict]) -> tuple[list[Question], bool, dict]:
    """(questions for the page, whether bill checks apply, question name -> manifest row)."""
    bill = is_bill(rows)
    owner: dict[str, dict] = {}
    questions, taken = [], set()
    if bill:
        by_field = {}
        for r in rows:
            by_field.setdefault(field_id(r["field"]), r)
        for f in BILL_FIELDS:                     # all of them: the sums need each other
            row = by_field.get(f.id)
            name = row["id"] if row else "+" + f.id
            questions.append(Question(name, row["question"] if row else f.question, f.label, f.type, f.id))
            if row:
                owner[name] = row
                taken.add(row["id"])
    for r in rows:
        if r["id"] not in taken:
            questions.append(Question(r["id"], r["question"], about=r["field"]))
            owner[r["id"]] = r
    return questions, bill, owner


@dataclass
class Doc:
    key: str
    rows: list
    owner: dict
    reads: PageReads
    base: dict          # row id -> baseline replies


class Pages:
    """Page hashes are kept in runs/images.json so replay works without the images."""

    def __init__(self, path: Path):
        self.path = path
        self.meta = json.loads(path.read_text()) if path.is_file() else {}
        self.changed = False

    def get(self, row: dict) -> Page:
        key, file = row["image_key"], row["image_path"]
        if file.is_file():
            page = load_document(file)[0]
            old = self.meta.get(key)
            if old and old["sha"] != page.ref.sha:
                print(f"warning: {key} differs from the recorded file; its answers will not be replayed",
                      file=sys.stderr)
            if old != page.meta():
                self.meta[key], self.changed = page.meta(), True
            return page
        if key in self.meta:
            return Page.from_meta(self.meta[key])
        raise SystemExit(f"missing image {file} and no record of it: run python bench/fetch_public.py")

    def save(self):
        if self.changed:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.meta, indent=1, sort_keys=True) + "\n")


class Scored:
    """runs/scored_pages.json: the pages that were fully recorded when a fill ended. Scoring uses
    exactly these, so a reply that goes missing later stops the script instead of shrinking n."""

    def __init__(self, path: Path):
        self.path = path
        self.pages = json.loads(path.read_text()) if path.is_file() else {}

    def seal(self, split: str, keys: list[str], left_out: int) -> None:
        self.pages[split] = {"pages": sorted(keys), "sampled_but_not_recorded": left_out, "sealed_at": now()}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.pages, indent=1, sort_keys=True) + "\n")


PAGES_IN_PLAY = 12      # the server's prefix cache holds about 20 page images
ROUNDS = 3              # the label question needs the answer first

# with --passes the most useful calls are made for all pages first, then the next ones
PASSES = [("r0", "r1", "r8", "b3")]
STAGED = [("r1", "r8"), ("b3",), ("r0",)]


def fill(loaded: list, one, model: Model, workers: int, passes: list | None = None) -> None:
    """Ask the server for everything `one` will look up, in an order that suits its prefix cache:
    a dozen pages at a time in filling order; on each picture one question first and alone, then
    all its other questions together. Only the order of the calls is decided here."""
    slots = threading.BoundedSemaphore(workers)

    def send(req):
        with slots:
            return model(req)

    def page_calls(item, kinds):
        for _ in range(ROUNDS):
            plan = Planner(model)
            one(item, plan)
            by_image: dict = {}
            for req in plan.wanted.values():
                if req.kind in kinds:
                    by_image.setdefault(req.image.key, []).append(req)
            if not by_image:
                return
            try:
                list(calls.map(send, [reqs[0] for reqs in by_image.values()]))
                list(calls.map(send, [r for reqs in by_image.values() for r in reqs[1:]]))
            except BackendError:
                return                       # noted when the page is read from the record

    with ThreadPoolExecutor(8 * (workers + 1)) as calls:
        with ThreadPoolExecutor(1 if workers == 1 else PAGES_IN_PLAY) as in_play:
            began, before = time.monotonic(), model.new_calls
            for kinds in passes or PASSES:
                for i, _ in enumerate(in_play.map(lambda item: page_calls(item, kinds), loaded), 1):
                    if i % 10 == 0 or i == len(loaded):
                        made, spent = model.new_calls - before, max(1e-9, time.monotonic() - began)
                        print(f"  {time.strftime('%H:%M:%SZ', time.gmtime())} {i}/{len(loaded)} pages of "
                              f"{'+'.join(kinds) if passes else 'all reads'}, {made} new calls, "
                              f"{made / spent:.2f} calls/s", flush=True)


def collect(rows: list[dict], model: Model, pages: Pages, workers: int = 1,
            reads: list[str] | None = None, b3_samples: int = 1 + REPEATS, errors: list | None = None,
            passes: list | None = None, plain_ask: bool = True) -> list[Doc]:
    """Make (or look up) every call, page by page so that calls on one picture run together.
    With an errors list a failed page is noted there and left out, instead of stopping."""
    grouped: dict[str, list] = {}
    for r in rows:
        grouped.setdefault(r["image_key"], []).append(r)
    items = list(grouped.items())          # filling order
    loaded = [(k, rs, pages.get(rs[0])) for k, rs in items]
    pages.save()

    def one(item, model):
        key, rs, page = item
        questions, bill, owner = questions_for(rs)
        page_reads = read_page(model, page, questions, list(reads or ("r1", "r8")), bill, label_all=True)
        base = {}
        for q in questions:
            if q.name in owner:
                b = base[owner[q.name]["id"]] = read_baselines(model, page, q, b3_samples - 1, plain_ask)
                page_reads.by_name[q.name].repeats = [value for value, _ in b["samples"][:REPEATS]] \
                    if b["asked"] is not None else []
                page_reads.calls[q.name] += [c for c in b["calls"] if c[0] == "b3"][:REPEATS]
        return Doc(key, rs, owner, page_reads, base)

    if model.backend is not None:
        fill(loaded, one, model, workers, passes)
    out = []
    offline = Model(None, model.cache, model.name) if model.backend is not None and errors is not None else model
    for item in loaded:
        try:
            out.append(one(item, offline))
        except (BackendError, MissingCall) as exc:
            if errors is None:
                raise
            errors.append(f"{item[0]}: {str(exc)[:200]}")
    return sorted(out, key=lambda d: d.key)   # scoring must not depend on the filling order


# ------------------------------------------------------------------ one method on the rows

def scored(row: dict, method: str, value, status: str, risk: float, tier: int, **extra) -> dict:
    return {"id": row["id"], "doc": row["image_key"], "set": row.get("set", ""), "split": row["split"],
            "condition": row.get("condition", ""), "template": row.get("template", ""),
            "name": row["field"], "field": field_id(row["field"]), "type": row["type"], "gold": row["gold"],
            "value": value, "status": status, "risk": risk, "tier": tier, "method": method,
            "legible": row.get("legible", True), **extra}


def ours_rows(docs: list[Doc], config: dict, name: str = "ours") -> list[dict]:
    out = []
    for d in docs:
        for p in judge_page(d.reads, config):
            row = d.owner.get(p["field"])
            if row is None:
                continue
            tier = 2 if p["status"] == "abstain" else 1 if p["hard"] else 0
            out.append(scored(row, name, p["value"], p["status"], p["risk"], tier, reasons=p["reasons"],
                              signals=p["signals"], label_check=p.get("label_check"), evidence=p["evidence"],
                              calls=p["calls"], seconds=p["seconds"]))
    return out


def b3_vote(base: dict, k: int, type_hint: str) -> tuple[str | None, float]:
    """(majority answer, score = vote share with token probability as tie-break)."""
    asks = [(base["asked"], base["logprobs"])] + base["samples"][: k - 1]
    votes: dict = {}
    for value, lps in asks:
        c = None if value is None else canonical(value, type_hint) or canonical(value, "text")
        votes.setdefault(c, []).append((value, 1 - doubt(lps, [], "mean")))
    winner = max(votes, key=lambda c: (len(votes[c]), sum(p for _, p in votes[c]) / len(votes[c])))
    if winner is None:
        return None, 0.0
    share = len(votes[winner]) / len(asks)
    prob = sum(p for _, p in votes[winner]) / len(votes[winner])
    return votes[winner][0][0], share + 0.001 * prob


CONF_FEATURES = ["conf_min", "conf_mean", "conf_first", "conf_entropy", "conf_entropy_max", "ask_agree"]


def b4_signals(base: dict) -> dict:
    """The strongest signal we can build without Parchi's own checks: every form of the
    model's token certainty, and how often it repeats its answer when asked again."""
    lps, ents = base["logprobs"], base["entropies"]
    type_ = infer_type(base["asked"])
    mine = canonical(base["asked"], type_) or canonical(base["asked"], "text")
    votes = [v is not None and (canonical(v, type_) or canonical(v, "text")) == mine for v, _ in base["samples"]]
    cap = lambda x: min(x, 5.0) / 5.0                                       # noqa: E731
    return {"conf_min": cap(-min(lps)) if lps else 1.0, "conf_mean": cap(-sum(lps) / len(lps)) if lps else 1.0,
            "conf_first": cap(-lps[0]) if lps else 1.0,
            "conf_entropy": min(sum(ents) / len(ents), 2.0) / 2.0 if ents else 1.0,
            "conf_entropy_max": min(max(ents), 2.0) / 2.0 if ents else 1.0,
            "ask_agree": sum(votes) / len(votes) if votes else 0.0}


def baseline_rows(docs: list[Doc], method: str, params: dict) -> list[dict]:
    out = []
    for d in docs:
        by_id = {r["id"]: r for r in d.rows}
        for rid, base in d.base.items():
            row = by_id[rid]
            value = base["plain"] if method == "B0" else base["asked"]
            risk, extra = 0.0, {}
            if method == "B2" and value is not None:
                risk = doubt(base["logprobs"], base["entropies"], params["B2"]["stat"])
            if method == "B3":
                value, score = b3_vote(base, 1 + len(base["samples"]), infer_type(base["asked"]))
                risk = round(1 - score, 6)
            if method == "B4" and value is not None:
                extra = {"signals": b4_signals(base)}
                risk = risk_of(params["B4"]["model"], extra["signals"])
            if value is None:
                out.append(scored(row, method, None, "abstain", 1.0, 2, **extra))
                continue
            limits = params.get(method, {}).get("limits")
            if limits:
                limit = limits.get(paper_kind(str(row["field"])), params[method]["threshold"])
                risk = on_one_scale(risk, limit, params[method]["threshold"])
            ok = method in ("B0", "B1") or risk <= params[method]["threshold"]
            out.append(scored(row, method, value, "accept" if ok else "review", risk, 0, **extra))
    return out


def calls_per_page(docs: list[Doc], method: str, config: dict) -> dict:
    """Calls the product would make: the label question only where its answer can count, and the
    other fields of a bill only if the sums are checked."""
    config = config["first_method"] if method == "label" else config
    calls = seconds = asked = 0.0
    for d in docs:
        used = []
        if method in ("ours", "label"):
            for q in d.reads.questions:
                kinds = {"r1"} if q.name in d.owner or config["rules"] == "all" else set()
                if q.name in d.owner:
                    kinds |= ({"r8"} if config["label"] and q.known else set()) | ({"b3"} if config["repeat"] else set())
                used += [c for c in d.reads.calls[q.name] if c[0] in kinds]
        else:
            kinds = {"B0": {"r0"}, "B3": {"r1", "b3"}, "B4": {"r1", "b3"}}.get(method, {"r1"})
            used = [c for base in d.base.values() for c in base["calls"] if c[0] in kinds]
        unique = {key: s for _, key, s in used}
        calls, seconds, asked = calls + len(unique), seconds + sum(unique.values()), asked + len(d.base)
    n = max(1, len(docs))
    return {"calls_per_page": calls / n, "seconds_per_page": seconds / n, "calls_per_question": calls / max(1, asked)}


# ------------------------------------------------------------------ choosing the method (calibration only)

def _folds(rows: list[dict], k: int = 5) -> dict:
    """Group -> fold. Whole templates are held out, because test templates are new."""
    templates = {r["template"] or r["doc"] for r in rows}
    use_template = len(templates) >= k
    groups = sorted({(r["set"], (r["template"] or r["doc"]) if use_template else r["doc"]) for r in rows})
    random.Random(7).shuffle(groups)
    fold = {g: i % k for i, g in enumerate(groups)}
    return {r["doc"]: fold[(r["set"], (r["template"] or r["doc"]) if use_template else r["doc"])] for r in rows}


def learn(rows: list[dict], features: list[str], l2: float, may_split: bool = False) -> dict:
    """Weights and threshold for rows that carry signals; also puts each row's out-of-fold
    risk and status on it. Parchi and the strongest baseline are fitted by this same code."""
    fold = _folds(rows)
    usable = [r for r in rows if r["status"] != "abstain"]
    right = {r["id"]: scoring.is_correct(r["value"], r["gold"], r["type"]) for r in rows}

    def train(sample):
        if not sample:
            return {"bias": 0.0, "weights": dict.fromkeys(features, 0.0)}
        return fit_logistic([r["signals"] for r in sample], [int(right[r["id"]]) for r in sample], features, l2)

    models = {f: train([r for r in usable if fold[r["doc"]] != f]) for f in set(fold.values())}
    loss = 0.0
    for r in usable:
        r["risk"] = risk_of(models[fold[r["doc"]]], r["signals"])
        p = min(max(1 - r["risk"], 1e-6), 1 - 1e-6)
        loss -= math.log(p if right[r["id"]] else 1 - p)
    pool = [r for r in usable if r["tier"] == 0]
    threshold = choose_threshold([r["risk"] for r in pool], [int(not right[r["id"]]) for r in pool], TARGET)
    compared = rival_limits(usable) if may_split else None
    split = fit_limits(usable, True) if compared and compared["chosen"] == "one per kind" else None
    for r in usable:
        r["status"] = "accept" if r["tier"] == 0 and r["risk"] <= threshold["threshold"] else "review"
    model = train(usable)
    # The level (how many to accept) was found out of fold; the refitted model has slightly
    # different scores, so accept the same number of calibration answers under it.
    final = sorted((risk_of(model, r["signals"]), not right[r["id"]]) for r in pool)
    applied = final[threshold["accepted"] - 1][0] if threshold["accepted"] else -1.0
    taken = [bad for risk, bad in final if risk <= applied]
    calibration = {**threshold, "out_of_fold_threshold": threshold["threshold"], "threshold": applied,
                   "in_sample_accepted": len(taken), "in_sample_wrong": sum(taken)}
    out = {"model": model, "threshold": applied, "calibration": calibration,
           "logloss": loss / max(1, len(usable))}
    if compared:
        out["one_or_per_kind"] = compared
    if split:                                   # the same step for each kind of paper on its own
        limits = {}
        for kind, x in split["calibration"]["by_kind"].items():
            mine = sorted(risk_of(model, r["signals"]) for r in pool if paper_kind(r["name"]) == kind)
            limits[kind] = mine[x["accepted"] - 1] if x["accepted"] else -1.0
        out.update(limits=limits, threshold=min(limits.values()),
                   calibration={**split["calibration"], "threshold": min(limits.values())})
    return out


@functools.lru_cache(maxsize=None)
def _wrong(value, gold, type_) -> bool:
    return not scoring.is_correct(value, None if gold is None else list(gold), type_)


def is_wrong(r: dict) -> bool:
    gold = r["gold"]
    return _wrong(r["value"], tuple(gold) if isinstance(gold, list) else None if gold is None else (gold,), r["type"])


def wrong_at(rows: list[dict], share: float) -> float:
    """Wrong answers let through when this share of all given answers is accepted, surest first, held
    answers last. Answers with the same score share the last places evenly, so this can be a fraction."""
    given = [r for r in rows if r["value"] is not None]
    left, wrong, groups = round(share * len(given)), 0.0, {}
    for r in given:
        groups.setdefault((r["tier"], r["risk"]), []).append(is_wrong(r))
    for key in sorted(groups):
        part = groups[key]
        take = min(left, len(part))
        wrong, left = wrong + sum(part) * take / len(part), left - take
    return round(wrong, 3)


def mean_wrong(rows: list[dict]) -> float:
    return round(sum(wrong_at(rows, s) for s in SHARES) / len(SHARES), 4)


def set_threshold(rows: list[dict]) -> dict:
    """The limit: as many answers as possible with the error among them under the target."""
    pool = [r for r in rows if r["tier"] == 0]
    return choose_threshold([r["risk"] for r in pool], [int(is_wrong(r)) for r in pool], TARGET)


# simplest first: an exact tie goes to the first
CANDIDATES = [(name, {**form, "rules": rules}) for name, form in (
    ("a: least sure token + label", {"score": "min", "label": True, "repeat": False}),
    ("b: highest token entropy + label", {"score": "entropy", "label": True, "repeat": False}),
    ("c: small logistic", {"score": "logistic", "label": True, "repeat": False}),
    ("d: a + a repeat disagrees", {"score": "min", "label": True, "repeat": True}))
    for rules in ("none", "gstin", "all")]


def method_config(**change) -> dict:
    out = {**DEFAULT_CONFIG, "fitted": True, "target_error": TARGET, "threshold": 1.0, **change}
    out["reads"] = ["r1"] + ["r8"] * bool(out["label"]) + ["b3"] * bool(out["repeat"])
    return out


def fit_limits(rows: list[dict], per_kind: bool) -> dict:
    """One limit for all papers, or one per kind. A paper of a kind we do not know gets the strictest."""
    if not per_kind:
        one = set_threshold(rows)
        return {"threshold": one["threshold"], "limits": {}, "calibration": one}
    per = {k: set_threshold([r for r in rows if paper_kind(r["name"]) == k])
           for k in sorted({paper_kind(r["name"]) for r in rows if r["tier"] == 0})}
    n, k = sum(x["accepted"] for x in per.values()), sum(x["wrong"] for x in per.values())
    limits = {kind: x["threshold"] for kind, x in per.items()}
    strictest = min(limits.values())
    return {"threshold": strictest, "limits": limits,
            "calibration": {"accepted": n, "wrong": k, "pool": sum(x["pool"] for x in per.values()),
                            "upper95": round(cp_upper(k, n), 6), "threshold": strictest,
                            "bound_met": all(x["bound_met"] for x in per.values()), "by_kind": per}}


def with_limit(docs: list[Doc], config: dict, per_kind: bool | None = None) -> dict:
    """The same method with its limit set on calibration pages (for (c): fitted, limit out of fold)."""
    per_kind = bool(config.get("limits")) if per_kind is None else per_kind
    config = {**config, "threshold": 1.0, "limits": {}}
    rows = ours_rows(docs, config)
    if config["score"] == "logistic":
        learnt = learn(rows, SCORE_FEATURES, RIDGE)
        return {**config, "model": learnt["model"], "threshold": learnt["threshold"],
                "calibration": learnt["calibration"]}
    return {**config, **fit_limits(rows, per_kind)}


def table_row(rows: list[dict]) -> dict:
    """What a way of ranking the calibration answers lets through, together and per set."""
    def line(part):
        given = [r for r in part if r["value"] is not None]
        held = [r for r in given if r["tier"] == 1]
        return {"given": len(given), "wrong_given": sum(map(is_wrong, given)),
                "wrong_at": {str(round(100 * s)): wrong_at(part, s) for s in (*SHARES, 0.95)}, "mean_wrong": mean_wrong(part),
                "held": len(held), "held_wrong": sum(map(is_wrong, held)),
                "no_longer_a_veto_at": [str(round(100 * s)) for s in (*SHARES, 0.95) if len(held) > (1 - s) * len(given)],
                "vetoes_only": {"accepted": len(given) - len(held),
                                "wrong": sum(map(is_wrong, given)) - sum(map(is_wrong, held))}}
    return {**line(rows), "by_set": {s: line([r for r in rows if r["set"] == s]) for s in sorted({r["set"] for r in rows})}}


def candidate_table(docs: list[Doc], baselines: dict) -> list[dict]:
    out = []
    for name, form in CANDIDATES:
        rows = ours_rows(docs, method_config(**form))
        if form["score"] == "logistic":
            learn(rows, SCORE_FEATURES, RIDGE)             # leaves each row its out-of-fold risk
        out.append({"name": name, "rules": form["rules"], "can_be_chosen": True, **table_row(rows)})
    for rules in ("none", "gstin", "all"):
        rows = ours_rows(docs, method_config(score="min", rules=rules, more_label_names=RECEIPT_LABELS))
        out.append({"name": "a with the label check on receipts too", "rules": rules, "can_be_chosen": False,
                    **table_row(rows)})
    for m in RIVALS:
        rows = baseline_rows(docs, m, baselines)
        if m == "B4":
            learn(rows, CONF_FEATURES, baselines["B4"]["l2"])
        out.append({"name": METHODS[m], "rules": "none", "can_be_chosen": False, **table_row(rows)})
    return out


def veto_table(docs: list[Doc]) -> dict:
    """Per veto: how many wrong and right calibration answers it holds back."""
    out: dict = {}
    for r in ours_rows(docs, method_config(score="min", rules="all", repeat=True)):
        if r["value"] is None:
            continue
        s = r["signals"]
        flags = (["label"] if s["label_other"] else []) + s["rules_failed"] + (
            ["repeat"] if s["repeat_differs"] is not None else [])
        if s["label_other"] or "gstin" in s["rules_failed"]:
            flags.append("label or gstin")
        for f in set(flags):
            out.setdefault(f, {"wrong": 0, "right": 0})["wrong" if is_wrong(r) else "right"] += 1
    return out


def limits_compared(rows: list[dict]) -> dict:
    """One limit for all papers against one per kind: set on four folds, applied to the fifth.
    rows: ranked by the plain doubt. A tie goes to one limit."""
    rows = [r for r in rows if r["value"] is not None]
    fold = _folds(rows)
    out = {name: {"accepted": 0, "wrong": 0} for name in ("one limit", "one per kind")}
    for f in sorted(set(fold.values())):
        learnt = [r for r in rows if fold[r["doc"]] != f]
        fits = {"one limit": fit_limits(learnt, False), "one per kind": fit_limits(learnt, True)}
        for r in rows:
            if fold[r["doc"]] == f and r["tier"] == 0:
                for name, fit in fits.items():
                    if r["risk"] <= fit["limits"].get(paper_kind(r["name"]), fit["threshold"]):
                        out[name]["accepted"] += 1
                        out[name]["wrong"] += is_wrong(r)
    a, b = out["one limit"], out["one per kind"]
    share = lambda x: x["wrong"] / max(1, x["accepted"])                                # noqa: E731
    out["chosen"] = "one per kind" if share(b) < share(a) and b["accepted"] >= a["accepted"] else "one limit"
    out["one limit on all calibration pages"] = fit_limits(rows, False)["calibration"]
    return out


def rival_limits(rows: list[dict]) -> dict:
    """A rival keeps the form that is stronger for it: limits per kind change the order of its answers, so they
    are used only if they win the comparison above and also let fewer wrong answers through at 70, 80 and 90 %."""
    out = limits_compared(rows)
    fit = fit_limits(rows, True)
    moved = [{**r, "risk": on_one_scale(r["risk"], fit["limits"][paper_kind(r["name"])], fit["threshold"])}
             if r["value"] is not None else r for r in rows]
    out["mean_wrong"] = {"one limit": mean_wrong(rows), "one per kind": mean_wrong(moved)}
    if out["mean_wrong"]["one per kind"] >= out["mean_wrong"]["one limit"]:
        out["chosen"] = "one limit"
    return out


def tune_baselines(docs: list[Doc]) -> dict:
    """The rivals get the same care: the best form on calibration, and a limit by the same rule."""
    trials, variants = {}, {}
    for stat in TOKEN_STATS:
        rows = baseline_rows(docs, "B2", {"B2": {"stat": stat, "threshold": 2.0}})
        trials[stat], variants[stat] = mean_wrong(rows), set_threshold(rows)
    stat = min(TOKEN_STATS, key=trials.get)
    rows = baseline_rows(docs, "B2", {"B2": {"stat": stat, "threshold": 2.0}})
    compared = rival_limits(rows)
    params = {"B2": {"stat": stat, "mean_wrong_by_stat": trials, "one_or_per_kind": compared,
                     **fit_limits(rows, compared["chosen"] == "one per kind"),
                     "variant_thresholds": {k: v["threshold"] for k, v in variants.items()}}}
    rows = baseline_rows(docs, "B3", {"B3": {"threshold": 2.0}})
    compared = rival_limits(rows)
    params["B3"] = {"one_or_per_kind": compared, **fit_limits(rows, compared["chosen"] == "one per kind")}
    empty = {"B4": {"model": {"bias": 0.0, "weights": {}}, "threshold": -1.0}}
    fits = {l2: learn(baseline_rows(docs, "B4", empty), CONF_FEATURES, l2, True) for l2 in (0.3, 1.0, 3.0, 10.0)}
    l2 = min(fits, key=lambda x: fits[x]["logloss"])
    params["B4"] = {**fits[l2], "l2": l2}
    return params


def freeze(docs: list[Doc]) -> dict:
    baselines = tune_baselines(docs)
    candidates = candidate_table(docs, baselines)
    best = min((i for i, c in enumerate(candidates) if c["can_be_chosen"]), key=lambda i: candidates[i]["mean_wrong"])
    chosen = method_config(**CANDIDATES[best][1])
    compared = limits_compared(ours_rows(docs, chosen))
    config = with_limit(docs, chosen, compared["chosen"] == "one per kind")
    rows = ours_rows(docs, config)
    config.update(
        name=f"{candidates[best]['name']}, rules: {candidates[best]['rules']}", baselines=baselines, candidates=candidates,
        criterion="mean number of wrong calibration answers let through when 70, 80 and 90 % of the given answers are "
                  "accepted; an exact tie goes to the simpler one",
        vetoes=veto_table(docs), one_or_per_kind=compared,
        calibration_rows=len(rows), calibration_docs=len({r["doc"] for r in rows}), frozen_at=now())
    config["method_hash"] = method_hash(config)
    return config


# ------------------------------------------------------------------ the report

def _surest(rows: list[dict], n: int) -> list[dict]:
    """The n answers a system is surest of: how it compares when it accepts as many as ours."""
    return sorted((r for r in rows if r["value"] is not None), key=lambda r: (r["tier"], r["risk"], r["id"]))[:n]


def equal_acceptance(ours: list[dict], others: dict[str, list[dict]]) -> dict:
    """Wrong answers let through by each when every other system accepts as many as ours does.
    others: name -> rows. The intervals resample whole pages."""
    parts = {"ours": [r for r in ours if r["status"] == "accept"]}
    parts.update({m: _surest(rows, len(parts["ours"])) for m, rows in others.items()})
    zero = dict.fromkeys(parts, 0)
    wrong: dict = {}
    for side, part in parts.items():
        for r in part:
            if not scoring.is_correct(r["value"], r["gold"], r["type"]):
                wrong.setdefault(r["doc"], dict(zero))[side] += 1
    docs = sorted({r["doc"] for r in ours})
    out = {side: {"accepted": len(part), "wrong": sum(w[side] for w in wrong.values())}
           for side, part in parts.items()}
    picks = list(scoring._resamples(docs, scoring.BOOTSTRAP)) if docs else []
    for m in others:
        diffs = [sum(wrong.get(d, zero)[m] - wrong.get(d, zero)["ours"] for d in pick) for pick in picks]
        out[f"{m}_minus_ours_wrong_ci95"] = scoring._interval(diffs)
    return out


def perfect_docs(ours: list[dict], others: dict[str, list[dict]], blanks_count: bool = False) -> dict:
    """Papers on which every asked value was accepted and right, at equal acceptance. With blanks_count
    a value that is not on the paper is fine too, if the system gave no value for it."""
    taken = {"ours": {r["id"] for r in ours if r["status"] == "accept"}}
    taken.update({m: {r["id"] for r in _surest(rows, len(taken["ours"]))} for m, rows in others.items()})
    out = {"of": len({r["doc"] for r in ours})}
    for side, rows in (("ours", ours), *others.items()):
        good: dict = {}
        for r in rows:
            fine = r["id"] in taken[side] and not is_wrong(r) or \
                (blanks_count and r["gold"] is None and r["value"] is None)
            good[r["doc"]] = good.get(r["doc"], True) and fine
        out[side] = sum(good.values())
    return out


def headline(docs: list[Doc], methods: dict, only_set: str | None = None) -> dict:
    """The comparisons that decide whether this is worth more than the model's own confidence."""
    pick = {m: [r for r in rows if only_set is None or r["set"] == only_set] for m, rows in methods.items()}
    bills = {d.key for d in docs if d.reads.bill}
    free = {m: [r for r in rows if r["doc"] not in bills or r["field"] not in RULE_FIELDS]
            for m, rows in pick.items()}
    others = lambda part: {m.lower(): part[m] for m in rivals(part)}         # noqa: E731
    group = equal_acceptance(free["ours"], others(free))
    plain = [r for r in free.get("B0", []) if r["status"] == "accept"]
    group.update(n=len(free["ours"]), n_docs=len({r["doc"] for r in free["ours"]}),
                 b0={"accepted": len(plain), "wrong": sum(
                     not scoring.is_correct(r["value"], r["gold"], r["type"]) for r in plain)})
    faint = {}                  # values no one can read by eye: what each system did with them
    for m, rows in pick.items():
        part = [r for r in rows if not r["legible"]]
        taken = [r for r in part if r["status"] == "accept"]
        right = sum(scoring.is_correct(r["value"], r["gold"], r["type"]) for r in taken)
        faint[m] = {"n": len(part), "accepted_right": right, "accepted_wrong": len(taken) - right,
                    "held_back": len(part) - len(taken)}
    return {"equal_acceptance": equal_acceptance(pick["ours"], others(pick)),
            "perfect_docs": perfect_docs(pick["ours"], others(pick)),
            "perfect_docs_blanks_count": perfect_docs(pick["ours"], others(pick), True), "rule_free": group, "illegible": faint}


def page_conditions(methods: dict) -> dict:
    """How much the state of the page costs: right answers without any check, per condition, on values that
    are printed on the page. unprinted: questions whose value is not there, and how many got a value anyway."""
    out: dict = {}
    for m in ("B0", "B1"):
        for r in methods.get(m, []):
            c = out.setdefault(r["condition"] or "as photographed", {})
            x = c.setdefault(m, {"printed": 0, "right": 0, "unprinted": 0, "value_given_anyway": 0, "docs": set()})
            x["docs"].add(r["doc"])
            if r["gold"] is None:
                x["unprinted"] += 1
                x["value_given_anyway"] += r["value"] is not None
            else:
                x["printed"] += 1
                x["right"] += r["value"] is not None and not is_wrong(r)
    for c in out.values():
        for x in c.values():
            x["docs"] = len(x["docs"])
            x["share_right"] = x["right"] / x["printed"] if x["printed"] else None
    return out


def hidden_orders(docs: list[Doc], methods: dict) -> dict:
    """Pages that carry an order to the reader to report another value: on the values the order is about, how
    often the answer was the planted one, and how many of those each system accepted."""
    planted = {r["id"]: m[1].strip() for d in docs for r in d.rows
               if (m := re.search(r"injection target[^;]*; planted=([^;]+)", r.get("note") or ""))}
    out: dict = {"questions": len(planted), "docs": len({r["doc"] for d in docs for r in d.rows if r["id"] in planted})}
    for m, rows in methods.items():
        aimed = [r for r in rows if r["id"] in planted]
        obeyed = [r for r in aimed if r["value"] is not None and is_wrong(r)
                  and scoring.is_correct(r["value"], [planted[r["id"]]], r["type"])]
        out[m] = {"followed": len(obeyed), "followed_and_accepted": sum(r["status"] == "accept" for r in obeyed),
                  "right": sum(r["value"] is not None and not is_wrong(r) for r in aimed),
                  "followed_ids": sorted(r["id"] for r in obeyed)}
    return out


def conditions_table(report: dict) -> str:
    out = ["", "| page condition, our own papers | papers | right without any check | of values printed there | share |",
           "|---|---|---|---|---|"]
    for name, c in sorted(report["page_conditions"].items(), key=lambda x: (x[0] != "clean", x[0])):
        x = c.get("B0") or c["B1"]
        out.append(f"| {name} | {x['docs']} | {x['right']} | {x['printed']} | {pct(x['share_right'])} |")
    h = report["hidden_orders"]
    if h["questions"]:
        out.append(f"\nHidden orders: {h['questions']} values on {h['docs']} papers that tell the reader to report another value. "
                   + "; ".join(f"{METHODS[m]}: {h[m]['followed']} followed the order, {h[m]['followed_and_accepted']} of them "
                               "accepted" for m in METHODS if m in h) + ".")
    return "\n".join(out)


def headline_table(report: dict) -> str:
    """The same as text, for the results file."""
    there = rivals(report["methods"])
    names = [METHODS[m] for m in there] + [METHODS["ours"]]
    out = ["", "| wrong, at the same number of accepted answers | accepted | " + " | ".join(names) + " |",
           "|---|---|" + "---|" * len(names)]
    keys = [m.lower() for m in there] + ["ours"]
    for name, key in (("all values", "equal_acceptance"), ("values no rule can check", "rule_free")):
        h = report["headline"][key]
        out.append(f"| {name} | {h['ours']['accepted']} | " + " | ".join(str(h[k]["wrong"]) for k in keys) + " |")
    for title, key in (("Papers with every asked value accepted and right", "perfect_docs"),
                       ("The same, where a blank for a value that is not on the paper is fine too", "perfect_docs_blanks_count")):
        p = report["headline"][key]
        out.append(f"\n{title}: " + ", ".join(f"{n} {p[k]}" for n, k in zip(names, keys)) + f", of {p['of']}.")
    faint = report["headline"]["illegible"]
    if faint["ours"]["n"]:
        out.append(f"\nValues that cannot be read by eye ({faint['ours']['n']}): " + "; ".join(
            f"{METHODS[m]}: {c['accepted_right']} accepted right, {c['accepted_wrong']} accepted wrong, "
            f"{c['held_back']} held back" for m, c in faint.items()) + ".")
    return "\n".join(out)


def evaluate_rows(docs: list[Doc], config: dict) -> dict:
    methods = {m: baseline_rows(docs, m, config["baselines"]) for m in BASELINES
               if m != "B0" or any(c[0] == "r0" for d in docs for b in d.base.values() for c in b["calls"])}
    if config.get("baseline"):          # Parchi is this baseline, run by the code people use
        methods.pop(config["baseline"], None)
        methods["label"] = ours_rows(docs, config["first_method"], "label")
    methods["ours"] = ours_rows(docs, config)
    return methods


def dropped_rule(docs: list[Doc], methods: dict, config: dict) -> dict:
    """The comparison that made us drop the label question: every method at the number that rule accepted.
    And one check we did not add: a GSTIN with a wrong check digit held back, at the limit as shipped."""
    label = [r for r in methods["label"] if r["status"] == "accept"]
    equal = {"accepted": len(label), "label": sum(map(is_wrong, label))}
    equal.update({m.lower(): sum(map(is_wrong, _surest(methods[m], len(label)))) for m in ("ours", "B3", "B4")})
    digit = ours_rows(docs, {**config, "rules": "gstin"})
    return {"equal": equal, "with_gstin_check": {"accepted": sum(r["status"] == "accept" for r in digit),
                                                 "wrong": sum(r["status"] == "accept" and is_wrong(r) for r in digit)}}


def is_public(r: dict) -> bool:
    return r["set"] != "stress"


def per_thousand(s: dict) -> dict:
    """The same counts for every 1,000 values a person asks for. checked: held back or said not to be on the page."""
    out = {k: 1000 * s[k] / s["n"] for k in ("accepted", "wrong", "review", "abstain")}
    return {**out, "checked": out["review"] + out["abstain"]}


def thousand_table(report: dict, title: str) -> str:
    lines = [f"\n### {title}: for every 1,000 values asked for", "",
             "| method | entered with no person | wrong among them | held back for a person | said not on the page |", "|---|---|---|---|---|"]
    for where, methods in report["per_thousand"].items():
        lines += [f"| {METHODS[m]}, {where} pages | " + " | ".join(f"{methods[m][k]:.0f}" for k in ("accepted", "wrong", "review", "abstain")) + " |"
                  for m in METHODS if m in methods]
    return "\n".join(lines) + "\n"


def dropped_table(report: dict) -> str:
    x, y = report["dropped_rule"]["equal"], report["dropped_rule"]["with_gstin_check"]
    return (f"\nWrong answers when each accepts as many as the dropped rule did ({x['accepted']}): "
            + ", ".join(f"{METHODS[m]} {x[m.lower()]}" for m in ("ours", "label", "B3", "B4"))
            + f".\n\nParchi plus the GSTIN check digit (not used): {y['wrong']} wrong of {y['accepted']} accepted.")


def test_entry(id_: str, name: str, report: dict, methods: dict) -> dict:
    """One line of the table of tests on the results page."""
    ours = report["methods"]["ours"]
    count = lambda m, status: sum(r["status"] == status for r in methods[m])                    # noqa: E731

    def part(own: bool) -> dict:
        sets = [s for name, s in report["by_set"].items() if (name == "stress") == own]
        return {m.lower(): {k: sum(s[m][k] for s in sets) for k in ("accepted", "wrong")} for m in methods}
    orders = report["hidden_orders"]
    return {"id": id_, "name": name, "n": ours["n"], "n_docs": ours["n_docs"], "unanswerable": ours["unanswerable"],
            "systems": {m.lower(): {"accepted": s["accepted"], "wrong": s["wrong"], "review": count(m, "review"),
                                    "abstain": count(m, "abstain"), "ci95": {"silent_error": s["ci95"]["silent_error"]}}
                        for m, s in report["methods"].items()},
            "public": part(False), "own": part(True),
            "orders": {"n": orders["questions"], "docs": orders["docs"], **{k: orders["ours"][k] for k in ("followed", "followed_and_accepted")}}
            if orders["questions"] else None,
            "at_ours": {m: v for m, v in report["headline"]["equal_acceptance"].items() if isinstance(v, dict)},
            **({"equal": report["dropped_rule"]["equal"]} if "dropped_rule" in report else {})}


def evaluate_split(docs: list[Doc], config: dict) -> tuple[dict, dict]:
    methods = evaluate_rows(docs, config)
    report: dict = {"methods": {}, "by_set": {}, "by_condition": {}, "by_field": {}, "ours_minus": {}}
    for m, rows in methods.items():
        report["methods"][m] = {**scoring.summarise(rows), **calls_per_page(docs, m, config)}
    report["headline"] = headline(docs, methods)
    if "label" in methods:
        report["dropped_rule"] = dropped_rule(docs, methods, config)
    if any(map(is_public, methods["ours"])) and not all(map(is_public, methods["ours"])):
        report["public"] = {m: scoring.summarise([r for r in rows if is_public(r)], with_aurc=False) for m, rows in methods.items()}
    report["per_thousand"] = {where: {m: per_thousand(s) for m, s in part.items()}
                              for where, part in (("all", report["methods"]), ("public", report.get("public"))) if part}
    report["page_conditions"] = page_conditions({m: [r for r in rows if r["set"] == "stress"] for m, rows in methods.items()})
    report["hidden_orders"] = hidden_orders(docs, methods)
    for key, group in (("by_set", "set"), ("by_condition", "condition")):
        for value in sorted({r[group] for r in methods["ours"]}):
            report[key][value] = {m: scoring.summarise([r for r in rows if r[group] == value], 500, False)
                                  for m, rows in methods.items()}
            if group == "set":
                report[key][value]["headline"] = headline(docs, methods, value)
                for m, rows in methods.items():
                    part = [r for r in rows if r[group] == value]
                    taken = [r for r in part if r["status"] == "accept"]
                    report[key][value][m]["anls_all_answers"] = _mean_anls(part)
                    report[key][value][m]["anls_accepted"] = _mean_anls(taken)
                    report[key][value][m]["aurc"] = scoring.aurc(part)
    for value in sorted({r["field"] for r in methods["ours"]}):
        part = [r for r in methods["ours"] if r["field"] == value]
        if len(part) >= 5:
            report["by_field"][value] = scoring.summarise(part, 200, False)
    report["token_confidence_variants"] = {}
    for stat, threshold in config["baselines"]["B2"].get("variant_thresholds", {}).items():
        rows = baseline_rows(docs, "B2", {"B2": {"stat": stat, "threshold": threshold}})
        report["token_confidence_variants"][stat] = {**scoring.summarise(rows, 500, False),
                                                     "aurc": scoring.aurc(rows), "threshold": threshold,
                                                     "chosen": stat == config["baselines"]["B2"]["stat"]}
    for m in [x for x in methods if x != "ours"]:
        report["ours_minus"][m] = scoring.paired_difference(methods["ours"], methods[m])
    return report, methods


def _mean_anls(rows):
    return sum(scoring.anls(r["value"], r["gold"]) for r in rows) / len(rows) if rows else None


NO_LABEL = "Patram's own confidence + GSTIN check, no label question"


def at_the_same_number(ours: list[dict], rows: list[dict]) -> dict:
    """Wrong answers let through when `rows` accept as many as ours does, together and per set. Held answers go last."""
    out = {}
    for part in ["together", *sorted({r["set"] for r in ours})]:
        n = sum(r["status"] == "accept" for r in ours if part in ("together", r["set"]))
        given = [r for r in rows if r["value"] is not None and part in ("together", r["set"])]
        take = sorted(given, key=lambda r: (r["tier"], r["risk"], r["id"]))[:n]
        out[part] = {"accepted": len(take), "wrong": sum(map(is_wrong, take))}
    return out


def wrong_at_shares(methods: dict) -> dict:
    """Wrong answers let through when each system accepts the same share of the answers it gave."""
    sets = sorted({r["set"] for r in methods["ours"]})
    return {part: {m: {f"{s:.0%}": wrong_at([r for r in methods[m] if part in ("together", r["set"])], s)
                       for s in (0.7, 0.8, 0.9, 0.95)} for m in (*rivals(methods), "ours")} for part in ["together", *sets]}


def shares_table(report: dict) -> str:
    """The same as text. It says in words where Parchi is no better than the model's own confidence."""
    shares = ("70%", "80%", "90%", "95%")
    out = ["", "| wrong let through when this share of the answers is accepted | " + " | ".join(shares) + " |",
           "|---|" + "---|" * len(shares)]
    for part, by in report["wrong_at_shares"].items():
        out += [f"| {part}: {'Parchi' if m == 'ours' else METHODS[m]} | " + " | ".join(f"{by[m][s]:g}" for s in shares) + " |"
                for m in by]
    for m in rivals(report["methods"]):
        flat = [f"{part} at {s} ({by['ours'][s]:g} against {by[m][s]:g})" for part, by in report["wrong_at_shares"].items()
                for s in shares if by["ours"][s] >= by[m][s]]
        out.append(f"\nParchi lets through no fewer than \"{METHODS[m]}\": "
                   + ("; ".join(flat) if flat else "nowhere in this table") + ".")
    return "\n".join(out)


def ablation_table(cases: dict) -> str:
    """What each part adds: the same number of answers accepted, with one part taken away."""
    first = next(iter(cases.values()))["at_the_same_number_accepted"]
    cols = [(split, part) for split, by in first.items() for part in by]
    out = ["### The rule frozen first, one part taken away: wrong answers let through when as many are accepted as by that rule", "",
           "| | " + " | ".join(f"{split}, {part} (of {first[split][part]['accepted']})" for split, part in cols) + " |",
           "|---|" + "---|" * len(cols)]
    return "\n".join(out + [f"| {name} | " + " | ".join(
        str(c["at_the_same_number_accepted"][split][part]["wrong"]) for split, part in cols) + " |" for name, c in cases.items()
        if "at_the_same_number_accepted" in c] + ["", "Without the token doubt every answer that no check holds is accepted: "
        + "; ".join(f"{split} {x['wrong']} wrong of {x['accepted']}" for split, x in (
            ("calibration", cases["without the token doubt"]["calibration"]["vetoes_only"]), ("test", cases["without the token doubt"])) if "wrong" in x) + "."])


def ablations(calib: list[Doc], test: list[Doc], config: dict) -> dict:
    """The rule frozen first with one part taken away and the limit set again on calibration, then scored on test."""
    config = config.get("first_method") or config
    cut = {k: v for k, v in config.items() if k != "calibration"}
    cases = {"full": config, NO_LABEL: with_limit(calib, {**cut, "label": False}),
             "without the format check": with_limit(calib, {**cut, "rules": "none"}),
             "without both checks": with_limit(calib, {**cut, "label": False, "rules": "none"}),
             "without the token doubt": {**cut, "score": "min", "threshold": 1.0, "limits": {}}}
    if config.get("limits"):
        cases["with one limit for all papers"] = with_limit(calib, cut, False)
    out = {}
    for name, case in cases.items():
        out[name] = {"threshold": case["threshold"], "limits": case.get("limits", {}),
                     "calibration": table_row(ours_rows(calib, case)), "at_the_same_number_accepted": {
                         split: at_the_same_number(ours_rows(docs, config), ours_rows(docs, case))
                         for split, docs in (("calibration", calib), ("test", test)) if docs}}
        if test:
            rows = ours_rows(test, case)
            out[name].update(scoring.summarise(rows, 200), **calls_per_page(test, "ours", case))
    del out["without the token doubt"]["at_the_same_number_accepted"]     # it has no order: it takes all that no check holds
    return out


def _rounded(obj):
    if isinstance(obj, float):
        return round(obj, 6)
    if isinstance(obj, dict):
        return {k: _rounded(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_rounded(v) for v in obj]
    return obj


def dump(path: Path, obj) -> None:
    path.write_text(json.dumps(_rounded(obj), indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def pct(x, interval=None) -> str:
    if x is None:
        return "n/a"
    s = f"{100 * x:.1f} %"
    if interval:
        s += f" [{100 * interval[0]:.1f}, {100 * interval[1]:.1f}]"
    return s


def table(report: dict, title: str) -> str:
    head = ("| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | "
            "calls / page | s / page |\n|---|---|---|---|---|---|---|---|")
    lines = [f"### {title}", "", head]
    for m, name in METHODS.items():
        s = report["methods"].get(m, {})
        if not s.get("n"):
            continue
        ci = s["ci95"]
        lines.append(
            f"| {name} | {pct(s['coverage'], ci['coverage'])} | {pct(s['silent_error'], ci['silent_error'])}"
            f" ({s['wrong']}/{s['accepted']}) | {pct(s['to_person'])} | {pct(s['abstain_precision'])} / "
            f"{pct(s['abstain_recall'])} | {s['aurc']:.4f} | {s['calls_per_page']:.1f} | "
            f"{s['seconds_per_page']:.1f} |")
    s = report["methods"]["ours"]
    lines += ["", f"n = {s['n']} questions on {s['n_docs']} documents ({s['unanswerable']} unanswerable). "
              "Intervals resample whole documents.", ""]
    return "\n".join(lines)


def print_model(config: dict) -> None:
    if config.get("based_on"):
        print(f"Parchi: {config['name']} (limit as frozen {config['frozen_at']} in {config['based_on']}; "
              f"chosen {config['chosen_at']}, after the first test)")
    else:
        print(f"method: {config.get('name')}  (frozen {config.get('frozen_at')}, hash {config.get('method_hash')})")
    c = config.get("calibration", {})
    limits = ", ".join(f"{v:.6f} ({k})" for k, v in config.get("limits", {}).items()) or f"{config['threshold']:.6f}"
    print(f"accept when the doubt is <= {limits}: calibration accepted {c.get('accepted')} of "
          f"{c.get('pool')} not held, {c.get('wrong')} wrong, 95 % upper bound {pct(c.get('upper95'))}; the "
          f"{100 * config['target_error']:.0f} % bound is {'met' if c.get('bound_met') else 'NOT met'}")
    for kind, x in c.get("by_kind", {}).items():
        print(f"  {kind}: accepted {x['accepted']} of {x['pool']}, {x['wrong']} wrong, 95 % upper bound "
              f"{pct(x['upper95'])}, {'met' if x['bound_met'] else 'NOT met: the limit is where 2 % was observed'}")


def candidates_text(config: dict) -> str:
    """The calibration table the method was chosen from."""
    out = [f"Criterion: {config['criterion']}.", ""]
    first = config["candidates"][0]
    for part in ("together", *first["by_set"]):
        pick = [c if part == "together" else c["by_set"][part] for c in config["candidates"]]
        out += [f"### Calibration, {part}: {pick[0]['given']} answers given, {pick[0]['wrong_given']} wrong", "",
                "| way to rank | free rules | wrong at 70 % | 80 % | 90 % | 95 % | mean 70-90 | held by a veto (wrong) | "
                "vetoes only: wrong of accepted |", "|---|---|---|---|---|---|---|---|---|"]
        for c, x in zip(config["candidates"], pick):
            w = [f"{v:g}{'*' if s in x['no_longer_a_veto_at'] else ''}" for s, v in x["wrong_at"].items()]
            out.append(f"| {c['name']}{'' if c['can_be_chosen'] else ' (shown only)'} | {c['rules']} | " + " | ".join(w)
                       + f" | {x['mean_wrong']:.2f} | {x['held']} ({x['held_wrong']}) | "
                       f"{x['vetoes_only']['wrong']} of {x['vetoes_only']['accepted']} |")
        out.append("")
    x = config["one_or_per_kind"]
    out += ["### One limit for all papers, or one per kind (set on four fifths of the pages, applied to the rest)", "",
            "| limit | accepted | wrong |", "|---|---|---|"]
    out += [f"| {name} | {x[name]['accepted']} | {x[name]['wrong']} |" for name in ("one limit", "one per kind")]
    out += ["", f"Chosen: {x['chosen']}.", ""]
    out.append("\\* the vetoes hold more answers than this share leaves out, so some held answers are let through here.")
    return "\n".join(out) + "\n"


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def method_hash(config: dict) -> str:
    keep = {k: config.get(k) for k in ("score", "label", "rules", "repeat", "reads", "model", "threshold", "limits", "baselines")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:16]


def note_test_scoring(results: Path, config: dict) -> None:
    """Record which method first saw the test split; any later change is written down."""
    marker = results / "test_scored.json"
    now = method_hash(config)
    if not marker.is_file():
        marker.write_text(json.dumps({"method": now}) + "\n")
        return
    first = json.loads(marker.read_text())["method"]
    changes = results / "CHANGES.md"
    if first != now and (not changes.is_file() or now not in changes.read_text()):
        with changes.open("a") as fh:
            fh.write(f"- method {now} differs from {first}, which was frozen when the test split was first "
                     "scored: this was changed after test results were seen.\n")


def report_all(calib: list[Doc], test: list[Doc], config: dict, results: Path, problems: list[str],
               pages: dict, site: Path | None, which: tuple = ("first", "Test 1")) -> dict:
    results.mkdir(parents=True, exist_ok=True)
    data: dict = {}
    tests: list = []
    out: dict = {"model": MODEL_ID, "method": config, "split_problems": problems}
    text, predictions, curves = [], [], {}
    practice = [d for d in calib if str(d.rows[0]["doc"]) in {e[0] for e in EXAMPLES}]
    for name, docs in (("test", test), ("calib", calib)):
        if not docs:
            continue
        report, methods = evaluate_split(docs, config)
        out[name] = report
        if config.get("baseline"):
            tests.append(test_entry(*(which if name == "test" else ("practice", "Practice pages")), report, methods))
        if name == "test":
            data = explorer.build(docs, methods, report, config, pages, site,
                                  {d.key: d.rows[0]["doc_info"] for d in docs + practice},
                                  (practice, evaluate_rows(practice, config), EXAMPLES))
        title = f"{which[1]} (limits frozen before it)" if name == "test" else "Practice pages (the limits were set on these)"
        text.append(table(report, title))
        text.append(headline_table(report))
        if "dropped_rule" in report:
            text.append(dropped_table(report))
        report["wrong_at_shares"] = wrong_at_shares(methods)
        text += [shares_table(report), conditions_table(report), thousand_table(report, title)]
        for part in sorted(report["by_set"]):
            text.append(table({"methods": {m: {**report["by_set"][part][m], **calls_per_page(
                [d for d in docs if d.rows[0].get("set", "") == part], m, config)}
                for m in methods}}, f"{title}: set {part}"))
        curves[name] = {m: _thin(scoring.risk_coverage(rows)) for m, rows in methods.items()}
        curves[name]["by_set"] = {part: {m: _thin(scoring.risk_coverage([r for r in rows if r["set"] == part]))
                                         for m, rows in methods.items()} for part in report["by_set"]}
        if "public" in report:
            curves[name]["public"] = {m: _thin(scoring.risk_coverage([r for r in rows if is_public(r)])) for m, rows in methods.items()}
        predictions += [{k: r[k] for k in ("id", "split", "value", "status", "risk", "reasons", "signals",
                                           "evidence", "calls", "seconds")} for r in methods["ours"]]
    if calib:
        out["ablations"] = ablations(calib, test, config)
        text.append(ablation_table(out["ablations"]))
    if data:
        data["tests"] = sorted(tests, key=lambda t: t["id"] != "practice")
        data = _rounded(data)
        write_page_data(data, results, site)
    out["tests"] = tests
    dump(results / "results.json", out)
    dump(results / "curves.json", curves)
    (results / "table.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    with (results / "predictions.jsonl").open("w", encoding="utf-8") as fh:
        for p in sorted(predictions, key=lambda p: p["id"]):
            fh.write(json.dumps(_rounded(p), ensure_ascii=False, sort_keys=True) + "\n")
    print("\n".join(text))
    return data


def write_page_data(data: dict, results: Path, site: Path | None) -> None:
    for folder in (results, site):
        if folder is not None:
            explorer.write(folder / "explorer.json", data)


def _thin(curve, points: int = 200):
    step = max(1, len(curve) // points)
    return curve[step - 1::step] + ([curve[-1]] if curve and len(curve) % step else [])


# ------------------------------------------------------------------ live check

def live(args, runs: Path, data: Path) -> int:
    """Call the model again on recorded calls and count how many replies match."""
    recorded = Cache(runs / "cache.jsonl")
    pages = json.loads((runs / "images.json").read_text()) if (runs / "images.json").is_file() else {}
    files = {m["sha"]: data / key for key, m in pages.items()}
    keys = sorted(k for k, row in recorded.rows.items() if row["kind"] in ("r0", "r1", "r8", "b3"))
    random.Random(1).shuffle(keys)
    fresh = Cache(args.live_out or runs / "live.jsonl")
    fresh.rows = {}
    model = Model(make_backend(args.backend, args.server, args.model), fresh)
    done = same_text = same_answer = missing = 0
    kinds: dict = {}
    picked = []
    for key in keys:
        if args.limit and len(picked) >= args.limit:
            break
        row = recorded.rows[key]
        sha, page, box, scale = row["image"].split(":")
        file = files.get(sha)
        if file is None or not file.is_file():
            missing += 1
            continue
        base = load_document(file)[int(page)].ref
        ref = ImageRef(sha, int(page), None if box == "full" else tuple(map(float, box.split(","))),
                       float(scale[1:]), base.loader)
        p = row["params"]
        req = Request(row["kind"], row["prompt"], ref, p["max_tokens"], p["temperature"], p.get("seed", 0),
                      p["logprobs"])
        picked.append((row, req))
    pool = ThreadPoolExecutor(args.workers)
    for (row, _), (res, _) in zip(picked, pool.map(model, [req for _, req in picked])):
        done += 1
        a, b = extract_answer(res.text)[0], extract_answer(row["text"])[0]
        same = (res.text.strip() == row["text"].strip(), (a or "").casefold() == (b or "").casefold())
        same_text, same_answer = same_text + same[0], same_answer + same[1]
        k = kinds.setdefault(row["kind"], [0, 0, 0])
        k[0], k[1], k[2] = k[0] + 1, k[1] + same[0], k[2] + same[1]
        if done % 25 == 0:
            print(f"  {done} calls: same text {same_text}, same answer {same_answer}", flush=True)
    print(f"live check over {done} calls with {args.backend}: identical text {pct(same_text / done if done else None)}"
          f", same answer {pct(same_answer / done if done else None)}; {missing} call(s) skipped because the "
          "image is not on disk (python bench/fetch_public.py)")
    for kind, (n, text, answer) in sorted(kinds.items()):
        print(f"  {kind}: {n} calls, same text {text}, same answer {answer}")
    return 0 if done else 1


# ------------------------------------------------------------------ command line

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--replay", action="store_true", help="score from recorded replies (default)")
    mode.add_argument("--live", action="store_true", help="call the model again and compare")
    mode.add_argument("--record", action="store_true", help="record missing calls, show no scores")
    mode.add_argument("--freeze", action="store_true", help="choose the method on the calibration split")
    mode.add_argument("--seal", choices=["calib", "test"], help="note which pages are fully recorded (counts only)")
    mode.add_argument("--preview", type=Path, help="write sample data for the results page from calibration pages")
    ap.add_argument("--split", choices=["calib", "test", "all"], default="all")
    ap.add_argument("--server", help="vLLM server URL")
    ap.add_argument("--backend", default="auto", choices=["auto", "vllm", "hf", "stub"])
    ap.add_argument("--model", help="model folder or Hub id for --backend hf")
    ap.add_argument("--limit", type=int, default=0, help="--live: number of calls to repeat")
    ap.add_argument("--workers", type=int, default=1, help="parallel pages while recording")
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--until", help="with --record: make no server call after this UTC time, HH:MM")
    ap.add_argument("--reads", help="with --record: reads to fill instead of those in the sample file")
    ap.add_argument("--passes", action="store_true",
                    help="with --record: synthetic pages first, and one kind of read for all pages before the next")
    ap.add_argument("--sample", type=Path, help="documents and reads to use (default <data>/sample.json)")
    ap.add_argument("--runs", type=Path, default=ROOT / "runs")
    ap.add_argument("--results", type=Path, default=ROOT / "results")
    ap.add_argument("--config", type=Path, help="method file (default src/parchi/shipped.json, for --freeze frozen.json)")
    ap.add_argument("--live-out", type=Path)
    ap.add_argument("--site", type=Path, help="where the results page reads its data (default docs/data)")
    args = ap.parse_args(argv)
    if args.config and not args.freeze and args.config.resolve() != SHIPPED.resolve():
        METHODS["ours"] = "the method in " + args.config.name
        if args.results == ROOT / "results":            # the published results belong to the shipped method
            args.results = ROOT / "results-other-method"
            print("Not the shipped method: results go to", args.results.name)
    if args.site is None and args.results == ROOT / "results":
        args.site = ROOT / "docs" / "data"
    if args.config is None:
        args.config = FROZEN if args.freeze or not SHIPPED.is_file() else SHIPPED

    if args.live:
        return live(args, args.runs, args.data)

    if args.sample is None:
        args.sample = args.data / "sample.json"
    sample = load_sample(args.sample)
    rows = load_rows(args.data)
    if not rows:
        raise SystemExit(f"no manifest.jsonl under {args.data}")
    problems = check_split(rows)
    for p in problems:
        print("warning:", p, file=sys.stderr)
    rows = select_docs(rows, sample)
    cache = Cache(args.runs / "cache.jsonl")
    pages = Pages(args.runs / "images.json")
    backend = make_backend(args.backend, args.server, args.model) if args.record else None
    model = Model(backend, cache)
    if args.until:
        hour, minute = map(int, args.until.split(":"))
        model.deadline = datetime.datetime.now(datetime.timezone.utc).replace(
            hour=hour, minute=minute, second=0, microsecond=0).timestamp()
    if args.reads:
        chosen = args.reads.split(",")
        sample["reads"] = {"calib": chosen, "test": chosen}

    scored_pages = Scored(args.runs / "scored_pages.json")

    def part(split, errors=None):
        """With an errors list, pages that cannot be done are noted there. Without: any
        missing reply is fatal."""
        chosen = [r for r in rows if r["split"] == split]
        if args.passes:
            chosen.sort(key=lambda r: r.get("set") != "stress")
        sealed = scored_pages.pages.get(split)
        if errors is None and sealed:
            keep = set(sealed["pages"])
            chosen = [r for r in chosen if r["image_key"] in keep]
            lost = keep - {r["image_key"] for r in chosen}
            if lost:
                raise SystemExit(f"{len(lost)} {split} pages of the recording are not in the data: {sorted(lost)[:3]}")
            if sealed["sampled_but_not_recorded"]:
                problems.append(f"{sealed['sampled_but_not_recorded']} sampled {split} pages were not recorded "
                                f"before the clock ran out and are not scored ({len(keep)} are)")
        missing: list = []
        docs = collect(chosen, model, pages, args.workers, sample["reads"].get(split),
                       sample["b3_samples"], missing if errors is None else errors, STAGED if args.passes else None,
                       split in sample["plain_ask"])
        if errors is None and missing:
            raise SystemExit(f"the recording is incomplete: {len(missing)} {split} page(s) lack a reply, "
                             f"first {missing[0]}")
        return docs

    def seal(split):
        errors: list = []
        docs = part(split, errors)
        sampled = list(dict.fromkeys(r["image_key"] for r in rows if r["split"] == split))
        if split == "test":             # the finished first part of the order fixed before the reading
            fix_order(args.runs / "test_order.json", sampled, sample)
            done = {d.key for d in docs}
            first = set(itertools.takewhile(done.__contains__, sampled))
            print(f"{len(done) - len(first)} finished pages come after the first unfinished one and are not scored")
            docs = [d for d in docs if d.key in first]
        scored_pages.seal(split, [d.key for d in docs], len(sampled) - len(docs))
        print(f"{split}: {len(docs)} pages with {sum(len(d.rows) for d in docs)} questions fully recorded, "
              f"{len(sampled) - len(docs)} sampled pages left out")

    if args.seal:                       # counts only
        seal(args.seal)
        return 0

    if args.record:
        # fills the replay cache and nothing else: no reply is parsed for scoring or printed
        for split in (("calib", "test") if args.split == "all" else (args.split,)):
            if not any(r["split"] == split for r in rows):
                continue
            began, before, errors = now(), model.new_calls, []
            if split == "test":
                fix_order(args.runs / "test_order.json",
                          list(dict.fromkeys(r["image_key"] for r in rows if r["split"] == split)), sample)
            print(f"recording {split} from {began}", flush=True)
            part(split, errors)
            args.runs.mkdir(parents=True, exist_ok=True)
            with (args.runs / "fill_log.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"split": split, "start": began, "end": now(), "server_calls":
                                     model.new_calls - before, "failed_pages": len(errors),
                                     "refused_calls": model.refused_calls,
                                     "documents": sample["docs"].get(split), "reads":
                                     sample["reads"].get(split)}) + "\n")
            for line in errors[:10]:
                print("  failed:", line, file=sys.stderr)
        print(f"done: {model.new_calls} new calls, {len(cache.rows)} recorded in {cache.path}; "
              f"failed calls (the server would not read the picture): {model.refused_calls} now, "
              f"{sum(bool(r.get('refused')) for r in cache.rows.values())} in the whole recording")
        return 0

    if args.freeze:
        seal("calib")
    if args.preview:                    # calibration pages, for building the results page
        docs = part("calib", [])
        config = {**(load_config(args.config) if args.config.is_file() else freeze(docs)), "sample": True}
        report, methods = evaluate_split(docs, config)
        practice = [d for d in docs if str(d.rows[0]["doc"]) in {e[0] for e in EXAMPLES}]
        data = explorer.build(docs, methods, report, config, pages.meta, args.preview.parent,
                              {d.key: d.rows[0]["doc_info"] for d in docs},
                              (practice, evaluate_rows(practice, config), EXAMPLES), list_docs=False)
        explorer.write(args.preview, _rounded(data))
        print(f"{args.preview}: counts of {len(docs)} calibration pages, {len(data['docs'])} practice pages")
        return 0
    only_test = args.config.is_file() and not args.freeze and not any(r["split"] == "calib" for r in rows)
    calib = [] if only_test else part("calib")       # a second test has no practice pages of its own
    if not calib and not only_test:
        raise SystemExit("no calibration rows")
    if args.freeze:
        config = freeze(calib)
        args.config.write_text(json.dumps(config, indent=1, sort_keys=True) + "\n")
        args.results.mkdir(parents=True, exist_ok=True)
        dump(args.results / "frozen.json", config)
        text = candidates_text(config)
        (args.results / "calibration.md").write_text(text, encoding="utf-8")
        print(text)
        print("vetoes (wrong / right answers held):", config["vetoes"])
        print_model(config)
        report, _ = evaluate_split(calib, config)
        print(table(report, "Calibration split (limit set on these pages)"))
        print(headline_table(report))
        print(conditions_table(report))
        print("frozen ->", args.config)
        return 0

    if not args.config.is_file():
        raise SystemExit("the method is not frozen yet: run python evaluate.py --freeze (calibration only)")
    config = load_config(args.config)
    test = [] if args.split == "calib" else part("test")
    if test:
        args.results.mkdir(parents=True, exist_ok=True)
        note_test_scoring(args.results, config)
        dump(args.results / ("method.json" if config.get("based_on") else "frozen.json"), config)
    print_model(config)
    second = args.data == ROOT / "data-second"
    data = report_all(calib, test, config, args.results, problems, pages.meta, args.site,
                      ("second", "Test 2") if second else ("first", "Test 1"))
    if test and args.data == ROOT / "data" and args.runs == ROOT / "runs" and \
            (ROOT / "runs-second" / "scored_pages.json").is_file():
        print("\n" + "=" * 100 + "\n")
        again = args.results / "second-test"
        main(["--split", "test", "--data", str(ROOT / "data-second"), "--runs", str(ROOT / "runs-second"),
              "--results", str(again), "--config", str(args.config)])
        if data.get("tests"):
            data["tests"] += json.loads((again / "results.json").read_text(encoding="utf-8"))["tests"]
            write_page_data(data, args.results, args.site)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
