"""Text forms: normalization (normalize, plain, deaccent), word-form matching (has_form, form_spans, form_re),
value forms and dates in text (dates_in, text_names_date, D_ISO / D_NUM / D_MDY / D_DMY). Pure text, no view, no
state. Moved from message_view.py (P4a.2); message_view re-exports every name (old private names as aliases)."""
from __future__ import annotations

import datetime
import functools
import json
import re
import unicodedata
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


# ----------------------------------------------------------------------------------------------- normalization

_TRANS = str.maketrans({
    "‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'", "ʼ": "'", "＇": "'",
    "`": "", "´": "'",
    "“": '"', "”": '"', "„": '"', "‟": '"', "″": '"', "«": '"', "»": '"',
    "＂": '"',
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "―": "-", "−": "-",
    " ": " ", " ": " ", " ": " ", " ": " ", " ": " ", "​": "", "﻿": "",
})
_MD_LINK = re.compile(r"!?\[([^\]\n]*)\]\(([^)\s]*)\)")
_MD_HEAD = re.compile(r"(?m)^[ \t]*#{1,6}[ \t]+")
_MD_QUOTE = re.compile(r"(?m)^[ \t]*>+[ \t]?")
_MD_RULE = re.compile(r"(?m)^[ \t]*([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_SPACES = re.compile(r"\s+")


def to_text(x: Any) -> str:
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, (dict, list)):
        return json.dumps(x)
    return str(x)


def deaccent(text: Any) -> str:
    """Accents removed (NFKD), curly quotes and dashes straight, odd spaces plain. Case and markdown kept."""
    t = unicodedata.normalize("NFKD", to_text(text))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return t.translate(_TRANS)


@functools.lru_cache(maxsize=200000)
def _normalize(text: str, lower: bool) -> str:
    t = deaccent(text)
    t = _MD_LINK.sub(r"\1", t)
    t = _MD_HEAD.sub("", t)
    t = _MD_QUOTE.sub("", t)
    t = _MD_RULE.sub(" ", t)
    t = t.replace("**", "").replace("__", "").replace("~~", "").replace("*", "")
    t = _SPACES.sub(" ", t).strip()
    return t.lower() if lower else t


def normalize(text: Any) -> str:
    """The normalized text: accents removed, curly quotes straight, markdown removed, spaces collapsed, lower case."""
    return _normalize(to_text(text), True)


def plain(text: Any) -> str:
    """As normalize(), but the case is kept (for upper-case codes such as IATA airport codes)."""
    return _normalize(to_text(text), False)


# ----------------------------------------------------------------------------------------------- value matching

_TOKCH = "a-z0-9_"


_ALPHA_FORM = re.compile(r"[a-z][a-z' .-]*")


@functools.lru_cache(maxsize=200000)
def form_re(form: str, case: bool = False) -> "re.Pattern[str]":
    """A whole-token pattern. For a form made of letters only (a name, a word), "_" also separates tokens, so a
    user who types the user id "daiki_johnson_9523" has typed the names Daiki and Johnson."""
    body = re.escape(form).replace(r"\ ", r"\s+")
    if case:
        return re.compile(rf"(?<![A-Za-z0-9_]){body}(?![A-Za-z0-9_])")
    tok = "a-z0-9" if _ALPHA_FORM.fullmatch(form) else _TOKCH
    return re.compile(rf"(?<![{tok}]){body}(?![{tok}])")


def has_form(norm_text: str, form: str) -> bool:
    """`form` (normalized) appears in the normalized text as a whole token."""
    if not form or form not in norm_text:
        return False
    return form_re(form).search(norm_text) is not None


def form_spans(norm_text: str, form: str) -> List[Tuple[int, int]]:
    if not form or form not in norm_text:
        return []
    return [m.span() for m in form_re(form).finditer(norm_text)]


ORDER_ID = re.compile(r"#?w\d{5,}")
_ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def scalar(value: Any) -> Any:
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, (str, int, float)):
        return value
    raise TypeError(f"a text or a number is needed, not a {type(value).__name__}")


@functools.lru_cache(maxsize=100000)
def _value_forms(value: Any) -> Tuple[str, ...]:
    v = normalize(str(value))
    if not v:
        return ()
    forms = [v]
    if ORDER_ID.fullmatch(v):
        bare = v.lstrip("#")
        forms += ["#" + bare, bare]
    return tuple(dict.fromkeys(forms))


def value_forms(value: Any) -> Tuple[str, ...]:
    """The normalized forms that name a value in a text (section 2 of p7_api.md; dates are matched by dates_in)."""
    value = scalar(value)
    if value is None or isinstance(value, bool):
        return ()
    return _value_forms(value)


_MONTHS = {"january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3, "april": 4, "apr": 4, "may": 5,
           "june": 6, "jun": 6, "july": 7, "jul": 7, "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9,
           "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12}
_MON = "|".join(sorted(_MONTHS, key=len, reverse=True))
_ORD = r"(?:st|nd|rd|th)?"
D_ISO = re.compile(r"(?<![0-9])(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?![0-9])")
D_NUM = re.compile(r"(?<![0-9])(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})(?![0-9])")
D_MDY = re.compile(rf"(?<![a-z])({_MON})\.?\s+(\d{{1,2}}){_ORD},?\s+(?:of\s+)?(\d{{4}})(?![0-9])")
D_DMY = re.compile(rf"(?<![0-9])(\d{{1,2}}){_ORD}\s+(?:of\s+)?({_MON})\.?,?\s+(\d{{4}})(?![0-9])")
D_MD = re.compile(rf"(?<![a-z])({_MON})\.?\s+(\d{{1,2}}){_ORD}(?![0-9])")
D_DM = re.compile(rf"(?<![0-9])(\d{{1,2}}){_ORD}\s+(?:of\s+)?({_MON})(?![a-z])")
D_NUM_MD = re.compile(r"(?<![0-9/.-])(\d{1,2})/(\d{1,2})(?![0-9/])")


def _iso(y: int, m: int, d: int) -> Optional[str]:
    try:
        return datetime.date(y, m, d).isoformat()
    except ValueError:
        return None


def _years(y: str) -> List[int]:
    if len(y) == 4:
        return [int(y)]
    return [1900 + int(y), 2000 + int(y)]


@functools.lru_cache(maxsize=100000)
def dates_in(norm_text: str) -> frozenset:
    """Every date (YYYY-MM-DD) a normalized text names in one of the six forms (both readings of a/b/yyyy)."""
    out = set()
    for y, m, d in D_ISO.findall(norm_text):
        out.add(_iso(int(y), int(m), int(d)))
    for a, b, y in D_NUM.findall(norm_text):
        for yy in _years(y):
            out.add(_iso(yy, int(a), int(b)))
            out.add(_iso(yy, int(b), int(a)))
    for mon, d, y in D_MDY.findall(norm_text):
        out.add(_iso(int(y), _MONTHS[mon], int(d)))
    for d, mon, y in D_DMY.findall(norm_text):
        out.add(_iso(int(y), _MONTHS[mon], int(d)))
    out.discard(None)
    return frozenset(out)


@functools.lru_cache(maxsize=100000)
def month_days_in(norm_text: str) -> frozenset:
    """(month, day) pairs named without a year ('May 20', '20 May', '5/20'): used only to find listing candidates."""
    out = set()
    for mon, d in D_MD.findall(norm_text):
        out.add((_MONTHS[mon], int(d)))
    for d, mon in D_DM.findall(norm_text):
        out.add((_MONTHS[mon], int(d)))
    for a, b in D_NUM_MD.findall(norm_text):
        out.add((int(a), int(b)))
    return frozenset(out)


def text_has_value(norm_text: str, value: Any) -> bool:
    """The normalized text names the value (whole token; order ids with and without '#'; dates in six forms)."""
    forms = value_forms(value)
    if not forms:
        return False
    if any(has_form(norm_text, f) for f in forms):
        return True
    if _ISO.fullmatch(forms[0]) and forms[0] in dates_in(norm_text):
        return True
    return False


def text_names_date(norm_text: str, iso: Any, without_year: bool = False) -> bool:
    if not isinstance(iso, str) or not _ISO.fullmatch(iso):
        return False
    if iso in dates_in(norm_text) or has_form(norm_text, iso):
        return True
    if without_year:
        y, m, d = (int(x) for x in iso.split("-"))
        return (m, d) in month_days_in(norm_text)
    return False
