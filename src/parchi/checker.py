"""A second open model as checker: it reads the same field, and only agrees or disagrees.

The value handed over is always Patram's. The second model is asked the question Patram was asked (r1), about the
same page, and only where Patram gave a value. Two limits on Patram's doubt decide (checker.json): one for a value
the second model also reads, one for a value it does not confirm.
"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

from .client import Model, VLLMBackend
from .page import ImageRef
from .policy import doubt
from .reads import PROMPTS, answer_logprobs, ask, extract_answer
from .scoring import is_correct

CHECKER_ID = "Qwen/Qwen3-VL-8B-Instruct"                         # Apache-2.0
CHECKER_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
RULE = Path(__file__).with_name("checker.json")                  # fixed on practice pages
MAX_PIXELS = 6_000_000                                           # larger scans are made smaller before they are sent


class CheckerBackend(VLLMBackend):
    """The same server call as for Patram, with a cap on the picture size."""

    def __init__(self, url: str, served_model: str | None = None, timeout: float = 600.0):
        super().__init__(url, served_model or os.environ.get("CHECKER_SERVED_NAME", CHECKER_ID), timeout)

    def _data_url(self, image: ImageRef) -> str:
        def smaller():
            im = image.load()
            s = (MAX_PIXELS / (im.width * im.height)) ** 0.5
            return im if s >= 1 else im.resize((int(im.width * s), int(im.height * s)))
        return super()._data_url(ImageRef(image.sha, image.page, None, 1.0, smaller))


def load_rule(path: str | Path | None = None) -> dict:
    return json.loads(Path(path or RULE).read_text(encoding="utf-8"))


def second_read(model: Model, page, question: str) -> tuple[str | None, float]:
    """(what the second model reads, its own doubt). None: it says the value is not there, or was not able to look."""
    res, _ = ask(model, page, "r1", PROMPTS["r1"].format(question=question), logprobs=True)
    value, span = extract_answer(res.text)
    return (None, 1.0) if value is None else (value, doubt(answer_logprobs(res.tokens, span), [], "min"))


def agrees(value: str | None, second: str | None, type_: str) -> bool:
    """The same value under the rule that scores every method. A blank agrees with nothing."""
    return value is not None and second is not None and is_correct(value, [second], type_)


def accepts(doubt_now: float, agreed: bool, rule: dict, second_doubt: float = 0.0) -> bool:
    if agreed and second_doubt <= rule.get("second_limit", 1.0):
        return doubt_now <= rule["limit_agreed"]
    return doubt_now <= rule["limit_alone"]
