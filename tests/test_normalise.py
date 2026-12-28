from decimal import Decimal

import pytest

from parchi import normalise as N


@pytest.mark.parametrize("text", ["1,23,456.00", "₹1,23,456", "Rs. 1,23,456/-", "INR 123456.00",
                                  "1,23,456/- only", "Rs1,23,456.00", "Total: ₹ 1,23,456"])
def test_indian_amounts(text):
    assert N.canonical(text, "amount") == "123456.00"


def test_amount_refuses_ambiguity():
    assert N.parse_amount("900.00 and 1,800.00") is None
    assert N.parse_amount("no figure here") is None
    assert N.parse_amount(None) is None
    assert N.parse_amount("") is None
    assert N.parse_amount("9" * 500) is None
    assert N.parse_amount("-450.50") == Decimal("-450.50")
    assert N.parse_amount("(450.50)") == Decimal("-450.50")
    assert N.parse_amount("1.5 lakh") == Decimal("150000")
    assert N.canonical("11800", "amount") != N.canonical("11,300", "amount")


def test_grouping():
    assert N.grouping_ok("1,23,456.00") and N.grouping_ok("123,456") and N.grouping_ok("999")
    assert not N.grouping_ok("11,80")
    assert not N.grouping_ok("1,2,345")


def test_indian_format():
    assert N.indian_format(Decimal("12345678.5")) == "1,23,45,678.50"
    assert N.indian_format(Decimal("11800")) == "11,800"


@pytest.mark.parametrize("words,value", [
    ("Rupees Eleven Thousand Eight Hundred Only", "11800"),
    ("One Lakh Twenty-Three Thousand Four Hundred and Fifty Six", "123456"),
    ("Two Crore Five Lakh Rupees only", "20500000"),
    ("Rupees One Lakh Five Hundred and Fifty Paise Only", "100500.50"),
    ("Five Hundred Rupees and Seventy Five Paise", "500.75"),
    ("Twelve Hundred", "1200"),
])
def test_words(words, value):
    assert N.words_to_amount(words) == Decimal(value)


def test_words_refuse_nonsense():
    assert N.words_to_amount("Sharma Traders") is None
    assert N.words_to_amount("") is None


@pytest.mark.parametrize("text", ["05-12-2026", "5/12/2026", "05.12.26", "2026-12-05", "5 Dec 2026",
                                  "05-Dec-26", "5th December, 2026", "December 5, 2026", "Date: 05/12/2026"])
def test_dates_day_first(text):
    assert N.parse_date(text) == "2026-12-05"


def test_bad_dates():
    assert N.parse_date("31-02-2026") is None
    assert N.parse_date("32/13/2026") is None
    assert N.parse_date("hello") is None


def test_gstin_check_digit():
    assert N.gstin_problem("27AAPFU0939F1ZV") is None      # the published worked example
    assert N.gstin_problem("27 AAPFU0939F1ZV") is None
    assert "check digit" in N.gstin_problem("27AAPFU0989F1ZV")
    assert "15 characters" in N.gstin_problem("27AAPFU0939F1Z")
    assert "state code" in N.gstin_problem("55AAPFU0939F1ZV")


@pytest.mark.parametrize("text", ["I don't know", "I don’t know.", "Not mentioned", "N/A", "null", "",
                                  "The value is not printed on the page.", "[unclear]", "unreadable",
                                  "The document does not contain the applicant's date of birth. The field is present but blank.",
                                  "There is no GSTIN on this page.", "The image does not show a total amount."])
def test_idk(text):
    assert N.is_idk(text)


@pytest.mark.parametrize("text", ["No", "11,800", "Sharma Traders", "Nil Kamal Stores", "Yes", "No Problem Traders",
                                  "Blank Canvas Studio"])
def test_not_idk(text):
    assert not N.is_idk(text)


def test_ids_and_text():
    assert N.canonical("Invoice No: st/2026/118", "id") == "ST/2026/118"
    assert N.canonical("ST/2026/118", "id") != N.canonical("ST-2026-118", "id")
    assert N.canonical("M/s. Sharma  Traders.", "text") == N.canonical("sharma traders", "text")


def test_infer_type():
    assert N.infer_type("₹ 11,800.00") == "amount"
    assert N.infer_type("05-12-2026") == "date"
    assert N.infer_type("ST/2026/118") == "id"
    assert N.infer_type("Sharma Traders") == "text"
    assert N.infer_type(None) == "text"
