"""Checks a clerk would do by hand: is the GSTIN possible, is the date real, do the numbers on
the bill add up. They need no call to the model.

Each check reports in plain words and names the answers it casts doubt on.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

from .fields import DATE_FIELDS, ID_FIELDS
from .normalise import (canonical, clean, grouping_ok, gstin_problem, indian_format, parse_amount,
                        parse_date, words_to_amount)

AMOUNT_FIELDS = ("taxable_value", "cgst", "sgst", "igst", "round_off", "total_amount")


@dataclass(frozen=True)
class RuleResult:
    rule: str
    ok: bool
    fields: tuple[str, ...]
    reason: str = ""


def _amounts(values: dict) -> dict[str, Decimal]:
    out = {}
    for f in AMOUNT_FIELDS:
        d = parse_amount(values.get(f))
        if d is not None:
            out[f] = d
    return out


def check_bill(values: dict[str, str | None]) -> list[RuleResult]:
    """Do the amounts of a purchase bill fit together? values: field id -> text as read.
    A check that lacks its inputs is not reported."""
    out: list[RuleResult] = []
    a = _amounts(values)
    fmt = indian_format

    if "cgst" in a and "sgst" in a:
        ok = abs(a["cgst"] - a["sgst"]) <= Decimal("0.01")
        out.append(RuleResult("cgst_sgst", ok, ("cgst", "sgst"), "" if ok else
                              f"CGST and SGST should be equal: {fmt(a['cgst'])} against {fmt(a['sgst'])}"))

    if a.get("igst", 0) > 0 and (a.get("cgst", 0) > 0 or a.get("sgst", 0) > 0):
        out.append(RuleResult("igst_or_cgst", False, ("igst", "cgst", "sgst"),
                              "a bill charges IGST or CGST with SGST, not both"))

    pair = "cgst" in a, "sgst" in a
    if "taxable_value" in a and "total_amount" in a and pair[0] == pair[1] and (pair[0] or "igst" in a):
        tax = a.get("cgst", 0) + a.get("sgst", 0) + a.get("igst", 0)
        expect = a["taxable_value"] + tax + a.get("round_off", 0)
        ok = abs(expect - a["total_amount"]) <= Decimal("1.00")
        involved = tuple(f for f in ("taxable_value", "cgst", "sgst", "igst", "total_amount") if f in a)
        out.append(RuleResult("tax_total", ok, involved, "" if ok else
                              "total does not equal taxable value plus tax: "
                              f"{fmt(a['total_amount'])} printed, {fmt(expect)} by taxable value and tax"))

    words = words_to_amount(values.get("amount_in_words"))
    if words is not None and "total_amount" in a:
        allow = Decimal("0.005") if words != words.to_integral_value() else Decimal("0.50")
        ok = abs(words - a["total_amount"]) <= allow
        out.append(RuleResult("words_figures", ok, ("total_amount", "amount_in_words"), "" if ok else
                              f"the amount in words says {fmt(words)} but the figure says "
                              f"{fmt(a['total_amount'])}"))

    return out


@dataclass(frozen=True)
class Item:
    """One answer: its name on the page, the known field it is for (or None), what was read, its type."""

    name: str
    field: str | None
    value: str | None
    type: str


def check_page(items: list[Item], level: str, bill: bool = False) -> list[RuleResult]:
    """level: 'none', 'gstin' (GSTINs only) or 'all'. The fields of a result are the names of the items."""
    items = [i for i in items if i.value]
    if level == "none":
        return []
    out = []
    for i in items:
        shape = re.fullmatch(r"\d{2}[A-Z]{5}\d{4}\w{4}", canonical(i.value, "id") or "")
        if i.field in ("supplier_gstin", "buyer_gstin") or (i.field is None and shape):
            problem = gstin_problem(i.value)
            out.append(RuleResult("gstin", problem is None, (i.name,), "" if problem is None else
                                  f"this GSTIN cannot be right: {problem}"))
    if level == "gstin":
        return out
    for i in items:
        if i.type == "amount" and not grouping_ok(i.value):
            out.append(RuleResult("grouping", False, (i.name,),
                                  f"the commas in {clean(i.value)} do not fit any number: a digit may be missing"))
        if i.field in DATE_FIELDS:
            ok = parse_date(i.value) is not None
            out.append(RuleResult("date", ok, (i.name,), "" if ok else f"{clean(i.value)} is not a real date"))
    same: dict = {}
    for i in items:
        if i.field in ID_FIELDS:
            same.setdefault(canonical(i.value, "id"), []).append(i)
    for number, group in same.items():
        fields = list(dict.fromkeys(i.field for i in group))
        if number and len(fields) > 1:
            names = " and the ".join(f.replace("_", " ") for f in fields)
            out.append(RuleResult("same_number", False, tuple(i.name for i in group),
                                  f"the same number was read for the {names}"))
    if bill:
        by_field = {i.field: i for i in items if i.field}
        out += [RuleResult(r.rule, r.ok, tuple(by_field[f].name for f in r.fields if f in by_field), r.reason)
                for r in check_bill({f: i.value for f, i in by_field.items()})]
    return out
