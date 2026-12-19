"""formula.language_spec: prompt language section. Contract: formula B36-B44, B41a, B41b, B42a."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from v5.formula.check import FUNCTIONS, REFUSED_FORMS, REFUSED_OPERATORS, VALUES, Scope
from v5.formula.evaluate import Env, ReadUnknown  # noqa: F401

BEGIN_MARK: str = "<<<EXPRESSION LANGUAGE>>>"  # [lead] B36: mark text
END_MARK: str = "<<<END EXPRESSION LANGUAGE>>>"


class _FixtureReader:
    """A small fixed Reader for RUNTIME_CLAIMS. Records: {type: {id: record}}."""

    def __init__(self, records: dict | None = None) -> None:
        self.records = records or {}

    def db(self, kind: str, oid: object) -> dict | None:
        return self.records.get(kind, {}).get(oid)

    def db_all(self, kind: str) -> list[dict]:
        return list(self.records.get(kind, {}).values())

    def shown(self, kind: str, oid: object) -> dict | None:
        return self.db(kind, oid)

    def shown_all(self, kind: str) -> list[dict]:
        return self.db_all(kind)

    def events(self, tool: str | None = None, ok: bool | None = None) -> list[dict]:
        return []


_SCOPE = Scope(
    types=frozenset({"user", "reservation"}),
    names=frozenset({"price", "rate"}),
    helpers={"is_gold": 1},
    actions=frozenset({"book", "cancel"}),
)


def _is_gold(level: object) -> bool:
    return level == "gold"


def _env(args: dict | None = None, names: dict | None = None,
         today: datetime | None = datetime(2025, 1, 2, 9, 0, 0)) -> Env:
    return Env(
        scope=_SCOPE,
        args=dict(args or {}),
        today=today,
        names=dict(names or {"price": 10, "rate": 0.5}),
        helpers={"is_gold": _is_gold},
        reader=_FixtureReader({"user": {"u1": {"user_id": "u1", "membership": "gold"}}}),
    )


_C_FIELD = "Read a field with x['k']. Use .get, exists or is None only when the policy sentence speaks about absence."
_C_TEXT = "< <= > >= on two texts compare letter by letter: '1000' <= '90' is True."
_C_SUM = "sum counts True as 1 and False as 0. min, max, abs, round and arithmetic refuse True and False."
_C_DATE = "date() gives midnight and today has a clock time, so date(x) == today is always False."
_C_GET = "x.get('k') != 'v' is True when k is absent."
_C_NONBOOL = ("A non-bool under not, and, or, a comprehension if, or in any/all blocks. "
              "A NaN or infinite number blocks. A final value that is not True/False blocks.")
_C_MISSING = "A missing record or a missing x['k'] blocks."
_C_POW = "** has no size limit."
_C_LOOP = "A loop variable may not reuse an O name, a function name, args or today."
_C_ZERO = "Division by zero blocks."
_C_HELPER_NONE = "None passed into a helper blocks; the helper is not run."
_C_HELPER = "Call an O helper with exactly its number of arguments, by name, never as a bare value."
_C_EVENTS = "events takes only the keywords tool and ok; tool is a text constant naming an action, ok is True or False."
_C_DBTYPE = "The first argument of db, db_all, shown and shown_all is a text constant naming an O type."
_C_GUARD = "args and args['k'] > 5"

PROMPT_CLAIMS: tuple[tuple[str, str, str | None], ...] = (
    (_C_FIELD, "args['k'] == 1", None),
    (_C_FIELD, "args.get('k') is None", None),
    (_C_LOOP, "[args for args in [1]] == [1]", "refused_form"),
    (_C_LOOP, "any(price for price in [True])", "refused_form"),
    (_C_LOOP, "any(len for len in [True])", "refused_form"),
    (_C_HELPER, "is_gold('gold')", None),
    (_C_HELPER, "is_gold('gold', 1)", "arg_count"),
    (_C_HELPER, "is_gold == True", "helper_as_value"),
    (_C_EVENTS, "len(events(tool='book', ok=True)) > 0", None),
    (_C_EVENTS, "len(events(tool='fly')) > 0", "events_argument"),
    (_C_EVENTS, "len(events(tool='book', ok=1)) > 0", "events_argument"),
    (_C_EVENTS, "len(events(who='book')) > 0", "refused_form"),
    (_C_DBTYPE, "db('user', args['u']) is None", None),
    (_C_DBTYPE, "db(args['t'], 1) is None", "type_not_constant"),
    (_C_DBTYPE, "db('plane', 1) is None", "unknown_type"),
)

RUNTIME_CLAIMS: tuple[tuple[str, str, Any, "bool | str"], ...] = (
    (_C_MISSING, "db('user', 'zz')['membership'] == 'gold'", _env(), "missing_record"),
    (_C_MISSING, "args['k'] == 1", _env(args={}), "missing_field"),
    (_C_NONBOOL, "price < rate", _env(names={"price": float("nan"), "rate": 1}), "non_finite"),
    (_C_NONBOOL, "not price", _env(), "not_bool"),
    (_C_NONBOOL, "price", _env(), "not_bool"),
    (_C_TEXT, "'1000' <= '90'", _env(), True),
    (_C_SUM, "sum([True, True, False]) == 2", _env(), True),
    (_C_SUM, "True + 1 == 2", _env(), "bad_operand"),
    (_C_DATE, "date('2025-01-02') == today", _env(), False),
    (_C_GET, "args.get('m') != 'gold'", _env(args={}), True),
    (_C_ZERO, "price / 0 > 1", _env(), "zero_division"),
    (_C_HELPER_NONE, "is_gold(args.get('m'))", _env(args={}), "helper_none_arg"),
    (_C_GUARD, "args and args['k'] > 5", _env(args={}), "not_bool"),          # B41b: contract text says not_boolean
    (_C_GUARD, "args and args['k'] > 5", _env(args={"other": 1}), "not_bool"),  # B41b says missing_argument; T54 (dict under and) gives not_bool
)

_ACCEPTED_FORMS: tuple[str, ...] = (
    "constants: text, int, float, True, False, None",
    "names: args, today, O item names, loop variables",
    "list and tuple displays: [a, b], (a, b)",
    "x['k'], x[0], x[-1]",
    "x.get('k') and x.get('k', default)",
    "calls of the functions below and of O helpers",
    "compare: == != < <= > >= in, not in, is, is not",
    "logic: and, or, not",
    "arithmetic: + - * / % // ** and unary minus",
    "list comprehension: [e for v in xs if c]",
    "a generator as the only argument of min, max, sum, any, all: sum(r['n'] for r in rows)",
)


def _claims_in_order() -> list[str]:
    seen: dict[str, None] = {}
    for row in PROMPT_CLAIMS:
        seen.setdefault(row[0], None)
    for row in RUNTIME_CLAIMS:
        if row[0] != row[1]:
            seen.setdefault(row[0], None)
    return list(seen)


def language_section() -> str:
    """The prompt text, generated from the tables above."""
    lines: list[str] = [BEGIN_MARK]
    lines.append("An expression is one Python expression limited to the forms below. It is not full Python.")
    lines.append("")
    lines.append("Values: " + ", ".join(VALUES) + ". args is the pending call's arguments. today is the policy time, or None.")
    lines.append("")
    lines.append("Allowed forms:")
    lines.extend(f"- {f}" for f in _ACCEPTED_FORMS)
    lines.append("")
    lines.append("Functions:")
    for name, spec in FUNCTIONS.items():
        lines.append(f"- {name}: {spec.note}")
    lines.append("")
    lines.append("Not allowed: " + " ".join(REFUSED_OPERATORS))
    lines.append("Not allowed forms:")
    for label, samples in REFUSED_FORMS.items():
        lines.append(f"- {label}, e.g. {samples[0]}")
    lines.append("")
    lines.append("Rules:")
    lines.extend(f"- {c}" for c in _claims_in_order())
    guards = sorted({row[1] for row in RUNTIME_CLAIMS if row[0] == row[1]})
    for g in guards:
        lines.append(f"- {g} does not hide absence: it blocks when args is empty or has no 'k'.")
    lines.append(END_MARK)
    return "\n".join(lines)
