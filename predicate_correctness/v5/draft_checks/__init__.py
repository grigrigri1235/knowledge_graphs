"""draft_checks: check rounds, stub/drop to fixpoint. Contract: draft_checks B1-B50."""
from __future__ import annotations

import ast
import copy
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from v5 import draft as _draft
from v5 import formula, ontology
from v5.draft import Applied
from v5.ontology import names as _names
from v5.draft_checks.field_check import FieldResult, RecType, Unchecked, field_check, item_record_type

if TYPE_CHECKING:
    from v5.draft import Rule
    from v5.ontology import O
    from v5.splitter import Chunk

PartKind = Literal["rule", "code", "question", "subtype", "helper"]


@dataclass(frozen=True)
class PartRef:
    kind: PartKind
    name: str


@dataclass(frozen=True)
class StubRecord:
    part: PartRef
    reason: str


@dataclass(frozen=True)
class DropRecord:
    part: PartRef
    reason: str
    global_id: str | None
    action: str | None
    sentences: list[str]
    problems: list[str]


@dataclass(frozen=True)
class ClearedSkip:
    item: str
    skip_value: bool


@dataclass(frozen=True)
class CheckWarning:
    kind: str
    part: str
    detail: str

    def to_dict(self, chunk: str) -> dict:
        """{"stage": "stage1", "chunk", "part", "kind", "detail"} [S38]"""
        return {"stage": "stage1", "chunk": chunk, "part": self.part, "kind": self.kind, "detail": self.detail}


@dataclass
class Outcome:
    draft: dict
    applied: Applied | None
    stubs: list[StubRecord]
    dropped: list[DropRecord]
    cleared_skips: list[ClearedSkip]
    warnings: list[CheckWarning]
    unchecked_reads: int
    rules_reaching_stub: list[str]
    rounds: int
    lost: str | None


class DraftCheckError(Exception):
    """Internal error: round cap hit, or the fixed draft failed to apply."""


_LABEL = {"rule": "rules", "code_item": "code_items", "question_item": "question_items",
          "subtype": "subtypes", "helper_item": "helper_items"}
_PKIND = {"rules": "rule", "code_items": "code", "question_items": "question", "subtypes": "subtype",
          "helper_items": "helper"}
_BROKENABLE = ("code_items", "question_items", "subtypes")
_PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z0-9_.\[\]]*\}")
_NAME_KINDS = ("name_bad", "name_tool", "name_reserved")
_STRUCT = ("parent_unknown", "sentences_empty", "sentence_format")


def _txt(x) -> bool:
    return isinstance(x, str) and x.strip() != ""


def _isstub(key: str, p: dict) -> bool:
    return key in _BROKENABLE and p.get("broken") is True and _txt(p.get("broken_reason"))


def _pname(key: str, i: int, p: dict) -> str:
    n = p.get("id" if key == "rules" else "name")
    return n if isinstance(n, str) and n else f"{key}[{i}]"


def _locate(d: dict, part: str, kind: str) -> list[tuple[str, int]]:
    """Resolve a DraftProblem.part to (list key, index) pairs."""
    m = re.match(r"^(\w+)\[(\d+)\]$", part)
    if m and m.group(1) in _PKIND:
        return [(m.group(1), int(m.group(2)))]
    if ":" not in part:
        return []
    label, name = part.split(":", 1)
    key = _LABEL.get(label)
    if key is None:
        return []
    hits = [(key, i) for i, p in enumerate(d[key]) if _pname(key, i, p) == name]
    if kind == "id_duplicate" and hits:
        return hits[-1:]
    return hits


def _scrub(d: dict, name) -> None:
    """Remove a dropped part's name from the derived_from of the others."""
    if not isinstance(name, str):
        return
    for k in ("code_items", "question_items", "subtypes"):
        for p in d.get(k, []):
            if isinstance(p.get("derived_from"), list) and name in p["derived_from"]:
                p["derived_from"] = [n for n in p["derived_from"] if n != name]


def _safe_form(path: str) -> str:
    return "__".join(_names.safe_name(s.replace("[]", "")) for s in path.split(".") if s.replace("[]", ""))


def _args_reads(expr: str) -> list[str]:
    try:
        tree = formula.parse_expr(expr)
    except formula.FormulaSyntaxError:
        return []
    out = []
    for n in ast.walk(tree):
        if (isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == "args"
                and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)):
            out.append(n.slice.value)
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
              and isinstance(n.func.value, ast.Name) and n.func.value.id == "args" and n.args
              and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
            out.append(n.args[0].value)
    return out


def _used(expr, scope) -> list[str]:
    if not isinstance(expr, str):
        return []
    try:
        return list(formula.names_used(expr, scope))
    except formula.FormulaSyntaxError:
        return []


def _pmsg(probs) -> str:
    return "; ".join(f"{p.kind}: {p.detail}" if hasattr(p, "kind") else str(p) for p in probs)


class _Run:
    def __init__(self, raw: dict, o, rules, chunk) -> None:
        self.o, self.rules, self.chunk = o, rules, chunk
        self.cid = chunk.id
        self.stubs: dict[tuple[str, str], StubRecord] = {}
        self.dropped: list[DropRecord] = []
        self.cleared: list[ClearedSkip] = []
        self.warnings: list[CheckWarning] = []
        self.unchecked: set[tuple[str, str, str]] = set()
        self.d: dict = {}
        self._base_probs = None

    # ---------------------------------------------------------- state helpers
    def tmp_merge(self, d: dict, fates: dict | None = None):
        t = copy.deepcopy(d)
        if fates:
            for (key, i), (act, reason) in sorted(fates.items(), key=lambda kv: -kv[0][1]):
                if act == "stub" and key in _BROKENABLE:
                    t[key][i]["broken"], t[key][i]["broken_reason"] = True, reason
                    t[key][i]["derived_from"] = []
                elif act == "drop" and reason == "no usable name":
                    gone = t[key][i].get("name")
                    del t[key][i]
                    _scrub(t, gone)
        # draft.merge is unchecked on content (S30); if it raises, that is exit 2 by design
        try:
            return _draft.merge(_draft.from_dict(t), self.o, self.rules, self.cid).o
        except (ontology.OntologyFormatError, _draft.DraftError) as e:
            raise DraftCheckError(f"merge failed: {e}") from e

    def base_problems(self):
        if self._base_probs is None:
            self._base_probs = set(ontology.validate(self.o, content_check=formula.content_problems))
        return self._base_probs

    def validate(self):
        dd = copy.deepcopy(self.d)
        return _draft.validate_draft(dd, self.o, self.chunk, self.rules)

    # ---------------------------------------------------------- apply fates
    def apply_stub(self, key: str, i: int, reason: str) -> None:
        p = self.d[key][i]
        name = _pname(key, i, p)
        p["broken"], p["broken_reason"] = True, reason
        p["derived_from"] = []
        ids = set(self.chunk.sentence_ids)
        p["sentences"] = [s for s in p.get("sentences") or [] if s in ids]
        self.stubs[(key, name)] = StubRecord(PartRef(_PKIND[key], name), reason)
        self.warnings.append(CheckWarning("part_stubbed", name, reason))

    def apply_drop(self, key: str, i: int, reason: str, problems: list[str] | None = None) -> None:
        p = self.d[key][i]
        name = _pname(key, i, p)
        self.stubs.pop((key, name), None)
        if key == "rules":
            gid = f"{self.cid}.{p.get('id')}"
            rec = DropRecord(PartRef("rule", name), reason, gid, p.get("action"),
                             list(p.get("sentences") or []), list(problems or [reason]))
            wpart = gid
        else:
            rec = DropRecord(PartRef(_PKIND[key], name), reason, None, None, [], [])
            wpart = name
        self.dropped.append(rec)
        self.warnings.append(CheckWarning("part_dropped", wpart, reason))
        del self.d[key][i]
        if key != "rules":
            _scrub(self.d, name)

    # ---------------------------------------------------------- phase A
    def phase_a(self) -> bool:
        d = self.d
        fates: dict[tuple[str, int], tuple[str, str]] = {}
        skipbad: dict[int, str] = {}

        def put(k, act, reason):
            cur = fates.get(k)
            if cur is None or (act == "drop" and cur[0] == "stub") or (
                    act == "drop" and reason == "no usable name" and cur[1] != reason):
                fates[k] = (act, reason)

        # (1) field rules
        for pr in self.validate():
            if pr.part == "top" or pr.part.startswith("rule"):
                continue
            for key, i in _locate(d, pr.part, pr.kind):
                if key == "rules":
                    continue
                p = d[key][i]
                stub = _isstub(key, p)
                text = f"{pr.kind}: {pr.detail}"
                if key == "helper_items":
                    put((key, i), "drop", "no usable name" if pr.kind in _NAME_KINDS else "broken helper")
                elif pr.kind in _NAME_KINDS:
                    put((key, i), "drop", "no usable name")
                elif stub:
                    if pr.kind in _STRUCT or pr.kind in ("name_in_o", "name_duplicate"):
                        put((key, i), "drop", "stub still broken in structure")
                elif pr.kind == "sentence_unknown":
                    put((key, i), "stub", f"unknown sentence id: {pr.detail}")
                elif pr.kind.startswith("key_args"):
                    put((key, i), "stub", f"bad key_args: {pr.detail}")
                elif pr.kind in ("name_in_o", "name_duplicate"):
                    continue
                else:
                    put((key, i), "stub", f"draft field rule: {text}")
        merged = self.tmp_merge(d, fates)
        scope = formula.Scope.from_o(merged)
        free = lambda key, i: (key, i) not in fates  # noqa: E731

        # items for expression-type checks
        types: dict = {}
        for _ in range(len(merged.items) + 1):
            grew = False
            for it in merged.items:
                if it.kind == "code" and it.extra.get("broken") is not True and isinstance(it.extra.get("expr"), str):
                    rt = item_record_type(it.extra["expr"], merged, item_types=types)
                    if rt is not None and types.get(it.name) != rt:
                        types[it.name] = rt
                        grew = True
            if not grew:
                break

        unchecked: set[tuple[str, str, str]] = set()

        def check_text(expr: str, part: str):
            """-> (expression problems, field problems), collects unchecked."""
            ep = formula.check_expr(expr, scope)
            if ep:
                return ep, []
            fr = field_check(expr, merged, item_types=types)
            for u in fr.unchecked:
                unchecked.add((part, u.shape, u.site))
            return [], fr.problems

        for i, p in enumerate(d["code_items"]):
            if not free("code_items", i) or _isstub("code_items", p) or not isinstance(p.get("expr"), str):
                continue
            ep, fp = check_text(p["expr"], p["name"])
            if ep:
                put(("code_items", i), "stub", "expression refused: " + _pmsg(ep))
            elif fp:
                put(("code_items", i), "stub", "field not in type: " + "; ".join(fp))
        for i, p in enumerate(d["subtypes"]):
            if not free("subtypes", i) or _isstub("subtypes", p) or not _txt(p.get("test_expr")):
                continue
            ep, fp = check_text(p["test_expr"], p["name"])
            if ep:
                put(("subtypes", i), "stub", "expression refused: " + _pmsg(ep))
            elif fp:
                put(("subtypes", i), "stub", "field not in type: " + "; ".join(fp))
        # (5) placeholders
        for i, q in enumerate(d["question_items"]):
            if not free("question_items", i) or _isstub("question_items", q):
                continue
            txt = _draft.render_question(q) + "\n" + str(q.get("second") or "")
            m = _PLACEHOLDER.search(txt)
            if m:
                put(("question_items", i), "stub", f"placeholder in question: {m.group(0)}")
        # (3) cycles
        for key, i in self.cycle_members(merged, scope, fates):
            put((key, i), "stub", "cycle: reference cycle")
        # (2) merge problems
        base = self.base_problems()
        newp = [p for p in ontology.validate(merged, content_check=formula.content_problems) if p not in base]
        for pr in newp:
            if pr.code == "cycle" or pr.record is None:
                continue
            for i, p in enumerate(d["subtypes"]):
                if (p.get("name") == pr.record and pr.field == "parent" and free("subtypes", i)
                        and _isstub("subtypes", p)):
                    put(("subtypes", i), "drop", "stub still broken in structure")
            for key in ("code_items", "question_items", "subtypes"):
                for i, p in enumerate(d[key]):
                    if p.get("name") == pr.record and free(key, i) and not _isstub(key, p):
                        if key == "question_items" and pr.field == "skip":
                            skipbad[i] = f"merge: {pr.text}"
                        else:
                            put((key, i), "stub", f"merge problem: {pr.text}")
        # (4) skips
        for i, q in enumerate(d["question_items"]):
            if not free("question_items", i) or _isstub("question_items", q) or not _txt(q.get("skip")):
                continue
            ep, fp = check_text(q["skip"], q["name"])
            if ep or fp:
                skipbad[i] = _pmsg(ep) if ep else "; ".join(fp)
        clears: list[int] = []
        if skipbad:
            bv = self.blocking_values(merged, scope)
            for i, why in skipbad.items():
                if not free("question_items", i):
                    continue
                q = d["question_items"][i]
                val = bv.get(q["name"])
                if val is None or not isinstance(q.get("skip_value"), bool) or q.get("skip_value") == val:
                    put(("question_items", i), "stub", f"bad skip: {why}")
                else:
                    clears.append(i)
        self.unchecked = {u for u in unchecked
                          if not any(_pname(k, i, d[k][i]) == u[0] and a == "stub" or (a == "drop" and _pname(k, i, d[k][i]) == u[0])
                                     for (k, i), (a, _r) in fates.items())}
        changed = False
        for (key, i), (act, reason) in sorted(fates.items()):
            if act == "stub":
                self.apply_stub(key, i, reason)
                changed = True
        for i in clears:
            q = d["question_items"][i]
            # draft rule B40: question derived_from = names read by skip only, so [] is right
            q["skip"], q["derived_from"] = None, []
            self.cleared.append(ClearedSkip(q["name"], q.get("skip_value")))
            self.warnings.append(CheckWarning("skip_cleared", q["name"], "bad skip cleared"))
            changed = True
        for key in ("code_items", "question_items", "subtypes", "helper_items"):
            for (k, i), (act, reason) in sorted(fates.items(), key=lambda kv: -kv[0][1]):
                if k == key and act == "drop":
                    self.apply_drop(k, i, reason)
                    changed = True
        return changed

    def cycle_members(self, merged, scope, fates):
        g: dict[str, set[str]] = {}
        for it in merged.items:
            e = set(it.derived_from or [])
            x = it.extra
            if x.get("broken") is not True:
                if it.kind == "code":
                    e |= set(_used(x.get("expr"), scope))
                elif it.kind == "non_code" and _txt(x.get("skip")):
                    e |= set(_used(x["skip"], scope))
            g[it.name] = e
        for s in merged.subtypes:
            e = {s.parent}
            t = s.test if isinstance(s.test, dict) else {}
            if s.broken is not True:
                if isinstance(t.get("item"), str):
                    e.add(t["item"])
                e |= set(_used(t.get("expr"), scope))
            g[s.name] = e
        oncycle: set[str] = set()
        for n in g:
            seen, stack = set(), list(g[n])
            while stack:
                m = stack.pop()
                if m == n:
                    oncycle.add(n)
                    break
                if m in seen:
                    continue
                seen.add(m)
                stack.extend(g.get(m, ()))
        out = []
        for key in ("code_items", "question_items", "subtypes"):
            for i, p in enumerate(self.d[key]):
                if p.get("name") in oncycle and not _isstub(key, p) and (key, i) not in fates:
                    out.append((key, i))
        return out

    # ---------------------------------------------------------- polarity
    def alive_conditions(self) -> list[str]:
        texts = []
        for r in self.rules:
            texts.append(r.condition)
            if r.exception_of and r.exception_subtype:
                texts.append(f"{r.exception_subtype} AND ({r.condition})")
        for r in self.d["rules"]:
            c = r.get("condition")
            if isinstance(c, str):
                texts.append(c)
                if r.get("exception_of") and r.get("exception_subtype"):
                    texts.append(f"{r['exception_subtype']} AND ({c})")
        return texts

    def blocking_values(self, merged, scope) -> dict[str, bool]:
        pol: dict[str, set[str]] = {}
        for t in self.alive_conditions():
            try:
                pd = formula.polarity(formula.parse_condition(t))
            except formula.FormulaSyntaxError:
                continue
            for a, v in pd.items():
                pol.setdefault(a, set()).add(v)

        def comb(s: set[str]) -> str | None:
            if not s or "both" in s or len(s) > 1:
                return None
            return next(iter(s))

        used_else: set[str] = set()
        for it in merged.items:
            x = it.extra
            if it.kind == "code" and x.get("broken") is not True:
                used_else |= set(_used(x.get("expr"), scope))
            if it.kind == "non_code":
                used_else |= set(x.get("key_args") or [])
                if x.get("broken") is not True and _txt(x.get("skip")):
                    used_else |= set(_used(x["skip"], scope))
        for s in merged.subtypes:
            t = s.test if isinstance(s.test, dict) else {}
            used_else |= set(_used(t.get("expr"), scope))
        out: dict[str, bool] = {}
        for it in merged.items:
            if it.name in used_else:
                continue
            ps = set(pol.get(it.name, set()))
            tested = [s for s in merged.subtypes if isinstance(s.test, dict) and s.test.get("item") == it.name]
            for s in tested:
                ps |= pol.get(s.name, set())
            if not ps and not tested:
                continue
            c = comb(ps)
            if c == "pos":
                out[it.name] = False
            elif c == "neg":
                out[it.name] = True
        return out

    # ---------------------------------------------------------- phase B
    def closure(self, merged, scope, r: dict) -> list[str]:
        start: list[str] = []
        try:
            start += list(formula.atoms(formula.parse_condition(r.get("condition") or "")))
        except formula.FormulaSyntaxError:
            pass  # unparsable condition is already a broken rule from validate_draft
        if r.get("exception_subtype"):
            start.append(r["exception_subtype"])
        seen: dict[str, None] = {}
        stack = list(start)
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen[n] = None
            it = merged.item(n)
            if it is not None:
                stack.extend(it.derived_from or [])
                x = it.extra
                if it.kind == "non_code":
                    stack.extend(x.get("key_args") or [])
                if x.get("broken") is not True:
                    if it.kind == "code":
                        stack.extend(_used(x.get("expr"), scope))
                    elif it.kind == "non_code" and _txt(x.get("skip")):
                        stack.extend(_used(x["skip"], scope))
                continue
            s = merged.subtype(n)
            if s is not None:
                stack.append(s.parent)
                t = s.test if isinstance(s.test, dict) else {}
                if isinstance(t.get("item"), str):
                    stack.append(t["item"])
                if s.broken is not True:
                    stack.extend(_used(t.get("expr"), scope))
        return list(seen)

    def reaches_stub(self, merged, names: list[str]) -> bool:
        for n in names:
            it, s = merged.item(n), merged.subtype(n)
            if it is not None and it.extra.get("broken") is True:
                return True
            if s is not None and s.broken is True:
                return True
        return False

    def phase_b(self) -> bool:
        d = self.d
        faults: dict[int, tuple[str, list[str]]] = {}
        for pr in self.validate():
            if pr.part.startswith("rule"):
                for key, i in _locate(d, pr.part, pr.kind):
                    if key == "rules":
                        cur = faults.setdefault(i, ("broken rule", []))
                        cur[1].append(f"{pr.kind}: {pr.detail}")
        merged = self.tmp_merge(d)
        scope = formula.Scope.from_o(merged)
        for i, r in enumerate(d["rules"]):
            if i in faults:
                continue
            action = r.get("action")
            tool = self.o.tool(action) if isinstance(action, str) else None
            cl = self.closure(merged, scope, r)
            bad_reads = []
            for n in cl:
                it, s = merged.item(n), merged.subtype(n)
                exprs = []
                if it is not None and it.extra.get("broken") is not True:
                    if it.kind == "code":
                        exprs.append(it.extra.get("expr"))
                    elif it.kind == "non_code":
                        exprs.append(it.extra.get("skip"))
                elif s is not None and s.broken is not True and isinstance(s.test, dict):
                    exprs.append(s.test.get("expr"))
                for e in exprs:
                    if not isinstance(e, str) or tool is None:
                        continue
                    for k in _args_reads(e):
                        ok = any(a.path == k or _safe_form(a.path) == k or a.path.split(".")[0].replace("[]", "") == k
                                 for a in tool.args)
                        if not ok:
                            bad_reads.append(f"args read {k!r} is not an argument of {action}")
            if bad_reads:
                faults[i] = ("args read not on action", sorted(set(bad_reads)))
                continue
            other = []
            for n in cl:
                it = merged.item(n)
                if it is not None and it.kind in ("call_arg", "target_id") and it.extra.get("tool") != action:
                    other.append(f"{n} belongs to {it.extra.get('tool')}, not {action}")
            if other:
                faults[i] = ("item of another action", other)
                continue
            if tool is not None and tool.kind == "respond" and self.reaches_stub(merged, cl):
                faults[i] = ("respond rule names a stub", ["the rule reads a stub"])
        for i in sorted(faults, reverse=True):
            self.apply_drop("rules", i, faults[i][0], faults[i][1])
        return bool(faults)

    # ---------------------------------------------------------- prepass
    def prepass(self) -> None:
        """Bad names, null parents, parent cycles and wrong-typed fields, before any merge."""
        d = self.d
        fates: dict[tuple[str, int], tuple[str, str]] = {}
        for key in ("code_items", "question_items", "helper_items", "subtypes"):
            for i, p in enumerate(d[key]):
                if not isinstance(p.get("name"), str):
                    fates[(key, i)] = ("drop", "no usable name")
        for i, p in enumerate(d["subtypes"]):
            if (("subtypes", i) not in fates and not isinstance(p.get("parent"), str)):
                fates[("subtypes", i)] = ("drop", "stub still broken in structure")
        par = {s.name: s.parent for s in self.o.subtypes}
        for i, p in enumerate(d["subtypes"]):
            if ("subtypes", i) not in fates:
                par[p["name"]] = p["parent"]
        for i, p in enumerate(d["subtypes"]):
            if ("subtypes", i) in fates:
                continue
            seen, n = set(), p["name"]
            while isinstance(n, str) and n in par:
                n = par[n]
                if n == p["name"]:
                    fates[("subtypes", i)] = ("drop", "stub still broken in structure")
                    break
                if n in seen:
                    break
                seen.add(n)
        for key in ("code_items", "question_items", "subtypes"):
            texts, lists = _draft._KINDS[key][2], _draft._KINDS[key][3]
            for i, p in enumerate(d[key]):
                if (key, i) in fates:
                    continue
                bad = []
                for k in texts:
                    if p.get(k) is not None and not isinstance(p.get(k), str):
                        bad.append(k)
                        p[k] = None
                for k in lists:
                    v = p.get(k)
                    if v is not None and not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                        bad.append(k)
                        p[k] = []
                if bad:
                    fates[(key, i)] = ("stub", "wrong type: " + ", ".join(bad))
        for (key, i), (act, reason) in sorted(fates.items()):
            if act == "stub":
                self.apply_stub(key, i, reason)
        for (key, i), (act, reason) in sorted(fates.items(), key=lambda kv: (kv[0][0], -kv[0][1])):
            if act == "drop":
                self.apply_drop(key, i, reason)

    # ---------------------------------------------------------- main
    def run(self) -> Outcome | None:
        d = self.d
        self.prepass()
        parts = sum(len(d[k]) for k in _PKIND)
        cap = 3 * parts + 1
        rnd = 0
        while True:
            rnd += 1
            if rnd > cap:
                raise DraftCheckError(f"no fixpoint after {cap} rounds")
            a = self.phase_a()
            b = self.phase_b()
            if not (a or b):
                break
        applied = None
        try:
            applied = _draft.apply_draft(_draft.from_dict(copy.deepcopy(d)), self.o, self.rules, self.cid)
        except _draft.DraftError as e:
            raise DraftCheckError(f"fixed draft does not apply: {e}") from e
        scope = formula.Scope.from_o(applied.o)
        reach = []
        for r in d["rules"]:
            if self.reaches_stub(applied.o, self.closure(applied.o, scope, r)):
                reach.append(f"{self.cid}.{r['id']}")
        for u in sorted(self.unchecked):
            self.warnings.append(CheckWarning("unchecked_read", u[0], f"{u[1]}: {u[2]}"))
        return Outcome(draft=d, applied=applied, stubs=list(self.stubs.values()), dropped=self.dropped,
                       cleared_skips=self.cleared, warnings=self.warnings, unchecked_reads=len(self.unchecked),
                       rules_reaching_stub=reach, rounds=rnd, lost=None)


def _lost(text: str) -> Outcome:
    return Outcome(draft={}, applied=None, stubs=[], dropped=[], cleared_skips=[], warnings=[],
                   unchecked_reads=0, rules_reaching_stub=[], rounds=0, lost=text)


def check_and_fix(raw: dict, o: "O", rules: list["Rule"], chunk: "Chunk") -> Outcome:
    """[S29] `raw` is the parsed model JSON object. Runs strip_runner_keys, from_dict, normalize_draft, then the check rounds to a fixpoint; stub or drop failed parts; never mutate inputs."""
    o = copy.deepcopy(o)
    rules = list(rules)
    stripped = _draft.strip_runner_keys(raw)
    try:
        dr = _draft.from_dict(stripped)
    except _draft.DraftFormatError as e:
        return _lost(str(e) or "bad draft shape")
    if dr.no_rule_reason is not None and not isinstance(dr.no_rule_reason, str):
        return _lost("no_rule_reason must be text or null")
    if not _txt(dr.chunk_id):
        return _lost("chunk_id is missing")
    if not dr.rules and not _txt(dr.no_rule_reason):
        return _lost("no rules and no no_rule_reason")
    nd, ws = _draft.normalize_draft(dr, o, rules, chunk.id)
    run = _Run(raw, o, rules, chunk)
    def _wpart(w) -> str:
        pt = w.part
        if pt.startswith("rule:"):
            return f"{chunk.id}.{pt[5:]}"
        return pt.split(":", 1)[1] if ":" in pt else pt
    run.warnings = [CheckWarning(w.kind, _wpart(w), w.detail) for w in ws]
    run.d = nd.to_dict()
    run.d["chunk_id"] = chunk.id
    return run.run()
