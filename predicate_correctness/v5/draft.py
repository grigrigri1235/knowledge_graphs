"""draft: lenient read, shape/field problems, apply to O, render question. Contract: draft B1-B56."""
from __future__ import annotations

import ast
import copy
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping

from v5 import formula, helpers, ontology
from v5.ontology import names as _names

if TYPE_CHECKING:
    from v5.ontology import O
    from v5.splitter import Chunk

TOP_KEYS = ("no_rule_reason", "rules", "code_items", "question_items", "subtypes", "helper_items")
# list name -> (part label, key order, text keys, list-of-text keys, required keys)
_KINDS: dict[str, tuple] = {
    "rules": ("rule", ("id", "action", "condition", "sentences", "description", "exception_of", "exception_subtype"),
              ("id", "action", "condition", "description", "exception_of", "exception_subtype"),
              ("sentences",), ("id", "action", "condition", "sentences")),
    "code_items": ("code_item", ("name", "expr", "value_type", "derived_from", "sentences", "about"),
                   ("name", "expr", "value_type", "about"), ("derived_from", "sentences"),
                   ("name", "expr", "value_type", "derived_from", "sentences")),
    "question_items": ("question_item",
                       ("name", "speaker", "ask", "definitions", "yes_forms", "no", "default", "key_args", "skip",
                        "skip_value", "on_unclear", "second", "sentences", "about"),
                       ("name", "speaker", "ask", "default", "skip", "on_unclear", "second", "about"),
                       ("definitions", "yes_forms", "no", "key_args", "sentences"),
                       ("name", "speaker", "ask", "yes_forms", "no", "default", "sentences")),
    "subtypes": ("subtype", ("name", "parent", "test_expr", "test_item", "sentences", "about"),
                 ("name", "parent", "test_expr", "test_item", "about"), ("sentences",),
                 ("name", "parent", "sentences")),
    "helper_items": ("helper_item", ("name", "params", "docstring", "python", "sentences", "about"),
                     ("name", "docstring", "python", "about"), ("params", "sentences"),
                     ("name", "params", "docstring", "python", "sentences")),
}
_LIST_KEYS = frozenset(k for v in _KINDS.values() for k in v[3])
_STRING_KEYS = frozenset("id action condition name expr value_type speaker ask default second parent docstring python".split())
_NAME_ORDER = ("code_items", "question_items", "helper_items", "subtypes")  # B39 order
_BROKENABLE = ("code_items", "question_items", "subtypes")
SPEAKERS = ("user", "agent", "either")
VALUE_TYPES = ("string", "integer", "number", "boolean", "object", "list", "any")
_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_SENT_RE = re.compile(r"^S[0-9]+$")
_STRUCTURAL = frozenset("name_bad name_tool name_reserved parent_unknown sentences_empty sentence_format "
                        "id_bad id_duplicate global_id_taken".split())


def _text(x: Any) -> bool:
    return isinstance(x, str) and x.strip() != ""


@dataclass(frozen=True)
class Draft:
    chunk_id: str | None
    no_rule_reason: str | None
    rules: list[dict]
    code_items: list[dict]
    question_items: list[dict]
    subtypes: list[dict]
    helper_items: list[dict]

    def to_dict(self) -> dict:
        """JSON form, top keys in the order of B1."""
        d: dict = {"no_rule_reason": self.no_rule_reason}
        for k in TOP_KEYS[1:]:
            d[k] = copy.deepcopy(getattr(self, k))
        if self.chunk_id is not None:
            d["chunk_id"] = self.chunk_id
        return d


@dataclass(frozen=True)
class Rule:
    id: str
    chunk: str
    action: str
    condition: str
    sentences: list[str]
    description: str | None
    exception_of: str | None
    exception_subtype: str | None

    def to_dict(self) -> dict:
        return {"id": self.id, "chunk": self.chunk, "action": self.action, "condition": self.condition,
                "sentences": list(self.sentences), "description": self.description,
                "exception_of": self.exception_of, "exception_subtype": self.exception_subtype}

    @classmethod
    def from_dict(cls, d: dict) -> "Rule":
        return cls(id=d["id"], chunk=d["chunk"], action=d["action"], condition=d["condition"],
                   sentences=list(d["sentences"]), description=d.get("description"),
                   exception_of=d.get("exception_of"), exception_subtype=d.get("exception_subtype"))


@dataclass(frozen=True)
class DraftProblem:
    part: str
    kind: str
    detail: str
    structural: bool


@dataclass(frozen=True)
class DraftWarning:
    chunk: str | None
    part: str
    kind: str
    detail: str

    def to_dict(self) -> dict:
        """{"stage": "stage1", "chunk", "part", "kind", "detail"} (a warnings.jsonl line)."""
        return {"stage": "stage1", "chunk": self.chunk, "part": self.part, "kind": self.kind, "detail": self.detail}


@dataclass(frozen=True)
class Applied:
    o: "O"
    rules: list[Rule]
    warnings: list[DraftWarning]


class DraftError(Exception):
    problems: list[DraftProblem]

    def __init__(self, message: str = "", problems: list[DraftProblem] | None = None) -> None:
        super().__init__(message)
        self.problems = list(problems or [])


class DraftFormatError(DraftError):
    """Bad shape: the whole chunk is lost."""


# ------------------------------------------------------------------ schema, read

def schema() -> dict:
    """The strict structured-output JSON schema of a draft (no chunk_id, every key required)."""
    def prop(kind: str, key: str) -> dict:
        if key in _KINDS[kind][3]:
            return {"type": "array", "items": {"type": "string"}}
        if key == "skip_value":
            return {"type": ["boolean", "null"]}
        if key in _STRING_KEYS:
            return {"type": "string"}
        return {"type": ["string", "null"]}

    props: dict = {"no_rule_reason": {"type": ["string", "null"]}}
    for kind, spec in _KINDS.items():
        keys = spec[1]
        item = {"type": "object", "additionalProperties": False,
                "properties": {k: prop(kind, k) for k in keys}, "required": list(keys)}
        props[kind] = {"type": "array", "items": item}
    return {"type": "object", "additionalProperties": False, "properties": props, "required": list(TOP_KEYS)}


def strip_runner_keys(d: dict) -> dict:
    """Copy of a raw draft with `broken` and `broken_reason` removed from every part."""
    out = copy.deepcopy(d)
    if isinstance(out, dict):
        for k in TOP_KEYS[1:]:
            v = out.get(k)
            if isinstance(v, list):
                for part in v:
                    if isinstance(part, dict):
                        part.pop("broken", None)
                        part.pop("broken_reason", None)
    return out


def from_dict(obj: Any) -> Draft:
    """Lenient read; raises DraftFormatError on a bad shape."""
    def bad(detail: str) -> DraftProblem:
        return DraftProblem("top", "shape", detail, False)

    if not isinstance(obj, dict):
        p = [bad("the draft must be a JSON object")]
        raise DraftFormatError(p[0].detail, p)
    probs: list[DraftProblem] = []
    for k in obj:
        if k not in TOP_KEYS and k != "chunk_id":
            probs.append(bad(f"unknown top key {k!r}"))
    lists: dict[str, list[dict]] = {}
    for k in TOP_KEYS[1:]:
        v = obj.get(k)
        if v is None:
            lists[k] = []
        elif not isinstance(v, list):
            probs.append(bad(f"{k!r} must be a list"))
        else:
            parts = []
            for i, el in enumerate(v):
                if not isinstance(el, dict):
                    probs.append(bad(f"{k}[{i}] must be an object"))
                    continue
                part = copy.deepcopy(el)
                for key in _KINDS[k][1]:
                    if key not in part:
                        part[key] = [] if key in _LIST_KEYS else None
                parts.append(part)
            lists[k] = parts
    if probs:
        raise DraftFormatError("; ".join(p.detail for p in probs), probs)
    return Draft(chunk_id=obj.get("chunk_id"), no_rule_reason=obj.get("no_rule_reason"), **lists)


# ------------------------------------------------------------------ render

def render_question(item: Mapping) -> str:
    """The question text of a question item (B31)."""
    def lst(k: str) -> list:
        v = item.get(k)
        return list(v) if isinstance(v, (list, tuple)) else []

    lines = [str(item.get("ask"))]
    ka = lst("key_args")
    if ka:
        lines.append("The arguments that matter: " + ", ".join(str(x) for x in ka) + ".")
    lines += [str(x) for x in lst("definitions")]
    lines.append("Yes, in any words: " + "; ".join(str(x) for x in lst("yes_forms")) + ".")
    lines.append("No: " + "; ".join(str(x) for x in lst("no")) + ".")
    lines.append("Default: " + str(item.get("default")))
    return "\n".join(lines)


# ------------------------------------------------------------------ helpers

def _is_broken(kind: str, part: Any) -> bool:
    return (kind in _BROKENABLE and isinstance(part, dict) and part.get("broken") is True
            and _text(part.get("broken_reason")))


def _pid(kind: str, i: int, part: Any) -> str:
    key = "id" if kind == "rules" else "name"
    v = part.get(key) if isinstance(part, dict) else None
    if isinstance(v, str) and v:
        return f"{_KINDS[kind][0]}:{v}"
    return f"{kind}[{i}]"


def _norm_ws(s: str) -> str:
    return " ".join(s.lower().split())


# ------------------------------------------------------------------ validate

def record_free(o, action) -> bool:
    """True when `action` is a tool of O with no argument that has `refers_to` (B21, ar_rulings_part4 R2)."""
    t = o.tool(action) if isinstance(action, str) else None
    return t is not None and not any(getattr(a, "refers_to", None) for a in t.args)


def validate_draft(obj: Any, o: "O", chunk: "Chunk | None", rules: list[Rule] | None) -> list[DraftProblem]:
    """Field problems of a raw draft: draft-format rules 1-6 and 8 only [S30]; [] when fine; never raises; rules=None skips cross-chunk checks."""
    try:
        from_dict(obj)
    except DraftFormatError as e:
        return list(e.problems)
    probs = _shape_problems(obj)
    if probs:
        return probs
    return _field_problems(obj, o, chunk, rules)


def _shape_problems(obj: dict) -> list[DraftProblem]:
    probs: list[DraftProblem] = []
    rr = obj.get("no_rule_reason")
    if rr is not None and not isinstance(rr, str):
        probs.append(DraftProblem("top", "shape", "no_rule_reason must be text or null", False))
    for kind in TOP_KEYS[1:]:
        for i, part in enumerate(obj.get(kind) or []):
            pid = _pid(kind, i, part)
            for k in _KINDS[kind][2]:
                v = part.get(k)
                if v is not None and not isinstance(v, str):
                    probs.append(DraftProblem(pid, "shape", f"{k} must be text or null", False))
            for k in _KINDS[kind][3]:
                v = part.get(k)
                if v is not None and not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                    probs.append(DraftProblem(pid, "shape", f"{k} must be a list of texts", False))
    return probs


def _field_problems(obj: dict, o: "O", chunk: "Chunk | None", rules: list[Rule] | None) -> list[DraftProblem]:
    out: list[DraftProblem] = []

    def add(part: str, kind: str, detail: str) -> None:
        out.append(DraftProblem(part, kind, detail, kind in _STRUCTURAL))

    parts = {k: list(obj.get(k) or []) for k in TOP_KEYS[1:]}
    cid = obj.get("chunk_id") if _text(obj.get("chunk_id")) else None

    # rule 1: no rule here
    if not parts["rules"] and not _text(obj.get("no_rule_reason")):
        add("top", "no_rule_reason", "no rules and no no_rule_reason")

    d_sub = {p.get("name") for p in parts["subtypes"] if isinstance(p.get("name"), str)}
    d_q = {p.get("name") for p in parts["question_items"] if isinstance(p.get("name"), str)}
    d_helper = {p.get("name") for p in parts["helper_items"] if isinstance(p.get("name"), str)}
    d_code = {p.get("name"): p for p in parts["code_items"] if isinstance(p.get("name"), str)}

    def status(name: str) -> str:
        k = o.kind(name)
        if k is not None:
            if k == "type":
                return "unknown"
            if k == "helper":
                return "not_boolean"
            it = o.item(name)
            if it is not None and it.extra.get("broken") is True:
                return "ok"
            return "ok" if o.value_type(name) == "boolean" else "not_boolean"
        if name in d_sub or name in d_q:
            return "ok"
        if name in d_code:
            p = d_code[name]
            if _is_broken("code_items", p) or p.get("value_type") == "boolean":
                return "ok"
            return "not_boolean"
        if name in d_helper:
            return "not_boolean"
        return "unknown"

    # required keys and sentences
    for kind in TOP_KEYS[1:]:
        for i, p in enumerate(parts[kind]):
            pid = _pid(kind, i, p)
            if not _is_broken(kind, p):
                for k in _KINDS[kind][4]:
                    if p.get(k) is None and not (kind == "question_items" and k == "second"):
                        add(pid, "field_missing", f"missing {k}")
            else:
                for k in (("name", "parent") if kind == "subtypes" else ("name",)):
                    if p.get(k) is None:
                        add(pid, "field_missing", f"missing {k}")
            s = p.get("sentences")
            if isinstance(s, list):
                if not s:
                    add(pid, "sentences_empty", "cites no sentence")
                for sid in s:
                    if not _SENT_RE.match(sid):
                        add(pid, "sentence_format", f"bad sentence id {sid!r}")
                    elif chunk is not None and sid not in chunk.sentence_ids:
                        add(pid, "sentence_unknown", f"{sid} is not a sentence of this chunk")

    # names, in B39 order
    seen: set[str] = set()
    for kind in _NAME_ORDER:
        for i, p in enumerate(parts[kind]):
            name = p.get("name")
            if not isinstance(name, str):
                continue
            pid = _pid(kind, i, p)
            if not _NAME_RE.match(name):
                add(pid, "name_bad", f"bad name {name!r}")
                continue
            if o.tool(name) is not None:
                add(pid, "name_tool", f"{name} is a tool name")
            if name in _names.RESERVED:
                add(pid, "name_reserved", f"{name} is a reserved name")
            if o.kind(name) is not None:
                add(pid, "name_in_o", f"{name} is already in O")
            if name in seen:
                add(pid, "name_duplicate", f"{name} is given twice in this draft")
            seen.add(name)

    # rules
    global_ids = {r.id for r in rules} if rules is not None else None
    earlier: dict[str, dict] = {}
    for i, r in enumerate(parts["rules"]):
        pid = _pid("rules", i, r)
        rid = r.get("id")
        if isinstance(rid, str):
            if not _ID_RE.match(rid):
                add(pid, "id_bad", f"bad rule id {rid!r}")
            elif rid in earlier:
                add(pid, "id_duplicate", f"rule id {rid} is used twice")
            elif cid is not None and global_ids is not None and f"{cid}.{rid}" in global_ids:
                add(pid, "global_id_taken", f"{cid}.{rid} is already a rule id")
        action = r.get("action")
        if isinstance(action, str) and o.tool(action) is None:
            add(pid, "action_unknown", f"{action!r} is not a tool of O")
        cond = r.get("condition")
        if isinstance(cond, str):
            try:
                tree = formula.parse_condition(cond)
            except formula.FormulaSyntaxError as e:
                add(pid, "condition_parse", str(e) or "the condition does not parse")
            else:
                for a in dict.fromkeys(formula.atoms(tree)):
                    if a != a.lower():
                        add(pid, "atom_case", f"atom {a} is not lower case")
                        continue
                    st = status(a)
                    if st == "unknown":
                        add(pid, "atom_unknown", f"{a} is not an item or subtype")
                    elif st == "not_boolean":
                        add(pid, "atom_not_boolean", f"{a} is not boolean")
        eo, es = r.get("exception_of"), r.get("exception_subtype")
        if eo is None and es is not None:
            add(pid, "exception_pair", "exception_of and exception_subtype must be set together")
        elif eo is not None and es is None and not record_free(o, action):
            add(pid, "exception_pair", "exception_subtype may be null only for an action that names no record")
        if eo is not None:
            found: bool | None = False
            parent_exc = parent_action = None
            if "." in eo:
                if rules is None:
                    found = None  # not checked
                else:
                    hit = next((x for x in rules if x.id == eo), None)
                    if hit is not None:
                        found, parent_exc, parent_action = True, hit.exception_of is not None, hit.action
            elif eo in earlier:
                par = earlier[eo]
                found, parent_exc, parent_action = True, par.get("exception_of") is not None, par.get("action")
            if found is False:
                add(pid, "exception_parent_missing", f"parent rule {eo} not found")
            elif found:
                if parent_exc:
                    add(pid, "exception_parent_is_exception", f"parent rule {eo} is itself an exception")
                if parent_action != action:
                    add(pid, "exception_action_differs", f"parent rule {eo} has another action")
        if es is not None and o.subtype(es) is None and es not in d_sub:
            add(pid, "exception_subtype_missing", f"{es} is not a subtype")
        if isinstance(rid, str):
            earlier.setdefault(rid, r)

    # code items
    for i, p in enumerate(parts["code_items"]):
        vt = p.get("value_type")
        if not _is_broken("code_items", p) and vt is not None and vt not in VALUE_TYPES:
            add(_pid("code_items", i, p), "value_type_bad", f"bad value_type {vt!r}")

    # question items
    for i, p in enumerate(parts["question_items"]):
        if _is_broken("question_items", p):
            continue
        pid = _pid("question_items", i, p)
        sp = p.get("speaker")
        if sp is not None and sp not in SPEAKERS:
            add(pid, "speaker_bad", f"bad speaker {sp!r}")
        ask = p.get("ask")
        if ask is not None and not ask.strip().endswith("?"):
            add(pid, "ask_no_question_mark", "ask does not end in ?")
        for k in ("yes_forms", "no"):
            if p.get(k) == []:
                add(pid, "list_empty", f"{k} is empty")
        d = p.get("default")
        if d is not None and not d.strip():
            add(pid, "default_empty", "default is empty")
        ka = p.get("key_args") or []
        if len(ka) > 2:
            add(pid, "key_args_count", f"{len(ka)} key args, at most 2")
        if len(set(ka)) != len(ka):
            add(pid, "key_args_repeat", "a key arg is repeated")
        tools = set()
        for a in dict.fromkeys(ka):
            it = o.item(a)
            if it is None or it.kind not in ("call_arg", "target_id"):
                add(pid, "key_args_kind", f"{a} is not a call_arg or target_id item of O")
            else:
                tools.add(it.extra.get("tool"))
        if len(tools) > 1:
            add(pid, "key_args_multi_tool", "key args come from more than one tool")
        ou = p.get("on_unclear")
        if ou is not None and ou not in ("block", "allow"):
            add(pid, "on_unclear_bad", f"bad on_unclear {ou!r}")
        skip, sv = p.get("skip"), p.get("skip_value")
        if skip is not None:
            if not isinstance(sv, bool):
                add(pid, "skip_pair", "skip needs a bool skip_value")
        elif sv is not None and not isinstance(sv, bool):
            add(pid, "skip_pair", "skip_value must be a bool or null")
        if not _text(p.get("second")):
            add(pid, "second_empty", "second is missing or empty")

    # subtypes
    for i, p in enumerate(parts["subtypes"]):
        if _is_broken("subtypes", p):
            continue
        pid = _pid("subtypes", i, p)
        set_keys = [k for k in ("test_expr", "test_item") if p.get(k) is not None]
        if not (len(set_keys) == 1 and _text(p.get(set_keys[0]))):
            add(pid, "test_count", "exactly one of test_expr and test_item is needed")
        par = p.get("parent")
        if par is not None and o.type(par) is None and o.subtype(par) is None and par not in d_sub:
            add(pid, "parent_unknown", f"parent {par!r} is not a type or subtype")

    # helpers
    for i, p in enumerate(parts["helper_items"]):
        pid = _pid("helper_items", i, p)
        doc = p.get("docstring")
        if doc is not None and not doc.strip():
            add(pid, "docstring_empty", "docstring is empty")
        py, name, params = p.get("python"), p.get("name"), p.get("params")
        if isinstance(py, str) and isinstance(name, str) and isinstance(params, list):
            for msg in helpers.check_helper(py, name, list(params)):
                add(pid, "helper_static", str(msg))
    return out


# ------------------------------------------------------------------ normalize

def normalize_draft(draft: Draft, o: "O", rules: list[Rule] | None, chunk_id: str | None = None) -> tuple[Draft, list[DraftWarning]]:
    """The logged fix-ups of B38-B45. Never raises."""
    cid = chunk_id if chunk_id is not None else draft.chunk_id
    d = draft.to_dict()
    lists = {k: d[k] for k in TOP_KEYS[1:]}
    warns: list[DraftWarning] = []

    def warn(kind: str, i: int, wkind: str, detail: str) -> None:
        warns.append(DraftWarning(cid, _pid(kind, i, lists[kind][i]), wkind, detail))

    if lists["rules"] and _text(d.get("no_rule_reason")):
        warns.append(DraftWarning(cid, "top", "reason_with_rules", "no_rule_reason is set although there are rules"))

    # B38: names already in O
    for kind in _NAME_ORDER:
        keep = []
        for i, p in enumerate(lists[kind]):
            n = p.get("name")
            if isinstance(n, str) and o.kind(n) is not None:
                warn(kind, i, "name_in_o", f"{n} is already in O; the draft copy is dropped")
            else:
                keep.append(p)
        lists[kind] = keep
    # B39: duplicates, first kept
    seen: set[str] = set()
    for kind in _NAME_ORDER:
        keep = []
        for i, p in enumerate(lists[kind]):
            n = p.get("name")
            if isinstance(n, str) and n:
                if n in seen:
                    warn(kind, i, "name_duplicate", f"{n} is given twice; the first copy is kept")
                    continue
                seen.add(n)
            keep.append(p)
        lists[kind] = keep
    # B40, B41
    for i, p in enumerate(lists["question_items"]):
        if _is_broken("question_items", p):
            continue
        sp = p.get("speaker")
        if sp not in SPEAKERS:
            p["speaker"] = "user"
            warn("question_items", i, "bad_speaker", f"speaker {sp!r} replaced by 'user'")
    for i, p in enumerate(lists["question_items"]):
        if _is_broken("question_items", p):
            continue
        ou = p.get("on_unclear")
        if ou is None:
            p["on_unclear"] = "block"
        elif ou not in ("block", "allow"):
            p["on_unclear"] = "block"
            warn("question_items", i, "bad_on_unclear", f"on_unclear {ou!r} replaced by 'block'")
    # B43b [AR-P4-R8]: a bare key_args name resolves through the action of a rule that uses the question
    for i, p in enumerate(lists["question_items"]):
        ka = p.get("key_args")
        qn = p.get("name")
        if _is_broken("question_items", p) or not isinstance(ka, list) or not isinstance(qn, str):
            continue
        actions: list[str] | None = None
        for j, a in enumerate(ka):
            if not isinstance(a, str):
                continue
            it = o.item(a)
            if it is not None and it.kind in ("call_arg", "target_id"):
                continue
            if actions is None:
                actions = []
                for r in lists["rules"]:
                    cond, act = r.get("condition"), r.get("action")
                    if not isinstance(cond, str) or not isinstance(act, str):
                        continue
                    try:
                        tree = formula.parse_expr(cond)
                    except Exception:
                        continue
                    if any(isinstance(n, ast.Name) and n.id == qn for n in ast.walk(tree)):
                        actions.append(act)
            hits = [x for x in o.items if x.kind == "call_arg" and getattr(x, "tool", None) in actions
                    and getattr(x, "path", None) == a]
            if len(hits) == 1:
                if ka is p.get("key_args"):
                    p["key_args"] = ka = list(ka)
                ka[j] = hits[0].name
                warn("question_items", i, "key_arg_resolved", f"{a} -> {hits[0].name}")
    # B42
    todo = [(i, p) for i, p in enumerate(lists["code_items"])
            if not _is_broken("code_items", p) and isinstance(p.get("expr"), str)]
    if todo:
        try:
            cur = Draft(None, d.get("no_rule_reason"), lists["rules"], lists["code_items"], lists["question_items"],
                        lists["subtypes"], lists["helper_items"])
            grown = merge(cur, o, list(rules or []), cid or "C0").o
        except ontology.OntologyFormatError:
            grown = None
        if grown is not None:
            scope = formula.Scope.from_o(grown)
            for i, p in todo:
                try:
                    used = list(formula.names_used(p["expr"], scope))
                except formula.FormulaSyntaxError:
                    continue
                old = p.get("derived_from")
                old_l = old if isinstance(old, list) else []
                if (set(x for x in old_l if isinstance(x, str)) != set(used)
                        or any(not isinstance(x, str) for x in old_l)):
                    warn("code_items", i, "derived_from_replaced", f"derived_from {old!r} replaced by {used!r}")
                p["derived_from"] = used
    # B43
    for i, p in enumerate(lists["question_items"]):
        sec = p.get("second")
        if _is_broken("question_items", p) or not _text(sec) or not _text(p.get("ask")):
            continue
        r = render_question(p)
        if _norm_ws(sec) == _norm_ws(r) or len(sec) >= len(r):
            warn("question_items", i, "second_wording", "second is not shorter than the question")
    return Draft(draft.chunk_id, d.get("no_rule_reason"), **lists), warns


# ------------------------------------------------------------------ merge

def _lst(x: Any) -> list | None:
    return list(x) if isinstance(x, list) else None


def _str_or_none(v: Any) -> Any:
    return v if isinstance(v, str) else None


def merge(draft: Draft, o: "O", rules: list[Rule], chunk_id: str) -> Applied:
    """[S30] No checks. Grown copy of O and the rule list; writes the O stub record for a part with broken/broken_reason."""
    d = draft.to_dict()
    new_rules = list(rules)
    for r in d["rules"]:
        eo = r.get("exception_of")
        if isinstance(eo, str) and "." not in eo:
            eo = f"{chunk_id}.{eo}"
        new_rules.append(Rule(id=f"{chunk_id}.{r.get('id')}", chunk=chunk_id, action=r.get("action"),
                              condition=r.get("condition"), sentences=_lst(r.get("sentences")) or [],
                              description=r.get("description"), exception_of=eo,
                              exception_subtype=r.get("exception_subtype")))
    od = copy.deepcopy(o.to_dict())
    n0 = len(od["items"])
    q_slots: list[tuple[int, dict]] = []

    def base(p: dict, kind: str, broken: bool) -> dict:
        rec = {"name": p.get("name"), "kind": kind, "provenance": "added",
               "sentences": _lst(p.get("sentences")) or []}
        if p.get("about") is not None and (not broken or _text(p.get("about"))):
            rec["about"] = p["about"]
        if broken:
            rec["broken"] = True
            rec["broken_reason"] = p.get("broken_reason")
        return rec

    for p in d["code_items"]:
        rec = base(p, "code", _is_broken("code_items", p))
        rec["derived_from"] = [x for x in (_lst(p.get("derived_from")) or []) if isinstance(x, str)]
        rec["expr"], rec["value_type"] = _str_or_none(p.get("expr")), _str_or_none(p.get("value_type"))
        od["items"].append(rec)
    for p in d["question_items"]:
        br = _is_broken("question_items", p)
        rec = base(p, "non_code", br)
        rec["derived_from"] = []
        renderable = (_text(p.get("ask")) and p.get("yes_forms") and p.get("no") and isinstance(p.get("default"), str))
        rec["question"] = render_question(p) if (renderable or not br) else None
        rec["second"] = _str_or_none(p.get("second"))
        rec["quote_from"] = _str_or_none(p.get("speaker")) if br else p.get("speaker")
        rec["key_args"] = _lst(p.get("key_args"))
        rec["skip"] = _str_or_none(p.get("skip")) if br else p.get("skip")
        sv = p.get("skip_value")
        rec["skip_value"] = sv if (isinstance(sv, bool) or not br) else None
        rec["on_unclear"] = _str_or_none(p.get("on_unclear")) if br else p.get("on_unclear")
        q_slots.append((len(od["items"]) - n0, p))
        od["items"].append(rec)
    for p in d["helper_items"]:
        rec = base(p, "helper", False)
        rec.pop("broken", None)
        rec.pop("broken_reason", None)
        rec["derived_from"] = []
        rec["params"] = _lst(p.get("params")) or []
        rec["docstring"], rec["python"] = p.get("docstring"), p.get("python")
        od["items"].append(rec)
    for p in d["subtypes"]:
        br = _is_broken("subtypes", p)
        rec = {"name": p.get("name"), "parent": p.get("parent"), "provenance": "added",
               "sentences": _lst(p.get("sentences")) or []}
        if p.get("about") is not None and (not br or _text(p.get("about"))):
            rec["about"] = p["about"]
        if _text(p.get("test_expr")):
            rec["test"] = {"expr": p["test_expr"]}
        elif _text(p.get("test_item")):
            rec["test"] = {"item": p["test_item"]}
        else:
            rec["test"] = None if br else {"expr": ""}
        if br:
            rec["broken"], rec["broken_reason"] = True, p.get("broken_reason")
        od["subtypes"].append(rec)
    grown = ontology.from_dict(od)
    # B48: derived_from of a question = the names its skip uses
    needs = [(slot, p) for slot, p in q_slots if not _is_broken("question_items", p) and _text(p.get("skip"))]
    if needs:
        scope = formula.Scope.from_o(grown)
        for slot, p in needs:
            try:
                used = list(formula.names_used(p["skip"], scope))
            except formula.FormulaSyntaxError:
                used = []
            grown.items[n0 + slot].derived_from = used
    return Applied(grown, new_rules, [])


# ------------------------------------------------------------------ apply

def apply_draft(draft: Draft, o: "O", rules: list[Rule], chunk_id: str) -> Applied:
    """[S30] normalize, validate, merge, ontology.validate; a new problem -> DraftError. Inputs are left unchanged. [A2-X7]"""
    if not _text(chunk_id):
        raise DraftError("chunk_id is missing", [DraftProblem("top", "chunk_id_missing", "chunk_id is missing", False)])
    nd, warns = normalize_draft(draft, o, rules, chunk_id)
    raw = nd.to_dict()
    raw["chunk_id"] = chunk_id
    probs = [p for p in validate_draft(raw, o, None, rules) if not (p.part == "top" and p.kind == "no_rule_reason")]
    if probs:
        raise DraftError("; ".join(f"{p.part}: {p.kind}" for p in probs), probs)
    try:
        applied = merge(nd, o, rules, chunk_id)
    except ontology.OntologyFormatError as e:
        raise DraftError(str(e), [DraftProblem("top", "o_format", str(e), False)]) from e
    base = set(ontology.validate(o, content_check=formula.content_problems))
    new = [p for p in ontology.validate(applied.o, content_check=formula.content_problems) if p not in base]
    if new:
        by_name: dict[str, str] = {}
        for kind in _NAME_ORDER:
            for p in getattr(nd, kind):
                if isinstance(p.get("name"), str):
                    by_name.setdefault(p["name"], f"{_KINDS[kind][0]}:{p['name']}")
        conv = [DraftProblem(by_name.get(p.record or "", "top"), p.code,
                              p.text if p.record in by_name else f"{p.record}.{p.field}: {p.text}", False) for p in new]
        raise DraftError("; ".join(f"{p.part}: {p.kind}" for p in conv), conv)
    return Applied(applied.o, applied.rules, warns)
