"""What Patram is asked about a page, and how its replies are parsed.

r0 the plain question (baseline), r1 the question with leave to say "I don't know", r8 the label question about
r1's answer, b3 = r1 asked again at temperature 0.7.
"""

from __future__ import annotations

import json
import math
import re

from .client import Model, Request
from .normalise import clean, is_idk
from .page import Page

PROMPTS = {
    "r0": "{question}\nAnswer with only the value.",
    "r1": "{question}\nAnswer with only the value, exactly as printed. If the answer is not on the "
          "page or cannot be read, say \"I don't know\".",
    "r8": "On this page, what label or heading is printed for the value \"{value}\"? Answer with the label "
          "exactly as printed. If this value is not printed on the page, answer: not printed.",
}
MAX_TOKENS = {"r0": 64, "r1": 64, "r8": 64, "b3": 64}


def ask(model: Model, page: Page, kind: str, prompt: str, *, image=None, logprobs=False,
        temperature=0.0, seed=0):
    return model(Request(kind, prompt, image or page.ref, MAX_TOKENS[kind], temperature, seed, logprobs))


# ------------------------------------------------------------------ parsing replies

_LEAD = re.compile(r"^\s*(?:answer|value)\s*(?:is\b|:)\s*|^\s*the\s+(?:[\w/&'-]+\s+){0,7}?(?:is|are|was)\s*:?\s+",
                   re.I)
_SPECIAL = re.compile(r"<\|[^|>]*\|>|</?s>")


def extract_answer(raw: str) -> tuple[str | None, tuple[int, int] | None]:
    """The answer inside a reply, and where its characters sit in the raw text.

    (None, None) means the model did not give an answer.
    """
    raw = raw or ""
    text = _SPECIAL.sub(" ", raw)
    text = re.sub(r"```(?:json)?", " ", text).strip()
    value: str | None = text
    if "{" in text:
        obj = parse_json(text)
        if obj and "answer" in obj:
            a = obj["answer"]
            if isinstance(a, (list, tuple)):
                a = ", ".join(str(x) for x in a)
            value = None if a is None else str(a)
    if value is None:
        return None, None
    value = _LEAD.sub("", value.strip()).strip()
    value = value.strip("*_`\"' \t\n").rstrip(".").strip("*_`\"' \t\n")
    if not value or is_idk(value):
        return None, None
    at = raw.rfind(value)
    return value, ((at, at + len(value)) if at >= 0 else None)


def placed_answer_tokens(tokens, span) -> list[tuple]:
    """(start, end, token) of the tokens that spell the answer, not the wrapper around it."""
    if not tokens:
        return []
    spans, pos = [], 0
    for token in tokens:
        spans.append((pos, pos + len(token[0]), token))
        pos += len(token[0])
    content = [s for s in spans if s[2][0].strip() and not _SPECIAL.fullmatch(s[2][0].strip())]
    if span is not None:
        inside = [s for s in content if s[0] < span[1] and s[1] > span[0]]
        if inside:
            return inside
    return [s for s in content if s[2][0].strip() != "."]


def answer_tokens(tokens, span) -> list[tuple]:
    return [t for _, _, t in placed_answer_tokens(tokens, span)]


def answer_logprobs(tokens, span) -> list[float]:
    return [t[1] for t in answer_tokens(tokens, span)]


def least_sure_piece(raw: str, tokens) -> tuple[str, int | None, int | None, float] | None:
    """(text, start, end, log-probability) of the token that `doubt(.., "min")` scores: the lowest of
    `answer_logprobs`. start and end are places in the answer, None if the pieces do not match it."""
    value, span = extract_answer(raw)
    placed = placed_answer_tokens(tokens, span) if value is not None else []
    if not placed:
        return None
    a, b, token = min(placed, key=lambda s: s[2][1])
    if span is not None and "".join(t[0] for t in tokens)[span[0]:span[1]] == value:
        start, end = max(a, span[0]) - span[0], min(b, span[1]) - span[0]
        text = value[start:max(start, end)]
        if text.strip():
            start += len(text) - len(text.lstrip())
            return text.strip(), start, start + len(text.strip()), token[1]
    text = token[0].strip()
    return text if text in value else "", None, None, token[1]


def entropy(top: list[float]) -> float:
    """Entropy (nats) of one token's distribution from its top alternatives; the mass
    outside them counts as one more outcome."""
    probs = [math.exp(x) for x in top]
    probs.append(max(0.0, 1.0 - sum(probs)))
    return -sum(p * math.log(p) for p in probs if p > 0)


def answer_entropies(tokens, span) -> list[float]:
    return [round(entropy(t[2]), 4) for t in answer_tokens(tokens, span) if len(t) > 2 and t[2]]


def parse_json(raw: str) -> dict | None:
    """The first JSON object in a reply; salvages key/value pairs from a cut-off one."""
    if not raw:
        return None
    start = raw.find("{")
    if start < 0:
        return None
    body = raw[start: raw.rfind("}") + 1] if "}" in raw[start:] else raw[start:]
    for candidate in (body, re.sub(r",\s*([}\]])", r"\1", body)):
        try:
            obj = json.loads(candidate)
            return obj if isinstance(obj, dict) else None
        except (json.JSONDecodeError, RecursionError):
            pass
    pairs = {}
    for k, v in re.findall(r'"([^"\\]{1,60})"\s*:\s*("(?:[^"\\]|\\.)*"|null|-?\d+(?:\.\d+)?(?=\s*[,}\n]))',
                           raw[start:]):
        try:
            pairs.setdefault(k, json.loads(v))
        except json.JSONDecodeError:
            continue
    return pairs or None


def parse_label(raw: str) -> str:
    """The label as the model gave it, or "not printed"."""
    s = clean(_SPECIAL.sub(" ", raw or "")).strip("*_`\"' ")
    return "not printed" if is_idk(s) else s          # judged whole, shown short
