"""Stage 0: build O from DB tables, tool schemas and tags. Contract: stage0.md."""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from v5 import ontology
from v5.ontology import names

if TYPE_CHECKING:
    from v5.envload import DomainInputs
    from v5.ontology import O
    from v5.tagger import TagResult

FALLBACK_EVENTS: frozenset[str] = frozenset(
    {"row_ignored", "table_key_ignored", "tool_unclear", "answer_unusable"}
)

MAP_KEYS = 20
FK_OVERLAP = 0.9
_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SCHEMA_TYPES = {"string": "string", "integer": "integer", "number": "number",
                 "boolean": "boolean", "object": "object", "array": "list"}
RESPOND_ABOUT = "Generic action, in every domain: the agent's message to the user (text)."


class Stage0Error(ValueError):
    problems: list[str]

    def __init__(self, problems):
        if isinstance(problems, str):
            problems = [problems]
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


# ------------------------------------------------------------------ types

def _vtype(vals: list) -> str:
    if not vals:
        return "any"
    if all(isinstance(v, bool) for v in vals):
        return "boolean"
    if any(isinstance(v, bool) for v in vals):
        return "any"
    if all(isinstance(v, int) for v in vals):
        return "integer"
    if all(isinstance(v, (int, float)) for v in vals):
        return "number"
    if all(isinstance(v, str) for v in vals):
        return "string"
    if all(isinstance(v, dict) for v in vals):
        return "object"
    if all(isinstance(v, list) for v in vals):
        return "list"
    return "any"


class _Spec:
    def __init__(self, raw: str, entries: list, parent: "_Spec | None", path: str | None):
        self.raw = raw
        self.entries = entries  # [(key, record dict)]
        self.parent = parent
        self.path = path
        self.fields: list[list] = []  # [path, vt]
        self.vals: dict[str, list] = {}
        self.name = ""
        self.id_field = ""
        self.fks: dict[str, str] = {}


def _union(dicts: list) -> list:
    seen: dict = {}
    for d in dicts:
        for k in d:
            seen.setdefault(k, None)
    return list(seen)


def _no_dots(keys) -> None:
    for k in keys:
        if "." in str(k) or "[]" in str(k):
            raise Stage0Error("field key with '.'")


def _analyze(spec: _Spec, queue: list) -> None:
    def emit(path, vals):
        spec.fields.append([path, _vtype(vals)])
        spec.vals[path] = vals

    def elements(path, elems):  # path ends with []
        if elems and all(isinstance(e, dict) for e in elems):
            keys = _union(elems)
            _no_dots(keys)
            if len(keys) > MAP_KEYS or any(not _KEY_RE.match(str(k)) for k in keys):
                elements(path, [v for e in elems for v in e.values() if v is not None])
                return
            for k in keys:
                visit(f"{path}.{k}", [e[k] for e in elems if e.get(k) is not None])
        else:
            emit(path, elems)

    def visit(path, vals):
        emit(path, vals)
        if not vals:
            return
        if all(isinstance(v, dict) for v in vals):
            ents = [(k, v) for d in vals for k, v in d.items()]
            if ents and all(isinstance(v, dict) for _, v in ents):
                cand = _union([v for _, v in ents])
                if any(all(v.get(f) == k for k, v in ents) for f in cand):
                    queue.append(_Spec(path.split(".")[-1].replace("[]", ""), ents, spec, path))
                    return
            keys = _union(vals)
            if len(keys) > MAP_KEYS or any(not _KEY_RE.match(str(k)) for k in keys):
                elements(path + "[]", [v for d in vals for v in d.values() if v is not None])
            else:
                for k in keys:
                    visit(f"{path}.{k}", [d[k] for d in vals if d.get(k) is not None])
        elif all(isinstance(v, list) for v in vals):
            elements(path + "[]", [e for lst in vals for e in lst if e is not None])

    recs = [r for _, r in spec.entries]
    _no_dots(_union(recs))
    for k in _union(recs):
        visit(k, [r[k] for r in recs if r.get(k) is not None])


def _get(rec: Any, path: str) -> Any:
    for part in path.split("."):
        if not isinstance(rec, dict) or part not in rec:
            return None
        rec = rec[part]
    return rec


def _build_types(tables: dict) -> list[_Spec]:
    specs: list[_Spec] = []
    for stem, tbl in tables.items():
        if not isinstance(tbl, dict) or not all(isinstance(r, dict) for r in tbl.values()):
            raise Stage0Error(f"table {stem!r} is not {{key: record}} of objects")
        specs.append(_Spec(stem, list(tbl.items()), None, None))
    i = 0
    while i < len(specs):
        _analyze(specs[i], specs)
        i += 1
    taken: set[str] = set()
    for s in specs:
        s.name = names.type_name(s.raw, taken, parent=s.parent.name if s.parent else None)
        taken.add(s.name)
    for s in specs:
        for p, vt in s.fields:
            if "[]" in p or vt in ("object", "list"):
                continue
            if all(isinstance(_get(r, p), str) and _get(r, p) == k for k, r in s.entries):
                s.id_field = p
                break
        if not s.id_field:
            f = f"{s.name}_id"
            if f in {p for p, _ in s.fields}:
                f += "_2"
            s.fields.append([f, "string"])
            s.id_field = f
    ids = {s.name: {k for k, _ in s.entries} for s in specs}
    for s in specs:
        for p, vt in s.fields:
            if vt != "string" or p == s.id_field:
                continue
            vals = {v for v in s.vals.get(p, []) if isinstance(v, str)}
            if not vals:
                continue
            hits = [n for n, idset in ids.items() if len(vals & idset) / len(vals) >= FK_OVERLAP]
            if len(hits) == 1:
                s.fks[p] = hits[0]
    return specs


# ------------------------------------------------------------------ tools

def _resolve(node: Any) -> Any:
    """The effective schema node (single non-null anyOf / oneOf member)."""
    if not isinstance(node, dict):
        return {}
    for key in ("anyOf", "oneOf"):
        mem = node.get(key)
        if isinstance(mem, list):
            nn = [m for m in mem if not (isinstance(m, dict) and m.get("type") == "null")]
            if len(nn) == 1:
                return _resolve(nn[0])
            return {}
    return node


def _arg_vt(node: dict) -> str:
    t = node.get("type")
    if isinstance(t, list):
        nn = [x for x in t if x != "null"]
        t = nn[0] if len(nn) == 1 else None
    if isinstance(t, str):
        return _SCHEMA_TYPES.get(t, "any")
    return "any"


def _enum(node: dict, orig: Any):
    for n in (node, orig):
        e = n.get("enum") if isinstance(n, dict) else None
        if isinstance(e, list):
            e = [x for x in e if x is not None]
            if e and all(isinstance(x, (str, int, float, bool)) for x in e):
                return e
    return None


def _args(params: Any) -> tuple[list[dict], dict[str, bool]]:
    args: list[dict] = []
    req: dict[str, bool] = {}
    if not isinstance(params, dict):
        return args, req

    def add(path, orig, required, leaf=False):
        node = _resolve(orig)
        vt = _arg_vt(node)
        a = {"path": path, "value_type": vt}
        en = _enum(node, orig)
        if en is not None:
            a["enum"] = en
        args.append(a)
        req[path] = required
        if leaf:
            return
        if vt == "object":
            props = node.get("properties")
            if isinstance(props, dict):
                rl = node.get("required") if isinstance(node.get("required"), list) else []
                for k, sub in props.items():
                    add(f"{path}.{k}", sub, required and k in rl)
        elif vt == "list":
            it = _resolve(node.get("items"))
            ivt = _arg_vt(it)
            if ivt == "object":
                props = it.get("properties")
                if isinstance(props, dict):
                    for k, sub in props.items():
                        add(f"{path}[].{k}", sub, False)
            elif it:
                add(path + "[]", node.get("items"), False, leaf=ivt == "list")

    props = params.get("properties")
    if isinstance(props, dict):
        rl = params.get("required") if isinstance(params.get("required"), list) else []
        for k, sub in props.items():
            add(k, sub, k in rl)
    return args, req


def _trials(seg: str) -> list[str]:
    words = seg.split("_")
    out = [seg, names.singular(seg)]
    for i in range(1, len(words) - 1):
        w = "_".join(words[i:])
        out += [w, names.singular(w)]
    return out


def _refers(path: str, vt: str, name_map: dict[str, set]) -> str | None:
    if vt not in ("string", "integer"):
        return None
    seg = path.split(".")[-1].replace("[]", "")
    for t in _trials(seg):
        ts = name_map.get(t)
        if ts and len(ts) == 1:
            return next(iter(ts))
    return None


def _line(event: str, tool: str, detail: str) -> str:
    return f"stage0: {event}: {tool}: {detail}"


def _effect(tag, args: list[dict], req: dict, type_names: set[str]):
    """-> (effect dict or None, detail)."""
    t = getattr(tag, "tag", None) if tag is not None else None
    if t is None:
        return None, "tag missing"
    if t == "unclear":
        return None, "tag unclear"
    if t == "update":
        ta = tag.target_arg
        a = next((x for x in args if isinstance(ta, str) and x["path"] == ta), None)
        if a is None:
            return None, "update: target_arg is not an arg of the tool"
        if a["value_type"] == "list" or "[]" in a["path"]:
            return None, "update: target_arg is a list"
        if a.get("refers_to") is None:
            return None, "update: target_arg has no refers_to"
        if not (isinstance(tag.target_type, str) and tag.target_type == a["refers_to"]):
            return None, "update: refers_to differs from target_type"
        if not req.get(a["path"]):
            return None, "update: target_arg is not required"
        return {"effect": "update", "target_type": a["refers_to"], "target_arg": a["path"],
                "target_source": "tagged"}, ""
    if t == "create":
        tt = tag.target_type
        if not (isinstance(tt, str) and tt in type_names):
            return None, "create: target_type is not a type in O"
        return {"effect": "create", "target_type": tt, "target_arg": None, "target_source": None}, ""
    return None, f"tag '{t}' is not read, update or create"


# ------------------------------------------------------------------ build

def build_o(inputs: DomainInputs, tags: TagResult) -> tuple[O, list[str]]:
    """Make O and the Stage 0 log lines (tagger lines first). Deterministic. Raises Stage0Error on bad inputs."""
    tables = inputs.tables
    if not isinstance(tables, dict):
        raise Stage0Error("tables is not a dict")
    specs = _build_types(tables)

    schemas = inputs.tool_schemas
    if schemas is None:
        raise Stage0Error("tool_schemas is None")
    if not isinstance(schemas, list):
        raise Stage0Error("tool_schemas is not a list")
    reals: list[str] = []
    for s in schemas:
        fn = s.get("function") if isinstance(s, dict) else None
        nm = fn.get("name") if isinstance(fn, dict) else None
        if not isinstance(nm, str) or not nm:
            raise Stage0Error(f"tool schema without a usable name: {s!r}")
        if nm in reals:
            raise Stage0Error(f"tool name used twice: {nm}")
        reals.append(nm)
    tmap = names.tool_names(reals)

    name_map: dict[str, set] = {}
    for s in specs:
        name_map.setdefault(s.id_field.split(".")[-1].replace("[]", ""), set()).add(s.name)
        for p, tn in s.fks.items():
            name_map.setdefault(p.split(".")[-1].replace("[]", ""), set()).add(tn)
    type_names = {s.name for s in specs}
    by_name = {s.name: s for s in specs}

    tools: list[dict] = []
    log: list[str] = []
    unknown: list[str] = []
    n_write = 0
    for real, sch in zip(reals, schemas):
        fn = sch["function"]
        args, req = _args(fn.get("parameters"))
        for a in args:
            a["refers_to"] = _refers(a["path"], a["value_type"], name_map)
            a["owner"] = False
        tag = tags.tags.get(real) if tags.source != "none" else None
        tool: dict = {"name": tmap[real], "writes": False, "kind": "read", "args": args}
        if tmap[real] != real:
            tool["original"] = real
        desc = fn.get("description")
        if isinstance(desc, str) and desc:
            tool["about"] = desc
        if not (tag is not None and getattr(tag, "tag", None) == "read"):
            n_write += 1
            tool["writes"] = True
            tool["kind"] = "write"
            eff, detail = _effect(tag, args, req, type_names)
            if eff is None:
                tool.update(effect=None, target_type=None, target_arg=None, target_source=None)
                unknown.append(real)
                log.append(_line("effect_unknown", real, detail))
            else:
                tool.update(eff)
                if eff["effect"] == "create":
                    fks = {v for p, v in by_name[eff["target_type"]].fks.items() if "[]" not in p}
                    cand = [a for a in args if "[]" not in a["path"] and a["refers_to"] in fks]
                    if len(cand) == 1:
                        cand[0]["owner"] = True
        for a in args:
            if a["refers_to"] is None:
                del a["refers_to"]
        tools.append(tool)
    log.append("stage0: effect unknown: %d of %d write tools: %s" % (len(unknown), n_write, ", ".join(unknown)))
    tools.append({"name": "respond", "writes": False, "kind": "respond",
                  "args": [{"path": "text", "value_type": "string", "owner": False}], "about": RESPOND_ABOUT})

    types: list[dict] = []
    for s in specs:
        d: dict = {"name": s.name, "id_field": s.id_field,
                   "fields": [{"path": p, "value_type": v} for p, v in s.fields],
                   "foreign_keys": dict(s.fks)}
        if s.parent is not None:
            d["nested_in"] = {"type": s.parent.name, "path": s.path}
        if s.raw != s.name:
            d["original"] = s.raw
        types.append(d)

    taken: set[str] = set(s.name for s in specs)
    items: list[dict] = []

    def item(name: str, kind: str, **kw):
        items.append({"name": name, "kind": kind, "provenance": "layer0", "sentences": [],
                      "derived_from": [], **kw})

    def new_name(prefix, path):
        n = names.item_name(prefix, path, taken)
        taken.add(n)
        return n

    for t in tools:
        if t["kind"] == "respond":
            continue
        if t.get("effect") == "update":
            item(new_name(t["name"], "target"), "target_id", tool=t["name"])
        item(new_name(t["name"], "ok_call"), "log_event", tool=t["name"], arg=None, ok=True)
        for a in t["args"]:
            if "refers_to" in a:
                item(new_name(t["name"], a["path"] + "_ok_call"), "log_event",
                     tool=t["name"], arg=a["path"], ok=True)
    for t in tools:
        for a in t["args"]:
            item(new_name(t["name"], a["path"]), "call_arg", tool=t["name"], path=a["path"])
    for s in specs:
        for p, vt in s.fields:
            if vt in ("object", "list"):
                continue
            item(new_name(s.name, p), "db_field", type=s.name, path=p)

    d = {"schema_version": 1, "domain": inputs.domain, "about": None, "types": types,
         "subtypes": [], "tools": tools, "items": items}
    try:
        o = ontology.from_dict(d)
    except ontology.OntologyFormatError as e:
        raise Stage0Error(list(e.problems)) from e
    probs = ontology.validate(o, content_check=None)
    if probs:
        raise Stage0Error([str(p) for p in probs])
    return o, list(tags.log) + log
