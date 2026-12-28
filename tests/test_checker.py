"""The rule for the second open model: it agrees, disagrees, says nothing, or is not there."""

import json

import pytest
from PIL import Image

from parchi import checker
from parchi.client import BackendError, Model, Response, StubBackend
from parchi.page import load_document

RULE = {"limit_agreed": 0.5, "limit_alone": 0.02}


@pytest.fixture
def page(tmp_path):
    im = Image.new("RGB", (400, 500), "white")
    im.paste((0, 0, 0), (40, 40, 300, 60))
    im.save(tmp_path / "p.png")
    return load_document(tmp_path / "p.png")[0]


def test_agree_is_the_scorers_match():
    assert checker.agrees("Rs. 1,200.00", "1200", "amount")
    assert checker.agrees("5 Jan 2026", "05/01/2026", "date")
    assert not checker.agrees("1200", "1260", "amount")


def test_a_blank_agrees_with_nothing():
    assert not checker.agrees("1200", None, "amount")
    assert not checker.agrees(None, "1200", "amount")
    assert not checker.agrees(None, None, "text")


@pytest.mark.parametrize("doubt,agreed,taken", [
    (0.3, True, True), (0.5, True, True), (0.51, True, False),       # confirmed: the looser limit
    (0.3, False, False), (0.02, False, True), (0.021, False, False)])        # not confirmed: the stricter one
def test_limits(doubt, agreed, taken):
    assert checker.accepts(doubt, agreed, RULE) is taken


def test_an_unsure_agreement_counts_as_none():
    rule = {**RULE, "second_limit": 0.1}
    assert checker.accepts(0.3, True, rule, 0.1)
    assert not checker.accepts(0.3, True, rule, 0.2)


def test_second_read(page):
    model = Model(StubBackend(lambda req: Response("1200", [("1200", -0.1, [])])), None, checker.CHECKER_ID)
    value, doubt = checker.second_read(model, page, "What is the total?")
    assert value == "1200" and 0.09 < doubt < 0.1


def test_second_read_blank(page):
    model = Model(StubBackend(lambda req: "I don't know"), None, checker.CHECKER_ID)
    assert checker.second_read(model, page, "What is the total?") == (None, 1.0)


def test_server_missing(page, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    model = Model(checker.CheckerBackend("http://127.0.0.1:9", timeout=1), None, checker.CHECKER_ID)
    with pytest.raises(BackendError):
        checker.second_read(model, page, "What is the total?")


def test_large_scans_are_made_smaller(tmp_path):
    Image.effect_noise((4000, 3000), 50).convert("RGB").save(tmp_path / "big.jpg")
    ref = load_document(tmp_path / "big.jpg")[0].ref
    sent = {}
    backend = checker.CheckerBackend("http://127.0.0.1:9")
    import base64
    import io
    url = backend._data_url(ref)
    sent = Image.open(io.BytesIO(base64.b64decode(url.split(",")[1])))
    assert sent.width * sent.height <= checker.MAX_PIXELS and abs(sent.width / sent.height - 4 / 3) < 0.01


def test_shipped_rule_was_fixed_on_practice_pages():
    if checker.RULE.is_file():
        rule = json.loads(checker.RULE.read_text())
        assert rule["model"] == checker.CHECKER_ID and rule["chosen_on"] == "practice pages only"
