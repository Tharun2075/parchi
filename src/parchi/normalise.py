"""Turn what is printed on an Indian document into one comparable form.

Every function returns None when the text is not clearly of that type, so two
unreadable strings never "agree" with each other by accident.
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from functools import lru_cache

# ------------------------------------------------------------------ general text


def clean(text: object) -> str:
    """NFKC, no control characters, single spaces."""
    if text is None:
        return ""
    s = unicodedata.normalize("NFKC", str(text))
    s = "".join(c if c.isprintable() or c.isspace() else " " for c in s)
    return re.sub(r"\s+", " ", s).strip()


def norm_text(text: object) -> str | None:
    s = clean(text).casefold()
    s = re.sub(r"[*_`#|]+", " ", s)                  # markdown marks
    s = re.sub(r"\bm\s*/\s*s\.?\s*", "", s)          # "M/s" before a firm name
    s = re.sub(r"\s*([,;:])\s*", r"\1 ", s)
    s = re.sub(r"\s+", " ", s).strip(" \t.,;:'\"()[]-")
    return s or None


_IDK = [
    r"\bi (?:do not|don['’]?t) know\b",
    r"\b(?:i )?(?:cannot|can['’]?t|could not|unable to) (?:be )?(?:read|determined?|find|found|tell|answer(?:ed)?|identif(?:y|ied))\b",
    r"\b(?:is |are )?not (?:present|mentioned|printed|available|visible|found|provided|specified|given|shown|stated|included|legible|readable|clear|answerable)\b",
    r"\b(?:unanswerable|illegible|unreadable|unclear|not applicable)\b",
    r"^\W*(?:null|none|n/?a|nil|unknown|-+|—)\W*$",
    r"\bno (?:such )?(?:information|answer|value|mention)\b",
    # Patram's own way of saying no is a sentence: "The document does not contain the ..."
    r"\b(?:document|image|page|picture|form|bill|invoice|receipt|text|letter)\b[^.]{0,60}?"
    r"\b(?:does not|doesn['’]t|did not|do not) (?:appear to )?"
    r"(?:contain|show|include|mention|provide|specify|state|indicate|list|display|have)\b",
    r"^\W*there (?:is|are) no\b",
    r"\bno\b[^.]{0,60}\b(?:is|are) (?:mentioned|provided|shown|visible|present|given|printed|specified|stated|listed)\b",
    r"\b(?:is|are|has been) (?:left )?(?:blank|empty|not filled)\b",
]
_IDK_RE = re.compile("|".join(_IDK), re.I)


def is_idk(text: object) -> bool:
    """True when the model said it does not know, or returned nothing."""
    s = clean(text)
    if not s:
        return True
    return len(s) <= 240 and bool(_IDK_RE.search(s))


# ------------------------------------------------------------------ amounts

_CURRENCY = re.compile(
    r"₹|\brs\b\.?|\brs(?=\d)\.?|\binr\b|\brupees?\b|/\s*-|/\s*=|\bonly\b|\$|€|£|"
    r"\b(?:rp|rm)(?=[\s.:\d])\.?", re.I)
_DOT_GROUPED = re.compile(r"(?<![\d.,])\d{1,3}(?:\.\d{3}){2,}(?![\d.])")   # 1.234.567
_NUMBER = re.compile(r"(?<![\w.])(?<!\d,)[-−]?\s?\(?\d[\d,]*(?:\.\d+)?\)?(?![\d])")
_SCALE = {"lakh": 10**5, "lakhs": 10**5, "lac": 10**5, "lacs": 10**5, "crore": 10**7,
          "crores": 10**7, "cr.": 10**7, "thousand": 10**3, "million": 10**6, "billion": 10**9}


def _amount_tokens(text: str) -> list[tuple[str, str]]:
    s = _CURRENCY.sub(" ", clean(text))
    s = _DOT_GROUPED.sub(lambda m: m.group(0).replace(".", ""), s)
    out = []
    for m in _NUMBER.finditer(s):
        out.append((m.group(0).strip(), s[m.end():]))
    return out


def _to_decimal(token: str) -> Decimal | None:
    neg = token.startswith(("-", "−")) or ("(" in token and ")" in token)
    digits = re.sub(r"[^\d.]", "", token)
    if not digits or len(digits) > 30:
        return None
    try:
        d = Decimal(digits)
    except InvalidOperation:
        return None
    return -d if neg else d


def parse_amount(text: object) -> Decimal | None:
    """'₹ 1,23,456.00/-' -> Decimal('123456.00'). None if zero or several numbers."""
    if text is None:
        return None
    values = []
    for token, rest in _amount_tokens(str(text)):
        d = _to_decimal(token)
        if d is None:
            continue
        word = re.match(r"\s*([a-z]+\.?)", rest.casefold())
        if word and word.group(1).rstrip(".") in _SCALE:
            d *= _SCALE[word.group(1).rstrip(".")]
        values.append(d)
    if not values or len(set(values)) != 1:
        return None
    return values[0]


def grouping_ok(text: object) -> bool:
    """False when the commas fit neither Indian (1,23,456) nor western (123,456) grouping."""
    for token, _ in _amount_tokens(str(text or "")):
        whole = re.sub(r"[^\d,.]", "", token).split(".")[0].rstrip(",")
        if "," not in whole:
            continue
        indian = re.fullmatch(r"\d{1,2}(?:,\d{2})*,\d{3}", whole)
        western = re.fullmatch(r"\d{1,3}(?:,\d{3})+", whole)
        if not (indian or western):
            return False
    return True


def amount_str(d: Decimal) -> str:
    if d == d.quantize(Decimal("0.01")):
        return f"{d.quantize(Decimal('0.01')):f}"
    return f"{d.normalize():f}"


def indian_format(d: Decimal) -> str:
    """Decimal('123456.5') -> '1,23,456.50' (used in reasons shown to a clerk)."""
    s = f"{abs(d):.2f}"
    whole, frac = s.split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        head = re.sub(r"\B(?=(\d\d)+$)", ",", head)
        whole = f"{head},{tail}"
    out = whole if frac == "00" else f"{whole}.{frac}"
    return ("-" if d < 0 else "") + out


# ------------------------------------------------------------------ amount in words

_UNITS = dict(zip(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen".split(), range(20)))
_TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
_TENS["fourty"] = 40
_MULT = {"thousand": 10**3, "lakh": 10**5, "lakhs": 10**5, "lac": 10**5, "lacs": 10**5,
         "million": 10**6, "billion": 10**9}
_SKIP = {"rupees", "rupee", "rs", "inr", "only", "and", "indian", "amount", "in", "words", "the", "of"}


def _words_int(words: list[str]) -> int | None:
    total = current = 0
    seen = False
    for w in words:
        if w in _UNITS or w in _TENS:
            current += _UNITS.get(w, _TENS.get(w, 0))
        elif w == "hundred":
            current = (current or 1) * 100
        elif w in _MULT:
            total += (current or 1) * _MULT[w]
            current = 0
        elif w in ("crore", "crores"):
            total = ((total + current) or 1) * 10**7
            current = 0
        elif w in _SKIP:
            continue
        else:
            return None
        seen = True
    return total + current if seen else None


def words_to_amount(text: object) -> Decimal | None:
    """'Rupees One Lakh Five Hundred and Fifty Paise Only' -> Decimal('100500.50')."""
    s = clean(text).casefold()[:600]
    words = re.findall(r"[a-z]+", s.replace("-", " "))
    paise = 0
    if "paise" in words or "paisa" in words:
        end = words.index("paise" if "paise" in words else "paisa")
        head = words[:end]
        cut = None
        for marker in ("and", "rupees", "rupee"):
            if marker in head:
                pos = len(head) - 1 - head[::-1].index(marker)
                cut = pos if cut is None else max(cut, pos)
        if cut is None:
            return None
        p = _words_int(head[cut + 1:])
        if p is None or p > 99:
            return None
        paise, words = p, head[:cut] + words[end + 1:]
    rupees = _words_int(words)
    if rupees is None:
        return None
    return Decimal(rupees) + Decimal(paise) / 100


# ------------------------------------------------------------------ dates

_MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), start=1)}
_MONTH_RE = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"


def _date(y: int, m: int, d: int) -> str | None:
    if y < 100:
        y += 2000 if y < 70 else 1900
    try:
        return dt.date(y, m, d).isoformat()
    except ValueError:
        return None


def parse_date(text: object) -> str | None:
    """Indian dates are day first. Returns ISO yyyy-mm-dd."""
    s = clean(text).casefold()
    s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", s)
    m = re.search(r"(?<!\d)(\d{4})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})(?!\d)", s)
    if m:
        return _date(int(m[1]), int(m[2]), int(m[3]))
    m = re.search(r"(?<!\d)(\d{1,2})\s*[-/. ]\s*(\d{1,2})\s*[-/. ]\s*(\d{4}|\d{2})(?!\d)", s)
    if m:
        d, mo, y = int(m[1]), int(m[2]), int(m[3])
        if mo > 12 >= d:          # written month first
            d, mo = mo, d
        return _date(y, mo, d)
    m = re.search(rf"(?<!\d)(\d{{1,2}})[\s\-/.]*{_MONTH_RE}[\s\-/.,']*(\d{{4}}|\d{{2}})(?!\d)", s)
    if m:
        return _date(int(m[3]), _MONTHS[m[2]], int(m[1]))
    m = re.search(rf"\b{_MONTH_RE}[\s\-.]*(\d{{1,2}})[\s,\-.]+(\d{{4}})(?!\d)", s)
    if m:
        return _date(int(m[3]), _MONTHS[m[1]], int(m[2]))
    return None


# ------------------------------------------------------------------ ids, ints, GSTIN


def norm_id(text: object) -> str | None:
    s = clean(text).upper()
    s = re.sub(r"^(?:(?:INVOICE|BILL|GSTIN|UIN|REF)\b\s*)?(?:(?:NO|NUMBER)\b\.?\s*)?[:#\-\s]*", "", s)
    s = re.sub(r"\s+", "", s).strip(".,;:'\"()[]*_")
    return s or None


def parse_int(text: object) -> int | None:
    d = parse_amount(text)
    if d is None:
        word = _words_int(re.findall(r"[a-z]+", clean(text).casefold().replace("-", " ")))
        return word
    return int(d) if d == d.to_integral_value() else None


_B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GST_STATES = {f"{i:02d}" for i in range(1, 39)} | {"97", "99"}


def gstin_check_char(first14: str) -> str:
    total = 0
    for i, c in enumerate(first14):
        product = _B36.index(c) * (2 if i % 2 else 1)
        total += product // 36 + product % 36
    return _B36[(36 - total % 36) % 36]


def gstin_problem(text: object) -> str | None:
    """None when the GSTIN passes its public checks, otherwise a plain-words problem."""
    g = norm_id(text) or ""
    if len(g) != 15:
        return f"a GSTIN has 15 characters, this has {len(g)}"
    if not re.fullmatch(r"\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]{3}", g):
        return "letters and digits are not where a GSTIN has them"
    if g[:2] not in GST_STATES:
        return f"{g[:2]} is not a state code"
    if gstin_check_char(g[:14]) != g[14]:
        return "its check digit does not match, so at least one character is wrong"
    return None


# ------------------------------------------------------------------ by type

TYPES = ("amount", "date", "id", "int", "text")


@lru_cache(maxsize=None)            # pure, and asked for the same few thousand values again and again
def canonical(value: object, type_: str) -> str | None:
    """One comparable string for the value, or None when it cannot be read as that type."""
    if value is None:
        return None
    if type_ == "amount":
        d = parse_amount(value)
        if d is None and not re.search(r"\d", str(value)):
            d = words_to_amount(value)
        return None if d is None else amount_str(d)
    if type_ == "date":
        return parse_date(value)
    if type_ == "id":
        return norm_id(value)
    if type_ == "int":
        i = parse_int(value)
        return None if i is None else str(i)
    return norm_text(value)


def same(a: object, b: object, type_: str) -> bool:
    ca, cb = canonical(a, type_), canonical(b, type_)
    return ca is not None and ca == cb


def infer_type(value: object) -> str:
    """Type of an answer to a free question, judged from how it looks."""
    s = clean(value)
    if not s:
        return "text"
    if parse_date(s) and len(s) <= 24:
        return "date"
    rest = _CURRENCY.sub("", s).strip(" .%")
    if re.fullmatch(r"[-−]?\(?\d[\d,]*(?:\.\d+)?\)?(?:\s*(?:lakhs?|crores?|thousand|million|billion))?", rest, re.I):
        return "amount"
    if " " not in s and len(s) >= 4 and re.search(r"\d", s) and re.search(r"[A-Za-z/\-]", s):
        return "id"
    return "text"
