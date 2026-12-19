"""DB at one check: live, rebuilt (replay), or empty; shown objects, events, today, label."""
from __future__ import annotations

import copy
import json
import logging
import re
import weakref
from datetime import datetime
from typing import TYPE_CHECKING, Literal, Protocol

from v5.formula import ReadUnknown

if TYPE_CHECKING:
    from v5.conversation import Conversation, Step
    from v5.envload import DomainInputs
    from v5.ontology import O

log = logging.getLogger(__name__)

DbLabel = Literal["live", "rebuilt", "empty_db"]

_TIME_RE = re.compile(r"The current time is (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})")


class StateError(Exception): ...


class LiveEnv(Protocol):
    data: dict


def _parse_today(policy_text: str) -> datetime | None:
    m = _TIME_RE.search(policy_text or "")
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def source_for(inputs: DomainInputs, o: O, *, live_env: LiveEnv | None = None) -> StateSource:
    """Pick the DB source: live_env given -> live; inputs has env package -> rebuilt; else empty_db."""
    if live_env is not None:
        if not hasattr(live_env, "data"):
            raise StateError("live_env has no 'data' attribute")
        return StateSource("live", inputs, o, live_env)
    if inputs.has_package:
        return StateSource("rebuilt", inputs, o, None)
    return StateSource("empty_db", inputs, o, None)


class _Cache:
    def __init__(self, db: dict) -> None:
        self.db = db
        self.key: list[tuple] = []
        self.views: weakref.WeakSet = weakref.WeakSet()


class StateSource:
    label: DbLabel

    def __init__(self, label: DbLabel, inputs, o, live_env) -> None:
        self.label = label
        self._inputs = inputs
        self._o = o
        self._live = live_env
        self._today = _parse_today(getattr(inputs, "policy_text", "") or "")
        self._cache: _Cache | None = None
        self._latest: dict = {}  # id(conv) -> (weakref conv, weakref view): latest view per conversation

    def _is_latest(self, view: DbView) -> bool:
        ent = self._latest.get(id(view._conv))
        return ent is not None and ent[0]() is view._conv and ent[1]() is view

    def _register(self, conv, view: DbView) -> None:
        if len(self._latest) > 64:
            self._latest = {k: e for k, e in self._latest.items() if e[0]() is not None and e[1]() is not None}
        self._latest[id(conv)] = (weakref.ref(conv), weakref.ref(view))

    def at(self, conv: Conversation, step: Step) -> DbView:
        """DB view for the check of `step` of conv. Replays calls before `step` by (index, pos)."""
        calls = sorted(conv.executed_before(step), key=lambda c: (c.index, c.pos))
        db = None
        if self.label == "rebuilt":
            db = self._replay(calls, step, conv)
        view = DbView(self, conv, step, calls, db)
        self._register(conv, view)
        if self._cache is not None and db is not None:
            self._cache.views.add(view)
        return view

    def _replay(self, calls, step, conv) -> dict:
        done = [c for c in calls if c.done]
        for c in done:
            if c.args is None:
                self._cache = None
                raise StateError(
                    f"cannot replay call {c.name!r} (message {c.index}) before step {step.index}: args missing")
        want = [(c.name, c.args) for c in done]
        cache = self._cache
        n = len(cache.key) if cache else 0
        if cache is not None and len(want) >= n and want[:n] == cache.key:
            todo = done[n:]
            if todo:
                self._detach_views(cache, conv)
        else:
            cache = None
            todo = done
        if cache is None:
            self._cache = None
            cache = _Cache(self._inputs.fresh_db())
            self._cache = cache
        for c in todo:
            try:
                self._inputs.run_tool(cache.db, c.name, copy.deepcopy(c.args))
            except Exception as e:
                self._cache = None
                raise StateError(
                    f"replay failed at step {step.index} on call {c.name!r} (message {c.index}): {e}") from e
            cache.key.append((c.name, copy.deepcopy(c.args)))
        return cache.db

    def _detach_views(self, cache: _Cache, conv) -> None:
        """Give live views a private copy before the shared DB is extended in place."""
        for v in list(cache.views):
            if v._conv is not conv and v._db is cache.db and self._is_latest(v):
                v._db = copy.deepcopy(cache.db)
        cache.views = weakref.WeakSet()


def _expand(v):
    if isinstance(v, dict):
        return list(v.values())
    if isinstance(v, list):
        return list(v)
    return []


def _entries(v):
    """(key, entry) pairs of a map or list; key None for list items."""
    if isinstance(v, dict):
        return list(v.items())
    if isinstance(v, list):
        return [(None, x) for x in v]
    return []


def _at_path(args: dict, path: str):
    cur = args
    for seg in path.split("."):
        if isinstance(cur, dict) and seg in cur:
            cur = cur[seg]
        else:
            return False, None
    return True, cur


class DbView:
    label: DbLabel
    today: datetime | None

    def __init__(self, source: StateSource, conv, step, calls, db) -> None:
        self.label = source.label
        self.today = source._today
        self._src = source
        self._conv = conv
        self._o = source._o
        self._calls = calls
        self._db = db
        self._shown: dict | None = None

    # ---- helpers ----
    def _check(self) -> None:
        if not self._src._is_latest(self):
            raise StateError("stale view")

    def _type(self, kind: str):
        try:
            t = self._o.type(kind)
        except KeyError:
            t = None
        if t is None:
            raise ReadUnknown(f"unknown type {kind!r}")
        return t

    def _data(self) -> dict:
        if self.label == "live":
            return self._src._live.data
        return self._db

    @staticmethod
    def _with_id(t, key, rec):
        if key is not None and t.id_field not in rec:
            rec = dict(rec)
            rec[t.id_field] = key
        return rec

    def _records(self, t, data):
        """All records of type t (live objects from data; shallow copies where the id is added)."""
        if not t.nested_in:
            table = t.original or t.name
            if not isinstance(data, dict) or not isinstance(data.get(table), (dict, list)):
                raise ReadUnknown(f"no table {table!r}")
            return [self._with_id(t, k, r) for k, r in _entries(data[table]) if isinstance(r, dict)]
        parent = self._type(t.nested_in["type"])
        nodes = self._records(parent, data)
        for seg in (s for s in t.nested_in["path"].split(".") if s):
            expand = seg.endswith("[]")
            name = seg[:-2] if expand else seg
            nxt = []
            for node in nodes:
                if isinstance(node, dict) and name in node:
                    v = node[name]
                    nxt.extend(_expand(v) if expand else [v])
            nodes = nxt
        out = []
        for v in nodes:
            for key, ent in _entries(v):
                if isinstance(ent, dict):
                    out.append(self._with_id(t, key, ent))
        return out

    # ---- Reader ----
    def db(self, kind: str, oid):
        self._check()
        if self.label == "empty_db":
            raise ReadUnknown("empty db")
        t = self._type(kind)
        want = str(oid)
        for rec in self._records(t, self._data()):
            if t.id_field in rec and str(rec[t.id_field]) == want:
                return copy.deepcopy(rec)
        return None

    def db_all(self, kind: str) -> list[dict]:
        self._check()
        if self.label == "empty_db":
            raise ReadUnknown("empty db")
        t = self._type(kind)
        return [copy.deepcopy(r) for r in self._records(t, self._data())]

    def shown(self, kind: str, oid):
        self._check()
        self._type(kind)
        rec = self._shown_map().get((kind, str(oid)))
        return copy.deepcopy(rec) if rec is not None else None

    def shown_all(self, kind: str) -> list[dict]:
        self._check()
        self._type(kind)
        return [copy.deepcopy(r) for (k, _), r in self._shown_map().items() if k == kind]

    def events(self, tool: str | None = None, ok: bool | None = None) -> list[dict]:
        self._check()
        out = []
        for c in self._calls:
            ev = self._event(c)
            if tool is not None and ev["tool"] != tool:
                continue
            if ok is not None and ev["ok"] != ok:
                continue
            out.append(ev)
        return out

    # ---- events ----
    def _event(self, c) -> dict:
        t = self._o.tool_by_real(c.name)
        args = c.args if isinstance(c.args, dict) else {}
        if t is None:
            name, mapped = c.name, copy.deepcopy(args)
        else:
            name, mapped = t.name, {}
            for a in t.args:
                found, val = _at_path(args, a.path)
                if found:
                    mapped[getattr(a, "name", None) or a.path] = copy.deepcopy(val)
        return {"tool": name, "real": c.name, "args": mapped, "ok": bool(c.done),
                "output": copy.deepcopy(c.output)}

    # ---- shown ----
    def _shown_map(self) -> dict:
        if self._shown is not None:
            return self._shown
        types = []
        for t in self._o.types:
            allowed = {f.path.replace("[]", "").split(".")[0] for f in t.fields}
            types.append((t, allowed))
        found: dict = {}
        for c in self._calls:
            if not isinstance(c.output, str):
                continue
            try:
                doc = json.loads(c.output)
            except ValueError:
                continue
            self._scan(doc, types, found)
            self._scan_added(doc, c, types, found)
        self._shown = found
        return found

    @staticmethod
    def _added_fits(d, types) -> list:
        """Types whose id field stage0 added, that dict d fits (B20a)."""
        keys = set(d)
        if not keys:
            return []
        return [t for t, allowed in types
                if allowed and t.id_field not in allowed and t.id_field not in keys and keys <= allowed]

    def _scan_added(self, doc, c, types, found) -> None:
        """B20a: shown records of types with an added id field (keyed map any depth; bare record top level)."""
        def keyed(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if isinstance(v, dict):
                        hits = self._added_fits(v, types)
                        if len(hits) == 1:
                            t = hits[0]
                            rec = copy.deepcopy(v)
                            rec[t.id_field] = str(k)
                            found[(t.name, str(k))] = rec
                    keyed(v)
            elif isinstance(node, list):
                for v in node:
                    keyed(v)
        keyed(doc)
        if not isinstance(doc, dict):
            return
        hits = self._added_fits(doc, types)
        if len(hits) != 1:
            if len(hits) > 1:
                log.info("shown bare record fits %d types, skipped", len(hits))
            return
        t = hits[0]
        tool = self._o.tool_by_real(c.name)
        args = c.args if isinstance(c.args, dict) else {}
        ids = []
        if tool is not None:
            for a in tool.args:
                if a.refers_to != t.name or "[]" in a.path:
                    continue
                ok, v = _at_path(args, a.path)
                if ok and isinstance(v, (str, int)) and not isinstance(v, bool):
                    ids.append(str(v))
        if len(ids) != 1:
            log.info("shown bare record of %s: %d id args, not shown", t.name, len(ids))
            return
        rec = copy.deepcopy(doc)
        rec[t.id_field] = ids[0]
        found[(t.name, ids[0])] = rec

    def _scan(self, node, types, found) -> None:
        if isinstance(node, dict):
            keys = set(node)
            hits = [t for t, allowed in types
                    if t.id_field in keys and (not allowed or keys <= allowed | {t.id_field})]
            if len(hits) == 1:
                t = hits[0]
                found[(t.name, str(node[t.id_field]))] = copy.deepcopy(node)
            elif len(hits) > 1:
                log.info("shown dict matches %d types, skipped", len(hits))
            for v in node.values():
                self._scan(v, types, found)
        elif isinstance(node, list):
            for v in node:
                self._scan(v, types, found)
