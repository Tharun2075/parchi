"""The piece the upload page points at is the one the decision was made on: on every recorded answer of both tests
and of the practice pages, and on made-up replies for the edges."""

import json
import math
from collections import Counter
from pathlib import Path

import pytest

import evaluate
from parchi.api import read_document
from parchi.client import Cache, Model, Response, StubBackend
from parchi.page import Page
from parchi.pipeline import add_least_sure, judge_page, read_page
from parchi.policy import doubt, load_config, sure_percent
from parchi.reads import least_sure_piece

ROOT = Path(__file__).resolve().parents[1]
CONFIG = load_config()


@pytest.mark.parametrize("data,runs,results", [("data", "runs", "results"),
                                               ("data-second", "runs-second", "results/second-test")])
def test_same_token_as_the_decision_on_all_recorded_answers(data, runs, results):
    """Position counts are printed with pytest -s."""
    stored = {r["id"]: r for r in map(json.loads, (ROOT / results / "predictions.jsonl").open(encoding="utf-8"))}
    pages = json.loads((ROOT / runs / "images.json").read_text())
    model, by_page = Model(None, Cache(ROOT / runs / "cache.jsonl")), {}
    for row in evaluate.load_rows(ROOT / data):
        by_page.setdefault(row["image_key"], []).append(row)
    seen, count = set(), Counter()
    for key, rows in by_page.items():
        if not any(r["id"] in stored for r in rows):
            continue
        questions, bill, owner = evaluate.questions_for(rows)
        pr = read_page(model, Page.from_meta(pages[key]), questions, ["r1"], bill)
        before = json.dumps(judge_page(pr, CONFIG))
        judged = judge_page(pr, CONFIG)
        for row in add_least_sure(judged, pr, CONFIG):
            unsure = row.pop("least_sure", None)
            if row["field"] not in owner or owner[row["field"]]["id"] not in stored:
                continue
            old = stored[owner[row["field"]]["id"]]
            seen.add(old["id"])
            assert (row["value"], row["status"], row["risk"]) == (old["value"], old["status"], old["risk"])
            if old["value"] is None:
                assert unsure is None
                continue
            reply = pr.by_name[row["field"]].reply
            piece = least_sure_piece(reply.text, reply.tokens)
            assert doubt([piece[3]], [], "min") == old["risk"] == old["signals"]["doubt_min"]
            assert unsure["limit"] == 91 and (old["status"] == "review") == (unsure["sure"] < 91)
            assert 0 <= (1 - old["risk"]) * 100 - unsure["sure"] < 1.000001 or unsure["sure"] == 91
            count["answers"] += 1
            count[old["status"]] += 1
            if unsure["start"] is not None:
                assert old["value"][unsure["start"]:unsure["end"]] == unsure["text"] != ""
                count["placed"] += 1
            count["no text"] += not unsure["text"]
            count["100%"] += unsure["sure"] == 100
        assert json.dumps(judged) == before          # nothing but the new field was added
    assert seen == set(stored)
    assert count["placed"] >= .99 * count["answers"]
    print(data, dict(count))


def test_rounding_never_crosses_the_limit():
    limit = CONFIG["threshold"]
    assert limit == 0.090081
    assert sure_percent(limit, limit) == (91, 91)                 # 90.9919 % is enough, so it must not read 90
    assert sure_percent(round(limit + 1e-6, 6), limit) == (90, 91)
    assert sure_percent(0.0, limit) == (100, 91) and sure_percent(1.0, limit) == (0, 91)
    for limit in (0.05, 0.09, 0.090081, 0.1, 0.333333):
        for d in range(0, 1_000_001, 97):
            sure, needed = sure_percent(d / 1e6, limit)
            assert (sure >= needed) == (d / 1e6 <= limit)


@pytest.mark.parametrize("text,tokens,want", [
    ("₹1,284.00", [("₹", -.1), ("1,", -.01), ("28", -.4), ("4.00", -.02)], ("28", 3, 5)),
    ('{"answer": "A 8"}', [('{"', -2.0), ('answer": "', -1.0), ("A", -.1), (' 8"', -.5), ("}", -3.0)], ("8", 2, 3)),
    ("12.", [("12", -.1), (".", -4.0)], ("12", 0, 2)),                             # the full stop is not the answer
    ("8 8", [("8", -.5), (" ", -3.0), ("8", -.1)], ("8", 0, 1)),                   # the first of two, not the last
    ('{"answer": "a\\nb"}', [('{"answer": "', -2.0), ("a", -.1), ("\\n", -.2), ('b"}', -.3)], ("", None, None)),
    ("total", [("to", -.1), ("Tal", -.3)], ("", None, None)),      # pieces that do not join into the reply
])
def test_place_of_the_piece(text, tokens, want):
    assert least_sure_piece(text, tokens)[:3] == want


def test_what_the_page_is_sent(bill_image):
    def ask(reply):
        return read_document(Model(StubBackend(lambda req: reply)), bill_image, "ask", ["Total?"], CONFIG)["answers"][0]

    held = ask(Response("11,800", [("11,", -.01, []), ("8", math.log(.625), []), ("00", -.01, [])]))
    assert held["status"] == "review"
    assert held["least_sure"] == {"text": "8", "start": 3, "end": 4, "sure": 62, "limit": 91}
    assert ask(Response("11,800", [("11,800", -.01, [])]))["least_sure"]["sure"] == 99
    assert "least_sure" not in ask(Response("I don't know", [("I don't know", -.5, [])]))
    assert "least_sure" not in ask(Response("11,800", []))        # no sureness came back
