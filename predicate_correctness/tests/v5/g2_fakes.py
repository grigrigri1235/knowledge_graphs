"""Shared G2 test fakes (seam fakes, not XG). Spec: RB/cases/stage2.md '## Fakes'."""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field as _dc_field
from datetime import datetime
from pathlib import Path

from v5 import stage2
from v5.draft import Rule
from v5.ontology import (Arg, Field, Item, O, OntologyFormatError, OProblem,
                         Subtype, Tool, Type)
from v5.splitter import Chunk, Sentence


@dataclass
class FakeO(O):
    domain: str = "d"
    types: list = _dc_field(default_factory=list)
    subtypes: list = _dc_field(default_factory=list)
    tools: list = _dc_field(default_factory=list)
    items: list = _dc_field(default_factory=list)
    about: str | None = None
    schema_version: int = 1

    def __post_init__(self):
        self.types = list(self.types)
        self.subtypes = list(self.subtypes)
        self.tools = list(self.tools)
        self.items = list(self.items)

    def tool(self, name):
        return next((t for t in self.tools if t.name == name), None)

    def tool_by_real(self, real):
        for t in self.tools:
            if t.original == real or (t.original is None and t.name == real):
                return t
        return None

    def item(self, name):
        return next((i for i in self.items if i.name == name), None)

    def type(self, name):
        return next((t for t in self.types if t.name == name), None)

    def subtype(self, name):
        return next((s for s in self.subtypes if s.name == name), None)

    def kind(self, name):
        if self.type(name) is not None:
            return "type"
        if self.subtype(name) is not None:
            return "subtype"
        it = self.item(name)
        return it.kind if it is not None else None

    def value_type(self, name):
        it = self.item(name)
        if it is None:
            return None
        k = it.kind
        if k == "db_field":
            t = self.type(it.extra["type"])
            if t is None:
                return None
            return next((f.value_type for f in t.fields if f.path == it.extra["path"]), None)
        if k == "call_arg":
            t = self.tool(it.extra["tool"])
            if t is None:
                return None
            return next((a.value_type for a in t.args if a.path == it.extra["path"]), None)
        if k == "target_id":
            t = self.tool(it.extra["tool"])
            if t is None:
                return None
            return next((a.value_type for a in t.args if a.path == t.target_arg), None)
        if k in ("log_event", "non_code", "subtype"):
            return "boolean"
        if k == "code":
            return it.extra.get("value_type")
        return None

    def actions(self):
        out = list(self.tools)
        if not any(t.name == "respond" for t in out):
            out.append(Tool(name="respond", writes=False, kind="respond", args=[]))
        return out

    def unknown_effect_tools(self):
        return [t.original or t.name for t in self.tools if t.writes and t.effect is None]

    def edges(self):
        out = []
        for s in self.subtypes:
            out.append(("subtype_of", s.name, s.parent))
        for i in self.items:
            for n in i.derived_from:
                out.append(("derived_from", i.name, n))
        for s in self.subtypes:
            if s.test.get("item"):
                out.append(("test", s.name, s.test["item"]))
        return out


# ---- item builders ----
def _l0(name, kind, extra):
    return Item(name=name, kind=kind, provenance="layer0", sentences=[],
                derived_from=[], extra=extra)


def db_field(type, path):
    return _l0(f"{type}__{path}", "db_field", {"type": type, "path": path})


def call_arg(tool, path):
    return _l0(f"{tool}__{path}", "call_arg", {"tool": tool, "path": path})


def target_id(tool):
    return _l0(f"{tool}__target", "target_id", {"tool": tool})


def log_event(tool, arg=None, ok=True):
    name = f"{tool}__ok_call" if arg is None else f"{tool}__{arg}_ok_call"
    return _l0(name, "log_event", {"tool": tool, "arg": arg, "ok": ok})


def code(name, expr, sentences=("S1",), *, value_type="boolean", broken=False,
         broken_reason=None, about=None, derived_from=()):
    return Item(name=name, kind="code", provenance="added", sentences=list(sentences),
                derived_from=list(derived_from), about=about,
                extra={"expr": expr, "value_type": value_type, "broken": broken,
                       "broken_reason": broken_reason})


def non_code(name, sentences=("S1",), *, question="Did the user ask?", second="Asked?",
             quote_from="user", key_args=(), skip=None, skip_value=None,
             on_unclear="block", broken=False, broken_reason=None, about=None):
    return Item(name=name, kind="non_code", provenance="added", sentences=list(sentences),
                derived_from=[], about=about,
                extra={"question": question, "second": second, "quote_from": quote_from,
                       "key_args": list(key_args), "skip": skip, "skip_value": skip_value,
                       "on_unclear": on_unclear, "broken": broken,
                       "broken_reason": broken_reason})


def subtype(name, parent, *, expr=None, item=None, sentences=("S9",),
            provenance="added", broken=False, broken_reason=None, about=None):
    test = {"expr": expr} if expr is not None else {"item": item}
    return Subtype(name=name, parent=parent, test=test, provenance=provenance,
                   sentences=list(sentences), broken=broken,
                   broken_reason=broken_reason, about=about)


# ---- LIB fixture ----
def lib_o():
    types = [
        Type(name="loan", id_field="loan_id",
             fields=[Field("loan_id", "string"), Field("renewals", "integer"),
                     Field("status", "string"), Field("active", "boolean"),
                     Field("member_id", "string")],
             foreign_keys={"member_id": "member"}),
        Type(name="member", id_field="member_id",
             fields=[Field("member_id", "string"), Field("role", "string"),
                     Field("tenure", "integer")],
             foreign_keys={}),
    ]
    tools = [
        Tool(name="get_loan", writes=False, kind="read",
             args=[Arg("loan_id", "string", refers_to="loan")]),
        Tool(name="renew_loan", writes=True, kind="write",
             args=[Arg("loan_id", "string", refers_to="loan")],
             effect="update", target_type="loan", target_arg="loan_id"),
        Tool(name="open_loan", writes=True, kind="write",
             args=[Arg("member_id", "string", refers_to="member")],
             effect="create", target_type="loan", target_arg=None),
        Tool(name="respond", writes=False, kind="respond",
             args=[Arg("text", "string")]),
    ]
    items = [
        db_field("loan", "renewals"), db_field("loan", "status"),
        db_field("loan", "active"), db_field("member", "role"),
        db_field("member", "tenure"),
        call_arg("renew_loan", "loan_id"), target_id("renew_loan"),
        log_event("get_loan"), log_event("renew_loan", "loan_id"),
        code("under_renewal_limit", "loan__renewals < 2", ("S5",)),
        code("no_fines", "db_all('loan') == []", ("S6",)),
        non_code("user_asked_renew", ("S6",),
                 question="Did the user ask to renew the loan?",
                 second="Asked renewal?", quote_from="user", key_args=[],
                 skip="loan__renewals == 0", skip_value=True, on_unclear="block"),
        non_code("user_confirmed", ("S7",)),
        code("is_manager", "args['role'] == 'm'", ("S8",)),
    ]
    subtypes = [
        subtype("staff_member", "member", expr="member__role == 'staff'"),
        subtype("senior_staff", "staff_member", expr="member__tenure > 5"),
    ]
    return FakeO(domain="library", types=types, subtypes=subtypes, tools=tools,
                 items=items, about=None)


# ---- chunks ----
@dataclass(frozen=True)
class FakeChunk(Chunk):
    cid: str = ""

    @property
    def id(self):
        return self.cid

    @property
    def sentence_ids(self):
        return tuple(s.id for s in self.sentences)


def chunk(cid, *pairs):
    return FakeChunk(index=int(cid[1:]) - 1, title="",
                     sentences=tuple(Sentence(i, t) for i, t in pairs), cid=cid)


def lib_chunks():
    texts = {5: "A loan may be renewed twice.", 9: "Staff may renew without limit."}

    def pairs(rng):
        return [(f"S{n}", texts.get(n, f"Sentence {n}.")) for n in rng]
    return [chunk("C1", *pairs(range(1, 5))), chunk("C2", *pairs(range(5, 11)))]


def rule(id, action, condition, sentences, *, description=None, exception_of=None,
         exception_subtype=None, chunk=None):
    return Rule(id=id, chunk=chunk if chunk is not None else id.split(".")[0],
                action=action, condition=condition, sentences=list(sentences),
                description=description, exception_of=exception_of,
                exception_subtype=exception_subtype)


def fake_numbered(chunks):
    return "\n".join(f"{s.id} {s.text}" for c in chunks for s in c.sentences)


# ---- monkeypatch helpers ----
def patch_g1(monkeypatch, *, wording=()):
    monkeypatch.setattr("v5.ontology.wording_warnings", lambda o: list(wording))
    monkeypatch.setattr("v5.splitter.numbered", fake_numbered)

    def _no_validate(*a, **k):
        raise AssertionError("stage2 must not validate O")
    monkeypatch.setattr("v5.ontology.validate", _no_validate)


def patch_o_io(monkeypatch):
    store = {}

    def save(o, path):
        Path(path).write_text(json.dumps({"fake_o": o.domain}) + "\n")
        store[str(Path(path).resolve())] = copy.deepcopy(o)

    def load(path):
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(str(path))
        try:
            json.loads(p.read_text())
        except ValueError:
            err = OntologyFormatError("bad json")
            err.problems = ["bad json"]
            raise err
        return copy.deepcopy(store[str(p.resolve())])

    monkeypatch.setattr("v5.ontology.save", save)
    monkeypatch.setattr("v5.ontology.load", load)
    return store


def compile_lib(rules, *, o=None, chunks=None, warnings=None):
    return stage2.compile(o or lib_o(), rules, chunks or lib_chunks(), warnings=warnings)


# --- formula fakes (added later) ---
import math as _math

from v5 import formula as _formula
from v5.formula import Env, ReadUnknown, Scope
from v5.ontology import Type as _Type

SC = Scope(types=frozenset({"t", "reservation", "user"}),
           names=frozenset({"limit", "gold_tier"}),
           helpers={"h1": 1, "h2": 2}, actions=frozenset({"book", "cancel"}))

_DEFAULT_TABLES = {
    ("t", "a"): {"k": 1, "n": 3, "m": "gold"},
    ("t", "nan"): {"f": _math.nan},
    ("t", "inf"): {"f": _math.inf},
    ("t", "big"): {"f": 1e308},
    ("t", "txt"): {"n": "x"},
    ("t", "nul"): {"n": None},
    ("t", "bl"): {"n": True},
    ("t", "dt"): {"d": datetime(2025, 1, 2)},
}
_DEFAULT_ALL = {"t": [{"p": 2, "n": 1}, {"p": 5, "n": 2}], "user": []}
_DEFAULT_EVENTS = {("book", True): [{"tool": "book", "ok": True}]}


class FakeReader:
    """Reader fake. Every call is recorded in .calls as (method, args, kwargs)."""

    def __init__(self, tables=None, all_tables=None, events_map=None):
        self.tables = dict(_DEFAULT_TABLES if tables is None else tables)
        self.all_tables = dict(_DEFAULT_ALL if all_tables is None else all_tables)
        self.events_map = dict(_DEFAULT_EVENTS if events_map is None else events_map)
        self.calls = []

    def _rec(self, m, a, k):
        self.calls.append((m, a, k))

    def db(self, kind, oid):
        self._rec("db", (kind, oid), {})
        return self.tables.get((kind, oid))

    def db_all(self, kind):
        self._rec("db_all", (kind,), {})
        return self.all_tables.get(kind, [])

    def shown(self, kind, oid):
        self._rec("shown", (kind, oid), {})
        return self.tables.get((kind, oid))

    def shown_all(self, kind):
        self._rec("shown_all", (kind,), {})
        return self.all_tables.get(kind, [])

    def events(self, tool=None, ok=None):
        self._rec("events", (), {"tool": tool, "ok": ok})
        return self.events_map.get((tool, ok), [])


class RaisingReader:
    def __init__(self, exc):
        self.exc = exc
        self.calls = []

    def _raise(self, m, a):
        self.calls.append((m, a, {}))
        raise self.exc

    def db(self, *a, **k):
        self._raise("db", a)

    def db_all(self, *a, **k):
        self._raise("db_all", a)

    def shown(self, *a, **k):
        self._raise("shown", a)

    def shown_all(self, *a, **k):
        self._raise("shown_all", a)

    def events(self, *a, **k):
        self._raise("events", a)


R0 = FakeReader()
RU = RaisingReader(ReadUnknown())

E0 = Env(scope=SC, args={"k": 7}, today=datetime(2025, 1, 2, 9, 0, 0),
         names={"limit": 5, "gold_tier": "gold"},
         helpers={"h1": lambda a: a, "h2": lambda a, b: a + b}, reader=R0)
E_args0 = Env(scope=SC, args={}, today=E0.today, names=dict(E0.names),
              helpers=dict(E0.helpers), reader=R0)
E_today_none = Env(scope=SC, args={"k": 7}, today=None, names=dict(E0.names),
                   helpers=dict(E0.helpers), reader=R0)
E_nonames = Env(scope=SC, args={"k": 7}, today=E0.today, names={},
                helpers=dict(E0.helpers), reader=R0)


def make_env(**overrides):
    """Fresh Env from E0 with fields replaced (mutable fields copied)."""
    kw = dict(scope=E0.scope, args=dict(E0.args), today=E0.today,
              names=dict(E0.names), helpers=dict(E0.helpers), reader=E0.reader)
    kw.update(overrides)
    return Env(**kw)


def counting(fn, order=None):
    def wrapper(*a, **k):
        wrapper.n += 1
        if order is not None:
            order.append(fn)
        wrapper.order = order if order is not None else wrapper.order
        return fn(*a, **k)
    wrapper.n = 0
    wrapper.order = order if order is not None else []
    return wrapper


def ret_helper(value):
    return lambda a=None, *r, **k: value


def raise_helper(exc):
    def f(*a, **k):
        raise exc
    return f


def type_(name):
    return Type(name, "id", [], {})


def tool_(name):
    return Tool(name, False, "read", [])


def code_item(name, expr, derived_from=(), broken=False):
    return Item(name, "code", "added", ["S1"], list(derived_from),
                extra={"expr": expr, "value_type": "boolean", "broken": broken,
                       "broken_reason": "r" if broken else None})


def non_code_item(name, skip=None):
    return Item(name, "non_code", "added", ["S1"], [],
                extra={"question": "q?", "second": "s", "quote_from": "user",
                       "key_args": [], "skip": skip,
                       "skip_value": None if skip is None else False,
                       "on_unclear": "block", "broken": False,
                       "broken_reason": None})


def helper_item(name, params, python="def f(a):\n    return a\n"):
    return Item(name, "helper", "added", ["S1"], [],
                extra={"params": list(params), "docstring": "d", "python": python})


def db_item(name):
    return Item(name, "db_field", "layer0", [], [], extra={"type": "t", "path": "k"})


def subtype_(name, test, broken=False):
    return Subtype(name, "t", test, "added", ["S1"], broken=broken)


class CheckHelperFake:
    """Fake for v5.helpers.check_helper; records (src, name, params) calls."""

    def __init__(self, result=()):
        self.result = list(result)
        self.calls = []

    def __call__(self, src, name, params):
        self.calls.append((src, name, params))
        return list(self.result)


def patch_check_helper(monkeypatch, result=()):
    fake = CheckHelperFake(result)
    monkeypatch.setattr("v5.helpers.check_helper", fake)
    return fake
