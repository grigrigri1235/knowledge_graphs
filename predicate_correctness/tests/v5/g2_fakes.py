"""Shared G2 test fakes (seam fakes, not XG). Spec: RB/cases/stage2.md '## Fakes'."""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path

from v5 import stage2
from v5.draft import Rule
from v5.ontology import (Arg, Field, Item, O, OntologyFormatError, OProblem,
                         Subtype, Tool, Type)
from v5.splitter import Chunk, Sentence


@dataclass
class FakeO(O):
    domain: str
    types: list
    subtypes: list
    tools: list
    items: list
    about: str | None = None
    schema_version: int = 1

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
        return list(self.tools)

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
