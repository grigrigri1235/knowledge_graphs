"""The draft: what the Stage 1 LLM returns for ONE policy chunk. Dataclasses, validate_draft(), apply_draft().

Spec (JSON format, example drafts, the meaning of each field): v5_architechture/rule_building/specs/draft_format.md.
JSON Schema for structured output: tracker/extract/draft_schema.json.

    from tracker.extract import draft as D
    d = D.from_dict(json_obj)                          # raises DraftFormatError (.problems) on a bad shape
    problems = D.validate_draft(json_obj_or_draft, o, chunk, rules=None)   # [] when fine; never raises
    o2, rules2 = D.apply_draft(o, rules, d)            # grows O and the rule list; raises DraftError on problems

A draft holds:
  no_rule_reason  one line, set only when the chunk gives no rule (rules == []); additions are still allowed then;
  rules           id (local to the draft), action (any tool of O: read, write or respond), condition (a boolean formula in the rule
                  logic: NOT AND OR, parentheses, TRUE FALSE, over boolean O names), cited sentences, optional
                  exception link (exception_of = parent rule id + exception_subtype);
  code_items      added code items: expr, value_type, derived_from (= the O names the expr uses);
  question_items  added non-code items, in parts (lessons/question_style.md): speaker, ask, definitions, yes_forms,
                  no, default, key_args (0-2 call_arg / target_id items), skip, skip_value, on_unclear, second
                  (required: shorter wording for the retry); quote_from is `speaker` (user / agent / either);
  helper_items    added helpers: name, params, docstring, python (one pure function), sentences; expressions of
                  the same draft may call them;
  subtypes        parent + test (test_expr: code, or test_item: a non-code item).
Every rule and added thing cites sentence ids of this chunk.

A rule compiles to `action IMPLIES (condition)` (v4 / TGR form). Each atom of the condition is one boolean fact.
An exception rule is not a rule of its own: the compiler rewrites its parent to
`parent_cond OR (exception_subtype AND exception_cond)`. A rule with no link stays a plain rule (safe: it blocks).

Standard library only. No LLM call, no network. Generic: no domain names in this file.
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from tracker.extract import ontology as O

SPEAKERS = ("user", "agent", "either")
MAX_KEY_ARGS = 2
KEY_ARG_KINDS = ("call_arg", "target_id")
COND_OPS = ("NOT", "AND", "OR")
COND_CONSTS = ("TRUE", "FALSE")
COND_NOT_ALLOWED = ("IMPLIES", "ALWAYS", "EVENTUALLY", "NEXT", "UNTIL")   # rule logic words a condition may not use
_ATOM = re.compile(r"^[a-z][a-z0-9_]*$")          # the rule logic's predicate names (lower case)
_LOCAL_ID = re.compile(r"^[A-Za-z0-9_-]+$")       # no ".": global id = "<chunk_id>.<local id>"
_PLACEHOLDER = re.compile(r"\{[^{}]*\}")
_TOKEN = re.compile(r"\s*(?:(\()|(\))|([A-Za-z_][A-Za-z0-9_]*)|(\S))")

TOP_KEYS = ("no_rule_reason", "rules", "code_items", "question_items", "subtypes", "helper_items")
TOP_OPTIONAL = ("chunk_id",)
RULE_REQ = ("id", "action", "condition", "sentences")
RULE_OPT = ("description", "exception_of", "exception_subtype")
CODE_REQ = ("name", "expr", "value_type", "derived_from", "sentences")
CODE_OPT = ("about", "broken", "broken_reason")
QUESTION_REQ = ("name", "speaker", "ask", "yes_forms", "no", "default", "second", "sentences")
QUESTION_OPT = ("definitions", "key_args", "skip", "skip_value", "on_unclear", "about", "broken", "broken_reason")
HELPER_REQ = ("name", "params", "docstring", "python", "sentences")
HELPER_OPT = ("about",)
SUBTYPE_REQ = ("name", "parent", "sentences")
SUBTYPE_OPT = ("test_expr", "test_item", "about", "broken", "broken_reason")


class DraftFormatError(ValueError):
    """The JSON does not have the draft's shape. .problems lists every problem found."""

    def __init__(self, problems: List[str]):
        super().__init__("; ".join(problems))
        self.problems = list(problems)


class DraftError(ValueError):
    """apply_draft refused the draft. .problems lists every problem found."""

    def __init__(self, problems: List[str]):
        super().__init__("; ".join(problems))
        self.problems = list(problems)


# ----------------------------------------------------------------------------------------------- dataclasses

@dataclass
class DraftRule:
    id: str                                   # local to the draft; apply_draft makes "<chunk_id>.<id>"
    action: str                               # any tool of O (read, write or respond)
    condition: str                            # NOT AND OR ( ) TRUE FALSE over boolean O names
    sentences: List[str]
    description: Optional[str] = None
    exception_of: Optional[str] = None        # parent rule: a local id earlier in this draft, or a global id
    exception_subtype: Optional[str] = None   # set iff exception_of is set


@dataclass
class CodeItem:
    name: str
    expr: str
    value_type: str
    derived_from: List[str]                   # must equal the O names expr uses
    sentences: List[str]
    about: Optional[str] = None
    broken: bool = False                      # set by the runner: a stub of a failed part (content is not checked)
    broken_reason: Optional[str] = None


@dataclass
class QuestionItem:
    name: str
    speaker: str                              # whose messages the quote must come from: user / agent / either
    ask: str                                  # the one sentence "Does the <speaker> ...?"
    yes_forms: List[str]
    no: List[str]                             # the look-alikes that are no
    default: str                              # what a chat with nothing relevant gets
    second: str                               # shorter second wording for the retry (required)
    sentences: List[str]
    definitions: List[str] = field(default_factory=list)
    key_args: List[str] = field(default_factory=list)   # 0-2 call_arg / target_id item names
    skip: Optional[str] = None
    skip_value: Optional[bool] = None
    on_unclear: str = "block"
    about: Optional[str] = None
    broken: bool = False
    broken_reason: Optional[str] = None


@dataclass
class HelperItem:
    name: str
    params: List[str]
    docstring: str
    python: str                               # source of ONE pure function named `name`, args == params
    sentences: List[str]
    about: Optional[str] = None


@dataclass
class DraftSubtype:
    name: str
    parent: str
    sentences: List[str]
    test_expr: Optional[str] = None
    test_item: Optional[str] = None
    about: Optional[str] = None
    broken: bool = False
    broken_reason: Optional[str] = None


@dataclass
class Draft:
    no_rule_reason: Optional[str] = None
    rules: List[DraftRule] = field(default_factory=list)
    code_items: List[CodeItem] = field(default_factory=list)
    question_items: List[QuestionItem] = field(default_factory=list)
    subtypes: List[DraftSubtype] = field(default_factory=list)
    helper_items: List[HelperItem] = field(default_factory=list)
    chunk_id: Optional[str] = None            # set by the runner (not by the LLM); apply_draft needs it


@dataclass
class Rule:
    """A rule after apply_draft: global id, exception link resolved to a global id."""
    id: str
    action: str
    condition: str
    sentences: List[str]
    chunk_id: str
    description: Optional[str] = None
    exception_of: Optional[str] = None
    exception_subtype: Optional[str] = None

    def logic(self) -> str:
        return f"{self.action} IMPLIES ({self.condition})"


# ----------------------------------------------------------------------------------------------- shape (JSON)

def _is_text(x: Any) -> bool:
    return isinstance(x, str) and x.strip() != ""


def _rec_shape(pre: str, d: Any, req: Sequence[str], opt: Sequence[str], lists: Iterable[str],
               bools: Iterable[str] = ()) -> List[str]:
    if not isinstance(d, dict):
        return [f"{pre}: not an object"]
    p = [f"{pre}: missing key {k!r}" for k in req if k not in d]
    p += [f"{pre}: unknown key {k!r}" for k in d if k not in req and k not in opt]
    lists, bools = set(lists), set(bools)
    for k, v in d.items():
        if k not in req and k not in opt:
            continue
        if k in lists:
            if v is None and k not in req:
                continue
            if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                p.append(f"{pre}: {k!r} must be a list of texts")
        elif k in bools:
            if v is not None and not isinstance(v, bool):
                p.append(f"{pre}: {k!r} must be true, false or null")
        elif v is None:
            if k in req:
                p.append(f"{pre}: {k!r} must be a text, not null")
        elif not isinstance(v, str):
            p.append(f"{pre}: {k!r} must be a text")
    return p


def shape_problems(d: Any) -> List[str]:
    """Shape of parsed JSON. [] when from_dict can build it. Never raises."""
    if not isinstance(d, dict):
        return ["draft: not an object"]
    p = [f"draft: unknown key {k!r}" for k in d if k not in TOP_KEYS and k not in TOP_OPTIONAL]
    for k in ("no_rule_reason", "chunk_id"):
        if d.get(k) is not None and not isinstance(d[k], str):
            p.append(f"draft: {k!r} must be a text or null")
    specs = {"rules": (RULE_REQ, RULE_OPT, ("sentences",), ()),
             "code_items": (CODE_REQ, CODE_OPT, ("sentences", "derived_from"), ("broken",)),
             "question_items": (QUESTION_REQ, QUESTION_OPT,
                                ("sentences", "yes_forms", "no", "definitions", "key_args"), ("skip_value", "broken")),
             "helper_items": (HELPER_REQ, HELPER_OPT, ("sentences", "params"), ()),
             "subtypes": (SUBTYPE_REQ, SUBTYPE_OPT, ("sentences",), ("broken",))}
    for key, (req, opt, lists, bools) in specs.items():
        v = d.get(key)
        if v is None:
            continue
        if not isinstance(v, list):
            p.append(f"draft: {key!r} must be a list")
            continue
        for n, rec in enumerate(v):
            p += _rec_shape(f"{key}[{n}]", rec, req, opt, lists, bools)
    return p


RUNNER_KEYS = ("broken", "broken_reason")


def strip_runner_keys(obj: Any) -> List[str]:
    """Remove `broken` / `broken_reason` from every item and subtype of a parsed model answer, in place. Only the
    runner (prune) may set them: a model that writes them would turn a stub into a drop or skip every content
    check. Returns a note for each part that had one. Call it on the model's object before any check."""
    out: List[str] = []
    if not isinstance(obj, dict):
        return out
    for key in ("code_items", "question_items", "subtypes"):
        for n, rec in enumerate(obj.get(key) or []):
            if isinstance(rec, dict):
                for k in RUNNER_KEYS:
                    if k in rec:
                        rec.pop(k)
                        out.append(f"{key}[{n}]: {k} is set by the runner only; removed from the answer")
    return out


def from_dict(d: Any) -> Draft:
    """Build a Draft from parsed JSON. Raises DraftFormatError on a bad shape. Missing lists = [], missing
    nullable keys = null, on_unclear null = "block"."""
    p = shape_problems(d)
    if p:
        raise DraftFormatError(p)
    return Draft(
        no_rule_reason=d.get("no_rule_reason"),
        chunk_id=d.get("chunk_id"),
        rules=[DraftRule(id=r["id"], action=r["action"], condition=r["condition"], sentences=list(r["sentences"]),
                         description=r.get("description"), exception_of=r.get("exception_of"),
                         exception_subtype=r.get("exception_subtype")) for r in d.get("rules") or []],
        code_items=[CodeItem(name=c["name"], expr=c["expr"], value_type=c["value_type"],
                             derived_from=list(c["derived_from"]), sentences=list(c["sentences"]),
                             about=c.get("about"), broken=bool(c.get("broken")),
                             broken_reason=c.get("broken_reason")) for c in d.get("code_items") or []],
        question_items=[QuestionItem(
            name=q["name"], speaker=q["speaker"], ask=q["ask"], yes_forms=list(q["yes_forms"]), no=list(q["no"]),
            default=q["default"], second=q["second"], sentences=list(q["sentences"]), definitions=list(q.get("definitions") or []),
            key_args=list(q.get("key_args") or []), skip=q.get("skip"), skip_value=q.get("skip_value"),
            on_unclear=q.get("on_unclear") or "block", about=q.get("about"),
            broken=bool(q.get("broken")), broken_reason=q.get("broken_reason"))
            for q in d.get("question_items") or []],
        subtypes=[DraftSubtype(name=s["name"], parent=s["parent"], sentences=list(s["sentences"]),
                               test_expr=s.get("test_expr"), test_item=s.get("test_item"), about=s.get("about"),
                               broken=bool(s.get("broken")), broken_reason=s.get("broken_reason"))
                  for s in d.get("subtypes") or []],
        helper_items=[HelperItem(name=h["name"], params=list(h["params"]), docstring=h["docstring"],
                                 python=h["python"], sentences=list(h["sentences"]), about=h.get("about"))
                      for h in d.get("helper_items") or []])


def to_dict(d: Draft) -> dict:
    """JSON-ready, every key present (the structured-output form). chunk_id only when set."""
    out: Dict[str, Any] = {}
    if d.chunk_id is not None:
        out["chunk_id"] = d.chunk_id
    out["no_rule_reason"] = d.no_rule_reason
    out["rules"] = [{"id": r.id, "action": r.action, "condition": r.condition, "sentences": list(r.sentences),
                     "description": r.description, "exception_of": r.exception_of,
                     "exception_subtype": r.exception_subtype} for r in d.rules]
    out["code_items"] = [{"name": c.name, "expr": c.expr, "value_type": c.value_type,
                          "derived_from": list(c.derived_from), "sentences": list(c.sentences), "about": c.about}
                         for c in d.code_items]
    out["question_items"] = [{"name": q.name, "speaker": q.speaker, "ask": q.ask,
                              "definitions": list(q.definitions), "yes_forms": list(q.yes_forms), "no": list(q.no),
                              "default": q.default, "key_args": list(q.key_args), "skip": q.skip,
                              "skip_value": q.skip_value, "on_unclear": q.on_unclear, "second": q.second,
                              "sentences": list(q.sentences), "about": q.about} for q in d.question_items]
    out["subtypes"] = [{"name": s.name, "parent": s.parent, "test_expr": s.test_expr, "test_item": s.test_item,
                        "sentences": list(s.sentences), "about": s.about} for s in d.subtypes]
    out["helper_items"] = [{"name": h.name, "params": list(h.params), "docstring": h.docstring, "python": h.python,
                            "sentences": list(h.sentences), "about": h.about} for h in d.helper_items]
    for key in ("code_items", "question_items", "subtypes"):      # only a stub carries the broken keys
        for rec, src in zip(out[key], getattr(d, key)):
            if src.broken:
                rec["broken"], rec["broken_reason"] = True, src.broken_reason
    return out


def rule_to_dict(r: Rule) -> dict:
    return {"id": r.id, "action": r.action, "condition": r.condition, "sentences": list(r.sentences),
            "chunk_id": r.chunk_id, "description": r.description, "exception_of": r.exception_of,
            "exception_subtype": r.exception_subtype}


def rule_from_dict(d: dict) -> Rule:
    return Rule(id=d["id"], action=d["action"], condition=d["condition"], sentences=list(d["sentences"]),
                chunk_id=d["chunk_id"], description=d.get("description"), exception_of=d.get("exception_of"),
                exception_subtype=d.get("exception_subtype"))


# ----------------------------------------------------------------------------------------------- condition

def condition_atoms(text: str) -> List[str]:
    """The O names a condition uses, sorted. Raises ValueError when it is not a formula of the condition
    grammar: NOT / AND / OR (upper case), parentheses, TRUE / FALSE, lower-case names. Same precedence and
    tokens as the rule logic parser (OR < AND < NOT); IMPLIES and time operators are refused."""
    toks: List[str] = []
    pos = 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if m is None:
            break
        if m.group(4):
            raise ValueError(f"unexpected character {m.group(4)!r}")
        toks.append(m.group(1) or m.group(2) or m.group(3))
        pos = m.end()
    if not toks:
        raise ValueError("empty condition")
    atoms: Set[str] = set()
    i = 0

    def peek() -> Optional[str]:
        return toks[i] if i < len(toks) else None

    def take() -> str:
        nonlocal i
        if i >= len(toks):
            raise ValueError("condition ends too early")
        i += 1
        return toks[i - 1]

    def or_() -> None:
        and_()
        while peek() == "OR":
            take()
            and_()

    def and_() -> None:
        unary()
        while peek() == "AND":
            take()
            unary()

    def unary() -> None:
        if peek() == "NOT":
            take()
            unary()
            return
        tok = take()
        if tok == "(":
            or_()
            if take() != ")":
                raise ValueError("missing ')'")
            return
        if tok in COND_CONSTS:
            return
        if tok in COND_NOT_ALLOWED:
            raise ValueError(f"{tok!r} is not allowed in a condition (only NOT AND OR)")
        if tok in COND_OPS or tok == ")":
            raise ValueError(f"{tok!r} where a name was expected")
        if tok.upper() in COND_OPS + COND_CONSTS + COND_NOT_ALLOWED:
            raise ValueError(f"operator {tok!r} must be upper case")
        if not _ATOM.match(tok):
            raise ValueError(f"name {tok!r} must be lower case (letters, digits, _)")
        atoms.add(tok)

    or_()
    if i != len(toks):
        tok = toks[i]
        if tok in COND_NOT_ALLOWED:
            raise ValueError(f"{tok!r} is not allowed in a condition (only NOT AND OR)")
        if tok.upper() in COND_OPS + COND_NOT_ALLOWED:
            raise ValueError(f"operator {tok!r} must be upper case")
        raise ValueError(f"unexpected {tok!r}")
    return sorted(atoms)


def exception_rewrite(parent_cond: str, subtype: str, exception_cond: str) -> str:
    """The parent's new condition once an exception is linked (the compiler applies it)."""
    return f"({parent_cond}) OR ({subtype} AND ({exception_cond}))"


# ----------------------------------------------------------------------------------------------- question text

def key_arg_label(name: str, o: O.Ontology) -> str:
    """The argument path a key_arg item names (call_arg: its path; target_id: the tool's target arg)."""
    it = o.item(name)
    if it is None:
        return name
    if it.kind == "call_arg":
        return it.path or name
    tl = o.tool(it.tool or "")
    return (tl.target_arg if tl else None) or name


def _clause(x: str) -> str:
    return x.strip().rstrip(".;")


def render_question(q: QuestionItem, o: O.Ontology) -> str:
    """The judge-facing text, template order (question_style.md section 2): ask, key arguments, definitions,
    yes forms, No list, default. The second wording is not part of it."""
    lines = [q.ask.strip()]
    if q.key_args:
        labels = ", ".join(key_arg_label(k, o) for k in q.key_args)
        lines.append(f"The arguments that matter: {labels}. The other arguments do not matter for this question.")
    lines += [d.strip() for d in q.definitions if d.strip()]
    lines.append("Yes, in any words: " + "; ".join(_clause(y) for y in q.yes_forms) + ".")
    lines.append("No: " + "; ".join(_clause(n) for n in q.no) + ".")
    lines.append(q.default.strip())
    return "\n".join(lines)


# ----------------------------------------------------------------------------------------------- merge helpers

def _to_items(d: Draft, o: O.Ontology) -> Tuple[List[O.Item], List[O.Subtype]]:
    items: List[O.Item] = []
    for h in d.helper_items:
        items.append(O.Item(name=h.name, kind="helper", provenance="added", about=h.about,
                            sentences=list(h.sentences), derived_from=[], params=list(h.params),
                            docstring=h.docstring, python=h.python))
    for c in d.code_items:
        items.append(O.Item(name=c.name, kind="code", provenance="added", about=c.about, sentences=list(c.sentences),
                            derived_from=[] if c.broken else O.computed_derived_from(c.expr, o), expr=c.expr,
                            value_type=c.value_type if c.value_type in O.VALUE_TYPES else "boolean",
                            broken=c.broken, broken_reason=c.broken_reason if c.broken else None))
    for q in d.question_items:
        skip_names: List[str] = []
        if _is_text(q.skip) and not q.broken:
            skip_names = O.computed_derived_from(q.skip, o)
        derived = sorted(set(skip_names))     # key_args are their own field now, not derived_from
        items.append(O.Item(name=q.name, kind="non_code", provenance="added", about=q.about,
                            sentences=list(q.sentences), derived_from=derived, question=render_question(q, o),
                            skip=q.skip, skip_value=q.skip_value, on_unclear=q.on_unclear or "block",
                            second=q.second, quote_from=q.speaker,
                            key_args=[] if q.broken else list(q.key_args),
                            broken=q.broken, broken_reason=q.broken_reason if q.broken else None))
    subs = [O.Subtype(name=s.name, parent=s.parent, test=O.Test(expr=s.test_expr, item=s.test_item),
                      provenance="added", sentences=list(s.sentences), about=s.about,
                      broken=s.broken, broken_reason=s.broken_reason if s.broken else None) for s in d.subtypes]
    return items, subs


def _merge(o: O.Ontology, d: Draft) -> O.Ontology:
    """A deep copy of O with the draft's items and subtypes added (no checks)."""
    o2 = copy.deepcopy(o)
    o2.subtypes.extend(_to_items(d, o)[1])
    # items reference each other (code -> question item), so render after the subtypes and items exist
    tmp = copy.deepcopy(o2)
    tmp.items.extend(_to_items(d, o2)[0])
    items, _ = _to_items(d, tmp)
    o2.items.extend(items)
    return o2


def _reach(names: Iterable[str], o: O.Ontology) -> Set[str]:
    """Every O name reachable from `names` over derived_from, subtype parents' tests and subtype tests."""
    seen: Set[str] = set()
    todo = list(names)
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        it = o.item(n)
        if it is not None:
            todo += list(it.derived_from)
            if it.kind == "non_code":
                todo += list(it.key_args or [])
            continue
        st = o.subtype(n)
        if st is not None:
            if st.test.item:
                todo.append(st.test.item)
            if st.test.expr:
                try:
                    todo += O.expr_names(st.test.expr, o)["names"]
                except Exception:
                    pass
            if o.subtype(st.parent) is not None:
                todo.append(st.parent)
    return seen


def _args_reads(names: Iterable[str], o: O.Ontology) -> Dict[str, str]:
    """{key: first item or subtype that reads args[key]} over everything reachable from `names` (code expressions,
    question skips, subtype tests). Stubs are skipped: their content is not checked."""
    out: Dict[str, str] = {}
    for n in sorted(_reach(names, o)):
        it, st = o.item(n), o.subtype(n)
        if it is not None and not it.broken and it.kind in ("code", "non_code"):
            exprs = [it.expr if it.kind == "code" else it.skip]
        elif st is not None and not st.broken:
            exprs = [st.test.expr]
        else:
            continue
        for e in exprs:
            for k in O.args_keys(e):
                out.setdefault(k, n)
    return out


def _chunk_info(chunk: Any) -> Tuple[Optional[str], Optional[Set[str]]]:
    if chunk is None:
        return None, None
    if isinstance(chunk, dict):
        return chunk.get("id"), set(chunk.get("sentence_ids") or [])
    return getattr(chunk, "id", None), set(getattr(chunk, "sentence_ids", None) or [])


def _sentence_problems(pre: str, sentences: List[str], allowed: Optional[Set[str]]) -> List[str]:
    if not sentences:
        return [f"{pre}: must cite at least one sentence id (S<n>) of this chunk"]
    bad = [s for s in sentences if not O._S_ID.match(s)]
    if bad:
        return [f"{pre}: sentence ids must look like S<n>, not {bad}"]
    if allowed is not None:
        out = [s for s in sentences if s not in allowed]
        if out:
            return [f"{pre}: sentences {out} are not in this chunk"]
    return []


# ----------------------------------------------------------------------------------------------- validate

class Problem(str):
    """A problem text with a class: `wording` (a warning; the part is kept), `field` (the runner sets a code default,
    `fix` says which) or `structural` (the part is broken: a rule is dropped, an item or subtype becomes a stub).
    A bad key_args is structural on purpose: one default for all calls would fail open."""
    cls: str = "structural"
    fix: Optional[Tuple[str, ...]] = None


FIELD_DEFAULTS = {"speaker": "user", "on_unclear": "block", "skip": None, "skip_value": None}
_WORDING = ("ask must be one question sentence", "second must differ from", "second must be shorter than",
            "second (the", "definitions must be non-empty texts")
_SKIP = ("skip must be a code expression", "skip_value must be true/false", "skip_value without skip",
         "skip needs skip_value", ": skip: ", "must include the O names the skip uses")


def _tag(text: str) -> Problem:
    if isinstance(text, Problem) and text.cls == "field" and text.fix:      # built tagged (derived_from note)
        return text
    t = text[len("O after merge: "):] if text.startswith("O after merge: ") else text
    pr = Problem(text)
    if any(w in t for w in _WORDING):
        pr.cls = "wording"
    elif "speaker must be one of" in t or "quote_from must be one of" in t:
        pr.cls, pr.fix = "field", ("set", "speaker", FIELD_DEFAULTS["speaker"])
    elif "on_unclear must be one of" in t:
        pr.cls, pr.fix = "field", ("set", "on_unclear", FIELD_DEFAULTS["on_unclear"])
    elif any(w in t for w in _SKIP):
        pr.cls, pr.fix = "field", ("clear_skip",)
    elif "name already in O" in t:
        pr.cls, pr.fix = "field", ("drop_copy",)          # reuse the O item instead
    elif "name used twice in this draft" in t:
        pr.cls, pr.fix = "field", ("drop_dup",)           # keep the first
    elif "name must be lower case" in t or "name is a tool name" in t:
        pr.fix = ("drop",)                                # no valid name, so no stub either
    return pr


def _polarity(text: str, out: Dict[str, Set[bool]]) -> None:
    """Add to `out` the blocking values of each atom of a condition: an atom under an even number of NOT can make
    the condition false with False, one under an odd number with True. Raises ValueError on a bad condition."""
    toks = [m.group(1) or m.group(2) or m.group(3) or m.group(4) for m in _TOKEN.finditer(text)]
    i = 0

    def peek() -> Optional[str]:
        return toks[i] if i < len(toks) else None

    def take() -> str:
        nonlocal i
        if i >= len(toks):
            raise ValueError("ends too early")
        i += 1
        return toks[i - 1]

    def or_(neg: bool) -> None:
        and_(neg)
        while peek() == "OR":
            take()
            and_(neg)

    def and_(neg: bool) -> None:
        unary(neg)
        while peek() == "AND":
            take()
            unary(neg)

    def unary(neg: bool) -> None:
        if peek() == "NOT":
            take()
            unary(not neg)
            return
        tok = take()
        if tok == "(":
            or_(neg)
            if take() != ")":
                raise ValueError("missing ')'")
        elif _ATOM.match(tok) and tok not in COND_CONSTS:
            out.setdefault(tok, set()).add(neg)
        elif tok not in COND_CONSTS:
            raise ValueError(f"unexpected {tok!r}")

    or_(False)
    if i != len(toks):
        raise ValueError("unexpected end")


def _blocking_values(name: str, d: Draft, o: O.Ontology, rules: Optional[Sequence[Any]]) -> Optional[Set[bool]]:
    """The values `name` blocks with, from the conditions of this draft's rules and the earlier rules. None when
    not known: no rule names it, it is reached only through other items, or a condition does not parse. An
    exception rule counts as both values (its condition is folded into the parent's with OR)."""
    pol: Dict[str, Set[bool]] = {}
    conds = [(r.condition, r.exception_of is not None) for r in d.rules]
    for r in rules or []:
        rr = r if isinstance(r, Rule) else rule_from_dict(r)
        conds.append((rr.condition, rr.exception_of is not None))
    indirect: Set[str] = set()
    for text, is_exc in conds:
        local: Dict[str, Set[bool]] = {}
        try:
            _polarity(text, local)
        except ValueError:
            return None
        for a, v in local.items():
            pol.setdefault(a, set()).update({True, False} if is_exc else v)
        indirect |= _reach(local, _merge(o, d)) - set(local)
    if name in indirect or name not in pol:
        return None
    return pol[name]


def _skip_stubs(tagged: List[Problem], draft: Any, o: O.Ontology, rules: Optional[Sequence[Any]]) -> List[Problem]:
    """A bad skip normally falls back to no skip. But a skip whose skip_value is the item's blocking value is a
    forced block: clearing it would loosen the rule. Then the whole item is a stub (always blocks). When the
    blocking value is not known, the same: fail closed. A skip with no boolean skip_value is cleared. User decision 2026-12-18."""
    if not any(getattr(p, "fix", None) == ("clear_skip",) for p in tagged):
        return tagged
    d = draft if isinstance(draft, Draft) else from_dict(draft)
    qs = {q.name: q for q in d.question_items if not q.broken}
    for n, p in enumerate(list(tagged)):
        if getattr(p, "fix", None) != ("clear_skip",):
            continue
        m = re.search(r"'([^']+)'", str(p))
        q = qs.get(m.group(1)) if m else None
        if q is None or q.skip is None:               # "skip_value without skip": nothing was meant to be skipped
            continue
        if not isinstance(q.skip_value, bool):         # no value to force: cleared as before
            continue
        bv = _blocking_values(q.name, d, o, rules)
        if bv is None or q.skip_value in bv:
            why = "blocking value not known" if bv is None else "skip_value is the blocking value"
            new = Problem(f"{p} [bad skip, {why}: the item is a stub that always blocks]")
            new.cls, new.fix = "structural", None
            tagged[n] = new
    return tagged


def _safe_action(o: O.Ontology, action: str) -> str:
    """The safe name of the tool a rule action names (the action may be the tool's original name)."""
    t = o.tool(action)
    return t.name if t is not None else action


def blocking(problems: Iterable[str]) -> List[str]:
    """The problems that are not wording warnings."""
    return [p for p in problems if getattr(p, "cls", "structural") != "wording"]


def validate_draft(draft: Any, o: O.Ontology, chunk: Any = None, rules: Optional[Sequence[Any]] = None) -> List[str]:
    """Checks one draft against O-so-far (spec, "Validation rules"). [] when fine. Never raises.
    Each problem is a `Problem` (a str with .cls = wording / field / structural and .fix for a field default).
    draft: a Draft or parsed JSON. chunk: a splitter Chunk or {"id", "sentence_ids"} (None: sentence membership and
    chunk id are not checked). rules: the rule list so far (Rule or dict; None: links to earlier chunks and global
    id clashes are not checked)."""
    try:
        tagged = [_tag(x) for x in _validate(draft, o, chunk, rules)]
        return _skip_stubs(tagged, draft, o, rules)
    except Exception as e:                    # a bug or a very odd input must not crash the runner
        return [f"draft: validator error {type(e).__name__}: {e}"]


def _validate(draft: Any, o: O.Ontology, chunk: Any, rules: Optional[Sequence[Any]]) -> List[str]:
    if not isinstance(draft, Draft):
        p = shape_problems(draft)
        if p:
            return p
        draft = from_dict(draft)
    d: Draft = draft
    p: List[str] = []
    chunk_id, allowed = _chunk_info(chunk)
    if chunk_id is not None and d.chunk_id is not None and d.chunk_id != chunk_id:
        p.append(f"draft: chunk_id {d.chunk_id!r} is not the chunk's id {chunk_id!r}")

    # V1 no rule here
    if not d.rules and not _is_text(d.no_rule_reason):
        p.append("draft: no rules, so no_rule_reason must give a one-line reason")
    if d.rules and d.no_rule_reason is not None and d.no_rule_reason.strip():
        p.append("draft: has rules, so no_rule_reason must be null")

    # V2 sentences
    for r in d.rules:
        p += _sentence_problems(f"rule {r.id!r}", r.sentences, allowed)
    for what, recs in (("code item", d.code_items), ("question item", d.question_items), ("subtype", d.subtypes),
                       ("helper item", d.helper_items)):
        for x in recs:
            p += _sentence_problems(f"{what} {x.name!r}", x.sentences, allowed)

    # V3 names of added things
    tools = {t.name for t in o.tools}
    existing = set(o.node_names())
    seen: Set[str] = set()
    for what, recs in (("code item", d.code_items), ("question item", d.question_items), ("subtype", d.subtypes),
                       ("helper item", d.helper_items)):
        for x in recs:
            pre = f"{what} {x.name!r}"
            if not _ATOM.match(x.name):
                p.append(f"{pre}: name must be lower case: a letter, then letters, digits, _")
            if x.name in existing:
                p.append(f"{pre}: name already in O (reuse the O item instead of adding it)")
            if x.name in tools:
                p.append(f"{pre}: name is a tool name")
            if x.name in seen:
                p.append(f"{pre}: name used twice in this draft")
            seen.add(x.name)

    # V4 code items: value_type (expr and derived_from are checked by O.validate on the merged O)
    for c in d.code_items:
        if c.value_type not in O.VALUE_TYPES and not c.broken:
            p.append(f"code item {c.name!r}: value_type must be one of {list(O.VALUE_TYPES)}")

    # V5 question items
    o_and_draft = _merge(o, d)
    # derived_from is computed by code; the model's own list is ignored. A difference is a warning, never a stub.
    for c in d.code_items:
        if c.broken:
            continue
        got = O.computed_derived_from(c.expr, o_and_draft)
        if sorted(set(c.derived_from)) != got or len(set(c.derived_from)) != len(c.derived_from):
            pr = Problem(f"code item {c.name!r}: derived_from {sorted(c.derived_from)} differs from the computed "
                         f"{got}; the computed list is used")
            pr.cls, pr.fix = "field", ("set", "derived_from", got)
            p.append(pr)
    for q in d.question_items:
        pre = f"question item {q.name!r}"
        if q.broken:                          # a stub: its content is not checked (O skips it too)
            continue
        if any(_PLACEHOLDER.search(x) for x in [q.ask, q.default, q.second, *q.yes_forms, *q.no, *q.definitions]
               if isinstance(x, str)):
            p.append(f"{pre}: question text has a {{placeholder}}, which the question loader rejects")
        if q.speaker not in SPEAKERS:
            p.append(f"{pre}: speaker must be one of {list(SPEAKERS)}")
        if not _is_text(q.ask) or not q.ask.strip().endswith("?"):
            p.append(f"{pre}: ask must be one question sentence ending in '?'")
        for k in ("yes_forms", "no"):
            v = getattr(q, k)
            if not v or not all(_is_text(x) for x in v):
                p.append(f"{pre}: {k} must be a non-empty list of non-empty texts")
        if not _is_text(q.default):
            p.append(f"{pre}: default must be a non-empty text")
        if any(not _is_text(x) for x in q.definitions):
            p.append(f"{pre}: definitions must be non-empty texts")
        if len(q.key_args) > MAX_KEY_ARGS:
            p.append(f"{pre}: key_args names at most {MAX_KEY_ARGS} arguments")
        if len(set(q.key_args)) != len(q.key_args):
            p.append(f"{pre}: key_args has repeats")
        for k in q.key_args:
            it = o_and_draft.item(k)
            if it is None or it.kind not in KEY_ARG_KINDS:
                p.append(f"{pre}: key_arg {k!r} must be a call_arg or target_id item of O")
        if len({o_and_draft.item(k).tool for k in q.key_args if o_and_draft.item(k) is not None}) > 1:
            p.append(f"{pre}: key_args must be arguments of one tool")
        if q.on_unclear not in O.ON_UNCLEAR:
            p.append(f"{pre}: on_unclear must be one of {list(O.ON_UNCLEAR)}")
        if q.skip is not None and not _is_text(q.skip):
            p.append(f"{pre}: skip must be a code expression or null")
        if (q.skip is None) != (q.skip_value is None):
            p.append(f"{pre}: skip_value must be true/false when skip is set, null when it is not")
        # second: non-empty here; "differs from and shorter than the question" is checked by O.validate (V7)
        if not _is_text(q.second):
            p.append(f"{pre}: second (the shorter second wording) must be a non-empty text")
        elif _is_text(q.ask) and " ".join(q.second.split()).lower() == " ".join(q.ask.split()).lower():
            p.append(f"{pre}: second must differ from ask")
        elif _is_text(q.ask) and len(q.second.strip()) >= len(q.ask.strip()):
            p.append(f"{pre}: second must be shorter than ask")

    # helper items: docstring, params, the static safety check (helpers.check) and the v4-name clash are checked
    # by O.validate on the merged copy (V7)

    # V6 subtypes: exactly one test (parent, test expr, test item are checked by O.validate)
    for s in d.subtypes:
        if not s.broken and (s.test_expr is None) == (s.test_item is None):
            p.append(f"subtype {s.name!r}: set exactly one of test_expr / test_item")

    # V7 O checks on the merged copy: expressions, derived_from, parents, test items, cycles, reserved names
    if not any("test_expr / test_item" in x for x in p):
        before = set(O.validate(o))
        p += [f"O after merge: {x}" for x in O.validate(o_and_draft) if x not in before]

    # V8 rules
    prior: Dict[str, Rule] = {}
    for r in rules or []:
        rr = r if isinstance(r, Rule) else rule_from_dict(r)
        prior[rr.id] = rr
    local: Dict[str, DraftRule] = {}
    for r in d.rules:
        pre = f"rule {r.id!r}"
        if not _LOCAL_ID.match(r.id):
            p.append(f"{pre}: id must be letters, digits, _ or - (no '.')")
        if r.id in local:
            p.append(f"{pre}: id used twice in this draft")
        cid = d.chunk_id if d.chunk_id is not None else chunk_id
        if cid is not None and f"{cid}.{r.id}" in prior:
            p.append(f"{pre}: global id {cid}.{r.id} already exists")
        tool = o.tool(r.action)
        if tool is None:
            p.append(f"{pre}: action {r.action!r} must be a tool of O (read, write or respond)")
        elif not _ATOM.match(tool.name):
            p.append(f"{pre}: action {r.action!r} must be lower case to be a rule-logic name")
        atoms: List[str] = []
        try:
            atoms = condition_atoms(r.condition)
        except ValueError as e:
            p.append(f"{pre}: condition: {e}")
        for a in atoms:
            vt = o_and_draft.value_type(a)
            if vt is None:
                p.append(f"{pre}: condition name {a!r} is not an O item or subtype")
            elif vt != "boolean":
                p.append(f"{pre}: condition name {a!r} is {vt}, not boolean (add a boolean code item)")
        # exception link
        reach_from = list(atoms)
        if (r.exception_of is None) != (r.exception_subtype is None):
            p.append(f"{pre}: exception_of and exception_subtype go together (both set or both null)")
        elif r.exception_of is not None:
            reach_from.append(r.exception_subtype)
            if o_and_draft.subtype(r.exception_subtype) is None:
                p.append(f"{pre}: exception_subtype {r.exception_subtype!r} is not a subtype of O or this draft")
            parent: Any = local.get(r.exception_of)
            if parent is None and r.exception_of in prior:
                parent = prior[r.exception_of]
            if parent is None:
                if rules is not None or "." not in r.exception_of:
                    p.append(f"{pre}: exception_of {r.exception_of!r} is not an earlier rule (local id earlier in "
                             "this draft, or a global id of an earlier chunk)")
            else:
                if parent.exception_of is not None:
                    p.append(f"{pre}: exception_of {r.exception_of!r} is itself an exception (no chains)")
                if _safe_action(o, parent.action) != _safe_action(o, r.action):
                    p.append(f"{pre}: exception has action {r.action!r}, parent has {parent.action!r}")
        # binding: a call argument reached from the rule must belong to the rule's action
        for n in sorted(_reach(reach_from, o_and_draft)):
            it = o_and_draft.item(n)
            if it is not None and it.kind in KEY_ARG_KINDS and it.tool != _safe_action(o, r.action):
                p.append(f"{pre}: uses {n!r}, an argument of {it.tool!r}, but the action is {r.action!r}")
        # args['k'] read by a code item the rule reaches: k must be an argument of the rule's own action
        if tool is not None:
            for k, owner in sorted(_args_reads(reach_from, o_and_draft).items()):
                if not O.tool_has_arg(tool, k):
                    p.append(f"{pre}: uses args[{k!r}] (in {owner!r}), but the action {r.action!r} "
                             f"has no such argument")
        local[r.id] = r
    return p


# ----------------------------------------------------------------------------------------------- apply

def apply_draft(o: O.Ontology, rules: Sequence[Any], draft: Any) -> Tuple[O.Ontology, List[Rule]]:
    """Grow O and the rule list by one draft. Inputs are not changed. Raises DraftError when the draft has
    problems (validate_draft with the rule list; sentence membership is checked by the caller with the chunk)
    or has no chunk_id. Rule ids become "<chunk_id>.<local id>"; local exception links become global."""
    if not isinstance(draft, Draft):
        sp = shape_problems(draft)
        if sp:
            raise DraftError(sp)
        draft = from_dict(draft)
    if not _is_text(draft.chunk_id):
        raise DraftError(["draft: chunk_id must be set (the runner sets it) before apply_draft"])
    prior = [r if isinstance(r, Rule) else rule_from_dict(r) for r in rules]
    p = [x for x in blocking(validate_draft(draft, o, None, prior))     # wording problems are warnings: the part is applied
         if "differs from the computed" not in x]                       # derived_from: code computes it, never fails
    if p:
        raise DraftError(p)
    o2 = _merge(o, draft)
    gid = {r.id: f"{draft.chunk_id}.{r.id}" for r in draft.rules}
    new = [Rule(id=gid[r.id], action=o.tool(r.action).name,        # original name -> safe name (Stage 2 keys on it)
                condition=r.condition, sentences=list(r.sentences),
                chunk_id=draft.chunk_id, description=r.description,
                exception_of=gid.get(r.exception_of, r.exception_of) if r.exception_of is not None else None,
                exception_subtype=r.exception_subtype) for r in draft.rules]
    return o2, [copy.deepcopy(r) for r in prior] + new
