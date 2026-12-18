"""The live database as a state source (v5). Opt-in: nothing in v4 imports this file.

v4 keeps a private copy of the τ-bench database and replays every executed call on it (state.Tracker). v5 reads the
database that the env holds RIGHT NOW, at check time. The pending call is not run yet, so this is the database
before the pending call, as in v4.

What is live and what is not:
  db_get / db_all    live: read from the env's data on every call (nothing is copied, nothing is replayed)
  shown, events, today, pending   as in v4: parsed from the saved messages (no database write is needed for them)

Online: the runner binds the unit's env for the calling thread (`with live_db.bind(env): ...`, P9), and the guard's
`state_source` is `live_source(domain)`. One guard object serves many threads, so the binding is per thread.
The env object is bound, not env.data: `Env.reset()` and `calculate_reward()` replace `env.data` by a new dict.

Offline (saved conversations): there is no env. The honest equivalent is the database rebuilt from the saved run:
the executed calls replayed on a fresh copy, which is what build_state already does. `offline_source()` returns
None, i.e. the guard's default; it is the same database a live read would show for a single agent. It differs
from a live read only when other agents write to the same database, which a saved single-agent run does not show.

Our code. Standard library only. No LLM call.
"""
from __future__ import annotations

import contextlib
import threading
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence

from tracker.state import state as S

_TLS = threading.local()


class NoLiveDb(RuntimeError):
    """A live read was asked for, but no env is bound to this thread."""


def _data_of(env_or_data: Any) -> Dict[str, Any]:
    return env_or_data.data if hasattr(env_or_data, "data") else env_or_data


@contextlib.contextmanager
def bind(env_or_data: Any) -> Iterator[None]:
    """Bind a τ-bench env (or a plain data dict) to the calling thread. An env is read as `env.data` at every read,
    so a reset of the env is seen. Nests: the previous binding comes back on exit."""
    old = getattr(_TLS, "src", None)
    _TLS.src = env_or_data
    try:
        yield
    finally:
        _TLS.src = old


def current_db() -> Dict[str, Any]:
    """The live data dict of the env bound to this thread."""
    src = getattr(_TLS, "src", None)
    if src is None:
        raise NoLiveDb("no env is bound to this thread (use live_db.bind(env))")
    return _data_of(src)


class LiveState(S.State):
    """A State whose `db` is the live database (via `provider`, called at every read). Same read API as State."""

    def __init__(self, domain: str, provider: Callable[[], Dict[str, Any]] = current_db,
                 kinds: Optional[Dict[str, dict]] = None, today: Optional[tuple] = None):
        self._provider = provider
        super().__init__(domain, {}, kinds=kinds, today=today)

    @property
    def db(self) -> Dict[str, Any]:                       # type: ignore[override]
        return self._provider()

    @db.setter
    def db(self, _value: Any) -> None:                    # State.__init__ assigns it; the live data is not ours
        pass


class NoReplayTracker(S.Tracker):
    """A Tracker that never runs a tool: the database is the live one (a replay would write into it). Events take
    the saved output; there is no replay check (match None). A call without a saved output has an event whose
    output is empty and a note in state.problems."""

    def __init__(self, domain: str, provider: Callable[[], Dict[str, Any]] = current_db,
                 kinds: Optional[Dict[str, dict]] = None, spec: Optional[Dict[str, dict]] = None,
                 today: Optional[tuple] = None):
        super().__init__(domain, db={}, kinds=kinds, spec=spec, today=today)
        self.state = LiveState(domain, provider, kinds=kinds, today=today)

    def finish(self) -> S.State:
        for call in list(self._open.values()):
            self.state.problems.append(f"call {call['tool']} (tool_call_id {call['tool_call_id']!r}) has no output "
                                       f"in the history; not replayed (live database)")
            self.apply_call(call["tool"], call["args"], "", step=call["step"],
                            tool_call_id=call["tool_call_id"], args_error=call["args_error"])
        self._open.clear()
        return self.state

    def apply_call(self, tool: str, args: Dict[str, Any], saved: Any = S._MISSING, step: Optional[int] = None,
                   tool_call_id: Optional[str] = None, args_error: Optional[str] = None) -> dict:
        st = self.state
        output = "" if saved is S._MISSING else saved
        ev = {"index": len(st.events), "step": step if step is not None else st.n_steps, "tool": tool,
              "args": args, "ok": not S.is_failure(output), "output": output, "match": None, "json_match": None,
              "changes_db": bool(self._spec.get(tool, {}).get("changes_db", False)), "tool_call_id": tool_call_id}
        if ev["ok"] and output != "":
            objs, problem = S.parse_output(self.domain, tool, args, output, self._custom_spec)
            if problem:
                st.parse_problems.append({"event": ev["index"], "step": ev["step"], "tool": tool,
                                          "problem": problem, "output": str(output)[:300]})
            for kind, oid, version in objs:
                st.add_shown(kind, oid, version, ev)
        st.events.append(ev)
        return ev


# ---- v5: kinds, tool spec and today come from O and the policy text, never from v4's files

def kinds_from_o(o: Any) -> Dict[str, dict]:
    """State's kind map from O. table = the type's `original` (the data key) or its name. A nested type gets
    nested_in = [owner type, path] and parent_id_as = the field that holds the owner's id (its foreign key to the
    owner, else `<owner>_id`). Row ids are the keys of the table dict."""
    kinds: Dict[str, dict] = {}
    for t in o.types:
        k: Dict[str, Any] = {"id_field": t.id_field}
        if t.nested_in:
            owner = t.nested_in["type"]
            fk = next((p for p, tn in (t.foreign_keys or {}).items() if tn == owner), None)
            k["nested_in"] = [owner, t.nested_in["path"]]
            k["parent_id_as"] = fk or f"{owner}_id"
        else:
            k["table"] = t.original or t.name
        kinds[t.name] = k
    return kinds


def spec_from_o(o: Any) -> Dict[str, dict]:
    """The tool spec of a v5 Tracker from O: changes_db = the tool's `writes`; output "text" for every tool, so
    nothing is parsed into the shown set (Stage 1 never offers shown()) and no tool is unknown. Keyed by the safe
    name and by the real name (`original`)."""
    spec: Dict[str, dict] = {}
    for t in o.tools:
        entry = {"changes_db": bool(t.writes), "output": "text", "kind": None}
        spec[t.name] = entry
        if t.original:
            spec[t.original] = entry
    return spec


today_from_text = S.today_from_text


def _v5_inputs(o: Any, policy_text: Optional[str], today: Optional[tuple]) -> dict:
    return {"kinds": kinds_from_o(o), "spec": spec_from_o(o),
            "today": today if today is not None else S.today_from_text(policy_text)}


def build_live_state(history: Sequence[dict], action: Any = None, domain: Optional[str] = None,
                     provider: Callable[[], Dict[str, Any]] = current_db, o: Any = None,
                     policy_text: Optional[str] = None, today: Optional[tuple] = None) -> LiveState:
    """The state before a step with the live database: like state.build_state, without the replay.
    o: the v5 ontology. With it, kinds, tool spec and today come from O and `policy_text` (or `today`, a
    (datetime, text) pair); v4's tool_table.json and policy files are not read. Without it: v4 behaviour."""
    domain = domain or S.infer_domain(history)
    kw = _v5_inputs(o, policy_text, today) if o is not None else {}
    tr = NoReplayTracker(domain, provider, **kw).feed(history)
    st = tr.finish()
    st.pending = S.normalize_action(action)
    return st


def live_source(domain: str, provider: Callable[[], Dict[str, Any]] = current_db, o: Any = None,
                policy_text: Optional[str] = None, today: Optional[tuple] = None) -> Callable[..., S.State]:
    """The switch for the guard: `guard.state_source = live_source(domain)` (or `session.state_source = ...`).
    A callable (history, tool, args) -> State, the signature the guard already uses for its offline speed-up.
    `o`, `policy_text`, `today`: as in build_live_state (v5)."""
    def source(history: List[dict], tool: str, args: Dict[str, Any]) -> S.State:
        return build_live_state(history, {"tool": tool, "args": args}, domain=domain, provider=provider,
                                o=o, policy_text=policy_text, today=today)
    return source


def offline_source() -> None:
    """Offline there is no env: the database rebuilt from the saved run (build_state's replay) is the stand-in.
    None means the guard's default (build_state). See the module text."""
    return None
