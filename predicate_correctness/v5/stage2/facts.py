"""Stage 2: facts.json. Name closure, stubs, parts (B14-B24, B32-B38)."""
from __future__ import annotations

import re

from v5 import formula
from v5.stage2.files import sort_sentences

def kv(it, key):
    """Kind key of an item: attribute first, then `extra` (AR-G2-1)."""
    v = getattr(it, key, None)
    if v is None:
        ex = getattr(it, "extra", None)
        if isinstance(ex, dict):
            v = ex.get(key)
    return v


SOURCE_ORDER = ("database", "event", "arguments", "structure", "question")


def bind_rows(o, action: str, type_name: str) -> list[tuple[str, str, str | None]]:
    tool = next((t for t in o.tools if t.name == action), None)
    if tool is None or tool.kind == "respond":
        return []
    rows = []
    for a in tool.args:
        vt = str(a.value_type)
        if a.refers_to == type_name and not (vt == "list" or vt.startswith("list") or vt.startswith("array")):
            rows.append(("arg", a.path, None))
    if rows:
        return rows
    if tool.writes and tool.effect == "update" and tool.target_type:
        ty = next((t for t in o.types if t.name == tool.target_type), None)
        if ty is not None:
            for fpath, target in sorted(ty.foreign_keys.items()):
                if target == type_name:
                    rows.append(("fk", tool.target_arg, fpath))
    return rows


class Ctx:
    def __init__(self, o):
        self.o = o
        self.items = {i.name: i for i in o.items}
        self.subtypes = {s.name: s for s in o.subtypes}
        self.types = {t.name: t for t in o.types}
        self.tools = {t.name: t for t in o.tools}
        self.scope = formula.Scope.from_o(o)
        self._direct: dict[str, list[str]] = {}
        self._closure: dict[str, frozenset] = {}

    def known(self, name):
        return name in self.items and self.items[name].kind != "helper" or name in self.subtypes

    def kind(self, name):
        if name in self.subtypes:
            return "subtype"
        it = self.items.get(name)
        return it.kind if it is not None and it.kind != "helper" else None

    def rec(self, name):
        return self.subtypes.get(name) or self.items.get(name)

    def is_broken(self, name) -> bool:
        if name in self.subtypes:
            return bool(self.subtypes[name].broken)
        it = self.items.get(name)
        return bool(it is not None and kv(it, "broken"))

    def broken_reason(self, name) -> str:
        r = self.subtypes[name].broken_reason if name in self.subtypes else kv(self.items[name], "broken_reason")
        return r or "broken"

    def expr_names(self, text) -> list[str]:
        if not text:
            return []
        try:
            return [n for n in formula.names_used(text, self.scope) if self.known(n)]
        except formula.FormulaSyntaxError:
            return []

    def direct(self, name) -> list[str]:
        if name in self._direct:
            return self._direct[name]
        out: list[str] = []
        if name in self.subtypes:
            st = self.subtypes[name]
            if st.parent in self.subtypes:
                out.append(st.parent)
            if "item" in st.test:
                out.append(st.test["item"])
            else:
                out += self.expr_names(st.test.get("expr"))
        elif name in self.items:
            it = self.items[name]
            if it.kind == "code":
                out += self.expr_names(kv(it, "expr"))
            elif it.kind == "non_code":
                out += self.expr_names(kv(it, "skip"))
                out += [k for k in (kv(it, "key_args") or []) if self.known(k)]
        out = [n for n in dict.fromkeys(out) if self.known(n)]
        self._direct[name] = out
        return out

    def closure(self, name) -> frozenset:
        """Name itself plus every item/subtype it reaches."""
        if name in self._closure:
            return self._closure[name]
        seen: set[str] = set()
        stack = [name]
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            stack += self.direct(n)
        res = frozenset(n for n in seen if self.known(n))
        self._closure[name] = res
        return res

    def closure_of(self, names) -> frozenset:
        out: set[str] = set()
        for n in names:
            out |= self.closure(n)
        return frozenset(out)

    def part_questions(self, name) -> dict[str, list[str]]:
        """B19: part id -> non_code items its own expr reaches (code and subtype only)."""
        def nc(names):
            return sorted(n for n in self.closure_of(names) if self.kind(n) == "non_code")
        if name in self.subtypes:
            st = self.subtypes[name]
            own = [st.test["item"]] if "item" in st.test else self.expr_names(st.test.get("expr"))
            out = {"a": nc(own)}
            if st.parent in self.subtypes:
                out["p"] = nc([st.parent])
            return out
        it = self.items.get(name)
        if it is not None and it.kind == "code":
            return {"a": nc(self.expr_names(kv(it, "expr")))}
        return {}

    def several_questions(self, name) -> bool:
        pq = self.part_questions(name)
        return any(len(v) > 1 for v in pq.values()) or sum(1 for v in pq.values() if v) > 1

    def texts(self, clos) -> str:
        parts = []
        for n in clos:
            if n in self.subtypes:
                parts.append(str(self.subtypes[n].test.get("expr") or ""))
            elif n in self.items and self.items[n].kind == "code":
                parts.append(str(kv(self.items[n], "expr") or ""))
        return "\n".join(parts)

    def source_of(self, names) -> str:
        """B15 for code and subtype text: first match."""
        clos = self.closure_of(names)
        kinds = {self.kind(n) for n in clos}
        text = self.texts(clos)
        if "non_code" in kinds:
            return "question"
        if "log_event" in kinds or re.search(r"\bevents\s*\(", text):
            return "event"
        if "db_field" in kinds or re.search(r"\b(db|db_all|shown|shown_all)\b", text):
            return "database"
        if kinds & {"call_arg", "target_id"} or re.search(r"\bargs\b", text):
            return "arguments"
        return "structure"

    def base_type(self, name) -> str | None:
        seen = set()
        while name in self.subtypes and name not in seen:
            seen.add(name)
            name = self.subtypes[name].parent
        return name

    def bound_type(self, name) -> str | None:
        """Type X a bare name needs a binding for, or None."""
        if name in self.subtypes:
            return self.base_type(name)
        it = self.items.get(name)
        if it is None:
            return None
        if it.kind == "db_field":
            return kv(it, "type")
        if it.kind == "log_event" and kv(it, "arg"):
            tool = self.tools.get(kv(it, "tool"))
            if tool is not None:
                for a in tool.args:
                    if a.path == kv(it, "arg"):
                        return a.refers_to
        return None

    def unbound(self, atom, action) -> bool:
        for n in self.closure(atom):
            x = self.bound_type(n)
            if x is not None and len(bind_rows(self.o, action, x)) != 1:
                return True
        return False


def stub_part(name, reason, bv):
    return {"source": "structure", "expr": f"v5_broken('{name}')", "question": None,
            "if_nonexistent": bv, "about": reason, "log_event": None}


def missing_text(bv: bool) -> str:
    return f"A missing or failed part takes the blocking value ({'true' if bv else 'false'})."


def build_fact(cx: Ctx, name: str, bv: bool, twin_of: str | None, kmap: dict, stub, policy: list[str]) -> dict:
    """`name` is the base item name; `stub` is None or (reason, by)."""
    kind = cx.kind(name) or "code"
    def part(source, expr, question=None, ifn=bv, log_event=None):
        return {"source": source, "expr": expr, "question": question, "if_nonexistent": ifn,
                "about": None, "log_event": log_event}
    if stub is not None:
        parts = {"a": stub_part(name, stub[0], bv)}
        combine = "a"
        stub_obj = {"reason": stub[0], "by": stub[1]}
    else:
        stub_obj = None
        combine = "a"
        parts = {}
        if name in cx.subtypes:
            st = cx.subtypes[name]
            if "item" in st.test:
                expr = st.test["item"]
            else:
                expr = st.test.get("expr")
            pq = cx.part_questions(name)
            src = cx.source_of([expr]) if "item" in st.test else _src_expr(cx, expr)
            parts["a"] = part(src, expr, _qid(pq["a"], kmap))
            if st.parent in cx.subtypes:
                parts["p"] = part(cx.source_of([st.parent]), st.parent, _qid(pq["p"], kmap))
                combine = "a AND p" if parts["p"]["source"] == "question" else "p AND a"
        else:
            it = cx.items[name]
            k = it.kind
            if k == "db_field":
                parts["a"] = part("database", None)
            elif k in ("call_arg", "target_id"):
                parts["a"] = part("arguments", None)
            elif k == "log_event":
                parts["a"] = part("event", None, log_event={"tool": kv(it, "tool"), "arg": kv(it, "arg"), "ok": kv(it, "ok")})
            elif k == "code":
                expr = kv(it, "expr")
                parts["a"] = part(_src_expr(cx, expr), expr, _qid(cx.part_questions(name)["a"], kmap))
            elif k == "non_code":
                parts["a"] = part("question", None, kmap.get(name))
                skip = kv(it, "skip")
                if skip:
                    parts["b"] = part(_src_expr(cx, skip), skip, None, False)
                    combine = "b OR a" if kv(it, "skip_value") else "NOT b AND a"
    srcs = {p["source"] for p in parts.values()}
    return {"item": name, "kind": kind, "sources": [s for s in SOURCE_ORDER if s in srcs],
            "parts": parts, "combine": combine, "blocking_value": bv, "rules": [],
            "policy": policy, "missing": missing_text(bv), "stub": stub_obj}


def _qid(ks, kmap):
    return kmap.get(ks[0]) if len(ks) == 1 else None


def _src_expr(cx: Ctx, expr) -> str:
    names = cx.expr_names(expr)
    clos = cx.closure_of(names)
    kinds = {cx.kind(n) for n in clos}
    text = (expr or "") + "\n" + cx.texts(clos)
    if "non_code" in kinds:
        return "question"
    if "log_event" in kinds or re.search(r"\bevents\s*\(", text):
        return "event"
    if "db_field" in kinds or re.search(r"\b(db|db_all|shown|shown_all)\b", text):
        return "database"
    if kinds & {"call_arg", "target_id"} or re.search(r"\bargs\b", text):
        return "arguments"
    return "structure"
