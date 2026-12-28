"""Ask Patram about one page, then judge every answer on it."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from . import label_names
from . import reads as R
from .client import Model, Response
from .fields import BILL_FIELDS, known_field, paper_kind
from .normalise import canonical, clean, infer_type
from .page import Page
from .policy import decide, doubt, limit_for, sure_percent
from .rules import Item, check_page

REPEATS = 2                      # extra asks per question where the method or a baseline uses them
B3_TEMPERATURE = 0.7


@dataclass(frozen=True)
class Question:
    name: str                    # key of the answer
    question: str
    label: str = ""              # short name shown to the reader
    type: str | None = None      # None: judged from the answer
    field: str | None = None     # purchase-bill field id, if it is one: the sums need it
    about: str | None = None     # what the asker calls the field, if they gave it a name

    @property
    def known(self) -> str | None:
        """The business-paper field whose usual labels we know. Only then is the label question asked."""
        return known_field(self.field or self.about, self.question)


def bill_questions() -> list[Question]:
    return [Question(f.id, f.question, f.label, f.type, f.id) for f in BILL_FIELDS]


@dataclass
class Reads:
    """Everything Patram said about one question."""

    asked: str | None = None                       # the answer, None when "I don't know"
    logprobs: list = field(default_factory=list)   # of the tokens that spell the answer
    entropies: list = field(default_factory=list)  # of the same tokens
    label: str | None = None                       # reply to the label question, None when it was not asked
    repeats: list = field(default_factory=list)    # the answers when asked again
    refused: bool = False                          # the model server would not read this picture
    label_refused: bool = False                    # the same, for the label question
    reply: Response | None = None                  # the reply the answer was taken from


@dataclass
class PageReads:
    page: Page
    bill: bool                   # a purchase bill, on which the sums can be checked
    questions: list
    by_name: dict = field(default_factory=dict)        # name -> Reads
    calls: dict = field(default_factory=dict)          # name -> [(read, key, seconds)]


def _first_answer(res) -> tuple[str | None, list, list]:
    value, span = R.extract_answer(res.text)
    if value is None:
        return None, [], []
    return value, R.answer_logprobs(res.tokens, span), R.answer_entropies(res.tokens, span)


def read_page(model: Model, page: Page, questions: list[Question], enabled: list[str], bill: bool,
              workers: int = 1, label_all: bool = False) -> PageReads:
    """Make the calls: r1 always, r8 (the label question) and b3 (repeats) if enabled. The label question goes
    only to answers for a known field; label_all asks it for every answer, as the recording for the study does."""
    out = PageReads(page, bill, list(questions))
    out.by_name = {q.name: Reads() for q in questions}
    out.calls = {q.name: [] for q in questions}
    if page.problem:
        return out

    def one(q: Question) -> None:
        r = out.by_name[q.name]

        def call(kind: str, prompt: str, **kw):
            res, key = R.ask(model, page, kind, prompt, logprobs=True, **kw)
            out.calls[q.name].append((kind, key, res.seconds))
            return res

        prompt = R.PROMPTS["r1"].format(question=q.question)
        res = call("r1", prompt)
        r.reply, r.refused = res, bool(res.refused)
        r.asked, r.logprobs, r.entropies = _first_answer(res)
        if "r8" in enabled and r.asked is not None and (label_all or q.known):
            back = call("r8", R.PROMPTS["r8"].format(value=clean(r.asked)[:200]))
            r.label_refused = bool(back.refused)
            r.label = R.parse_label(back.text)
        if "b3" in enabled and r.asked is not None:
            r.repeats = [R.extract_answer(call("b3", prompt, temperature=B3_TEMPERATURE, seed=seed).text)[0]
                         for seed in range(1, REPEATS + 1)]

    if workers > 1 and len(questions) > 1:
        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(one, questions))
    else:
        for q in questions:
            one(q)
    return out


def _differs(repeats: list, value: str, type_: str) -> str | None:
    """The first repeated answer that is not the same value."""
    mine = canonical(value, type_) or canonical(value, "text")
    for other in repeats:
        if other is None:
            return "I don't know"
        if (canonical(other, type_) or canonical(other, "text")) != mine:
            return other
    return None


def judge_page(pr: PageReads, config: dict) -> list[dict]:
    """The decision for every question of a page. Calls nothing."""
    if pr.page.problem:
        why = ("the page is blank: there is nothing to read" if pr.page.problem == "blank"
               else "the image is too small to read")
        return [_row(q, None, "text", "abstain", 1.0, False, [why], {}, [], pr) for q in pr.questions]

    # names tried in the study and not used by the method: "label check on receipts too"
    names = {**label_names.N, **config.get("more_label_names", {})}
    known = {q.name: q.known or (q.about if q.about in config.get("more_label_names", {}) else None)
             for q in pr.questions}
    types = {q.name: q.type or infer_type(pr.by_name[q.name].asked) for q in pr.questions}
    checked = check_page([Item(q.name, known[q.name], pr.by_name[q.name].asked, types[q.name]) for q in pr.questions],
                         config["rules"], pr.bill)
    rows = []
    for q in pr.questions:
        r, type_ = pr.by_name[q.name], types[q.name]
        asked_label = config["label"] and known[q.name] is not None and r.label is not None
        verdict = label_names.judge(known[q.name], r.asked, r.label, names) if asked_label else "echo"
        failed = [x for x in checked if not x.ok and q.name in x.fields]
        sig = {"kind": paper_kind(q.field or q.about),
               "doubt_min": doubt(r.logprobs, r.entropies, "min"), "doubt_entropy": doubt(r.logprobs, r.entropies, "entropy"),
               "label": r.label[:120] if asked_label and verdict in ("", "other") else None,
               "label_other": int(verdict == "other"),
               "rules_failed": [x.rule for x in failed], "rule_failures": [x.reason for x in failed],
               "repeat_differs": _differs(r.repeats, r.asked, type_) if config["repeat"] and r.asked is not None else None,
               "refused": r.refused or (r.label_refused and asked_label)}     # a check that failed is not a pass
        status, risk, held, reasons = decide(r.asked, sig, config)
        used = [c for c in pr.calls[q.name] if c[0] == "r1" or (c[0] == "r8" and asked_label)
                or (c[0] == "b3" and config["repeat"])]
        row = _row(q, r.asked, type_, status, risk, held, reasons, sig, used, pr)
        if asked_label:
            row["label_check"] = {"reply": None if verdict == "not printed" else r.label[:120], "flag": verdict == "other"}
        rows.append(row)
    return rows


def _row(q, value, type_, status, risk, held, reasons, sig, calls, pr: PageReads) -> dict:
    return {"field": q.name, "label": q.label or q.name, "question": q.question, "type": type_,
            "value": value, "normalised": canonical(value, type_), "status": status, "risk": risk, "hard": held,
            "reasons": [r[:1].upper() + r[1:] for r in reasons], "signals": sig,
            "evidence": {} if value is None else {"page": pr.page.ref.page + 1}, "calls": len(calls),
            "seconds": round(sum(s for _, _, s in calls), 3)}


def add_least_sure(rows: list[dict], pr: PageReads, config: dict) -> list[dict]:
    """For the upload page: the piece of each answer that decided its score, as "least_sure". Changes no
    decision. Left out when there is no answer or the score is not the least sure token."""
    for row in rows:
        reply = pr.by_name[row["field"]].reply
        if row["value"] is None or config["score"] != "min" or reply is None:
            continue
        piece = R.least_sure_piece(reply.text, reply.tokens)
        if piece is not None:
            sure, limit = sure_percent(row["signals"]["doubt_min"], limit_for(row["signals"], config))
            row["least_sure"] = {"text": piece[0], "start": piece[1], "end": piece[2], "sure": sure, "limit": limit}
    return rows


def answer(model: Model, pages: list[Page], questions: list[Question], config: dict, bill: bool,
           workers: int = 1) -> list[list[dict]]:
    """For each page, one row per question."""
    read = [read_page(model, p, questions, config["reads"], bill, workers) for p in pages]
    return [add_least_sure(judge_page(pr, config), pr, config) for pr in read]


_RANK = {"accept": 0, "review": 1, "abstain": 2}


def best_per_field(per_page: list[list[dict]]) -> list[dict]:
    """Across pages: the answer a person would take. Differing accepted values go to review."""
    out = []
    for rows in zip(*per_page):
        found = [dict(r, page=i + 1) for i, r in enumerate(rows)]
        best = dict(min(found, key=lambda r: (_RANK[r["status"]], r["risk"])))
        others = {r["normalised"] for r in found if r["status"] == "accept"}
        if len(others) > 1:
            best["status"] = "review"
            pages = ", ".join(f"page {r['page']}: {r['value']}" for r in found if r["status"] == "accept")
            best["reasons"] = [f"Different pages give different values ({pages}); check which page you mean"]
        out.append(best)
    return out


# ------------------------------------------------------------------ baselines use the same model

def read_baselines(model: Model, page: Page, q: Question, repeats: int = REPEATS, plain_ask: bool = True) -> dict:
    """The plain ask (if wanted), the ask with "I don't know", and the same ask repeated."""
    if page.problem:
        return {"plain": None, "asked": None, "logprobs": [], "entropies": [], "samples": [], "calls": []}
    calls = []

    def call(kind, prompt, **kw):
        res, key = R.ask(model, page, kind, prompt, **kw)
        calls.append((kind, key, res.seconds))
        return res

    plain = None
    if plain_ask:
        plain = R.extract_answer(call("r0", R.PROMPTS["r0"].format(question=q.question)).text)[0]
    prompt = R.PROMPTS["r1"].format(question=q.question)
    asked, logprobs, entropies = _first_answer(call("r1", prompt, logprobs=True))
    samples = [_first_answer(call("b3", prompt, logprobs=True, temperature=B3_TEMPERATURE, seed=seed))[:2]
               for seed in range(1, repeats + 1)]
    return {"plain": plain, "asked": asked, "logprobs": logprobs, "entropies": entropies,
            "samples": samples, "calls": calls}
