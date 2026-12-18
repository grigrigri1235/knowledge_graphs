"""O, the type tree of v5 rule extraction: dataclasses, JSON load/save and validate().

Spec (the JSON format, field meanings, validation rules): v5_architechture/rule_building/specs/O_format.md.

    from tracker.extract import ontology as O
    o = O.load(path)                 # raises OntologyFormatError (with the list of problems) on a bad shape
    problems = O.validate(o)         # [] when O is fine
    O.save(o, path)                  # stable output: fixed key order, indent 2, trailing newline
    O.validate_dict(d)               # shape + meaning checks on a parsed JSON object, never raises

O holds:
  types      DB kinds: fields (path, value_type, enum), an id field, foreign keys (field path -> type), nesting;
  tools      every possible rule action: each domain tool (kind read or write) plus the generic `respond(text)`
             (kind respond, the agent's message to the user). Args: path, value_type, enum, refers_to, owner. Write
             tools also say what they write (target_type), how (create / update) and the target id arg (updates);
  subtypes   nodes under a type or another subtype, each with a test: a code expression or a non-code item;
  items      everything an expression can name. Layer 0 (built by code): db_field, call_arg, target_id, log_event.
             Added (Stage 1): code (an expression), non_code (a yes/no question, optional code skip) and helper
             (a small pure Python function expressions may call; tracker/extract/helpers.py).
Edges are not stored: "subtype_of" comes from subtype.parent, "derived_from" from item.derived_from (edges()).

Expressions use v4's restricted language (tracker/facts/expr.py; arithmetic + - * / on numbers) with no v4 helpers. They may name
O items and subtypes as bare values, O type names as db()/shown() kinds, and call O helper items. Policy constants are
literals. Names are safe snake_case; Type.original / Tool.original keep the source name when it differs.

Standard library only. No LLM call, no network. Generic: no domain names in this file.
"""
from __future__ import annotations

import ast
import json
import keyword
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from tracker.facts import expr as L
from tracker.facts import fact_eval as FE
from tracker.extract import helpers as H

_LOG = logging.getLogger(__name__)
SCHEMA_VERSION = 1
VALUE_TYPES = ("string", "integer", "number", "boolean", "object", "list", "any")
PROVENANCE = ("layer0", "added")
LAYER0_KINDS = ("db_field", "call_arg", "target_id", "log_event")
ADDED_KINDS = ("code", "non_code", "helper")
ITEM_KINDS = LAYER0_KINDS + ADDED_KINDS
EFFECTS = ("create", "update")
TARGET_SOURCES = ("foreign_key", "tagged")
ON_UNCLEAR = ("block", "allow")
TOOL_KINDS = ("read", "write", "respond")       # what the action does: reads data, writes the DB, talks to the user
RESPOND = "respond"                              # the generic action: the agent's message to the user
RESPOND_ARG = "text"
QUOTE_FROM = ("user", "agent", "either")         # whose message the judge's quote must come from
MAX_KEY_ARGS = 2
KEY_ARG_KINDS = ("call_arg", "target_id")
EDGE_KINDS = ("subtype_of", "derived_from")

TOP_FIELDS = ("schema_version", "domain", "types", "subtypes", "tools", "items")
TOP_OPTIONAL = ("about",)
TYPE_FIELDS = ("name", "id_field", "fields", "foreign_keys")
TYPE_OPTIONAL = ("nested_in", "about", "original")
FIELD_FIELDS = ("path", "value_type")
FIELD_OPTIONAL = ("enum",)
NESTED_FIELDS = ("type", "path")
TOOL_FIELDS = ("name", "writes", "args")
TOOL_OPTIONAL = ("kind", "effect", "target_type", "target_arg", "target_source", "about", "original")
ARG_FIELDS = ("path", "value_type")
ARG_OPTIONAL = ("enum", "refers_to", "owner")
SUBTYPE_FIELDS = ("name", "parent", "test", "provenance")
SUBTYPE_OPTIONAL = ("sentences", "about", "broken", "broken_reason")
TEST_KEYS = ("expr", "item")
ITEM_FIELDS = ("name", "kind", "provenance")
ITEM_OPTIONAL = ("about", "sentences", "derived_from", "broken", "broken_reason")
# kind -> (required fields, optional fields)
KIND_FIELDS: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "db_field": (("type", "path"), ()),
    "call_arg": (("tool", "path"), ()),
    "target_id": (("tool",), ()),
    "log_event": (("tool",), ("arg", "ok")),
    "code": (("expr", "value_type"), ()),
    "non_code": (("question", "second", "quote_from"), ("key_args", "skip", "skip_value", "on_unclear")),
    "helper": (("params", "docstring", "python"), ()),
}

_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
SAFE_NAME = re.compile(r"^[a-z][a-z0-9_]*$")     # rule logic atoms: tool (action) names must be lower case
_PATH = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\[\])?(\.[A-Za-z_][A-Za-z0-9_]*(\[\])?)*$")
_S_ID = re.compile(r"^S[1-9][0-9]*$")
RESERVED = frozenset(L.FUNCTIONS) | frozenset(L.VALUES) | {FE.ITEM, "get", "self", "this"}


class OntologyFormatError(ValueError):
    """The JSON does not have O's shape. .problems lists every problem found."""

    def __init__(self, problems: List[str]):
        super().__init__("O has a bad shape:\n  " + "\n  ".join(problems))
        self.problems = problems


# ----------------------------------------------------------------------------------------------- dataclasses

@dataclass
class Field:
    path: str                                 # dotted path in the object; "[]" = each element of a list or map
    value_type: str                           # one of VALUE_TYPES
    enum: Optional[List[Any]] = None          # allowed values, when the data or schema has a fixed set


@dataclass
class Type:
    name: str
    id_field: str                             # path of the field that holds the object's id
    fields: List[Field]
    foreign_keys: Dict[str, str]              # field path -> type name
    nested_in: Optional[Dict[str, str]] = None   # {"type": owner type, "path": field of the owner holding these}
    about: Optional[str] = None
    original: Optional[str] = None            # the source name (data file stem / map key) when it differs from name


@dataclass
class Arg:
    path: str                                 # dotted path in the call's arguments; "[]" = each element
    value_type: str
    enum: Optional[List[Any]] = None
    refers_to: Optional[str] = None           # type name whose id this argument holds
    owner: bool = False                       # the id of the owner of the written row (skipped as a window key)


@dataclass
class Tool:
    name: str
    writes: bool                              # True: the tool changes the DB
    args: List[Arg]
    effect: Optional[str] = None              # write tools: "create" or "update" (cancel/delete count as update)
    target_type: Optional[str] = None         # write tools: the type of the row written
    target_arg: Optional[str] = None          # updates: the arg path holding the target id; creates: None
    target_source: Optional[str] = None       # updates: "foreign_key" (schema) or "tagged" (schema LLM)
    about: Optional[str] = None
    kind: Optional[str] = None                # "read" / "write" / "respond"; None -> from writes
    original: Optional[str] = None            # the tool's real name (what the agent calls) when it differs from name

    def __post_init__(self) -> None:
        if self.kind is None:
            self.kind = "write" if self.writes else "read"


@dataclass
class Test:
    expr: Optional[str] = None                # code test, or
    item: Optional[str] = None                # the name of a non_code item


@dataclass
class Subtype:
    name: str
    parent: str                               # a type or another subtype
    test: Test
    provenance: str = "added"
    sentences: List[str] = field(default_factory=list)
    about: Optional[str] = None
    broken: bool = False                      # a failed draft part: a stub that always takes the blocking value
    broken_reason: Optional[str] = None


@dataclass
class Item:
    name: str
    kind: str                                 # one of ITEM_KINDS
    provenance: str                           # "layer0" or "added"
    about: Optional[str] = None
    sentences: List[str] = field(default_factory=list)       # policy sentence ids (S<n>) that caused it
    derived_from: List[str] = field(default_factory=list)    # O names it is computed from
    type: Optional[str] = None                # db_field
    path: Optional[str] = None                # db_field (field path), call_arg (arg path)
    tool: Optional[str] = None                # call_arg, target_id, log_event
    arg: Optional[str] = None                 # log_event: arg path matched against a value (None: any call)
    ok: Optional[bool] = None                 # log_event: True worked calls, False failed, None both
    expr: Optional[str] = None                # code
    value_type: Optional[str] = None          # code
    question: Optional[str] = None            # non_code
    skip: Optional[str] = None                # non_code: code expression; True -> question not asked
    skip_value: Optional[bool] = None         # non_code: the item's value when skip is True
    on_unclear: Optional[str] = None          # non_code: "block" (default) or "allow"
    second: Optional[str] = None              # non_code: shorter second wording (re-ask); required
    quote_from: Optional[str] = None          # non_code: "user" / "agent" / "either": whose message the quote is from
    key_args: Optional[List[str]] = None      # non_code: 0-2 call_arg / target_id item names of one action
    params: Optional[List[str]] = None        # helper: argument names
    docstring: Optional[str] = None           # helper: what it does, args, result
    python: Optional[str] = None              # helper: source of one pure function named `name`
    broken: bool = False                      # code / non_code: a failed draft part; content is not checked, stage 2
    broken_reason: Optional[str] = None       #   compiles a fact that always takes the blocking value


@dataclass
class Ontology:
    domain: str
    types: List[Type] = field(default_factory=list)
    subtypes: List[Subtype] = field(default_factory=list)
    tools: List[Tool] = field(default_factory=list)
    items: List[Item] = field(default_factory=list)
    about: Optional[str] = None
    schema_version: int = SCHEMA_VERSION

    # --- lookups
    def type(self, name: str) -> Optional[Type]:
        return next((t for t in self.types if t.name == name), None)

    def subtype(self, name: str) -> Optional[Subtype]:
        return next((s for s in self.subtypes if s.name == name), None)

    def tool(self, name: str) -> Optional[Tool]:
        """A tool by its safe name or its `original` name (e.g. camelCase). The safe name wins."""
        return (next((t for t in self.tools if t.name == name), None)
                or next((t for t in self.tools if t.original is not None and t.original == name), None))

    def item(self, name: str) -> Optional[Item]:
        return next((i for i in self.items if i.name == name), None)

    def node_names(self) -> List[str]:
        """Every name in O's one namespace: types, subtypes, items."""
        return [t.name for t in self.types] + [s.name for s in self.subtypes] + [i.name for i in self.items]

    def value_names(self) -> List[str]:
        """Names an expression may use as values: items (not helpers: those are called) and subtypes."""
        return [i.name for i in self.items if i.kind != "helper"] + [s.name for s in self.subtypes]

    def edges(self) -> List[Tuple[str, str, str]]:
        """(edge kind, from, to): subtype_of from subtype.parent, derived_from from item.derived_from."""
        out = [("subtype_of", s.name, s.parent) for s in self.subtypes]
        out += [("derived_from", i.name, d) for i in self.items for d in i.derived_from]
        return out

    def value_type(self, name: str) -> Optional[str]:
        """The value type of an item or subtype (looked up in its type or tool for layer 0 items)."""
        if self.subtype(name) is not None:
            return "boolean"
        i = self.item(name)
        if i is None:
            return None
        if i.kind in ("log_event", "non_code"):
            return "boolean"
        if i.kind == "helper":
            return None                       # a function, not a value
        if i.kind == "code":
            return i.value_type
        if i.kind == "db_field":
            t = self.type(i.type or "")
            f = next((f for f in t.fields if f.path == i.path), None) if t else None
            return f.value_type if f else None
        tl = self.tool(i.tool or "")
        path = i.path if i.kind == "call_arg" else (tl.target_arg if tl else None)
        a = next((a for a in tl.args if a.path == path), None) if tl else None
        return a.value_type if a else None

    def write_tools(self) -> List[Tool]:
        return [t for t in self.tools if t.writes]

    def actions(self) -> List[Tool]:
        """Every possible rule action: all tools (read, write) and respond."""
        return list(self.tools)

    def helpers(self) -> List[Item]:
        return [i for i in self.items if i.kind == "helper"]


# ----------------------------------------------------------------------------------------------- expressions

def expr_names(expr: str, o: Ontology) -> Dict[str, List[str]]:
    """Check one expression against O. Returns {"names": O items/subtypes used, "kinds": types used, "helpers": O
    helpers called}. Raises expr.LookupFormatError (FE.UnknownName for a name that is not in O or the language).
    The registry is O's own helpers only (no v4 helpers); nothing global is read or changed."""
    tree = L.parse(expr)
    v = FE._Validator([t.name for t in o.types], H.static_registry(o.helpers()), tuple(o.value_names()))
    v.visit(tree, frozenset())
    return {"names": sorted(v.values_used), "kinds": sorted(v.kinds_used), "helpers": sorted(v.helpers)}


def _args_keys(expr: str) -> List[str]:
    """Top-level keys the expression reads from the call arguments: args['k'] and args.get('k')."""
    out: List[str] = []
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError:
        return out
    for n in ast.walk(tree):
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == "args":
            k = n.slice
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                out.append(k.value)
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
              and isinstance(n.func.value, ast.Name) and n.func.value.id == "args" and n.args
              and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
            out.append(n.args[0].value)
    return out


def args_keys(expr: Any) -> List[str]:
    """Top-level keys an expression reads from the call arguments (args['k'], args.get('k')); [] for a bad one."""
    return _args_keys(expr) if _is_text(expr) else []


def tool_has_arg(tool: Tool, key: str) -> bool:
    """True when `key` (as read by args['key']) is an argument of the tool: the path itself or its top segment."""
    return any(a.path == key or a.path.startswith(key + ".") or a.path.startswith(key + "[") for a in tool.args)


def computed_derived_from(expr: Any, o: Ontology) -> List[str]:
    """derived_from as code computes it (the model's own list is ignored): the O names the expression uses.
    args['k'] / args.get('k') add nothing: args is the call of the rule's own action, so it is checked per rule
    (draft.validate_draft, args_problems), not mapped to the items of every tool that has an argument k.
    A bad expression gives [] (O.validate reports it)."""
    if not _is_text(expr):
        return []
    try:
        return sorted(set(expr_names(expr, o)["names"]))
    except Exception:
        return []


# ----------------------------------------------------------------------------------------------- shape (JSON)

def _keys(pre: str, d: Any, req: Iterable[str], opt: Iterable[str]) -> List[str]:
    if not isinstance(d, dict):
        return [f"{pre}: not an object"]
    req, opt = tuple(req), tuple(opt)
    p = [f"{pre}: missing field {k!r}" for k in req if k not in d]
    p += [f"{pre}: unknown field {k!r}" for k in d if k not in req + opt]
    return p


def _is_text(x: Any) -> bool:
    return isinstance(x, str) and bool(x.strip())


def _opt_text(pre: str, d: dict, k: str) -> List[str]:
    if d.get(k) is not None and not _is_text(d[k]):
        return [f"{pre}: {k} must be null or a non-empty text"]
    return []


def _str_list(pre: str, d: dict, k: str) -> List[str]:
    x = d.get(k, [])
    if not isinstance(x, list) or not all(isinstance(e, str) for e in x):
        return [f"{pre}: {k} must be a list of texts"]
    return []


NON_TEXT_KEYS = frozenset({"fields", "foreign_keys", "nested_in", "args", "test", "writes", "owner", "ok", "skip_value",
                           "enum", "sentences", "derived_from", "schema_version", "types", "subtypes", "tools", "items",
                           "key_args", "params", "broken"})
NULLABLE_KEYS = frozenset({"about", "effect", "target_type", "target_arg", "target_source", "refers_to", "arg", "skip",
                           "on_unclear", "expr", "item", "broken_reason"})


def _text_keys(pre: str, d: dict) -> List[str]:
    """Every key that holds a name, path, expression or word must be a text (or null where allowed)."""
    p = []
    for k, v in d.items():
        if k in NON_TEXT_KEYS or (v is None and k in NULLABLE_KEYS) or isinstance(v, str):
            continue
        p.append(f"{pre}: {k} must be a text" + (" or null" if k in NULLABLE_KEYS else "") + f", not {v!r}")
    return p


def _enum_shape(pre: str, d: dict) -> List[str]:
    e = d.get("enum")
    if e is None:
        return []
    if not isinstance(e, list) or not e or not all(x is None or type(x) in (str, int, float, bool) for x in e):
        return [f"{pre}: enum must be null or a non-empty list of scalars"]
    return []


BROKEN_KINDS = ("code", "non_code")


def _broken_shape(pre: str, d: dict) -> List[str]:
    b = d.get("broken", False)
    if not isinstance(b, bool):
        return [f"{pre}: broken must be true or false"]
    p = _opt_text(pre, d, "broken_reason")
    if b and not _is_text(d.get("broken_reason")):
        p.append(f"{pre}: a broken record needs broken_reason (non-empty text)")
    if not b and d.get("broken_reason") is not None:
        p.append(f"{pre}: broken_reason without broken")
    return p


def shape_problems(d: Any) -> List[str]:
    """Problems with the JSON shape (fields present, no unknown fields, basic value types). [] when fine."""
    p = _keys("O", d, TOP_FIELDS, TOP_OPTIONAL)
    if p and not isinstance(d, dict):
        return p
    if d.get("schema_version") != SCHEMA_VERSION:
        p.append(f"O: schema_version must be {SCHEMA_VERSION}, not {d.get('schema_version')!r}")
    if not _is_text(d.get("domain")):
        p.append("O: domain must be a non-empty text")
    p += _opt_text("O", d, "about")
    for k in ("types", "subtypes", "tools", "items"):
        if not isinstance(d.get(k, []), list):
            p.append(f"O: {k} must be a list")
            d = {**d, k: []}
    for n, t in enumerate(d.get("types", [])):
        pre = f"type #{n}" + (f" {t.get('name')!r}" if isinstance(t, dict) else "")
        p += _keys(pre, t, TYPE_FIELDS, TYPE_OPTIONAL)
        if not isinstance(t, dict):
            continue
        p += _text_keys(pre, t) + _opt_text(pre, t, "original")
        if not isinstance(t.get("fields", []), list):
            p.append(f"{pre}: fields must be a list")
        else:
            for m, f in enumerate(t.get("fields", [])):
                fp = f"{pre}: field #{m}"
                p += _keys(fp, f, FIELD_FIELDS, FIELD_OPTIONAL)
                if isinstance(f, dict):
                    p += _enum_shape(fp, f) + _text_keys(fp, f)
        fk = t.get("foreign_keys", {})
        if not isinstance(fk, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in fk.items()):
            p.append(f"{pre}: foreign_keys must be an object of field path -> type name")
        if t.get("nested_in") is not None:
            p += _keys(f"{pre}: nested_in", t["nested_in"], NESTED_FIELDS, ())
            if isinstance(t["nested_in"], dict):
                p += _text_keys(f"{pre}: nested_in", t["nested_in"])
        p += _opt_text(pre, t, "about")
    for n, t in enumerate(d.get("tools", [])):
        pre = f"tool #{n}" + (f" {t.get('name')!r}" if isinstance(t, dict) else "")
        p += _keys(pre, t, TOOL_FIELDS, TOOL_OPTIONAL)
        if not isinstance(t, dict):
            continue
        p += _text_keys(pre, t) + _opt_text(pre, t, "original")
        if not isinstance(t.get("writes", False), bool):
            p.append(f"{pre}: writes must be true or false")
        if not isinstance(t.get("args", []), list):
            p.append(f"{pre}: args must be a list")
        else:
            for m, a in enumerate(t.get("args", [])):
                ap = f"{pre}: arg #{m}"
                p += _keys(ap, a, ARG_FIELDS, ARG_OPTIONAL)
                if isinstance(a, dict):
                    p += _enum_shape(ap, a) + _text_keys(ap, a)
                    if not isinstance(a.get("owner", False), bool):
                        p.append(f"{ap}: owner must be true or false")
        p += _opt_text(pre, t, "about")
    for n, s in enumerate(d.get("subtypes", [])):
        pre = f"subtype #{n}" + (f" {s.get('name')!r}" if isinstance(s, dict) else "")
        sb = isinstance(s, dict) and s.get("broken") is True
        p += _keys(pre, s, tuple(k for k in SUBTYPE_FIELDS if not (sb and k == "test")),
                   SUBTYPE_OPTIONAL + (("test",) if sb else ()))
        if not isinstance(s, dict):
            continue
        p += _broken_shape(pre, s)
        p += _text_keys(pre, s if not sb else {k: v for k, v in s.items() if v is not None or k != "test"})
        test = s.get("test")
        if "test" in s and not sb:
            if not isinstance(test, dict) or set(test) - set(TEST_KEYS) or \
                    sum(test.get(k) is not None for k in TEST_KEYS) != 1:
                p.append(f"{pre}: test must be an object with exactly one of 'expr' or 'item'")
            else:
                p += _text_keys(f"{pre}: test", test)
        p += _str_list(pre, s, "sentences") + _opt_text(pre, s, "about")
    for n, i in enumerate(d.get("items", [])):
        pre = f"item #{n}" + (f" {i.get('name')!r}" if isinstance(i, dict) else "")
        kind = i.get("kind") if isinstance(i, dict) else None
        req, opt = KIND_FIELDS.get(kind, ((), ())) if isinstance(kind, str) else ((), ())
        ib = isinstance(i, dict) and i.get("broken") is True and kind in BROKEN_KINDS
        if ib:
            req, opt = (), req + opt                  # a stub: content fields may be missing or null
        p += _keys(pre, i, ITEM_FIELDS + req, ITEM_OPTIONAL + opt)
        if not isinstance(i, dict):
            continue
        p += _broken_shape(pre, i)
        p += _text_keys(pre, i if not ib else {k: v for k, v in i.items() if v is not None or k in ITEM_FIELDS})
        if kind not in ITEM_KINDS:
            p.append(f"{pre}: kind must be one of {ITEM_KINDS}, not {kind!r}")
        p += _str_list(pre, i, "sentences") + _str_list(pre, i, "derived_from") + _opt_text(pre, i, "about")
        if ib:
            continue
        if kind == "log_event" and i.get("ok") is not None and not isinstance(i["ok"], bool):
            p.append(f"{pre}: ok must be null, true or false")
        if kind == "non_code" and i.get("skip_value") is not None and not isinstance(i["skip_value"], bool):
            p.append(f"{pre}: skip_value must be null, true or false")
        if kind == "non_code" and i.get("key_args") is not None:
            p += _str_list(pre, i, "key_args")
        if kind == "helper":
            p += _str_list(pre, i, "params")
    return p


def from_dict(d: Any) -> Ontology:
    """Build O from parsed JSON. Raises OntologyFormatError when the shape is wrong (meaning: validate())."""
    p = shape_problems(d)
    if p:
        raise OntologyFormatError(p)
    types = [Type(name=t["name"], id_field=t["id_field"],
                  fields=[Field(f["path"], f["value_type"], f.get("enum")) for f in t["fields"]],
                  foreign_keys=dict(t["foreign_keys"]), nested_in=t.get("nested_in"), about=t.get("about"),
                  original=t.get("original"))
             for t in d["types"]]
    tools = [Tool(name=t["name"], writes=t["writes"],
                  args=[Arg(a["path"], a["value_type"], a.get("enum"), a.get("refers_to"), a.get("owner", False))
                        for a in t["args"]],
                  effect=t.get("effect"), target_type=t.get("target_type"), target_arg=t.get("target_arg"),
                  target_source=t.get("target_source"), about=t.get("about"), kind=t.get("kind"),
                  original=t.get("original"))
             for t in d["tools"]]
    subtypes = [Subtype(name=s["name"], parent=s["parent"],
                        test=Test(expr=(s.get("test") or {}).get("expr"), item=(s.get("test") or {}).get("item")),
                        provenance=s["provenance"], sentences=list(s.get("sentences", [])), about=s.get("about"),
                        broken=bool(s.get("broken", False)), broken_reason=s.get("broken_reason"))
                for s in d["subtypes"]]
    items = []
    for i in d["items"]:
        kw = {k: i[k] for k in KIND_FIELDS[i["kind"]][0] + KIND_FIELDS[i["kind"]][1] if k in i}
        if i["kind"] == "non_code" and kw.get("on_unclear") is None:
            kw["on_unclear"] = "block"
        if i["kind"] == "non_code":
            kw["key_args"] = list(kw.get("key_args") or [])
        if i["kind"] == "helper":
            kw["params"] = list(kw["params"])
        items.append(Item(name=i["name"], kind=i["kind"], provenance=i["provenance"], about=i.get("about"),
                          sentences=list(i.get("sentences", [])), derived_from=list(i.get("derived_from", [])),
                          broken=bool(i.get("broken", False)), broken_reason=i.get("broken_reason"), **kw))
    return Ontology(domain=d["domain"], types=types, subtypes=subtypes, tools=tools, items=items,
                    about=d.get("about"), schema_version=d["schema_version"])


def to_dict(o: Ontology) -> dict:
    """O as JSON-ready data, keys in a fixed order. Every field of a record's kind is written (null when unset)."""
    def drop_none(d: dict, keep: Iterable[str]) -> dict:
        keep = set(keep)
        return {k: v for k, v in d.items() if v is not None or k in keep}

    out: Dict[str, Any] = {"schema_version": o.schema_version, "domain": o.domain}
    if o.about is not None:
        out["about"] = o.about
    out["types"] = [drop_none({
        "name": t.name, "id_field": t.id_field,
        "fields": [drop_none({"path": f.path, "value_type": f.value_type, "enum": f.enum}, ())
                   for f in t.fields],
        "foreign_keys": dict(t.foreign_keys), "nested_in": t.nested_in, "about": t.about, "original": t.original}, ())
        for t in o.types]
    out["subtypes"] = []
    for s in o.subtypes:
        d = drop_none({
            "name": s.name, "parent": s.parent,
            "test": {"expr": s.test.expr} if s.test.expr is not None else {"item": s.test.item},
            "provenance": s.provenance, "sentences": list(s.sentences), "about": s.about}, ())
        if s.broken:
            if s.test.expr is None and s.test.item is None:
                del d["test"]
            d.update(broken=True, broken_reason=s.broken_reason)
        out["subtypes"].append(d)
    out["tools"] = []
    for t in o.tools:
        args = [drop_none({"path": a.path, "value_type": a.value_type, "enum": a.enum, "refers_to": a.refers_to,
                           "owner": a.owner}, ()) for a in t.args]
        tw = {"name": t.name, "writes": t.writes, "kind": t.kind, "args": args}
        if t.writes:
            tw.update({"effect": t.effect, "target_type": t.target_type, "target_arg": t.target_arg,
                       "target_source": t.target_source})
        if t.about is not None:
            tw["about"] = t.about
        if t.original is not None:
            tw["original"] = t.original
        out["tools"].append(tw)
    out["items"] = []
    for i in o.items:
        d = {"name": i.name, "kind": i.kind, "provenance": i.provenance}
        if i.about is not None:
            d["about"] = i.about
        d["sentences"] = list(i.sentences)
        d["derived_from"] = list(i.derived_from)
        req, opt = KIND_FIELDS.get(i.kind, ((), ()))
        for k in req + opt:
            v = getattr(i, k)
            d[k] = list(v) if isinstance(v, list) else (v if v is not None or k != "key_args" else [])
        if i.broken:
            d.update(broken=True, broken_reason=i.broken_reason)
        out["items"].append(d)
    return out


def load(path: str) -> Ontology:
    with open(path, encoding="utf-8") as f:
        return from_dict(json.load(f))


def save(o: Ontology, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_dict(o), f, indent=2, ensure_ascii=False)
        f.write("\n")


def validate_dict(d: Any) -> List[str]:
    """Shape and meaning checks on parsed JSON. [] when fine. Never raises."""
    p = shape_problems(d)
    return p if p else validate(from_dict(d))


# ----------------------------------------------------------------------------------------------- meaning

def _name_problems(pre: str, name: Any) -> List[str]:
    if not isinstance(name, str) or not _NAME.match(name):
        return [f"{pre}: name {name!r} must be an identifier (letter first, then letters, digits, _)"]
    if name in RESERVED or keyword.iskeyword(name) or name.upper() in FE.COMBINE_WORDS:
        return [f"{pre}: name {name!r} is reserved"]
    return []


def _value_type(pre: str, vt: Any) -> List[str]:
    return [] if vt in VALUE_TYPES else [f"{pre}: value_type must be one of {VALUE_TYPES}, not {vt!r}"]


def _check_expr(pre: str, expr: Any, o: Ontology) -> Tuple[List[str], Optional[Set[str]]]:
    """(problems, O names used or None when the expression is bad)."""
    if not _is_text(expr):
        return [f"{pre}: must be a non-empty text"], None
    try:
        info = expr_names(expr, o)
    except FE.UnknownName as e:
        return [f"{pre}: unknown name {e.name!r} (not an O item or subtype, and not in the expression language)"], None
    except L.LookupFormatError as e:
        return [f"{pre}: {e}"], None
    bad, skipped = field_problems(expr, o)
    for sk in skipped:
        _LOG.info("%s: field check skipped: %s", pre, sk)
    return [f"{pre}: {b}" for b in bad], set(info["names"])


# ----------------------------------------------------------------------------------------------- field check
# User decision 2026-12-18: field names come from the database, so a field a code item reads must be a field of the
# O type it reads from (a missing value then really means "absent", and compares as plain None). Static, no data.

_KIND_CALLS = {"db": False, "shown": False, "db_all": True, "shown_all": True}     # name -> returns many rows


class _Ref:
    """A value the checker knows: a row of `type` (path "") or a field inside it (path in the O field notation,
    "[]" = each element of a list or map). many: a list of rows (db_all)."""
    __slots__ = ("type", "path", "many")

    def __init__(self, type_: str, path: str = "", many: bool = False):
        self.type, self.path, self.many = type_, path, many


def _prefixes(t: Type) -> Set[str]:
    """Every path that is a field or lies on the way to one ("cards[].id" -> cards, cards[], cards[].id)."""
    out: Set[str] = set()
    for f in t.fields:
        cur = ""
        for seg in f.path.split("."):
            if seg.endswith("[]"):
                out.add(cur + seg[:-2])
            cur = cur + seg
            out.add(cur)
            cur += "."
    return out


class _FieldWalk:
    def __init__(self, o: Ontology):
        self.o = o
        self.pref: Dict[str, Set[str]] = {}
        self.problems: List[str] = []
        self.skipped: List[str] = []
        self.argvars: Set[str] = set()                 # loop variables over a value read from args (not data)

    def prefixes(self, tname: str) -> Set[str]:
        if tname not in self.pref:
            self.pref[tname] = _prefixes(self.o.type(tname))
        return self.pref[tname]

    def _children(self, tname: str, path: str) -> List[str]:
        pre = path + "." if path else ""
        return sorted({x[len(pre):].split(".")[0].replace("[]", "") for x in self.prefixes(tname)
                       if x.startswith(pre) and x != path})

    def access(self, base: Optional[_Ref], key: ast.AST, via: str) -> Optional[_Ref]:
        lit = key.value if isinstance(key, ast.Constant) and isinstance(key.value, str) else None
        if base is None:
            return None
        pref = self.prefixes(base.type)
        if base.many:                                  # db_all(...)[0] (any index): one row
            return None if lit is not None else _Ref(base.type)
        p = base.path
        if lit is None:                                # an index or a data key: one element
            return _Ref(base.type, p + "[]") if p + "[]" in pref else None
        child = (p + "." if p else "") + lit
        if "." not in lit and "[" not in lit and child in pref:
            return _Ref(base.type, child)
        if p + "[]" in pref:                           # a map keyed by data (dates['2024-05-01'], payments['card_1'])
            return _Ref(base.type, p + "[]")
        container = p == "" or any(x.startswith(p + ".") for x in pref)
        if container:
            where = f"{base.type!r}" + (f" at {p!r}" if p else "")
            kids = self._children(base.type, p)
            self.problems.append(f"field {lit!r} (read with {via}) is not a field of {where}"
                                 + (f"; fields there: {', '.join(kids[:12])}{', ...' if len(kids) > 12 else ''}"
                                    if kids else ""))
        return None                                    # a leaf (free-form value): not known inside

    def _rooted_in_args(self, n: ast.AST) -> bool:
        while True:
            if isinstance(n, ast.Subscript):
                n = n.value
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                n = n.func.value
            else:
                return isinstance(n, ast.Name) and (n.id == "args" or n.id in self.argvars)

    def skip(self, node: ast.AST, why: str) -> None:
        self.skipped.append(f"{why}: {ast.unparse(node)}")

    def walk(self, n: ast.AST, env: Dict[str, Optional[_Ref]]) -> Optional[_Ref]:
        if isinstance(n, ast.Name):
            return env.get(n.id)
        if isinstance(n, ast.Subscript):
            base = self.walk(n.value, env)
            self.walk(n.slice, env)
            if base is None and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str) \
                    and not self._rooted_in_args(n.value):
                self.skip(n, f"type of the value not known statically (key {n.slice.value!r} not checked)")
            return self.access(base, n.slice, f"[{n.slice.value!r}]" if isinstance(n.slice, ast.Constant) else "[...]")
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Attribute):           # x.get(k[, d])
                base = self.walk(f.value, env)
                for a in n.args[1:]:
                    self.walk(a, env)
                if n.args:
                    self.walk(n.args[0], env)
                    if base is None and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str) \
                            and not self._rooted_in_args(f.value):
                        self.skip(n, f"type of the value not known statically (key {n.args[0].value!r} not checked)")
                    return self.access(base, n.args[0], f".get({ast.unparse(n.args[0])})")
                return None
            args = [self.walk(a, env) for a in n.args]
            for k in n.keywords:
                self.walk(k.value, env)
            if isinstance(f, ast.Name) and f.id in _KIND_CALLS:
                k = n.args[0] if n.args else None
                if isinstance(k, ast.Constant) and isinstance(k.value, str) and self.o.type(k.value) is not None:
                    return _Ref(k.value, "", _KIND_CALLS[f.id])
                return None
            if isinstance(f, ast.Name) and f.id not in L.FUNCTIONS and any(a is not None for a in args):
                self.skip(n, "a record is passed to a helper; fields read inside it are not checked")
            return None
        if isinstance(n, (ast.ListComp, ast.GeneratorExp)):
            inner = dict(env)
            for g in n.generators:
                it = self.walk(g.iter, inner)
                elem = None
                if it is not None:
                    pref = self.prefixes(it.type)
                    if it.many:
                        elem = _Ref(it.type)
                    elif it.path + "[]" in pref:
                        elem = _Ref(it.type, it.path + "[]")
                if isinstance(g.target, ast.Name):
                    inner[g.target.id] = elem
                    if self._rooted_in_args(g.iter):
                        self.argvars.add(g.target.id)
                else:
                    for t in ast.walk(g.target):
                        if isinstance(t, ast.Name):
                            inner[t.id] = None
                for c in g.ifs:
                    self.walk(c, inner)
            self.walk(n.elt, inner)
            return None
        if isinstance(n, ast.BoolOp):                  # (db(..) or []): the one typed operand, others plain constants
            tys = [self.walk(v, env) for v in n.values]
            typed = [t for t in tys if t is not None]
            plain = all(t is not None or isinstance(v, (ast.Constant, ast.List, ast.Tuple))
                        for t, v in zip(tys, n.values))
            return typed[0] if len(typed) == 1 and plain else None
        for c in ast.iter_child_nodes(n):
            self.walk(c, env)
        return None


def field_problems(expr: str, o: Ontology) -> Tuple[List[str], List[str]]:
    """(problems, skipped). Every literal field name an expression reads from a db() / db_all() / shown() /
    shown_all() result (x['f'], x.get('f'[, d]), nested, through comprehension variables) must be a field of that
    O type. A value whose type is not known statically (passed through a helper, a loop over an unknown value) is not
    checked and is listed in `skipped`. `expr` must already be a valid expression."""
    w = _FieldWalk(o)
    w.walk(L.parse(expr), {})
    return sorted(set(w.problems)), w.skipped


def _sentences(pre: str, prov: str, sentences: List[str]) -> List[str]:
    if prov == "layer0":
        return [f"{pre}: a layer0 record has no sentences"] if sentences else []
    if not sentences:
        return [f"{pre}: an added record must name the policy sentences (S<n>) that caused it"]
    bad = [s for s in sentences if not _S_ID.match(s)]
    return [f"{pre}: sentence ids must look like S<n>, not {bad}"] if bad else []


def _cycles(graph: Dict[str, List[str]]) -> List[List[str]]:
    """Each cycle found once (as a path that returns to its start)."""
    WHITE, GREY, BLACK = 0, 1, 2
    color = {n: WHITE for n in graph}
    found: List[List[str]] = []

    def dfs(n: str, stack: List[str]) -> None:
        color[n] = GREY
        stack.append(n)
        for m in graph.get(n, []):
            if color.get(m, BLACK) == GREY:
                found.append(stack[stack.index(m):] + [m])
            elif color.get(m) == WHITE:
                dfs(m, stack)
        stack.pop()
        color[n] = BLACK

    for n in sorted(graph):
        if color[n] == WHITE:
            dfs(n, [])
    return found


def wording_warnings(o: Ontology) -> List[str]:
    """Wording faults that do not stop O: the second wording equals or is not shorter than the question (council
    2026-12-18: a wording fault is a warning, the part is kept). [] when fine. Broken items are skipped."""
    w: List[str] = []
    for i in o.items:
        if i.kind != "non_code" or i.broken or not _is_text(i.question) or not _is_text(i.second):
            continue
        if " ".join(i.second.split()).lower() == " ".join(i.question.split()).lower():
            w.append(f"item {i.name!r}: second should differ from question")
        elif len(i.second.strip()) >= len(i.question.strip()):
            w.append(f"item {i.name!r}: second should be shorter than question")
    return w


def validate(o: Ontology) -> List[str]:
    """Meaning checks (spec, "Validation rules"). [] when O is fine. Unused items are never a problem."""
    p: List[str] = []
    if o.schema_version != SCHEMA_VERSION:
        p.append(f"O: schema_version must be {SCHEMA_VERSION}")

    # 1. names: one namespace for types, subtypes, items; tools have their own
    seen: Dict[str, str] = {}
    for what, recs in (("type", o.types), ("subtype", o.subtypes), ("item", o.items)):
        for r in recs:
            p += _name_problems(f"{what} {r.name!r}", r.name)
            if r.name in seen:
                p.append(f"{what} {r.name!r}: name already used by a {seen[r.name]}")
            seen.setdefault(r.name, what)
    tool_seen: Set[str] = set()
    for t in o.tools:
        p += _name_problems(f"tool {t.name!r}", t.name)
        if isinstance(t.name, str) and _NAME.match(t.name) and not SAFE_NAME.match(t.name):
            p.append(f"tool {t.name!r}: an action name must be lower case (rule logic); keep the real name in "
                     f"'original'")
        if t.name in tool_seen:
            p.append(f"tool {t.name!r}: name used twice")
        tool_seen.add(t.name)
    type_names = {t.name for t in o.types}
    FE.register_all()                                          # idempotent: the v4 name list must not depend on call order
    v4_names = set(FE.registered_names())
    for i in o.helpers():
        if i.name in v4_names:
            p.append(f"item {i.name!r}: a helper may not reuse the name of a registered v4 helper")
    for r in list(o.types) + list(o.tools):
        if r.original is not None and not _is_text(r.original):
            p.append(f"{r.name!r}: original must be a non-empty text when set")

    # 2. types
    for t in o.types:
        pre = f"type {t.name!r}"
        paths = [f.path for f in t.fields]
        for f in t.fields:
            if not isinstance(f.path, str) or not _PATH.match(f.path):
                p.append(f"{pre}: field path {f.path!r} is not a dotted path")
            p += _value_type(f"{pre}: field {f.path!r}", f.value_type)
        dup = sorted({x for x in paths if paths.count(x) > 1})
        if dup:
            p.append(f"{pre}: field paths used twice: {dup}")
        if t.id_field not in paths:
            p.append(f"{pre}: id_field {t.id_field!r} is not one of its fields")
        for fp, target in t.foreign_keys.items():
            if fp not in paths:
                p.append(f"{pre}: foreign key {fp!r} is not one of its fields")
            if target not in type_names:
                p.append(f"{pre}: foreign key {fp!r} points to unknown type {target!r}")
        if t.nested_in is not None:
            owner = o.type(t.nested_in.get("type", ""))
            if owner is None:
                p.append(f"{pre}: nested_in names unknown type {t.nested_in.get('type')!r}")
            elif t.nested_in.get("path") not in [f.path for f in owner.fields]:
                p.append(f"{pre}: nested_in path {t.nested_in.get('path')!r} is not a field of {owner.name!r}")
            elif owner.name == t.name:
                p.append(f"{pre}: nested_in names itself")

    # 3. tools
    if sum(t.kind == RESPOND for t in o.tools) > 1:
        p.append("tools: at most one tool has kind 'respond'")
    for t in o.tools:
        pre = f"tool {t.name!r}"
        paths = [a.path for a in t.args]
        if t.kind not in TOOL_KINDS:
            p.append(f"{pre}: kind must be one of {TOOL_KINDS}, not {t.kind!r}")
        elif t.writes != (t.kind == "write"):
            p.append(f"{pre}: writes must be true exactly when kind is 'write'")
        if t.kind == RESPOND and ([(a.path, a.value_type) for a in t.args] != [(RESPOND_ARG, "string")]):
            p.append(f"{pre}: the respond action has exactly one arg {RESPOND_ARG!r} of value_type string")
        for a in t.args:
            ap = f"{pre}: arg {a.path!r}"
            if not isinstance(a.path, str) or not _PATH.match(a.path):
                p.append(f"{ap}: not a dotted path")
            p += _value_type(ap, a.value_type)
            if a.refers_to is not None and a.refers_to not in type_names:
                p.append(f"{ap}: refers_to unknown type {a.refers_to!r}")
            if a.owner and a.refers_to is None:
                p.append(f"{ap}: an owner arg must say which type it refers_to")
        dup = sorted({x for x in paths if paths.count(x) > 1})
        if dup:
            p.append(f"{pre}: arg paths used twice: {dup}")
        if sum(a.owner for a in t.args) > 1:
            p.append(f"{pre}: at most one arg is the owner")
        if not t.writes:
            if any(x is not None for x in (t.effect, t.target_type, t.target_arg, t.target_source)):
                p.append(f"{pre}: a read tool has no effect, target_type, target_arg or target_source")
            continue
        if t.effect is None:
            # an untyped write (Stage 0 had no type hint): nothing says what it writes. Window and facts fail closed.
            if any(x is not None for x in (t.target_type, t.target_arg, t.target_source)):
                p.append(f"{pre}: a write tool with no effect has no target_type, target_arg or target_source")
            continue
        if t.effect not in EFFECTS:
            p.append(f"{pre}: effect must be one of {EFFECTS}, not {t.effect!r}")
        if t.target_type not in type_names:
            p.append(f"{pre}: target_type {t.target_type!r} is not a type")
        if t.effect == "create":
            if t.target_arg is not None or t.target_source is not None:
                p.append(f"{pre}: a create has no target_arg or target_source (the row does not exist yet)")
        elif t.effect == "update":
            a = next((a for a in t.args if a.path == t.target_arg), None)
            if a is None:
                p.append(f"{pre}: target_arg {t.target_arg!r} is not one of its args")
            elif a.refers_to != t.target_type:
                p.append(f"{pre}: target_arg {t.target_arg!r} must refer to target_type {t.target_type!r}")
            if t.target_source not in TARGET_SOURCES:
                p.append(f"{pre}: target_source must be one of {TARGET_SOURCES}, not {t.target_source!r}")

    # 4. subtypes
    graph: Dict[str, List[str]] = {}
    for s in o.subtypes:
        pre = f"subtype {s.name!r}"
        if s.provenance not in PROVENANCE:
            p.append(f"{pre}: provenance must be one of {PROVENANCE}")
        else:
            p += _sentences(pre, s.provenance, s.sentences)
        if s.parent not in type_names and o.subtype(s.parent) is None:
            p.append(f"{pre}: parent {s.parent!r} is not a type or subtype")
        refs = [s.parent]
        if s.broken:
            if not _is_text(s.broken_reason):
                p.append(f"{pre}: a broken record needs broken_reason (non-empty text)")
        elif (s.test.expr is None) == (s.test.item is None):
            p.append(f"{pre}: test must have exactly one of expr or item")
        elif s.test.expr is not None:
            q, used = _check_expr(f"{pre}: test expr", s.test.expr, o)
            p += q
            refs += sorted(used or ())
        else:
            ti = o.item(s.test.item)
            if ti is None or ti.kind != "non_code":
                p.append(f"{pre}: test item {s.test.item!r} is not a non_code item")
            refs.append(s.test.item)
        graph[s.name] = refs

    # 5. items
    names = set(seen)
    for i in o.items:
        pre = f"item {i.name!r}"
        if i.kind not in ITEM_KINDS:
            p.append(f"{pre}: kind must be one of {ITEM_KINDS}")
            continue
        want = "layer0" if i.kind in LAYER0_KINDS else "added"
        if i.provenance != want:
            p.append(f"{pre}: a {i.kind} item has provenance {want!r}, not {i.provenance!r}")
        p += _sentences(pre, want, i.sentences)
        if want == "layer0" and i.derived_from:
            p.append(f"{pre}: a layer0 item has no derived_from")
        for dname in i.derived_from:
            if dname not in names:
                p.append(f"{pre}: derived_from names unknown {dname!r}")
            if dname == i.name:
                p.append(f"{pre}: derived_from names itself")
            elif o.item(dname) is not None and o.item(dname).kind == "helper":
                p.append(f"{pre}: derived_from names helper {dname!r} (helpers are functions, not data)")
        if len(set(i.derived_from)) != len(i.derived_from):
            p.append(f"{pre}: derived_from lists a name twice")
        graph[i.name] = list(i.derived_from)
        if i.broken:
            # a stub (failed draft part): structure above stays checked; content checks are skipped
            if i.kind not in BROKEN_KINDS:
                p.append(f"{pre}: only a code or non_code item can be broken, not {i.kind}")
            elif not _is_text(i.broken_reason):
                p.append(f"{pre}: a broken record needs broken_reason (non-empty text)")
            continue
        if i.kind == "db_field":
            t = o.type(i.type or "")
            if t is None:
                p.append(f"{pre}: type {i.type!r} is not a type")
            elif i.path not in [f.path for f in t.fields]:
                p.append(f"{pre}: path {i.path!r} is not a field of {t.name!r}")
        elif i.kind in ("call_arg", "target_id", "log_event"):
            t = o.tool(i.tool or "")
            if t is None:
                p.append(f"{pre}: tool {i.tool!r} is not a tool")
            elif i.kind == "call_arg":
                if i.path not in [a.path for a in t.args]:
                    p.append(f"{pre}: path {i.path!r} is not an arg of {t.name!r}")
            elif i.kind == "target_id":
                if not (t.writes and t.effect == "update" and t.target_arg):
                    p.append(f"{pre}: target_id needs a write tool with effect 'update' and a target_arg")
            elif i.arg is not None and i.arg not in [a.path for a in t.args]:
                p.append(f"{pre}: arg {i.arg!r} is not an arg of {t.name!r}")
        elif i.kind == "code":
            p += _value_type(pre, i.value_type)
            q, used = _check_expr(f"{pre}: expr", i.expr, o)
            p += q
            # derived_from is computed by code (computed_derived_from); a stored list is not compared to the expr
        elif i.kind == "helper":
            if i.derived_from:
                p.append(f"{pre}: a helper is a pure function: no derived_from")
            if not _is_text(i.docstring):
                p.append(f"{pre}: docstring must be a non-empty text")
            p += [f"{pre}: {x}" for x in H.load_problems(i.name, i.params, i.python)]
        elif i.kind == "non_code":
            if not _is_text(i.question):
                p.append(f"{pre}: question must be a non-empty text")
            if not _is_text(i.second):
                p.append(f"{pre}: second (the second wording) must be a non-empty text")
            if i.quote_from not in QUOTE_FROM:
                p.append(f"{pre}: quote_from must be one of {QUOTE_FROM}, not {i.quote_from!r}")
            ka = i.key_args or []
            if len(ka) > MAX_KEY_ARGS:
                p.append(f"{pre}: key_args names at most {MAX_KEY_ARGS} arguments")
            if len(set(ka)) != len(ka):
                p.append(f"{pre}: key_args lists a name twice")
            ka_tools = set()
            for k in ka:
                ki = o.item(k)
                if ki is None or ki.kind not in KEY_ARG_KINDS:
                    p.append(f"{pre}: key_arg {k!r} must be a call_arg or target_id item")
                else:
                    ka_tools.add(ki.tool)
            if len(ka_tools) > 1:
                p.append(f"{pre}: key_args must be arguments of one action, not {sorted(ka_tools)}")
            if i.on_unclear not in ON_UNCLEAR:
                p.append(f"{pre}: on_unclear must be one of {ON_UNCLEAR}, not {i.on_unclear!r}")
            if i.skip is None:
                if i.skip_value is not None:
                    p.append(f"{pre}: skip_value without skip")
            else:
                q, used = _check_expr(f"{pre}: skip", i.skip, o)
                p += q
                if not isinstance(i.skip_value, bool):
                    p.append(f"{pre}: skip needs skip_value true or false")
                if used is not None and not used <= set(i.derived_from):
                    p.append(f"{pre}: derived_from must include the O names the skip uses: "
                             f"{sorted(used - set(i.derived_from))}")
    for t in o.types:
        graph.setdefault(t.name, [])

    # 6. no cycles (subtype_of, derived_from, subtype test references)
    for c in _cycles(graph):
        p.append("cycle: " + " -> ".join(c))
    return p
