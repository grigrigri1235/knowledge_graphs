"""Stage 2 (second half, P8b): compile O's items and subtypes into v4's facts file and questions file.

    from tracker.extract import stage2_facts as SF
    facts, questions = SF.compile_facts(o, used_names, blocking)       # raises SF.CompileError (.problems)
    SF.fill_from_rule_table(facts, rule_table)                         # rules + blocking_value from P8a's table
    SF.write_files(facts, questions, out_dir, domain)                  # facts.json, questions.json
    with SF.bound(o, window_func): ...                                 # O's helpers + the v5 window helper (P9)

Input
  o            the final ontology (tracker/extract/ontology.py).
  used_names   the item AND subtype names the rules use (P8a's rule_set predicates): a list, or
               {name: [tool names the rules use it at]}. The tool list is only read when the name itself does not
               fix the action (a bare db field, a subtype with no call arg).
  blocking     {name: bool} or {name: {"blocking_value": bool, "rules": [...], "policy": [...]}}. Optional keys fill
               what the rule table says; fill_from_rule_table() sets rules and blocking_value from P8a's table.

Binding (specs/O_format.md): O names become v4 expressions at the pending action T.
  call_arg / target_id   args['path']   (a path with [] gives a list comprehension)
  db_field of type X     db('X', <id>)['path'];  <id>: the one non-list arg of T that refers to X; else one foreign
                         key hop from T's target row (update) or from the row of a read's id arg; else a problem
  log_event              events(tool='<original>', ok=..) with an args match when `arg` is set
  code / subtype         their expression / test, names replaced (recursively); helpers stay calls
                         (a subtype under a subtype also needs the parent to hold)
  non_code               (skip or ask) / (not skip and ask), with ask = ask_first_yes('K<n>', v5_window('K<n>'))
A used name must be boolean. A fact whose part holds a question has source "question".

Broken items (O `broken: true`, a failed draft part): the fact of a broken item or subtype, and every fact whose
closure reaches one (nested in an expression, a skip, key_args, a parent subtype), is one stub part
`v5_broken('<name>')` (source "structure"). It raises UseBlockingValue, so the fact always takes its blocking value
(problem kind "broken_item"). The whole fact is a stub, not only the nested name: `a and v5_broken(..)` could skip
the call and fail open. A stub asks no question.

Every non-code item reached gets one question entry (K<n> in order of O's items). Window: the generic v5 rule, not a
picker: the entry says window "generic_v5" and the expression calls v5_window('K<n>'). P9 registers v5_window (see
`window_helper_doc`) in the scope made by bound().

Standard library plus v4's questions module (hashes). No LLM call, no network.
"""
from __future__ import annotations

import ast
import contextlib
import copy
import json
import logging
import os
import re
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

from tracker import env as tenv

_LOG = logging.getLogger(__name__)
from tracker.extract import helpers as H
from tracker.extract import ontology as O
from tracker.facts import expr as L
from tracker.facts import fact_eval as FE
from tracker.facts import fact_file as FF

WINDOW_HELPER = "v5_window"
AT = "__at_"                  # <name>__at_<action>: a fact split per action (bindings differ)
BV_TRUE = "__bv_true"          # <name>__bv_true: a fact split per blocking value (used where True blocks)
ASK_HELPER = "ask_first_yes"
BROKEN_HELPER = "v5_broken"    # stub parts: raises UseBlockingValue (kind BROKEN_KIND), so the fact takes its blocking value
BROKEN_KIND = "broken_item"
WINDOW_NAME = "generic_v5"
BASE_QUESTIONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions_base.json")
SYSTEM_VERSION = 2          # v4's loader refuses system 1; system 2's schema still has `missing` (see the build log)
_PLACE = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")

window_helper_doc = (
    "v5_window(qid) -> list of candidates for ask_first_yes. One candidate: a 1-tuple holding the list of message "
    "texts of the generic window (tracker/extract/window.py: pick_window) for the pending call, oldest first, each "
    "text starting with its speaker. [] when there is no message. P9 registers it as a 'structure' helper with "
    "exactly 1 positional argument; it may read ctx.args / ctx.state / ctx.view. The window retry (wide window on "
    "'no') is P9's, not this file's.")


class CompileError(ValueError):
    def __init__(self, problems: List[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


class _Unbound(Exception):
    pass


# ------------------------------------------------------------------------------------------------ small pieces

def _lit(s: Any) -> str:
    return repr(s)


def _access(base: str, path: str) -> str:
    """base[...] for a dotted path; a token ending in [] iterates (list comprehension)."""
    def go(b: str, ts: List[str], d: int) -> str:
        if not ts:
            return b
        t = ts[0]
        if t.endswith("[]"):
            var = f"el{d}"
            return f"[{go(var, ts[1:], d + 1)} for {var} in {b}[{_lit(t[:-2])}]]"
        return go(f"{b}[{_lit(t)}]", ts[1:], d)
    return go(base, path.split("."), 0)


def _has_list(path: str) -> bool:
    return "[]" in path


class _Names(ast.NodeTransformer):
    def __init__(self, fn: Callable[[str], Optional[str]], skip: Set[str]):
        self.fn, self.skip = fn, skip

    def visit_Name(self, node: ast.Name) -> Any:
        if isinstance(node.ctx, ast.Load) and node.id not in self.skip:
            sub = self.fn(node.id)
            if sub is not None:
                return ast.parse(f"({sub})", mode="eval").body
        return node


# ------------------------------------------------------------------------------------------------ the binder

class _Binder:
    """Expands O names into v4 expressions at one pending action T (None: unknown)."""

    def __init__(self, o: O.Ontology, tool: Optional[str], qids: Dict[str, str]):
        self.o, self.qids = o, qids
        self.T = o.tool(tool) if tool else None
        self.tool_name = tool
        self.memo: Dict[str, str] = {}
        self.stack: List[str] = []

    def row_id(self, kind: str) -> str:
        """Expression of the id of the `kind` row in context (Binding rules 1 and 2)."""
        T = self.T
        if T is None:
            raise _Unbound(f"a {kind} row: the action is not known (give the tool in used_names)")
        direct = [a for a in T.args if a.refers_to == kind and not _has_list(a.path)]
        if len(direct) == 1:
            return _access("args", direct[0].path)
        starts: List[Tuple[str, str]] = []        # (expression of a row id, its type)
        if T.kind == "write" and T.effect == "update" and T.target_arg and T.target_type:
            starts.append((_access("args", T.target_arg), T.target_type))
        elif T.kind == "read":
            starts += [(_access("args", a.path), a.refers_to) for a in T.args
                       if a.refers_to and not _has_list(a.path)]
        cands = []
        for idx, ty in starts:
            t = self.o.type(ty)
            for fpath, to in (t.foreign_keys if t else {}).items():
                if to == kind and not _has_list(fpath):
                    cands.append(_access(f"db({_lit(ty)}, {idx})", fpath))
        if len(cands) == 1:
            return cands[0]
        why = "no" if not cands and not direct else "several"
        raise _Unbound(f"a {kind} row cannot be bound at {T.name}: {why} candidate(s); "
                       f"the expression must use db('{kind}', id) explicitly")

    def expand(self, name: str) -> str:
        if name in self.memo:
            return self.memo[name]
        if name in self.stack:
            raise _Unbound(f"cycle at {name}")
        self.stack.append(name)
        try:
            out = self._expand(name)
        finally:
            self.stack.pop()
        self.memo[name] = out
        return out

    def sub(self, expr: str) -> str:
        tree0 = ast.parse(expr, mode="eval")
        skip = {n.id for n in ast.walk(tree0) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        names = set(self.o.value_names())
        tree = _Names(lambda n: self.expand(n) if n in names else None, skip).visit(tree0)
        ast.fix_missing_locations(tree)
        return ast.unparse(tree)

    def ask(self, name: str) -> str:
        k = self.qids[name]
        return f"{ASK_HELPER}({_lit(k)}, {WINDOW_HELPER}({_lit(k)}))"

    def _own(self, tool: Optional[str], name: str) -> Any:
        tl = self.o.tool(tool or "")
        here = self.T.name if self.T is not None else self.tool_name
        if self.tool_name is not None and (tl.name if tl is not None else tool) != here:
            raise _Unbound(f"{name}: belongs to action {tool}, not to {self.tool_name}")
        return tl

    def _expand(self, name: str) -> str:
        o = self.o
        st = o.subtype(name)
        if st is not None:
            test = self.expand(st.test.item) if st.test.item else self.sub(st.test.expr or "False")
            if o.subtype(st.parent) is not None:
                return f"({self.expand(st.parent)}) and ({test})"
            return test
        it = o.item(name)
        if it is None:
            raise _Unbound(f"{name}: not an item or subtype of O")
        if it.kind == "helper":
            raise _Unbound(f"{name}: a helper is called, not used as a value")
        if it.kind == "db_field":
            return _access(f"db({_lit(it.type)}, {self.row_id(it.type or '')})", it.path or "")
        if it.kind == "call_arg":
            self._own(it.tool, name)
            return _access("args", it.path or "")
        if it.kind == "target_id":
            tl = self._own(it.tool, name)
            return _access("args", tl.target_arg)
        if it.kind == "log_event":
            tl = o.tool(it.tool or "")
            real = (tl.original or tl.name) if tl else it.tool
            kw = f"tool={_lit(real)}" + ("" if it.ok is None else f", ok={bool(it.ok)}")
            ev = f"events({kw})"
            if it.arg is None:
                return f"len({ev}) > 0"
            a = next((a for a in (tl.args if tl else []) if a.path == it.arg), None)
            if a is not None and a.refers_to:
                val = self.row_id(a.refers_to)
            elif tl is not None and tl.name == self.tool_name:
                val = _access("args", it.arg)
            else:
                raise _Unbound(f"{name}: the value to match for arg {it.arg!r} cannot be bound")
            return f"any(ev['args'].get({_lit(it.arg)}) == {val} for ev in {ev})"
        if it.kind == "code":
            return self.sub(it.expr or "False")
        if it.kind == "non_code":
            q = self.ask(name)
            if not it.skip:
                return q
            s = self.sub(it.skip)
            return f"({s}) or {q}" if it.skip_value else f"(not ({s})) and {q}"
        raise _Unbound(f"{name}: unknown kind {it.kind}")


# ------------------------------------------------------------------------------------------------ closure

def _is_broken(o: O.Ontology, name: str) -> bool:
    x = o.item(name) or o.subtype(name)
    return bool(getattr(x, "broken", False))


def _children(o: O.Ontology, name: str) -> List[str]:
    if _is_broken(o, name):
        return []                                 # content of a stub is not read (it may be invalid)
    st = o.subtype(name)
    if st is not None:
        out = [st.parent] if o.subtype(st.parent) is not None else []
        if st.test.item:
            out.append(st.test.item)
        elif st.test.expr:
            out += O.expr_names(st.test.expr, o)["names"]
        return out
    it = o.item(name)
    out = []
    if it is None:
        return out
    if it.kind == "code" and it.expr:
        out += O.expr_names(it.expr, o)["names"]
    if it.kind == "non_code":
        if it.skip:
            out += O.expr_names(it.skip, o)["names"]
        out += list(it.key_args or [])
    return out


def _closure(o: O.Ontology, name: str) -> List[str]:
    seen: Set[str] = set()
    order: List[str] = []

    def go(n: str) -> None:
        if n in seen:
            return
        seen.add(n)
        order.append(n)
        for c in _children(o, n):
            go(c)

    go(name)
    return order


def _leaf_tools(o: O.Ontology, names: Iterable[str]) -> Set[str]:
    out: Set[str] = set()
    for n in names:
        it = o.item(n)
        if it is not None and it.kind in ("call_arg", "target_id") and it.tool:
            out.add(it.tool)
    return out


def _needs_action(o: O.Ontology, names: Iterable[str]) -> bool:
    for n in names:
        it = o.item(n)
        if it is not None and (it.kind == "db_field" or (it.kind == "log_event" and it.arg)):
            return True
    return False


def _sentences(o: O.Ontology, names: Iterable[str]) -> List[str]:
    out: List[str] = []
    for n in names:
        x = o.item(n) or o.subtype(n)
        for s in (getattr(x, "sentences", None) or []):
            if s not in out:
                out.append(s)
    return sorted(out, key=lambda s: int(s[1:]) if s[1:].isdigit() else 0)


# ------------------------------------------------------------------------------------------------ scope

def window_helper(func: Optional[Callable[..., Any]] = None) -> FE.Helper:
    """The v5_window helper. func(ctx, qid) -> candidates; default: no candidates (validation stand-in)."""
    return FE.Helper(WINDOW_HELPER, func or (lambda ctx, qid: []), 1, 1, (), "structure", window_helper_doc)


def _broken(ctx: Any, name: str) -> Any:
    raise FE.UseBlockingValue(f"{name} is a broken item (failed draft part): blocking value", kind=BROKEN_KIND)


broken_helper_doc = ("v5_broken(name) -> never returns: raises UseBlockingValue (problem kind 'broken_item'), so the "
                     "fact takes its blocking value. Stub for a broken O item (specs/O_format.md, `broken`).")


def broken_helper() -> FE.Helper:
    return FE.Helper(BROKEN_HELPER, _broken, 1, 1, (), "structure", broken_helper_doc)


def scope_for(o: O.Ontology, window_func: Optional[Callable[..., Any]] = None) -> FE.HelperScope:
    """O's helpers plus the v5 window helper, in one scope (a second `scoped` would replace the first)."""
    return FE.HelperScope({**H.scope_for(o).helpers, WINDOW_HELPER: window_helper(window_func),
                           BROKEN_HELPER: broken_helper()})


@contextlib.contextmanager
def bound(o: O.Ontology, window_func: Optional[Callable[..., Any]] = None):
    """with bound(o, func): fact expressions of the v5 facts file validate and run (O helpers + v5_window)."""
    FE.register_all()
    with FE.scoped(scope_for(o, window_func)) as s:
        yield s


# ------------------------------------------------------------------------------------------------ compile

def _part_source(expr: str, kinds: List[str]) -> str:
    info = FE.validate_expr(expr, kinds)
    if ASK_HELPER in info["helpers"]:
        return "question"
    calls = set(info["calls"])
    if "events" in calls:
        return "event"
    if calls & {"db", "db_all", "shown", "shown_all"}:
        return "database"
    return "arguments"


def _plain(o: O.Ontology, name: str) -> str:
    x = o.item(name) or o.subtype(name)
    if getattr(x, "about", None):
        return x.about
    if isinstance(x, O.Item):
        if x.kind == "code":
            return f"{name}: {x.expr}"
        if x.kind == "non_code":
            return x.question or name
        return f"{name}: {x.kind} {x.path or x.tool or ''}".strip()
    return f"{name}: subtype of {getattr(x, 'parent', '?')}"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def _who(it: Optional[O.Item]) -> str:
    if it is not None and it.kind == "non_code":
        return "agent" if it.quote_from == "agent" else "ask"
    return "none"


def _check_item_texts(it: O.Item, problems: List[str], warnings: Optional[List[str]] = None) -> None:
    if not it.question or not it.second:
        problems.append(f"{it.name}: question and second must be non-empty")
    elif (_norm(it.question) == _norm(it.second) or len(it.second) >= len(it.question)) \
            and warnings is not None:
        msg = f"{it.name}: second should be different from and shorter than question"
        if msg not in warnings:
            warnings.append(msg)
    if it.quote_from not in ("user", "agent", "either"):
        problems.append(f"{it.name}: quote_from must be user, agent or either")
    if _PLACE.search(it.question or "") or _PLACE.search(it.second or ""):
        problems.append(f"{it.name}: a {{placeholder}} in the question text (v4's loader allows only call/choice "
                        f"text inputs there)")


def _ask_sites(expr: str, pol: Optional[bool] = True) -> List[Tuple[str, Optional[bool]]]:
    """[(qid, polarity)] of every ask call in expr. polarity True: the fact moves with the answer; False: under an
    odd number of `not`; None: any other context (compare, call argument, ...), so no allow value."""
    out: List[Tuple[str, Optional[bool]]] = []

    def go(n: ast.AST, p: Optional[bool]) -> None:
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == ASK_HELPER and n.args \
                and isinstance(n.args[0], ast.Constant):
            out.append((str(n.args[0].value), p))
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            go(n.operand, None if p is None else not p)
        elif isinstance(n, (ast.Expression, ast.BoolOp)):
            for c in ast.iter_child_nodes(n):
                if not isinstance(c, ast.boolop):
                    go(c, p)
        else:
            for c in ast.iter_child_nodes(n):
                go(c, None)
    go(ast.parse(expr, mode="eval"), pol)
    return out


def _canon(o: O.Ontology, t: Optional[str]) -> Optional[str]:
    """A tool's safe name (a hint or an item may give its original name)."""
    tl = o.tool(t) if t else None
    return tl.name if tl is not None else t


def set_if_nonexistent(facts_doc: dict, only: Optional[Iterable[str]] = None) -> None:
    """R2-1/R3-1 (fail closed): every part gets `if_nonexistent` = the value that gives the FACT its blocking value
    when a row (or an id of the wrong type) is missing. A part counts toward the fact positively, except the skip
    part of "NOT a AND b" (negated: it takes `not blocking_value`). Uses the facts' current blocking_value, so call
    it again after fill_from_rule_table, and for every twin (a twin has its own blocking value)."""
    for fname, e in facts_doc["facts"].items():
        if only is not None and fname not in only:
            continue
        bv = e.get("blocking_value")
        if not isinstance(bv, bool):
            continue
        for pid, p in e["parts"].items():
            neg = e.get("combine") == "NOT a AND b" and pid == "a"
            p["if_nonexistent"] = (not bv) if neg else bv


def refresh_questions(facts_doc: dict, questions_doc: dict) -> None:
    """R2-5: recompute each question's `facts` list and per-fact `allow` values from the FINAL facts (after the
    action splits, the polarity twins and fill_from_rule_table), in place. One entry per final fact name."""
    from tracker.questions import questions as Q
    domain = facts_doc.get("domain") or next(iter(next(iter(questions_doc["questions"].values()))["facts"]), "")
    facts_of: Dict[str, Set[str]] = {}
    allow_of: Dict[str, Dict[str, Optional[bool]]] = {}
    for fname, e in facts_doc["facts"].items():
        bval = e.get("blocking_value")
        for pid, p in e["parts"].items():
            base_pol = False if (e.get("combine") == "NOT a AND b" and pid == "a") else True
            for qid, pol in _ask_sites(p["expr"], base_pol):
                facts_of.setdefault(qid, set()).add(fname)
                val = None if (pol is None or not isinstance(bval, bool)) else ((not bval) if pol else bval)
                seen = allow_of.setdefault(qid, {})
                seen[fname] = val if seen.get(fname, val) == val else None
    for qid, q in questions_doc["questions"].items():
        q["facts"] = {domain: sorted(facts_of.get(qid, []))}
        q["allow"] = dict(sorted((f, v) for f, v in allow_of.get(qid, {}).items() if v is not None))
        q["text_sha256"] = Q.question_hash(q)


def _question_entry(o: O.Ontology, it: O.Item, qid: str, facts_of: List[str], domain: str,
                    allow: Optional[Dict[str, bool]] = None) -> dict:
    from tracker.questions import questions as Q
    paths = []
    for k in it.key_args or []:
        ki = o.item(k)
        tl = o.tool(ki.tool or "") if ki else None
        if ki is None or tl is None:
            continue
        paths.append({"item": k, "tool": tl.original or tl.name,
                      "path": ki.path if ki.kind == "call_arg" else tl.target_arg})
    q: Dict[str, Any] = {
        "id": qid,
        "item": it.name,
        "facts": {domain: sorted(facts_of)},
        "inputs": [
            {"name": "span", "type": "messages",
             "label": "Conversation window (oldest first; each message starts with its speaker)"},
            {"name": "call", "type": "text", "from": "call",
             "label": "The pending call (its arguments are not part of the conversation and cannot be quoted)",
             "about": "P9: render the call's arguments, key_args first (a v5 renderer, not v4's render_action)"},
        ],
        "question": it.question,
        "second": {"id": qid + "b", "question": it.second, "version": 1},
        "on_unclear": it.on_unclear or "block",
        "allow": dict(sorted((allow or {}).items())),
        "quote_from": ["span"],
        "quote_speaker": it.quote_from,
        "key_args": list(it.key_args or []),
        "key_arg_paths": paths,
        "few_shot": [],
        "window": WINDOW_NAME,
        "window_note": ("generic v5 window (tracker/extract/window.py); the expression calls "
                        f"{WINDOW_HELPER}('{qid}'). No hand-written picker."),
        "version": 1,
        "system_version": SYSTEM_VERSION,
    }
    q["second"]["text_sha256"] = Q.question_hash(q["second"])
    q["text_sha256"] = Q.question_hash(q)
    return q


def _questions_doc(questions: Dict[str, dict], domain: str, base: Optional[dict]) -> dict:
    from tracker.questions import questions as Q
    if base is None:
        with open(BASE_QUESTIONS_PATH, encoding="utf-8") as f:       # v5-owned copy; v4's file is not read
            base = json.load(f)
    base = Q.normalize_doc(base)
    return {
        "_about": f"v5 questions for {domain}, compiled from O non_code items by stage2_facts.py. Same system text, "
                  f"model and answer format as v4's file; no few-shots (user decision); one generic window "
                  f"('{WINDOW_NAME}'), no hand-written pickers.",
        "answer_format": base.get("answer_format", {"answer": "yes|no|unclear", "quote": "..."}),
        "domain_texts": {},
        "effort": base["effort"],
        "model": base["model"],
        "price": base["price"],
        "systems": {str(SYSTEM_VERSION): copy.deepcopy(base["systems"][str(SYSTEM_VERSION)])},
        "questions": questions,
    }


def compile_facts(o: O.Ontology, used_names: Any, blocking: Dict[str, Any], *, domain: Optional[str] = None,
                  base_questions: Optional[dict] = None, warnings: Optional[List[str]] = None
                  ) -> Tuple[dict, dict]:
    """(facts_doc, questions_doc). Raises CompileError with every problem found. Wording faults (second not
    different or not shorter) are appended to `warnings` when given; they do not stop the compile."""
    domain = domain or o.domain
    problems: List[str] = []
    hints: Dict[str, List[str]] = ({n: list(v or []) for n, v in used_names.items()}
                                   if isinstance(used_names, dict) else {n: [] for n in used_names})
    kinds = [t.name for t in o.types]
    reached: Dict[str, List[str]] = {}
    for n in hints:
        if o.item(n) is None and o.subtype(n) is None:
            problems.append(f"{n}: not an item or subtype of O")
        elif o.item(n) is not None and o.item(n).kind == "helper":
            problems.append(f"{n}: a helper is not a fact")
        else:
            reached[n] = _closure(o, n)
    stubbed = {n for n, cl in reached.items() if any(_is_broken(o, m) for m in cl)}
    nc_all = {m for n, cl in reached.items() if n not in stubbed for m in cl
              if o.item(m) is not None and o.item(m).kind == "non_code"}
    ordered_nc = [i.name for i in o.items if i.name in nc_all]
    qids = {n: f"K{k}" for k, n in enumerate(ordered_nc, 1)}
    asked_by: Dict[str, List[str]] = {n: [] for n in ordered_nc}
    binders: Dict[Optional[str], _Binder] = {}
    facts: Dict[str, dict] = {}
    allow_of: Dict[str, Dict[str, Optional[bool]]] = {}     # qid -> fact -> allow value (None: unknown, no allow)

    def binder(tool: Optional[str]) -> _Binder:
        if tool not in binders:
            binders[tool] = _Binder(o, tool, qids)
        return binders[tool]

    def emit(n: str, fname: str, cl: List[str], it: Any, sk: Optional[str], main: str, stub: bool = False,
             why: Optional[str] = None) -> None:
        bv = blocking.get(n)
        extra = bv if isinstance(bv, dict) else {}
        bval = extra.get("blocking_value") if isinstance(bv, dict) else bv
        if not isinstance(bval, bool):
            problems.append(f"{n}: blocking has no true/false value")
            return
        parts: Dict[str, dict] = {}
        if stub:
            why = why or next((getattr(o.item(m) or o.subtype(m), "broken_reason", None)
                               for m in cl if _is_broken(o, m)), None)
            parts["a"] = {"source": "structure", "plain": f"{n}: broken, always blocks ({why})", "expr": main,
                          "question": None, "about": None}
            combine = "a"
        elif it is not None and it.kind == "non_code":
            _check_item_texts(it, problems, warnings)
            qpart = {"source": "question", "plain": it.question, "expr": main, "question": qids[n],
                     "about": None, "who": _who(it)}
            if sk is not None:
                parts["a"] = {"source": _part_source(sk, kinds), "plain": f"skip of {n}: {it.skip}",
                              "expr": sk, "question": None, "about": None}
                parts["b"] = qpart
                combine = "a OR b" if it.skip_value else "NOT a AND b"
            else:
                parts["a"] = qpart
                combine = "a"
        else:
            parts["a"] = {"source": _part_source(main, kinds), "plain": _plain(o, n), "expr": main,
                          "question": None, "about": None}
            combine = "a"
        for pid, p in parts.items():
            try:
                info = FE.validate_expr(p["expr"], kinds)
                problems.extend(f"{n}: part {pid}: {x}" for x in FE.helper_use_problems(p["source"],
                                                                                     info["helpers"]))
            except L.LookupFormatError as e:
                problems.append(f"{n}: part {pid}: {e}")
        for pid, p in parts.items():
            # a skip part is negated in "NOT a AND b"
            base_pol = False if (combine == "NOT a AND b" and pid == "a") else True
            for qid, pol in _ask_sites(p["expr"], base_pol):
                # the value of the site that makes the fact differ from its blocking value
                val = None if pol is None else ((not bval) if pol else bval)
                seen = allow_of.setdefault(qid, {})
                seen[fname] = val if seen.get(fname, val) == val else None
        sources: List[str] = []
        for p in parts.values():
            if p["source"] not in sources:
                sources.append(p["source"])
        policy = list(extra.get("policy") or _sentences(o, cl))
        if not policy:
            problems.append(f"{n}: no policy sentence (a layer 0 name has none: give blocking[{n!r}]['policy'])")
        facts[fname] = {
            "sources": sources, "parts": parts, "combine": combine, "start": False,
            "update": "Read from the pending call, the database and the messages at each check; no history.",
            "who": _who(it),
            "evidence": (f"{n}: broken, always blocks" if stub else
                         (it.question if it is not None and it.kind == "non_code" else _plain(o, n))) or n,
            "policy": policy,
            "rules": list(extra.get("rules") or []),
            "blocking_value": bval,
            "missing": ("A missing argument, or a missing field of an existing object: the blocking value, "
                        "counted. A nonexistent object: the part is false."),
            "reading": None,
            "fixed": [f"v5: compiled by stage2_facts from O {n}; the blocking value comes from the rule table"],
            "reason": f"Compiled from O {n}" + (f" (sentences {', '.join(policy)})" if policy else "") + ".",
            "v2": "none: a v5 fact (no v2 counterpart).",
        }
        for m in ([] if stub else cl):
            if m in asked_by and fname not in asked_by[m]:
                asked_by[m].append(fname)

    with bound(o):
        for n, cl in reached.items():
            if n in stubbed:
                emit(n, n, cl, None, None, f"{BROKEN_HELPER}({_lit(n)})", stub=True)
                continue
            if o.value_type(n) != "boolean":
                problems.append(f"{n}: a fact must be boolean, not {o.value_type(n)}")
                continue
            tools: List[Optional[str]] = sorted(_canon(o, t) for t in _leaf_tools(o, cl))
            if not tools:
                tools = sorted({_canon(o, t) for t in hints[n]}) or [None]
            tools = sorted(set(tools), key=str)
            it = o.item(n)
            exprs: Dict[Optional[str], Tuple[Optional[str], str]] = {}
            unbound: List[str] = []
            for t in tools:
                try:
                    b = binder(t)
                    if it is not None and it.kind == "non_code":
                        exprs[t] = (b.sub(it.skip) if it.skip else None, b.ask(n))
                    else:
                        exprs[t] = (None, b.expand(n))
                except (_Unbound, L.LookupFormatError, ValueError) as e:
                    unbound.append(str(e))
            if unbound:
                # R2-6: one fact that cannot bind must not stop the domain. Stub it (blocking value, as a broken
                # item) and keep the rest; list it in the warnings and the log.
                why = "cannot be bound: " + "; ".join(unbound)
                msg = f"{n}: stubbed (always blocks), {why}"
                _LOG.warning("stage2_facts: %s", msg)
                if warnings is not None and msg not in warnings:
                    warnings.append(msg)
                emit(n, n, cl, None, None, f"{BROKEN_HELPER}({_lit(n)})", stub=True, why=why)
                continue
            if not exprs:
                continue
            if len(set(exprs.values())) > 1:
                # v4 has one expression per fact and no way to read the pending action in it, so the fact is
                # split: one fact per action, named <name>__at_<action> (stage2_rules.rename_atoms renames it in
                # the rules of that action; see finalize()).
                variants = [(f"{n}{AT}{t}", exprs[t]) for t in sorted(exprs, key=str)]
            else:
                variants = [(n, next(iter(exprs.values())))]
            for fname, (sk, main) in variants:
                emit(n, fname, cl, it, sk, main)
    ordered_nc = [n for n in ordered_nc if asked_by[n]]      # a question only a stubbed fact would use is dropped
    for n in ordered_nc:
        _check_item_texts(o.item(n), problems, warnings) if n not in facts else None
    if problems:
        raise CompileError(sorted(set(problems)))
    questions = {qids[n]: _question_entry(
        o, o.item(n), qids[n], asked_by[n], domain,
        {f: v for f, v in allow_of.get(qids[n], {}).items() if v is not None}) for n in ordered_nc}
    facts_doc = {"_about": f"v5 facts file for {domain}, compiled from O by tracker/extract/stage2_facts.py. "
                           f"Question parts call {ASK_HELPER}('K<n>', {WINDOW_HELPER}('K<n>')); {WINDOW_HELPER} is a "
                           f"scoped structure helper P9 provides.",
                 "domain": domain, "schema_version": FF.SCHEMA_VERSION, "facts": facts}
    set_if_nonexistent(facts_doc)
    return facts_doc, _questions_doc(questions, domain, base_questions)


# ------------------------------------------------------------------------------------------------ rule table, files

def fill_from_rule_table(facts_doc: dict, rule_table: dict) -> List[str]:
    """Set `rules` and `blocking_value` of every fact from P8a's rule table. Returns problems."""
    info = FF.fact_rules(rule_table)
    out: List[str] = []
    for n, e in facts_doc["facts"].items():
        r = info.get(n)
        if r is None:
            out.append(f"{n}: in no rule of the rule table")
            continue
        e["rules"] = list(r["rules"])
        if len(r["blocking"]) == 1:
            e["blocking_value"] = r["blocking"][0]
        else:
            out.append(f"{n}: the rule table gives blocking values {r['blocking']}")
    set_if_nonexistent(facts_doc)
    return out


def finalize(rule_set: dict, facts_doc: dict) -> Tuple[dict, dict]:
    """(rule_set, facts_doc) with the splits applied. Call after compile_facts and before the rule table is built.
    1. Action split: a fact `n__at_<action>` replaces atom `n` in the rules of that action.
    2. Polarity split: v4 keeps one blocking value per fact. A fact that blocks with False in some rules and True
       in others gets a twin `n__bv_true` (same parts) used in the rules where True blocks.
    Returns copies; the inputs are unchanged. A rule that needs both values of one fact stays a problem
    (fill_from_rule_table reports it)."""
    from tracker.extract import stage2_rules as SR
    from tracker.facts import rule_table as RT
    have = facts_doc["facts"]
    safe = rule_set.get("tool_names") or {}                 # action atom -> safe name (facts are split by safe name)
    rs = SR.rename_atoms(rule_set, lambda r, a: (f"{a}{AT}{safe.get(r['action'], r['action'])}"
                                                 if f"{a}{AT}{safe.get(r['action'], r['action'])}" in have
                                                 and a not in have else None))
    facts = dict(have)
    table = RT.build_table(rs)
    twin: Dict[Tuple[str, str], str] = {}
    for n, e in FF.fact_rules(table).items():
        if len(e["blocking"]) > 1:
            twin.update({(str(r["id"]), n): n + BV_TRUE for r in table["rules"]
                         if n in r["facts"] and r["blocking_values"][n] == [True]})
    rs = SR.rename_atoms(rs, lambda r, a: twin.get((r["id"], a)))
    for (_rid, n), new in twin.items():
        if new not in facts and n in facts:
            facts[new] = copy.deepcopy(facts[n])
            facts[new]["blocking_value"] = True
            set_if_nonexistent({"facts": {new: facts[new]}})          # R2-1: the twin's own blocking value
    return rs, dict(facts_doc, facts=facts)


def check(facts_doc: dict, questions_doc: dict, domain: str, o: O.Ontology, rule_set: dict, rule_table: dict
          ) -> List[str]:
    """v4's own checks: fact_file.validate (under the v5 scope) and questions.check_doc."""
    from tracker.questions import questions as Q
    with bound(o):
        p = FF.validate(facts_doc, domain, rule_set=rule_set, rule_table=rule_table,
                        kinds=[t.name for t in o.types])
    p += Q.check_doc(questions_doc)
    ids = {part["question"] for e in facts_doc["facts"].values() for part in e["parts"].values()
           if part["question"]}
    p += [f"question {q} is used by a fact but not in the questions file" for q in sorted(ids)
          if q not in questions_doc["questions"]]
    return p


def write_files(facts_doc: dict, questions_doc: dict, out_dir: str) -> Tuple[str, str]:
    """facts.json and questions.json in out_dir (data/v5/<domain>/). Stable: indent 2, trailing newline."""
    os.makedirs(out_dir, exist_ok=True)
    refresh_questions(facts_doc, questions_doc)
    paths = []
    for name, doc in (("facts.json", facts_doc), ("questions.json", questions_doc)):
        p = os.path.join(out_dir, name)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2, ensure_ascii=False)
            f.write("\n")
        paths.append(p)
    return paths[0], paths[1]


def default_dir(domain: str) -> str:
    return tenv.data("v5", domain)
