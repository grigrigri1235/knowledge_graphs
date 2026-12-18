"""Stage 0 of v5 rule extraction: build O layer 0 from a domain's DB data files and tool schemas. Code only, no LLM.

    python -m tracker.extract.stage0 --domain <name>        # writes data/v5/<domain>/O0.json

Input: <env root>/<domain>/data/*.json (each top-level file maps id -> record) and <env root>/<domain>/tools/*.py
(classes with get_info(), a JSON function schema). Output: an Ontology (see specs/O_format.md) with types, tools and
the four layer 0 item kinds (db_field, call_arg, target_id, log_event). Nothing here names a domain.

Methods (each also written to Ontology.about and returned in the log):
  types       one type per top-level file; a dict whose entries all carry their own key in one field (a "keyed
              record map", e.g. payment_methods{id -> {id: ...}}) becomes a nested type. Other dicts are structs
              (their keys become path parts) or free-key maps (path part "[]") when a key is not an identifier or
              there are more than MAP_KEYS distinct keys. Lists flatten to "[]" paths.
  id field    the field whose value equals the record key in every record; if none, a field "<type>_id" is added.
  enum        a string field with 2..ENUM_MAX distinct values, seen at least ENUM_MIN_RATIO times per value.
  foreign key a string field whose distinct values lie (>= FK_OVERLAP) in the ids of one type. Value overlap only.
  args        flattened from the JSON schema (objects: dotted, arrays: "[]"). refers_to: the arg's last name part
              (or its singular, or a 2+ part suffix) equals the id field or foreign-key field name of exactly one type.
  read/write  tags come from `tags=` (dict) or `tagger=` (callable, e.g. tracker.extract.tagger.make_tagger: an LLM
              reads each tool's name, description and argument schema). No file is read. A tool without a valid
              tag is write (fail closed). Every tool is a possible rule action: kind "read" or "write". A generic
              action `respond(text)` (kind "respond": the agent's message to the user) is added to every domain.
  safe names  tool and type names (and the path parts in item names) are mapped to lower snake_case (safe_name):
              camelCase -> camel_case, other characters -> "_". The source name is kept in `original` when it
              differs. Field and arg paths stay the real keys (they read the data and the call's arguments).
  effect      target type = (1) a type that no arg refers to but whose foreign keys cover >= 2 of the types the args
              refer to (a "junction" row, e.g. loan for member + book), else (2) the first type named in the tool name,
              else its description, else the one type its non-list id args refer to. A non-list arg that refers to it -> update (target_arg); none -> create.
  owner       create tools only: the one non-list arg whose type the written type points to with a non-list foreign key.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import keyword
import logging
import os
import pkgutil
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

from tracker.extract import ontology as O
from tracker.extract import tagger as T

_LOG = logging.getLogger(__name__)

PC_ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = PC_ROOT / "data" / "v5"
TOOL_TABLE = PC_ROOT / "data" / "tool_table.json"
ENV_PACKAGE = "tau_bench.envs"        # where domain env folders live (data/ and tools/)

ENUM_MAX = 10          # a string field with at most this many distinct values gets an enum
ENUM_MIN_RATIO = 3     # ... when it was seen at least this many times per distinct value
ENUM_MAX_LEN = 40      # ... and no value is longer than this
MAP_KEYS = 20          # a dict with more distinct keys than this is a free-key map
FK_OVERLAP = 0.9       # share of a field's distinct values that must be ids of one type
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


# ------------------------------------------------------------------------------------------------ small helpers

def singular(w: str) -> str:
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("sses"):
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss") and len(w) > 2:
        return w[:-1]
    return w


def safe_name(raw: str) -> str:
    """Any name -> lower snake_case identifier: getUserDetails -> get_user_details, HTTPCode -> http_code,
    "user-id" -> user_id. A leading digit gets "n_" in front; an empty result is "x"."""
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", str(raw))
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).lower()
    s = re.sub(r"_+", "_", s).strip("_") or "x"
    return f"n_{s}" if s[0].isdigit() else s


def mangle(path: str) -> str:
    """Path -> the part of an item name: parts made safe, "." -> "__", "[]" dropped."""
    return "__".join(safe_name(p) for p in path.replace("[]", "").split("."))


def join(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def vtype(v: Any) -> str:
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, int):
        return "integer"
    if isinstance(v, float):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, dict):
        return "object"
    if isinstance(v, list):
        return "list"
    return "any"


def merge_types(types: Iterable[str]) -> str:
    ts = {t for t in types if t != "any"}
    if not ts:
        return "any"
    if len(ts) == 1:
        return next(iter(ts))
    if ts <= {"integer", "number"}:
        return "number"
    return "any"


# ------------------------------------------------------------------------------------------------ record analysis

class Walk:
    """Stats over many records of one type: per path the value types, the string values and the count."""

    def __init__(self) -> None:
        self.types: Dict[str, Set[str]] = {}
        self.strings: Dict[str, Counter] = {}
        self.count: Dict[str, int] = {}
        self.nested: List[Tuple[str, str, Dict[str, dict]]] = []   # (path, id field, key -> record)

    def note(self, path: str, vals: List[Any]) -> None:
        self.types.setdefault(path, set()).update(vtype(v) for v in vals)
        self.count[path] = self.count.get(path, 0) + len(vals)
        strs = [v for v in vals if isinstance(v, str)]
        if strs:
            self.strings.setdefault(path, Counter()).update(strs)


def key_field(dicts: List[dict]) -> Optional[str]:
    """The field whose value equals the entry key in every entry of every dict (a keyed record map)."""
    entries = [(k, v) for d in dicts for k, v in d.items()]
    if not entries or not all(isinstance(v, dict) for _, v in entries):
        return None
    first = entries[0][1]
    for f in first:
        if all(v.get(f) == k for k, v in entries):
            return f
    return None


def is_free_map(dicts: List[dict]) -> bool:
    keys: List[str] = []
    for d in dicts:
        for k in d:
            if k not in keys:
                keys.append(k)
    return any(not IDENT.match(k) for k in keys) or len(keys) > MAP_KEYS


def observe(w: Walk, vals: List[Any], path: str) -> None:
    vals = [v for v in vals if v is not None]
    if not vals:
        w.note(path, [])
        w.types.setdefault(path, set()).add("any")
        return
    if path:
        w.note(path, vals)
    dicts = [v for v in vals if isinstance(v, dict)]
    lists = [v for v in vals if isinstance(v, list)]
    if dicts:
        f = key_field(dicts) if path else None
        if f:
            w.nested.append((path, f, {k: v for d in dicts for k, v in d.items()}))
        elif path and is_free_map(dicts):
            observe(w, [x for d in dicts for x in d.values()], path + "[]")
        else:
            keys: List[str] = []
            for d in dicts:
                for k in d:
                    if k not in keys:
                        keys.append(k)
            for k in keys:
                observe(w, [d[k] for d in dicts if k in d], join(path, k))
    if lists:
        elems: List[Any] = []

        def flat(x: Any) -> None:
            for y in x:
                flat(y) if isinstance(y, list) else elems.append(y)
        for l in lists:
            flat(l)
        observe(w, elems, path + "[]")


def analyze_records(records: List[dict]) -> Walk:
    w = Walk()
    observe(w, records, "")
    return w


def field_list(w: Walk, id_field: str, fk_paths: Set[str], log: List[str], tname: str) -> List[O.Field]:
    fields: List[O.Field] = []
    for path, ts in w.types.items():
        vt = merge_types(ts)
        if path.endswith("[]") and vt in ("object", "list"):
            continue                                        # the element container itself is not a field
        enum = None
        c = w.strings.get(path)
        if (vt == "string" and c and path != id_field and path not in fk_paths
                and 2 <= len(c) <= ENUM_MAX and sum(c.values()) >= ENUM_MIN_RATIO * len(c)
                and all(len(s) <= ENUM_MAX_LEN for s in c)):
            enum = sorted(c)
        fields.append(O.Field(path=path, value_type=vt, enum=enum))
    return fields


# ------------------------------------------------------------------------------------------------ types

def build_types(tables: Dict[str, Dict[str, dict]], log: List[str]) -> List[O.Type]:
    specs: List[Dict[str, Any]] = []     # name, records, keys, nested_in
    taken: Set[str] = set()

    def name_for(base: str, parent: Optional[str]) -> str:
        n = singular(safe_name(base))
        if n in O.RESERVED or n in taken or not O._NAME.match(n):
            n = f"{parent}_{n}" if parent and O._NAME.match(f"{parent}_{n}") else f"t_{n}"
        taken.add(n)
        return n

    def add(name: str, records: Dict[str, dict], nested_in: Optional[Dict[str, str]], key_f: Optional[str],
            original: str) -> None:
        w = analyze_records(list(records.values()))
        if key_f is None:                                   # find the id field: equals the key in every record
            for f in (w.types if records else {}):
                if "." not in f and "[]" not in f and all(r.get(f) == k for k, r in records.items()):
                    key_f = f
                    break
        synthetic = key_f is None
        if synthetic:
            key_f = f"{name}_id"
            while key_f in w.types:
                key_f = f"{key_f}_"
            log.append(f"type {name}: no field equals the record key; added field {key_f} (the key)")
        specs.append({"name": name, "records": records, "walk": w, "id_field": key_f, "synthetic": synthetic,
                      "nested_in": nested_in, "original": original})
        for path, f, entries in w.nested:
            leaf = path.split(".")[-1]
            add(name_for(leaf, name), entries, {"type": name, "path": path}, f, leaf)

    for stem, table in tables.items():
        add(name_for(stem, None), table, None, None, stem)

    ids: Dict[str, Set[str]] = {s["name"]: set(s["records"]) for s in specs}
    fks = find_foreign_keys(specs, ids, log)
    types: List[O.Type] = []
    for s in specs:
        fk = fks[s["name"]]
        fields = field_list(s["walk"], s["id_field"], set(fk), log, s["name"])
        if s["synthetic"]:
            fields.insert(0, O.Field(path=s["id_field"], value_type="string"))
        types.append(O.Type(name=s["name"], id_field=s["id_field"], fields=fields, foreign_keys=fk,
                            nested_in=s["nested_in"], original=s["original"] if s["original"] != s["name"] else None))
        enums = [f"{f.path}={len(f.enum)}" for f in fields if f.enum]
        log.append(f"type {s['name']}: {len(fields)} fields, {len(s['records'])} records, enums: {enums or 'none'}")
    return types


def find_foreign_keys(specs: List[dict], ids: Dict[str, Set[str]], log: List[str]) -> Dict[str, Dict[str, str]]:
    out: Dict[str, Dict[str, str]] = {}
    for s in specs:
        fk: Dict[str, str] = {}
        for path, c in s["walk"].strings.items():
            if path == s["id_field"] or len(c) == 0:
                continue
            vals = set(c)
            scored = []
            for tn, idset in ids.items():
                hit = len(vals & idset)
                if hit and hit / len(vals) >= FK_OVERLAP:
                    scored.append((hit / len(vals), hit, tn))
            if not scored:
                continue
            scored.sort(reverse=True)
            best = [x for x in scored if x[:2] == scored[0][:2]]
            if len(best) > 1:
                leaf = path.split(".")[-1].replace("[]", "")
                named = [x for x in best if x[2] in leaf]
                if len(named) != 1:
                    log.append(f"foreign key {s['name']}.{path}: ambiguous between {[x[2] for x in best]}; skipped")
                    continue
                best = named
            fk[path] = best[0][2]
            log.append(f"foreign key {s['name']}.{path} -> {best[0][2]} (overlap {best[0][0]:.2f} of {len(vals)} values)")
        out[s["name"]] = fk
    return out


# ------------------------------------------------------------------------------------------------ tools

def flatten_schema(schema: Dict[str, Any], path: str, out: List[O.Arg]) -> None:
    t = schema.get("type")
    if t == "object" and schema.get("properties"):
        for k, sub in schema["properties"].items():
            flatten_schema(sub, join(path, k), out)
    elif t == "array":
        items = schema.get("items") or {}
        flatten_schema(items, path + "[]", out)
    else:
        vt = {"string": "string", "integer": "integer", "number": "number", "boolean": "boolean",
              "object": "object"}.get(t, "any")
        enum = schema.get("enum")
        out.append(O.Arg(path=path, value_type=vt, enum=list(enum) if isinstance(enum, list) and enum else None))


def tool_args(info: Dict[str, Any]) -> List[O.Arg]:
    params = (info.get("function") or {}).get("parameters") or {}
    out: List[O.Arg] = []
    for k, sub in (params.get("properties") or {}).items():
        flatten_schema(sub, k, out)
    return out


def tag_write_tools(domain: str, tool_names: List[str], table_path: Path = TOOL_TABLE) -> Dict[str, bool]:
    """v4 opt-in ONLY, never a default: read/write labels from data/tool_table.json (changes_db). Not on the v5 path."""
    table = json.loads(Path(table_path).read_text())["domains"].get(domain, {}).get("tools", {})
    return {n: bool(table.get(n, {}).get("changes_db", False)) for n in tool_names}


def name_index(types: List[O.Type]) -> Dict[str, Set[str]]:
    """arg-name -> types: the id field name and every foreign-key field name (last path part) of each type."""
    idx: Dict[str, Set[str]] = {}

    def leaf(p: str) -> str:
        return safe_name(p.split(".")[-1].replace("[]", ""))
    for t in types:
        idx.setdefault(leaf(t.id_field), set()).add(t.name)
        for p, target in t.foreign_keys.items():
            idx.setdefault(leaf(p), set()).add(target)
    return idx


def refers_to(arg_path: str, idx: Dict[str, Set[str]]) -> Optional[str]:
    leaf = safe_name(arg_path.split(".")[-1].replace("[]", ""))
    parts = leaf.split("_")
    cands = [leaf, singular(leaf)]
    for i in range(1, len(parts) - 1):                       # suffix of 2+ parts: new_item_ids -> item_id
        suf = "_".join(parts[i:])
        cands += [suf, singular(suf)]
    for c in cands:
        ts = idx.get(c)
        if ts and len(ts) == 1:
            return next(iter(ts))
    return None


def types_in_text(text: str, types: List[O.Type]) -> List[str]:
    toks = [singular(t) for t in re.split(r"[^a-z0-9]+", text.lower()) if t]
    found: List[Tuple[int, str]] = []
    for t in types:
        seq = [singular(p) for p in t.name.lower().split("_")]
        for i in range(len(toks) - len(seq) + 1):
            if toks[i:i + len(seq)] == seq:
                found.append((i, t.name))
                break
    return [n for _, n in sorted(found)]


CREATE_WORDS = frozenset({"create", "creates", "add", "adds", "new", "make", "makes", "place", "places", "open",
                          "opens", "register", "registers", "issue", "issues", "submit", "submits", "book", "books",
                          "borrow", "borrows", "insert", "insert", "record", "records"})


def creates_row(name: str, description: str) -> bool:
    """The tool name's first word or the description's first word is a create verb."""
    first = [name.split("_")[0].lower()] + re.findall(r"[a-z]+", description.lower())[:1]
    return any(w in CREATE_WORDS for w in first)


def junction_type(args: List[O.Arg], types: List[O.Type], named: List[str]) -> Optional[str]:
    """A type no arg refers to, whose foreign keys cover >= 2 of the arg-referred types: the row a create writes."""
    referred = {a.refers_to for a in args if a.refers_to}
    best: List[Tuple[int, str]] = []
    for t in types:
        if t.name in referred:
            continue
        cover = len(referred & set(t.foreign_keys.values()))
        if cover >= 2:
            best.append((cover, t.name))
    if not best:
        return None
    top = max(c for c, _ in best)
    names = [n for c, n in best if c == top]
    if len(names) > 1:
        names = [n for n in names if n in named] or names
    return names[0] if len(names) == 1 else None


def build_tool(info: Dict[str, Any], name: str, writes: bool, types: List[O.Type], idx: Dict[str, Set[str]],
               log: List[str]) -> O.Tool:
    """One tool as an action. `name` is its safe name; the real name goes to `original` when it differs."""
    fn = info.get("function") or {}
    args = tool_args(info)
    for a in args:
        a.refers_to = refers_to(a.path, idx)
    tool = O.Tool(name=name, writes=writes, args=args, original=fn["name"] if fn["name"] != name else None)
    if not writes:
        log.append(f"tool {name}: read, refers_to={ {a.path: a.refers_to for a in args if a.refers_to} or None}")
        return tool
    flat = [a for a in args if a.refers_to and "[]" not in a.path]
    arg_types = [a.refers_to for a in flat]
    named = types_in_text(name, types) or types_in_text(fn.get("description", ""), types)
    junction = junction_type(args, types, named)
    given = [n for n in named if n in arg_types]    # a type the tool name/description names AND an arg identifies
    if given and junction and creates_row(name, fn.get("description", "")):
        given = []                                  # says it creates a row: the junction row is what is made
    if given:
        target = given[0]                           # an update of that row, not a create of a junction row
    elif junction:
        target = junction
    elif named:
        target = named[0]
    elif len(set(arg_types)) == 1:
        target = arg_types[0]
    else:
        if arg_types:
            target = arg_types[0]
            log.append(f"tool {name}: target type not clear from name/description/args; guessed {target}")
        else:                                       # no hint at all: no made-up target; the guard fails closed
            log.append(f"tool {name}: write with no target type from name/description/args; left no target "
                       "(effect, target_type, target_arg empty)")
            return tool
    hit = next((a for a in flat if a.refers_to == target), None)
    if hit is None:                  # named type not given by id: a child row (non-list foreign key to it) is the target
        child = next((a for a in flat if any("[]" not in p and tn == target
                                              for p, tn in next(t for t in types if t.name == a.refers_to).foreign_keys.items())), None)
        if child:
            target, hit = child.refers_to, child
    tool.target_type = target
    if hit:
        tool.effect, tool.target_arg, tool.target_source = "update", hit.path, "foreign_key"
    else:
        tool.effect = "create"
        ttype = next(t for t in types if t.name == target)
        owners = [a for a in flat if any("[]" not in p and tn == a.refers_to for p, tn in ttype.foreign_keys.items())]
        if len(owners) == 1:
            owners[0].owner = True
    log.append(f"tool {name}: write, {tool.effect} {target}, target_arg={tool.target_arg}, "
               f"owner={[a.path for a in args if a.owner] or None}")
    return tool


# ------------------------------------------------------------------------------------------------ items

def tool_names(raw: List[str]) -> Dict[str, str]:
    """real tool name -> safe action name: lower snake_case, unique, not reserved, not the generic `respond`."""
    out: Dict[str, str] = {}
    taken: Set[str] = {O.RESPOND}
    for r in raw:
        n = safe_name(r)
        if n == O.RESPOND or n in O.RESERVED or keyword.iskeyword(n) or n.upper() in ("AND", "OR", "NOT"):
            n = f"{n}_tool"                                 # the generic respond, or a reserved word
        base, k = n, 2
        while n in taken:
            n, k = f"{base}_{k}", k + 1
        taken.add(n)
        out[r] = n
    return out


def respond_tool() -> O.Tool:
    return O.Tool(name=O.RESPOND, writes=False, kind=O.RESPOND,
                  args=[O.Arg(path=O.RESPOND_ARG, value_type="string")],
                  about="Generic action, in every domain: the agent's message to the user (text).")


def layer0_items(types: List[O.Type], tools: List[O.Tool]) -> List[O.Item]:
    items: List[O.Item] = []
    seen: Set[str] = set(t.name for t in types)

    def add(name: str, **kw: Any) -> None:
        n, k = name, 2
        while n in seen:
            n, k = f"{name}_{k}", k + 1
        seen.add(n)
        items.append(O.Item(name=n, provenance="layer0", **kw))

    for t in types:
        for f in t.fields:
            if f.value_type not in ("object", "list"):
                add(f"{t.name}__{mangle(f.path)}", kind="db_field", type=t.name, path=f.path)
    for tl in tools:
        for a in tl.args:                                   # every action: read, write and respond
            add(f"{tl.name}__{mangle(a.path)}", kind="call_arg", tool=tl.name, path=a.path)
        if tl.writes and tl.effect == "update":
            add(f"{tl.name}__target", kind="target_id", tool=tl.name)
        if tl.kind == O.RESPOND:                            # not a tool call: no log events
            continue
        add(f"{tl.name}__ok_call", kind="log_event", tool=tl.name, arg=None, ok=True)
        for a in tl.args:
            if a.refers_to:
                add(f"{tl.name}__{mangle(a.path)}_ok_call", kind="log_event", tool=tl.name, arg=a.path, ok=True)
    return items


# ------------------------------------------------------------------------------------------------ build / env

def resolve_writes(domain: str, tool_infos: List[Dict[str, Any]], tagger: Optional[Callable[..., Any]],
                   tags: Optional[Dict[str, Any]], log: List[str]) -> Dict[str, bool]:
    """tool name -> is_write, resolved now (not at definition time). `tags` wins over `tagger`. No file is read.
    The tagger is called as tagger(domain, tool_infos) and returns {name: bool | "read" | "write"}."""
    names = [i["function"]["name"] for i in tool_infos]
    if tags is not None:
        log.append("read/write labels: from the given tags dict")
        return T.resolve_tags(names, tags, log)
    if tagger is not None:
        got = tagger(domain, tool_infos)
        log.extend(getattr(tagger, "log", None) or [])
        log.append("read/write labels: from the tagger")
        return T.resolve_tags(names, got, log, "the tagger")
    log.append("read/write labels: no tags and no tagger given; every tool is write")
    return {n: True for n in names}


def build(domain: str, tables: Dict[str, Dict[str, dict]], tool_infos: List[Dict[str, Any]],
          tagger: Optional[Callable[..., Any]] = None, tags: Optional[Dict[str, Any]] = None
          ) -> Tuple[O.Ontology, List[str]]:
    """Pure builder: tables (stem -> {id: record}) and tool_infos (get_info() dicts) in, (Ontology, log) out."""
    log: List[str] = []
    types = build_types(tables, log)
    idx = name_index(types)
    names = [i["function"]["name"] for i in tool_infos]
    writes = resolve_writes(domain, tool_infos, tagger, tags, log)
    safe = tool_names(names)
    for r, n in safe.items():
        if r != n:
            log.append(f"tool name {r!r} -> action name {n!r}")
    tools = [build_tool(i, safe[i["function"]["name"]], writes[i["function"]["name"]], types, idx, log)
             for i in tool_infos]
    tools.append(respond_tool())
    items = layer0_items(types, tools)
    about = ("Layer 0 built by tracker.extract.stage0 (code only). "
             f"Thresholds: enum <= {ENUM_MAX} distinct strings seen >= {ENUM_MIN_RATIO}x each; free-key map when a key "
             f"is not an identifier or > {MAP_KEYS} keys; foreign key when >= {FK_OVERLAP} of a field's distinct values "
             "are ids of one type (value overlap). Arg refers_to by arg name vs id/foreign-key field names. "
             "Read/write labels come from the given tags or tagger; missing = write. Effect: type named in the tool name; "
             "update when a non-list arg refers to it, else create. Every tool is an action (kind read/write) "
             "plus the generic respond(text). Names are lower snake_case; `original` keeps the source name.")
    o = O.Ontology(domain=domain, types=types, tools=tools, items=items, about=about)
    return o, log


def env_dir(domain: str, env_root: Optional[str] = None, package: str = ENV_PACKAGE) -> Path:
    if env_root:
        return Path(env_root) / domain
    spec = importlib.util.find_spec(package)
    if spec is None or not spec.submodule_search_locations:
        raise FileNotFoundError(f"cannot find package {package}; pass --env-root")
    return Path(next(iter(spec.submodule_search_locations))) / domain


def _import_tool_module(pkg: str, tools_dir: Path, name: str) -> Any:
    """Import by package name when that package is this very folder; else by file path (env_root without package)."""
    try:
        spec = importlib.util.find_spec(pkg)
    except (ImportError, ValueError):
        spec = None
    here = tools_dir.resolve()
    if spec is not None and any(Path(x).resolve() == here for x in (spec.submodule_search_locations or [])):
        return importlib.import_module(f"{pkg}.{name}")
    path = tools_dir / f"{name}.py"
    fspec = importlib.util.spec_from_file_location(f"_env_{abs(hash(str(here)))}_{name}", path)
    if fspec is None or fspec.loader is None:
        raise ImportError(f"cannot import tool file {path}")
    mod = importlib.util.module_from_spec(fspec)
    fspec.loader.exec_module(mod)
    return mod


def load_env(domain: str, env_root: Optional[str] = None, package: str = ENV_PACKAGE,
             log: Optional[List[str]] = None) -> Tuple[Dict[str, Dict[str, dict]], List[Dict[str, Any]]]:
    d = env_dir(domain, env_root, package)
    tables: Dict[str, Dict[str, dict]] = {}
    for p in sorted((d / "data").glob("*.json")):
        data = json.loads(p.read_text())
        if isinstance(data, dict) and data and all(isinstance(v, dict) for v in data.values()):
            tables[p.stem] = data
        else:
            msg = f"data file {p.name} skipped: not a non-empty id -> record map ({type(data).__name__})"
            _LOG.warning(msg)
            if log is not None:
                log.append(msg)
    pkg = f"{package}.{domain}.tools"
    infos: List[Dict[str, Any]] = []
    for m in sorted(pkgutil.iter_modules([str(d / "tools")]), key=lambda m: m.name):
        mod = _import_tool_module(pkg, d / "tools", m.name)
        for obj in vars(mod).values():
            if isinstance(obj, type) and obj.__module__ == mod.__name__ and callable(getattr(obj, "get_info", None)):
                infos.append(obj.get_info())
    return tables, infos


def build_domain(domain: str, env_root: Optional[str] = None, package: str = ENV_PACKAGE,
                 tagger: Optional[Callable[..., Any]] = None, tags: Optional[Dict[str, Any]] = None
                 ) -> Tuple[O.Ontology, List[str]]:
    skipped: List[str] = []
    tables, infos = load_env(domain, env_root, package, skipped)
    o, log = build(domain, tables, infos, tagger, tags)
    return o, skipped + log


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--domain", required=True)
    ap.add_argument("--env-root", default=None, help="folder holding <domain>/data and <domain>/tools")
    ap.add_argument("--package", default=ENV_PACKAGE, help="import root of the env folders (default %(default)s)")
    ap.add_argument("--out", default=None, help=f"default {OUT_ROOT}/<domain>/O0.json")
    a = ap.parse_args(argv)
    o, log = build_domain(a.domain, a.env_root, a.package)
    problems = O.validate(o)
    for line in log:
        print(line)
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    out = Path(a.out) if a.out else OUT_ROOT / a.domain / "O0.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    O.save(o, str(out))
    kinds = Counter(t.kind for t in o.tools)
    print(f"wrote {out}: {len(o.types)} types, {sum(len(t.foreign_keys) for t in o.types)} foreign keys, "
          f"tools {dict(sorted(kinds.items()))}, {len(o.items)} items {dict(sorted(Counter(i.kind for i in o.items).items()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
