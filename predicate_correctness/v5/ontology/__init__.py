"""O: the type tree of one domain. Contract: ontology.md."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from v5.ontology import names


class OntologyFormatError(Exception):
    problems: list[str]  # shape problems, one line each

    def __init__(self, problems):
        if isinstance(problems, str):
            problems = [problems]
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


@dataclass(frozen=True)
class OProblem:
    record: str | None
    field: str | None
    code: str
    text: str

    def __str__(self) -> str:
        where = ".".join(x for x in (self.record, self.field) if x is not None)
        return f"{where}: {self.text}" if where else self.text


@dataclass
class Arg:
    path: str
    value_type: str
    owner: bool = False
    enum: list | None = None
    refers_to: str | None = None


@dataclass
class Field:
    path: str
    value_type: str
    enum: list | None = None


@dataclass
class Type:
    name: str
    id_field: str
    fields: list[Field]
    foreign_keys: dict[str, str]
    nested_in: dict | None = None
    about: str | None = None
    original: str | None = None


@dataclass
class Subtype:
    name: str
    parent: str
    test: dict
    provenance: str
    sentences: list[str]
    broken: bool = False
    broken_reason: str | None = None
    about: str | None = None


@dataclass
class Tool:
    name: str
    writes: bool
    kind: str
    args: list[Arg]
    original: str | None = None
    effect: str | None = None
    target_type: str | None = None
    target_arg: str | None = None
    target_source: str | None = None
    about: str | None = None


@dataclass
class Item:
    name: str
    kind: str
    provenance: str
    sentences: list[str]
    derived_from: list[str]
    about: str | None = None
    # kind-specific keys (db_field, call_arg, target_id, log_event, code, non_code, helper)
    extra: dict[str, Any] = field(default_factory=dict)

    def __getattr__(self, key: str):
        if key.startswith("__") or key == "extra":
            raise AttributeError(key)
        ex = self.__dict__.get("extra", {})
        if key in ex:
            return ex[key]
        raise AttributeError(key)

    def __setattr__(self, key: str, value) -> None:
        if key in _ITEM_FIELDS or key not in _ALL_KIND_KEYS:
            object.__setattr__(self, key, value)
        else:
            self.__dict__.setdefault("extra", {})[key] = value


# ---------------------------------------------------------------- key tables

TOP_KEYS = ["schema_version", "domain", "about", "types", "subtypes", "tools", "items"]
VALUE_TYPES = ("string", "integer", "number", "boolean", "object", "list", "any")
ITEM_COMMON = ["name", "kind", "provenance", "sentences", "derived_from", "about"]
KIND_KEYS: dict[str, list[str]] = {
    "db_field": ["type", "path"],
    "call_arg": ["tool", "path"],
    "target_id": ["tool"],
    "log_event": ["tool", "arg", "ok"],
    "code": ["expr", "value_type", "broken", "broken_reason"],
    "non_code": ["question", "second", "quote_from", "key_args", "skip", "skip_value",
                 "on_unclear", "broken", "broken_reason"],
    "helper": ["params", "docstring", "python"],
}
_ITEM_FIELDS = frozenset(["name", "kind", "provenance", "sentences", "derived_from", "about", "extra"])
_ALL_KIND_KEYS = frozenset(k for ks in KIND_KEYS.values() for k in ks) - _ITEM_FIELDS
# keys that may be absent when the record is not broken
KIND_OPTIONAL = {"skip", "skip_value", "on_unclear", "broken", "broken_reason"}
KIND_DEFAULTS = {"broken": False, "broken_reason": None, "on_unclear": "block"}
_BROKEN_KEYS = ("broken", "broken_reason")
_PATH_RE = re.compile(r"^[^.\[\]\s]+(\[\])?(\.[^.\[\]\s]+(\[\])?)*$")
_SENT_RE = re.compile(r"^S\d+$")


def _valid_path(p) -> bool:
    return isinstance(p, str) and bool(_PATH_RE.match(p))


@dataclass
class O:
    schema_version: int
    domain: str
    about: str | None
    types: list[Type]
    subtypes: list[Subtype]
    tools: list[Tool]
    items: list[Item]

    def tool(self, name: str) -> Tool | None:
        """By safe name."""
        return next((t for t in self.tools if t.name == name), None)

    def tool_by_real(self, real: str) -> Tool | None:
        """By `original`, else `name`."""
        for t in self.tools:
            if t.original == real:
                return t
        for t in self.tools:
            if t.original is None and t.name == real:
                return t
        return None

    def item(self, name: str) -> Item | None:
        return next((i for i in self.items if i.name == name), None)

    def type(self, name: str) -> Type | None:
        return next((t for t in self.types if t.name == name), None)

    def subtype(self, name: str) -> Subtype | None:
        return next((s for s in self.subtypes if s.name == name), None)

    def kind(self, name: str) -> str | None:
        """'type'|'subtype'|'db_field'|'call_arg'|'target_id'|'log_event'|'code'|'non_code'|'helper'|None; tools are not in the namespace."""
        if self.type(name) is not None:
            return "type"
        if self.subtype(name) is not None:
            return "subtype"
        it = self.item(name)
        return it.kind if it is not None else None

    def edges(self) -> list[tuple[str, str, str]]:
        """(edge kind, from, to)."""
        out: list[tuple[str, str, str]] = []
        for s in self.subtypes:
            out.append(("subtype_of", s.name, s.parent))
            if isinstance(s.test, dict) and isinstance(s.test.get("item"), str):
                out.append(("subtype_test", s.name, s.test["item"]))
        for it in self.items:
            for d in it.derived_from or []:
                out.append(("derived_from", it.name, d))
        return out

    def value_type(self, name: str) -> str | None:
        """None for a helper or unknown name."""
        if self.subtype(name) is not None:
            return "boolean"
        it = self.item(name)
        if it is None:
            return None
        k = it.kind
        if k in ("log_event", "non_code"):
            return "boolean"
        if k == "code":
            return it.extra.get("value_type")
        if k == "db_field":
            t = self.type(it.extra.get("type"))
            if t is not None:
                for f in t.fields:
                    if f.path == it.extra.get("path"):
                        return f.value_type
            return None
        if k == "call_arg":
            tl = self.tool(it.extra.get("tool"))
            if tl is not None:
                for a in tl.args:
                    if a.path == it.extra.get("path"):
                        return a.value_type
            return None
        if k == "target_id":
            tl = self.tool(it.extra.get("tool"))
            if tl is not None:
                for a in tl.args:
                    if a.path == tl.target_arg:
                        return a.value_type
            return None
        return None

    def actions(self) -> list[Tool]:
        """Every tool, read and write, plus respond."""
        return list(self.tools)

    def unknown_effect_tools(self) -> list[str]:
        """Real names of write tools with effect null, in `tools` order."""
        return [t.original if t.original is not None else t.name
                for t in self.tools if t.kind == "write" and t.effect is None]

    def to_dict(self) -> dict:
        """Fixed key order, nulls kept for kind keys."""
        return {
            "schema_version": self.schema_version,
            "domain": self.domain,
            "about": self.about,
            "types": [_type_dict(t) for t in self.types],
            "subtypes": [_subtype_dict(s) for s in self.subtypes],
            "tools": [_tool_dict(t) for t in self.tools],
            "items": [_item_dict(i) for i in self.items],
        }


def _type_dict(t: Type) -> dict:
    d: dict = {"name": t.name, "id_field": t.id_field,
               "fields": [_field_dict(f) for f in t.fields],
               "foreign_keys": dict(t.foreign_keys)}
    if t.nested_in is not None:
        d["nested_in"] = {"type": t.nested_in.get("type"), "path": t.nested_in.get("path")}
    if t.about is not None:
        d["about"] = t.about
    if t.original is not None:
        d["original"] = t.original
    return d


def _field_dict(f: Field) -> dict:
    d = {"path": f.path, "value_type": f.value_type}
    if f.enum is not None:
        d["enum"] = list(f.enum)
    return d


def _arg_dict(a: Arg) -> dict:
    d: dict = {"path": a.path, "value_type": a.value_type}
    if a.enum is not None:
        d["enum"] = list(a.enum)
    if a.refers_to is not None:
        d["refers_to"] = a.refers_to
    d["owner"] = a.owner
    return d


def _tool_dict(t: Tool) -> dict:
    d: dict = {"name": t.name, "writes": t.writes, "kind": t.kind}
    if t.original is not None:
        d["original"] = t.original
    d["args"] = [_arg_dict(a) for a in t.args]
    if t.kind == "write":
        d["effect"] = t.effect
        d["target_type"] = t.target_type
        d["target_arg"] = t.target_arg
        d["target_source"] = t.target_source
    if t.about is not None:
        d["about"] = t.about
    return d


def _subtype_dict(s: Subtype) -> dict:
    d: dict = {"name": s.name, "parent": s.parent, "test": s.test,
               "provenance": s.provenance, "sentences": list(s.sentences)}
    if s.about is not None:
        d["about"] = s.about
    d["broken"] = s.broken
    d["broken_reason"] = s.broken_reason
    return d


def _item_dict(i: Item) -> dict:
    d: dict = {"name": i.name, "kind": i.kind, "provenance": i.provenance,
               "sentences": list(i.sentences), "derived_from": list(i.derived_from)}
    if i.about is not None:
        d["about"] = i.about
    for k in KIND_KEYS.get(i.kind, []):
        if k in _BROKEN_KEYS and i.kind not in ("code", "non_code"):
            continue
        v = i.extra.get(k, KIND_DEFAULTS.get(k))
        if k == "on_unclear" and v is None:
            v = "block"
        d[k] = v
    for k in _BROKEN_KEYS:
        if k in i.extra and k not in d:
            d[k] = i.extra[k]
    return d


# ---------------------------------------------------------------- from_dict

def _is_text(x) -> bool:
    return isinstance(x, str)


def _is_list(x) -> bool:
    return isinstance(x, list)


def _check_keys(obj, path: str, allowed, required, probs: list[str]) -> bool:
    if not isinstance(obj, dict):
        probs.append(f"{path}: must be an object")
        return False
    for k in obj:
        if k not in allowed:
            probs.append(f"{path}: unknown key '{k}'")
    for k in required:
        if k not in obj:
            probs.append(f"{path}: missing key '{k}'")
    return True


def _expect(obj: dict, key: str, path: str, pred, what: str, probs: list[str], *, nullable=False) -> None:
    if key not in obj:
        return
    v = obj[key]
    if v is None and nullable:
        return
    if not pred(v):
        probs.append(f"{path}.{key}: must be {what}")


def from_dict(d: dict) -> O:
    """Strict shape; raises OntologyFormatError."""
    probs: list[str] = []
    if not isinstance(d, dict):
        raise OntologyFormatError(["top level: must be an object"])
    _check_keys(d, "top level", TOP_KEYS, ["schema_version", "domain", "types", "subtypes", "tools", "items"], probs)
    sv = d.get("schema_version")
    if "schema_version" in d and (type(sv) is not int or sv != 1):
        probs.append("schema_version: must be the integer 1")
    _expect(d, "domain", "top level", _is_text, "text", probs)
    _expect(d, "about", "top level", _is_text, "text or null", probs, nullable=True)
    for k in ("types", "subtypes", "tools", "items"):
        _expect(d, k, "top level", _is_list, "a list", probs)

    types: list[Type] = []
    for i, t in enumerate(d.get("types") if _is_list(d.get("types")) else []):
        p = f"types[{i}]"
        if not _check_keys(t, p, ["name", "id_field", "fields", "foreign_keys", "nested_in", "about", "original"],
                           ["name", "id_field", "fields", "foreign_keys"], probs):
            continue
        for k in ("name", "id_field"):
            _expect(t, k, p, _is_text, "text", probs)
        _expect(t, "about", p, _is_text, "text or null", probs, nullable=True)
        _expect(t, "original", p, _is_text, "text or null", probs, nullable=True)
        _expect(t, "foreign_keys", p, lambda x: isinstance(x, dict), "an object", probs)
        _expect(t, "fields", p, _is_list, "a list", probs)
        _expect(t, "nested_in", p, lambda x: isinstance(x, dict), "an object or null", probs, nullable=True)
        if isinstance(t.get("foreign_keys"), dict):
            for fk, fv in t["foreign_keys"].items():
                if not _is_text(fv):
                    probs.append(f"{p}.foreign_keys.{fk}: must be text")
        if isinstance(t.get("nested_in"), dict):
            _check_keys(t["nested_in"], p + ".nested_in", ["type", "path"], ["type", "path"], probs)
            for nk in ("type", "path"):
                if nk in t["nested_in"] and not _is_text(t["nested_in"][nk]):
                    probs.append(f"{p}.nested_in.{nk}: must be text")
        fields = []
        for j, f in enumerate(t.get("fields") if _is_list(t.get("fields")) else []):
            fp = f"{p}.fields[{j}]"
            if _check_keys(f, fp, ["path", "value_type", "enum"], ["path", "value_type"], probs):
                _expect(f, "path", fp, _is_text, "text", probs)
                _expect(f, "value_type", fp, _is_text, "text", probs)
                _expect(f, "enum", fp, _is_list, "a list", probs, nullable=True)
                fields.append(Field(f.get("path"), f.get("value_type"), f.get("enum")))
        if not any(pr.startswith(p) for pr in probs):
            types.append(Type(t["name"], t["id_field"], fields, dict(t["foreign_keys"]),
                              dict(t["nested_in"]) if t.get("nested_in") is not None else None,
                              t.get("about"), t.get("original")))

    subtypes: list[Subtype] = []
    for i, s in enumerate(d.get("subtypes") if _is_list(d.get("subtypes")) else []):
        p = f"subtypes[{i}]"
        broken = isinstance(s, dict) and s.get("broken") is True
        req = ["name", "parent", "provenance", "sentences"] + ([] if broken else ["test"])
        if not _check_keys(s, p, ["name", "parent", "test", "provenance", "sentences", "about", "broken", "broken_reason"], req, probs):
            continue
        for k in ("name", "parent", "provenance"):
            _expect(s, k, p, _is_text, "text", probs)
        _expect(s, "sentences", p, _is_list, "a list", probs)
        _expect(s, "test", p, lambda x: isinstance(x, dict), "an object", probs, nullable=broken)
        _expect(s, "about", p, _is_text, "text or null", probs, nullable=True)
        if isinstance(s.get("test"), dict):
            tt = s["test"]
            if _check_keys(tt, p + ".test", ["expr", "item"], [], probs):
                for k in ("expr", "item"):
                    if k in tt and not _is_text(tt[k]):
                        probs.append(f"{p}.test.{k}: must be text")
        _expect(s, "broken", p, lambda x: isinstance(x, bool), "true or false", probs)
        _expect(s, "broken_reason", p, _is_text, "text or null", probs, nullable=True)
        if not any(pr.startswith(p) for pr in probs):
            subtypes.append(Subtype(s["name"], s["parent"], s.get("test"), s["provenance"], list(s["sentences"]),
                                    s.get("broken", False), s.get("broken_reason"), s.get("about")))

    tools: list[Tool] = []
    for i, t in enumerate(d.get("tools") if _is_list(d.get("tools")) else []):
        p = f"tools[{i}]"
        if not _check_keys(t, p, ["name", "writes", "kind", "original", "args", "effect", "target_type",
                                  "target_arg", "target_source", "about"], ["name", "writes", "args"], probs):
            continue
        _expect(t, "name", p, _is_text, "text", probs)
        _expect(t, "writes", p, lambda x: isinstance(x, bool), "true or false", probs)
        _expect(t, "kind", p, _is_text, "text", probs)
        _expect(t, "args", p, _is_list, "a list", probs)
        for k in ("original", "effect", "target_type", "target_arg", "target_source", "about"):
            _expect(t, k, p, _is_text, "text or null", probs, nullable=True)
        args = []
        for j, a in enumerate(t.get("args") if _is_list(t.get("args")) else []):
            ap = f"{p}.args[{j}]"
            if _check_keys(a, ap, ["path", "value_type", "enum", "refers_to", "owner"], ["path", "value_type"], probs):
                _expect(a, "path", ap, _is_text, "text", probs)
                _expect(a, "value_type", ap, _is_text, "text", probs)
                _expect(a, "enum", ap, _is_list, "a list", probs, nullable=True)
                _expect(a, "refers_to", ap, _is_text, "text or null", probs, nullable=True)
                _expect(a, "owner", ap, lambda x: isinstance(x, bool), "true or false", probs)
                args.append(Arg(a.get("path"), a.get("value_type"), a.get("owner", False),
                                a.get("enum"), a.get("refers_to")))
        if not any(pr.startswith(p) for pr in probs):
            kind = t["kind"] if "kind" in t else ("write" if t["writes"] else "read")
            tools.append(Tool(t["name"], t["writes"], kind, args, t.get("original"), t.get("effect"),
                              t.get("target_type"), t.get("target_arg"), t.get("target_source"), t.get("about")))

    items: list[Item] = []
    for i, it in enumerate(d.get("items") if _is_list(d.get("items")) else []):
        p = f"items[{i}]"
        if not isinstance(it, dict):
            probs.append(f"{p}: must be an object")
            continue
        kind = it.get("kind")
        if "kind" not in it:
            probs.append(f"{p}: missing key 'kind'")
            continue
        if not isinstance(kind, str):
            probs.append(f"{p}.kind: must be text")
            continue
        if kind not in KIND_KEYS:
            probs.append(f"{p}.kind: unknown kind {kind!r}")
            continue
        own = KIND_KEYS[kind]
        broken = it.get("broken") is True and kind in ("code", "non_code")
        req = ["name", "kind", "provenance", "sentences", "derived_from"]
        req += [k for k in own if k not in KIND_OPTIONAL and not (broken and k != "name")]
        if kind == "non_code" and broken:
            req = req[:5]
        allowed = ITEM_COMMON + own + [k for k in _BROKEN_KEYS if k not in own]
        if not _check_keys(it, p, allowed, req, probs):
            continue
        for k in ("name", "provenance"):
            _expect(it, k, p, _is_text, "text", probs)
        for k in ("sentences", "derived_from"):
            _expect(it, k, p, _is_list, "a list", probs)
        _expect(it, "about", p, _is_text, "text or null", probs, nullable=True)
        _expect(it, "broken", p, lambda x: isinstance(x, bool), "true or false", probs)
        _expect(it, "broken_reason", p, _is_text, "text or null", probs, nullable=True)
        if kind == "non_code":
            _expect(it, "key_args", p, _is_list, "a list", probs, nullable=True)
        if kind == "helper":
            _expect(it, "params", p, _is_list, "a list", probs)
        if not any(pr.startswith(p) for pr in probs):
            extra: dict[str, Any] = {}
            for k in own:
                if k in it:
                    extra[k] = it[k]
                elif k in KIND_DEFAULTS and kind in ("code", "non_code"):
                    extra[k] = KIND_DEFAULTS[k]
                elif kind in ("code", "non_code") or k not in KIND_OPTIONAL:
                    extra[k] = None
            if kind == "non_code" and extra.get("on_unclear") is None:
                extra["on_unclear"] = "block"
            for k in _BROKEN_KEYS:
                if k not in own and k in it:
                    extra[k] = it[k]
            items.append(Item(it["name"], kind, it["provenance"], list(it["sentences"]),
                              list(it["derived_from"]), it.get("about"), extra))

    if probs:
        raise OntologyFormatError(probs)
    return O(1, d["domain"], d.get("about"), types, subtypes, tools, items)


def load(path: str | Path) -> O:
    """Read JSON, then from_dict."""
    raw = Path(path).read_bytes()
    try:
        d = json.loads(raw.decode("utf-8"))
    except ValueError as e:  # includes UnicodeDecodeError
        raise OntologyFormatError([f"{path}: not valid JSON ({e})"])
    if not isinstance(d, dict):
        raise OntologyFormatError([f"{path}: top level must be an object"])
    return from_dict(d)


def save(o: O, path: str | Path) -> None:
    """Stable text: indent 2, trailing newline."""
    text = json.dumps(o.to_dict(), indent=2, ensure_ascii=False) + "\n"
    Path(path).write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- validate

def _P(record, fld, code, text) -> OProblem:
    return OProblem(None if record is None else str(record), fld, code, text)


def _is_scalar(x) -> bool:
    return isinstance(x, (str, int, float, bool))


def _check_enum(rec, fld, enum, out, code="type") -> None:
    if enum is None:
        return
    if not isinstance(enum, list) or not enum:
        out.append(_P(rec, fld, code, "enum must be a non-empty list"))
    elif not all(_is_scalar(x) for x in enum):
        out.append(_P(rec, fld, code, "enum holds only text, numbers and booleans"))


def _check_paths(rec, fld_name, paths, out, code) -> None:
    seen = set()
    for p in paths:
        if not _valid_path(p):
            out.append(_P(rec, fld_name, code, f"path {p!r} is not a valid path"))
        elif p in seen:
            out.append(_P(rec, fld_name, code, f"path {p!r} is repeated"))
        seen.add(p) if isinstance(p, str) else None


def _names_checks(o: O, out: list[OProblem]) -> None:
    seen: dict[str, str] = {}
    recs = ([(t.name, "type") for t in o.types] + [(s.name, "subtype") for s in o.subtypes]
            + [(i.name, i.kind) for i in o.items])
    for name, kind in recs:
        if not names.is_name(name):
            why = "is reserved" if isinstance(name, str) and re.match(r"^[a-z][a-z0-9_]*$", name) else \
                "must match ^[a-z][a-z0-9_]*$"
            out.append(_P(name, "name", "name", f"{kind} name {name!r} {why}"))
        if name in seen:
            out.append(_P(name, "name", "namespace",
                          f"name {name!r} is used by a {seen[name]} and a {kind}"))
        else:
            seen[name] = kind
    tseen = set()
    for t in o.tools:
        if not isinstance(t.name, str) or t.name != t.name.lower():
            out.append(_P(t.name, "name", "namespace", f"tool name {t.name!r} must be lower case"))
        if t.name in tseen:
            out.append(_P(t.name, "name", "namespace", f"tool name {t.name!r} is repeated"))
        tseen.add(t.name)
    def _generic(t: Tool) -> bool:
        return t.kind == "respond" and t.original is None

    byreal: dict[str, list[str]] = {}
    for t in o.tools:
        if _generic(t) or not isinstance(t.name, str):
            continue
        byreal.setdefault(t.original if t.original is not None else t.name, []).append(t.name)
    for real, names_ in byreal.items():
        if len(names_) > 1:
            out.append(_P(real, "name", "namespace",
                          f"real name {real!r} used by tools {' and '.join(names_)}"))
    for t in o.tools:
        for u in o.tools:
            if u is t or u.original is None or t.name != u.original or _generic(t):
                continue
            if t.original is None and len(byreal.get(t.name, [])) > 1:
                continue  # already reported as a repeated real name
            out.append(_P(t.name, "name", "namespace",
                          f"tool name {t.name!r} equals the original name of tool {u.name!r}"))


def _types_checks(o: O, out: list[OProblem]) -> None:
    tnames = {t.name for t in o.types}
    for t in o.types:
        paths = []
        for f in t.fields:
            paths.append(f.path)
            if f.value_type not in VALUE_TYPES:
                out.append(_P(t.name, f"fields.{f.path}", "type", f"value_type {f.value_type!r} is not allowed"))
            _check_enum(t.name, f"fields.{f.path}", f.enum, out)
        _check_paths(t.name, "fields", paths, out, "type")
        if t.id_field not in paths:
            out.append(_P(t.name, "id_field", "reference", f"id_field {t.id_field!r} is not a field path"))
        for k, v in t.foreign_keys.items():
            if k not in paths:
                out.append(_P(t.name, "foreign_keys", "reference", f"foreign key {k!r} is not a field path"))
            if v not in tnames:
                out.append(_P(t.name, "foreign_keys", "reference", f"foreign key {k!r} points to unknown type {v!r}"))
        if t.nested_in is not None:
            parent = o.type(t.nested_in.get("type"))
            if parent is None:
                out.append(_P(t.name, "nested_in", "reference", f"nested_in type {t.nested_in.get('type')!r} does not exist"))
            else:
                if parent is t or parent.name == t.name:
                    out.append(_P(t.name, "nested_in", "reference", "nested_in names the type itself"))
                if t.nested_in.get("path") not in [f.path for f in parent.fields]:
                    out.append(_P(t.name, "nested_in", "reference",
                                  f"nested_in path {t.nested_in.get('path')!r} is not a field of {parent.name!r}"))


def _tools_checks(o: O, out: list[OProblem]) -> None:
    tnames = {t.name for t in o.types}
    responds = [t for t in o.tools if t.kind == "respond"]
    if len(responds) > 1:
        out.append(_P(responds[1].name, "kind", "tool", "more than one respond tool"))
    for t in o.tools:
        r = t.name
        if t.kind not in ("read", "write", "respond"):
            out.append(_P(r, "kind", "tool", f"kind {t.kind!r} must be read, write or respond"))
        elif t.writes != (t.kind == "write"):
            out.append(_P(r, "writes", "tool", f"writes is {t.writes} but kind is {t.kind!r}"))
        if t.kind == "respond":
            a = t.args
            if not (len(a) == 1 and a[0].path == "text" and a[0].value_type == "string"):
                out.append(_P(r, "args", "tool", "respond args must be exactly [text: string]"))
        paths = []
        owners = 0
        for a in t.args:
            paths.append(a.path)
            if a.value_type not in VALUE_TYPES:
                out.append(_P(r, f"args.{a.path}", "type", f"value_type {a.value_type!r} is not allowed"))
            _check_enum(r, f"args.{a.path}", a.enum, out)
            if a.refers_to is not None and a.refers_to not in tnames:
                out.append(_P(r, f"args.{a.path}", "tool", f"refers_to {a.refers_to!r} is not a type"))
            if a.owner:
                owners += 1
                if a.refers_to is None:
                    out.append(_P(r, f"args.{a.path}", "tool", "owner is true but refers_to is not set"))
        if owners > 1:
            out.append(_P(r, "args", "tool", "more than one arg has owner true"))
        _check_paths(r, "args", paths, out, "tool")
        if t.kind in ("read", "respond"):
            for k in ("effect", "target_type", "target_arg", "target_source"):
                if getattr(t, k) is not None:
                    out.append(_P(r, k, "tool", f"a {t.kind} tool carries no {k}"))
        elif t.kind == "write":
            vals = [t.effect, t.target_type, t.target_arg, t.target_source]
            if all(v is None for v in vals):
                continue
            if t.effect not in ("create", "update"):
                out.append(_P(r, "effect", "tool", f"effect {t.effect!r} must be create or update"))
                continue
            if t.target_type not in tnames:
                out.append(_P(r, "target_type", "tool", f"target_type {t.target_type!r} is not a type"))
            if t.effect == "create":
                if t.target_arg is not None:
                    out.append(_P(r, "target_arg", "tool", "create has no target_arg"))
                if t.target_source is not None:
                    out.append(_P(r, "target_source", "tool", "create has no target_source"))
            else:
                a = next((x for x in t.args if x.path == t.target_arg), None)
                if a is None:
                    out.append(_P(r, "target_arg", "tool", f"target_arg {t.target_arg!r} is not an arg"))
                elif a.refers_to != t.target_type:
                    out.append(_P(r, "target_arg", "tool", "target_arg does not refer to target_type"))
                if t.target_source not in ("foreign_key", "tagged"):
                    out.append(_P(r, "target_source", "tool", "target_source must be foreign_key or tagged"))


def _broken_checks(rec, obj, kind: str, out: list[OProblem]) -> None:
    b = obj.broken if hasattr(obj, "broken") else obj.extra.get("broken")
    reason = obj.broken_reason if hasattr(obj, "broken_reason") else obj.extra.get("broken_reason")
    if b is True and not (isinstance(reason, str) and reason.strip()):
        out.append(_P(rec, "broken_reason", "broken", "broken record needs a broken_reason"))
    if b is True and kind in ("helper", "layer0"):
        out.append(_P(rec, "broken", "broken", f"a {kind} record cannot be broken"))


def _sent_checks(rec, sentences, out: list[OProblem]) -> None:
    if not isinstance(sentences, list) or not sentences or not any(isinstance(s, str) and _SENT_RE.match(s) for s in sentences):
        out.append(_P(rec, "sentences", "item", "an added record needs at least one sentence id like S3"))


def _subtypes_checks(o: O, out: list[OProblem]) -> None:
    for s in o.subtypes:
        r = s.name
        if s.parent not in {t.name for t in o.types} | {x.name for x in o.subtypes}:
            out.append(_P(r, "parent", "reference", f"parent {s.parent!r} is not a type or subtype"))
        if s.provenance == "added":
            _sent_checks(r, s.sentences, out)
        elif s.provenance == "layer0":
            if s.sentences:
                out.append(_P(r, "sentences", "item", "a layer0 subtype has no sentences"))
        else:
            out.append(_P(r, "provenance", "item", f"provenance {s.provenance!r} must be layer0 or added"))
        _broken_checks(r, s, "subtype", out)
        if s.broken is True:
            continue
        t = s.test
        if not isinstance(t, dict) or (("expr" in t) == ("item" in t)):
            out.append(_P(r, "test", "item", "test needs exactly one of expr or item"))
        elif "item" in t:
            it = o.item(t["item"])
            if it is None or it.kind != "non_code":
                out.append(_P(r, "test", "item", f"test item {t['item']!r} is not a non_code item"))


_L0 = ("db_field", "call_arg", "target_id", "log_event")


def _items_checks(o: O, out: list[OProblem]) -> None:
    ns = {t.name for t in o.types} | {s.name for s in o.subtypes} | {i.name for i in o.items}
    for it in o.items:
        r, k, x = it.name, it.kind, it.extra
        layer0 = k in _L0
        want = "layer0" if layer0 else "added"
        if it.provenance != want:
            out.append(_P(r, "provenance", "item", f"a {k} item has provenance {want!r}, not {it.provenance!r}"))
        if layer0:
            if it.sentences:
                out.append(_P(r, "sentences", "item", "a layer0 item has no sentences"))
            if it.derived_from:
                out.append(_P(r, "derived_from", "item", "a layer0 item has no derived_from"))
        else:
            _sent_checks(r, it.sentences, out)
        if k in ("code", "non_code") or layer0 or k == "helper":
            _broken_checks(r, it, "layer0" if layer0 else ("helper" if k == "helper" else k), out)
        broken = k in ("code", "non_code") and x.get("broken") is True
        # derived_from
        df = it.derived_from
        if k == "helper" and df:
            out.append(_P(r, "derived_from", "item", "a helper has no derived_from"))
        seen = set()
        for n in df:
            if n == r:
                out.append(_P(r, "derived_from", "item", "derived_from names the item itself"))
            elif n in seen:
                out.append(_P(r, "derived_from", "item", f"derived_from repeats {n!r}"))
            elif n not in ns:
                out.append(_P(r, "derived_from", "item", f"derived_from {n!r} does not exist"))
            elif o.kind(n) == "helper":
                out.append(_P(r, "derived_from", "item", f"derived_from names a helper {n!r}"))
            seen.add(n)
        # kind references
        if k == "db_field":
            t = o.type(x.get("type"))
            if t is None:
                out.append(_P(r, "type", "reference", f"type {x.get('type')!r} does not exist"))
            elif x.get("path") not in [f.path for f in t.fields]:
                out.append(_P(r, "path", "reference", f"path {x.get('path')!r} is not a field of {t.name!r}"))
        elif k in ("call_arg", "target_id", "log_event"):
            tl = o.tool(x.get("tool"))
            if tl is None:
                out.append(_P(r, "tool", "reference", f"tool {x.get('tool')!r} does not exist"))
            elif k == "call_arg" and x.get("path") not in [a.path for a in tl.args]:
                out.append(_P(r, "path", "reference", f"path {x.get('path')!r} is not an arg of {tl.name!r}"))
            elif k == "target_id" and not (tl.kind == "write" and tl.effect == "update"):
                out.append(_P(r, "tool", "reference", f"tool {tl.name!r} is not a write tool with effect update"))
            elif k == "log_event":
                if x.get("arg") is not None and x.get("arg") not in [a.path for a in tl.args]:
                    out.append(_P(r, "arg", "reference", f"arg {x.get('arg')!r} is not an arg of {tl.name!r}"))
            if k == "log_event" and x.get("ok") is not None and not isinstance(x.get("ok"), bool):
                out.append(_P(r, "ok", "reference", "ok must be true, false or null"))
        elif k == "code":
            if not broken and x.get("value_type") not in VALUE_TYPES:
                out.append(_P(r, "value_type", "item", f"value_type {x.get('value_type')!r} is not allowed"))
        elif k == "non_code" and not broken:
            _non_code_checks(o, it, out)


def _non_code_checks(o: O, it: Item, out: list[OProblem]) -> None:
    r, x = it.name, it.extra
    for f in ("question", "second"):
        if not (isinstance(x.get(f), str) and x[f].strip()):
            out.append(_P(r, f, "item", f"{f} must be non-empty text"))
    if x.get("quote_from") not in ("user", "agent", "either"):
        out.append(_P(r, "quote_from", "item", "quote_from must be user, agent or either"))
    if x.get("on_unclear") not in ("block", "allow", None):
        out.append(_P(r, "on_unclear", "item", "on_unclear must be block or allow"))
    ka = x.get("key_args") or []
    if not isinstance(ka, list):
        out.append(_P(r, "key_args", "item", "key_args must be a list"))
    else:
        if len(set(map(str, ka))) != len(ka):
            out.append(_P(r, "key_args", "item", "key_args repeats a name"))
        if len(set(map(str, ka))) > 2:
            out.append(_P(r, "key_args", "item", "key_args holds at most 2 names"))
        tools = set()
        for n in ka:
            ki = o.item(n)
            if ki is None or ki.kind not in ("call_arg", "target_id"):
                out.append(_P(r, "key_args", "item", f"key_arg {n!r} is not a call_arg or target_id item"))
            else:
                tools.add(ki.extra.get("tool"))
        if len(tools) > 1:
            out.append(_P(r, "key_args", "item", "key_args must belong to one action"))
    skip, sv = x.get("skip"), x.get("skip_value")
    if skip is not None and not isinstance(sv, bool):
        out.append(_P(r, "skip_value", "item", "skip is set, so skip_value must be true or false"))
    if skip is None and sv is not None and not isinstance(sv, bool):
        out.append(_P(r, "skip_value", "item", "skip_value must be true, false or null"))


def _cycle_checks(o: O, out: list[OProblem]) -> None:
    ns = {t.name for t in o.types} | {s.name for s in o.subtypes} | {i.name for i in o.items}
    g: dict[str, list[str]] = {}
    for _, a, b in o.edges():
        if a in ns and b in ns:
            g.setdefault(a, []).append(b)
    state: dict[str, int] = {}
    reported: set[frozenset] = set()

    def visit(n: str, stack: list[str]) -> None:
        state[n] = 1
        stack.append(n)
        for m in g.get(n, []):
            if state.get(m) == 1:
                cyc = stack[stack.index(m):] + [m]
                key = frozenset(cyc)
                if key not in reported:
                    reported.add(key)
                    out.append(_P(m, "derived_from", "cycle", "reference cycle: " + " -> ".join(cyc)))
            elif m not in state:
                visit(m, stack)
        stack.pop()
        state[n] = 2

    for n in list(g):
        if n not in state:
            visit(n, [])


def validate(o: O, *, content_check: Callable[[O], list[OProblem]] | None) -> list[OProblem]:
    """Meaning problems of one O."""
    out: list[OProblem] = []
    for chk in (_names_checks, _types_checks, _tools_checks, _subtypes_checks, _items_checks, _cycle_checks):
        try:
            chk(o, out)
        except Exception as e:  # hand-built O with wrong types: report, never raise
            out.append(_P(None, None, "shape", f"{chk.__name__.strip('_')} could not run: {type(e).__name__}: {e}"))
    if content_check is not None:
        try:
            out.extend(content_check(o))
        except Exception as e:
            out.append(_P(None, None, "shape", f"content_check could not run: {type(e).__name__}: {e}"))
    return out


def validate_dict(d: dict, *, content_check: Callable[[O], list[OProblem]] | None) -> list[OProblem]:
    """Shape + meaning on parsed JSON; never raises."""
    try:
        o = from_dict(d)
    except OntologyFormatError as e:
        return [OProblem(None, None, "shape", p) for p in e.problems]
    return validate(o, content_check=content_check)


def wording_warnings(o: O) -> list[OProblem]:
    """`second` equal to or not shorter than `question`; field="second"."""
    out: list[OProblem] = []
    for it in o.items:
        if it.kind != "non_code":
            continue
        q, s = it.extra.get("question"), it.extra.get("second")
        if not isinstance(q, str) or not isinstance(s, str):
            continue
        nq, ns_ = " ".join(q.lower().split()), " ".join(s.lower().split())
        if ns_ == nq:
            out.append(_P(it.name, "second", "wording", "second is the same as question"))
        elif len(ns_) >= len(nq):
            out.append(_P(it.name, "second", "wording", "second is not shorter than question"))
    return out
