import pytest
from conftest import BILL

from parchi import policy, scoring
from parchi.reads import answer_logprobs, extract_answer
from parchi.rules import Item, check_bill, check_page

TYPES = {"invoice_date": "date", "supplier_gstin": "id", "buyer_gstin": "id", "invoice_number": "id"}


def failed(values, level="all", bill=True):
    items = [Item(k, k, v, TYPES.get(k, "text" if k.endswith(("name", "words")) else "amount")) for k, v in values.items()]
    return {(r.rule, name): r for r in check_page(items, level, bill) if not r.ok for name in r.fields}


def test_clean_bill_passes():
    assert check_bill(BILL) and all(r.ok for r in check_bill(BILL))
    assert failed(BILL) == {}


def test_total_contradiction_in_clerk_words():
    out = failed({**BILL, "total_amount": "11,300.00"})
    assert ("words_figures", "total_amount") in out
    assert out["tax_total", "total_amount"].reason == ("total does not equal taxable value plus tax: 11,300 printed, "
                                                       "11,800 by taxable value and tax")


@pytest.mark.parametrize("rule,field,change", [
    ("gstin", "supplier_gstin", {"supplier_gstin": "27AAPFU0989F1ZV"}),
    ("grouping", "total_amount", {"total_amount": "1,18,00"}),
    ("date", "invoice_date", {"invoice_date": "31-02-2026"}),
    ("same_number", "buyer_gstin", {"buyer_gstin": BILL["supplier_gstin"]}),
    ("cgst_sgst", "sgst", {"sgst": "90.00"}),
    ("igst_or_cgst", "igst", {"igst": "1800"}),
    ("tax_total", "taxable_value", {"taxable_value": "1,000.00"}),
    ("words_figures", "amount_in_words", {"amount_in_words": "Rupees Eleven Thousand Only"})])
def test_each_free_rule_on_a_failing_case(rule, field, change):
    values = {**BILL, **change}
    assert (rule, field) in failed(values)
    assert failed(values, "none") == {}
    assert {r for r, _ in failed(values, "gstin")} == ({"gstin"} if rule == "gstin" else set())


def test_a_gstin_is_known_by_its_shape_when_the_question_has_no_name():
    page = [Item("q1", None, "27AAPFU0989F1ZV", "id"), Item("q2", None, "ST/2026/118", "id")]
    assert [r.fields for r in check_page(page, "gstin") if not r.ok] == [("q1",)]


def test_rules_on_empty_and_hostile_values():
    assert check_bill({}) == [] and check_page([], "all", True) == []
    failed({k: "<script>" * 50 for k in BILL})
    failed({k: "" for k in BILL})


def test_a_limit_per_kind_of_paper():
    config = {**policy.DEFAULT_CONFIG, "threshold": 0.1, "limits": {"business paper": 0.6, "any other paper": 0.1}}
    sig = {"doubt_min": 0.4, "doubt_entropy": 0.4, "label": None, "label_other": 0, "rules_failed": [],
           "rule_failures": [], "repeat_differs": None, "refused": False}
    ask = lambda kind, d: policy.decide("5", {**sig, "kind": kind, "doubt_min": d}, config)[:2]      # noqa: E731
    assert ask("business paper", 0.4)[0] == "accept" and ask("any other paper", 0.4)[0] == "review"
    assert ask("never seen", 0.4)[0] == "review"                             # an unknown kind gets the strictest
    assert ask("business paper", 0.6) == ("accept", 0.1)                     # the limits meet on one scale
    assert ask("business paper", 0.600001)[1] > 0.1
    doubts = [0.0, 1e-5, 2e-5, 0.3, 0.59, 0.6, 0.61, 0.9, 1.0]
    moved = [ask("business paper", d) for d in doubts]
    assert [r for _, r in moved] == sorted({r for _, r in moved})            # the order stays, no two merge
    assert all((r <= 0.1) == (s == "accept") for s, r in moved)


def test_answer_extraction_and_token_span():
    assert extract_answer("I don't know") == (None, None)
    assert extract_answer('{"answer": null}') == (None, None)
    assert extract_answer('{"answer": "11,800"}')[0] == "11,800"
    value, span = extract_answer("The total amount is 11,800.")
    assert value == "11,800"
    tokens = [("The", -3.0), (" total", -2.0), (" amount", -2.0), (" is", -1.0), (" 11", -0.1),
              (",800", -0.2), (".", -4.0), ("<|im_end|>", -5.0)]
    assert answer_logprobs(tokens, span) == [-0.1, -0.2]       # the wrapper does not count
    assert answer_logprobs(None, span) == []


def test_clopper_pearson():
    assert abs(policy.cp_upper(0, 149) - (1 - 0.05 ** (1 / 149))) < 1e-9
    assert policy.cp_upper(0, 149) <= 0.02 < policy.cp_upper(0, 140)
    assert abs(policy.cp_upper(1, 100) - 0.0466) < 5e-4
    assert policy.cp_upper(5, 5) == 1.0 and policy.cp_upper(0, 0) == 1.0


def test_threshold_proven_fallback_and_nothing():
    proven = policy.choose_threshold([i / 1000 for i in range(200)], [0] * 200, 0.02)
    assert proven["bound_met"] and proven["accepted"] == 200
    small = policy.choose_threshold([0.1, 0.2, 0.3, 0.9], [0, 0, 0, 1], 0.02)
    assert not small["bound_met"] and small["accepted"] == 3 and small["upper95"] > 0.02
    assert policy.choose_threshold([0.1], [1], 0.02)["threshold"] == -1.0
    assert policy.choose_threshold([], [], 0.02)["accepted"] == 0
    tied = policy.choose_threshold([0.5, 0.5], [0, 1], 0.02)
    assert tied["accepted"] == 0             # equal risks cannot be split


def test_logistic_learns_the_signal():
    rows = [{"a": i % 2, "b": (i // 2) % 2} for i in range(80)]
    labels = [r["a"] for r in rows]
    model = policy.fit_logistic(rows, labels, ["a", "b"])
    assert model["weights"]["a"] > 2 and abs(model["weights"]["b"]) < 0.3
    assert policy.risk_of(model, {"a": 1}) < 0.2 < 0.8 < policy.risk_of(model, {"a": 0})


def row(doc, value, gold, status="accept", tier=0, risk=0.1, type_="amount"):
    return {"doc": doc, "value": value, "gold": gold, "status": status, "tier": tier, "risk": risk, "type": type_}


def test_null_gold_answered_is_a_silent_error():
    s = scoring.summarise([row("d1", "500", None), row("d1", "500", ["500.00"]),
                           row("d2", None, None, "abstain", 2), row("d2", None, ["7"], "abstain", 2)], 200)
    assert s["wrong"] == 1 and s["accepted"] == 2 and s["silent_error"] == 0.5
    assert s["abstain_precision"] == 0.5 and s["abstain_recall"] == 0.5
    assert s["n_docs"] == 2 and s["ci95"]["silent_error"] == [0.5, 0.5]


def test_type_aware_exact_match():
    assert scoring.is_correct("₹ 11,800/-", ["11800"], "amount")
    assert not scoring.is_correct("11,801", ["11800"], "amount")
    assert scoring.is_correct("05-12-2026", ["2026-12-05"], "date")
    assert not scoring.is_correct(None, ["1"], "amount")
    assert scoring.anls("Sharma Trader", ["Sharma Traders"]) > 0.9
    assert scoring.anls("x", None) == 0.0


def test_curve_ties_and_coverage():
    rows = [row("a", "1", ["1"], risk=0.0), row("b", "2", ["3"], risk=0.0)]
    assert scoring.risk_coverage(rows) == [(0.5, 0.5), (1.0, 0.5)]     # no score: a flat line
    ranked = [row("a", "1", ["1"], risk=0.1), row("b", "2", ["3"], risk=0.9)]
    assert scoring.aurc(ranked) == 0.25 and scoring.coverage_at(ranked, 0.01) == 0.5
    assert scoring.summarise([]) == {"n": 0, "n_docs": 0}
    empty = scoring.summarise([row("a", None, ["1"], "abstain", 2)], 50)
    assert empty["silent_error"] is None and empty["coverage"] == 0
