"""What the command line and the web page both call."""

from __future__ import annotations

import os

from .client import Cache, Model, make_backend
from .page import BadInput, load_document
from .pipeline import Question, answer, best_per_field, bill_questions
from .policy import load_config

MAX_QUESTION = 500


def make_model(backend: str = "auto", server: str | None = None, model_path: str | None = None,
               cache: str | None = None) -> Model:
    cache = cache or os.environ.get("PARCHI_CACHE")
    return Model(make_backend(backend, server, model_path), Cache(cache) if cache else None)


def read_document(model: Model, source, mode: str, questions: list[str] | None = None,
                  config: dict | None = None, workers: int = 4) -> dict:
    """source: path or bytes. mode: 'bill' or 'ask'."""
    config = config or load_config()
    if mode == "bill":
        asked = bill_questions()
    elif mode == "ask":
        cleaned = [" ".join(q.split())[:MAX_QUESTION] for q in (questions or []) if q and q.strip()]
        if not cleaned:
            raise BadInput("type a question about the document")
        asked = [Question(f"q{i + 1}", q) for i, q in enumerate(cleaned[:20])]
    else:
        raise BadInput(f"unknown mode: {mode}")
    pages = load_document(source)
    per_page = answer(model, pages, asked, config, bill=mode == "bill", workers=workers)
    return {"mode": mode, "pages": [{"page": i + 1, "answers": rows} for i, rows in enumerate(per_page)],
            "answers": best_per_field(per_page), "fitted": config.get("fitted", False),
            "calibration": config.get("calibration")}
