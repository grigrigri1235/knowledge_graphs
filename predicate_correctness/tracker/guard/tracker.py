"""The v4 guard: TGR (the partner's runtime, vendor/tgr/method_tgr/runtime.py, unchanged) with every fact value set by
our fact evaluator instead of an LLM judge. One class, `Tracker`. TGR's own code (rules, circuit, mln.decide, trace,
feedback, commit) runs unchanged; the tracker fills TGR's hooks:

  _judge     no judge at all: the fact pass (below) sets every fact; returns {name: {value, evidence, source}} for TGR's
             decision and keeps the check's data (state, view, per-fact results) on the thread for the message.
  _feedback  the block message (switch `messages`): frozen = TGR's own; simple = TGR's without its closing line
             (fact_pass.simple_message); rule = tracker.guard.block_message.build_message(...). Any exception there
             gives TGR's own message, counted (counters["message_fallbacks"]), so TGR.step never retries and raises.
  _step      adds rec["tracker"], rec["v3"], rec["v4"], rec["blocking_facts"] (layout: tracker/guard/record.py) and
             the block memory entry (tracker/guard/block_memory.py).
  commit     TGR's commit, plus the block memory entry of a cap-overridden step is marked executed.

The fact pass (tracker/guard/fact_pass.py). Every fact first runs with a probe answers hook that stops at the first
question, so the code parts of every fact run first. A fact that needs a question is answered only while some rule of
the circuit that holds it is not decided by the values known so far (lazy = True, the default; lazy = False answers
every such fact). A skipped fact takes its blocking value. Then the transfer escape (block_memory.py) may set the
domain's transfer fact true.

Switches (stored in rec["v3"]["switches"]):
  facts     v4 (the only value): the v4 fact files data/facts/facts_<domain>.json;
  meaning   saved_judge  offline stand-in: the judge's saved value of the fact (set_given) stands in for the
                 tiny-question answer (questions.StandInAnswers). A saved "unknown": the fact is evaluated with the
                 answer yes and with the answer no; if both agree, code decided it; else the fact is unknown (None);
            tiny the tiny questions through the answers hook given to the guard;
  messages  frozen | simple | rule (above).

Fact sources (rec["v3"]["facts"][name]["source"], fact_pass.KINDS): code, question, saved_judge, saved_unknown,
lazy_skip, blocking_value, state_error (the state could not be trusted: every fact takes its blocking value, counted),
fact_error (the evaluator raised: that fact takes its blocking value, counted), escape.

Hard stops of the answers hook (budget, network, real mode, answer not saved) pass through.

Our code. It imports the runner copy through tracker/env.py (setup_imports), never imports gold code or a scoring
module, and makes no LLM call and no network call.
"""
from __future__ import annotations

import collections
import hashlib
import importlib
import json
import os
import threading
import time
from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Tuple

from tracker import env

env.setup_imports("tgr")

from method_tgr.rules import RESPOND                                     # noqa: E402  (runner copy)
from method_tgr.runtime import TGR, TGRConfig, load_rule_set              # noqa: E402  (runner copy)

from tracker.facts import fact_eval as F                                 # noqa: E402
from tracker.facts import fact_file as FF                                # noqa: E402
from tracker.guard import fact_pass as FP                                # noqa: E402
from tracker.guard.block_memory import (                                 # noqa: E402,F401  (re-exported)
    ESCAPE_MIN_TINY, OBJECT_ID_KEYS, TRANSFER_FACTS, TRANSFER_TOOL, escape_candidate, executed_positions, kstr,
    mark_executed, memory_of, object_id_paths_from, record_block, transfer_fact_from, write_key, write_tools,
    write_tools_from)
from tracker.guard.fact_pass import (                                    # noqa: E402,F401  (re-exported)
    DEFERRED, ESCAPE, HARD_STOPS, KINDS, STANDIN_OFFER, CountingHook, Deferred, Probe, evidence_text, fact_summary,
    rule_decided, simple_message)
from tracker.guard.record import TEXT_HELPER_RE, new_data, text_facts_of, v3_part, v4_fields   # noqa: E402,F401
from tracker.questions import questions as Q                              # noqa: E402
from tracker.state.state import build_state                              # noqa: E402

NAME = "tgr_tracker_v4"                      # stored in info["guard"] and rows: keep
VERSION = "v4.p1.1"                          # rec["v3"]["version"], rec["v4"]["version"]
TRACKER_VERSION = "v4"                       # rec["tracker"]["version"]
FEEDBACK_MODULE = "tracker.guard.block_message"
JUDGE_EFFORT = "medium"                      # TGRConfig as repro_online/guards.py::TGRGuard (no judge is called)
EPSILON = 0.1
FACTS = ("v4",)
MEANINGS = ("saved_judge", "tiny")
MESSAGES = ("frozen", "rule", "simple")
FACTS_REL = "data/facts/facts_{}.json"
RULE_TABLE_REL = "data/rule_tables/rule_table_{}.json"
_NO_FACT_TRACKER = {"version": "b", "code_predicates": [], "judge_skipped": False, "applied": False}

# domain -> the text facts of the domain's v4 fact file (filled by load_checked_facts)
TEXT_FACTS: Dict[str, FrozenSet[str]] = {}


class FactFileProblem(RuntimeError):
    """The fact file of a domain has problems (fact_file.validate) or lacks a fact of the rule set."""


def sha256(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_switches(facts: str, meaning: str, messages: str, answers: Any = None) -> None:
    if facts not in FACTS:
        raise ValueError(f"facts must be one of {FACTS}, not {facts!r}")
    if meaning not in MEANINGS:
        raise ValueError(f"meaning must be one of {MEANINGS}, not {meaning!r}")
    if messages not in MESSAGES:
        raise ValueError(f"messages must be one of {MESSAGES}, not {messages!r}")
    if meaning == "tiny":
        if answers is None or not callable(getattr(answers, "ask", None)):
            raise ValueError("meaning = tiny needs an answers hook with ask() (questions.Questions)")
        if getattr(answers, "standin", False):
            raise ValueError("meaning = tiny cannot use the stand-in hook (that is meaning = saved_judge)")




# ----------------------------------------------------------------------------------------------- the guard
class _EventHook(CountingHook):
    """v5: also keeps the v5 ask events the question runner pushes (window, branch, quote, result) in the check's list;
    the event still goes on to the inner hook."""

    def __init__(self, inner: Any, log: Optional[List[dict]] = None, events: Optional[List[dict]] = None):
        super().__init__(inner, log)
        self.events = events

    def push_event(self, ev: dict) -> None:
        if self.events is not None and isinstance(ev, dict) and ev.get("v5"):
            self.events.append(ev)
        push = getattr(self.inner, "push_event", None)
        if callable(push):
            push(ev)


class _WritesOnly:
    """A view of O whose tools are write tools by `writes` alone (R3-10): block_memory's helpers read kind or writes."""

    def __init__(self, o: Any):
        from types import SimpleNamespace
        self.tools = [SimpleNamespace(name=t.name, original=getattr(t, "original", None),
                                      target_arg=getattr(t, "target_arg", None), writes=bool(t.writes),
                                      kind="write" if t.writes else "read")
                      for t in (getattr(o, "tools", None) or [])]


class _EventProbe(Probe):
    """The first-pass hook that also keeps the v5 events (empty_window, ...) of the check (R3-6): a fact decided in
    the probe pass gets no _EventHook run, so its events would be lost."""

    def __init__(self, standin: bool, events: Optional[List[dict]] = None):
        super().__init__(standin)
        self.events = events

    def push_event(self, ev: dict) -> None:
        if self.events is not None and isinstance(ev, dict) and ev.get("v5"):
            self.events.append(ev)


class Tracker(TGR):
    """TGR with the facts from our evaluator, no judge, block memory, the transfer escape; see the module text."""

    def __init__(self, rule_set: dict, tools: List[dict], config: TGRConfig, domain: str, *, facts: str = "v4",
                 meaning: str = "saved_judge", messages: str = "frozen", lazy: bool = True, answers: Any = None,
                 facts_doc: Optional[dict] = None, rule_table: Optional[dict] = None,
                 text_facts: Optional[Iterable[str]] = None, o: Any = None):
        F.register_all()                                   # the built-in fact helpers (idempotent)
        check_switches(facts, meaning, messages, answers)
        super().__init__(rule_set, tools, config)
        if facts_doc is None or rule_table is None:
            raise ValueError("the tracker needs the fact file (facts_doc) and the rule table (rule_table)")
        missing = sorted(set(rule_set["predicates"]) - set(facts_doc.get("facts") or {}))
        if missing:
            raise FactFileProblem(f"{domain}: facts without a v3 entry: {missing}")
        self.domain = domain
        self.switches = {"facts": facts, "meaning": meaning, "messages": messages}
        self.lazy = bool(lazy)
        self.answers = answers
        self.facts_doc = facts_doc
        self.rule_table = rule_table
        self._rt_rules = {str(r["id"]): r for r in (rule_table or {}).get("rules", [])}
        self.text_facts = frozenset(text_facts) if text_facts is not None else text_facts_of(facts_doc)
        if o is None:                                      # v4: the hand-made tables
            self.write_tools = write_tools(domain)
            self.id_paths: Optional[Dict[str, Optional[str]]] = None
            self.transfer_fact = TRANSFER_FACTS.get(domain)
        else:                                              # v5: from the ontology only (study 0b D6, D7)
            # one write tag: O's `writes` (the ontology validator requires it, as a bool; `kind` is optional and is
            # not checked against it). A tool with kind "write" and writes false is not a write tool.
            w_only = _WritesOnly(o)
            self.write_tools = write_tools_from(w_only)
            self.id_paths = object_id_paths_from(w_only)
            self.transfer_fact = transfer_fact_from(o)
        # per thread, during one check: data (state, view, results), message, info (rec["tracker"]), conv, escape,
        # asks (the counting hooks' ask log)
        self._tls = threading.local()
        self._given_tls = threading.local()
        self._lock = threading.Lock()
        self.counters: collections.Counter = collections.Counter()
        self.info: Dict[str, Any] = {}
        # Offline speed only: a callable (history, tool, args) -> State that must equal
        # build_state(history, {"tool": tool, "args": args}, domain). None (the default, and always online).
        self.state_source: Optional[Any] = None
        # Optional callable (step, violated, text) called after every block message (the guard session's capture).
        self.on_message: Optional[Any] = None
        # v5 only: (ontology, questions_doc, facts_doc); every fact evaluation runs inside runtime_v5.bind_v5. None = v4.
        self.v5: Optional[Tuple[Any, dict, dict]] = None

    # --------------------------------------------------------------------------------------------- given values
    def set_given(self, judged: Optional[Dict[str, dict]]) -> None:
        """The saved judge values {name: {value, evidence}} for the next check (offline); None clears them."""
        self._given_tls.values = judged

    def given(self) -> Optional[Dict[str, dict]]:
        return getattr(self._given_tls, "values", None)

    def _given_value(self, name: str) -> Optional[bool]:
        g = (self.given() or {}).get(name)
        v = g.get("value") if isinstance(g, dict) else None
        return v if isinstance(v, bool) else None

    def _count(self, key: str, n: int = 1) -> None:
        with self._lock:
            self.counters[key] += n

    def last_data(self) -> Optional[Dict[str, Any]]:
        """The kept data of the check in progress on this thread (state, view, results); None outside a check."""
        return getattr(self._tls, "data", None)

    # --------------------------------------------------------------------------------------------- TGR hooks
    def _step(self, conv, step) -> dict:
        blocks = memory_of(conv)
        n0 = len(blocks)
        tls = self._tls
        tls.conv, tls.data, tls.escape, tls.message, tls.info, tls.asks = conv, None, None, None, None, []
        tls.v5_events = []
        t0 = time.time()
        try:
            rec = super()._step(conv, step)                    # TGR._step (unchanged); calls _judge / _feedback
            info = tls.info
            rec["tracker"] = info if info is not None else dict(_NO_FACT_TRACKER)
            d = tls.data
            rec["v3"] = v3_part(VERSION, self.switches, self.lazy, d, tls.message, round(time.time() - t0, 3))
        except BaseException:
            del blocks[n0:]                                    # as TGR.step's trace: a failed attempt leaves nothing
            raise
        finally:
            tls.conv = tls.info = tls.message = None
            asks, tls.asks = list(tls.asks or []), None
            v5_events, tls.v5_events = list(getattr(tls, "v5_events", None) or []), None
        esc = tls.escape
        tls.data = tls.escape = None
        if d is None:
            rec["tracker"] = {"version": TRACKER_VERSION, "applied": False, "code_predicates": [],
                              "judge_skipped": False}
        elif isinstance(rec.get("tracker"), dict):
            rec["tracker"]["version"] = TRACKER_VERSION
        tool = RESPOND if step.kind == "respond" else step.name
        args = step.arguments if isinstance(step.arguments, dict) else {}
        allowed = bool(rec.get("action_allowed", True))
        wk = write_key(self.domain, tool, args, self.write_tools, self.id_paths)
        kinds = (d or {}).get("kinds") or {}
        bf = self.blocking_facts(rec, tool, kinds)
        tiny = (not allowed) and wk is not None and any(b["text"] for b in bf)
        fields = v4_fields(asks, (d or {}).get("results") or {}, (self.facts_doc or {}).get("facts") or {})
        entry = record_block(blocks, wk, allowed, tiny, step.index, len(step.history or []))
        since = [e for e in blocks + ([entry] if entry else []) if wk is not None and e.get("tiny")
                 and kstr(e.get("write_key")) == kstr(wk)]
        v3p = rec.get("v3") or {}
        rec["blocking_facts"] = bf
        rec["v4"] = dict(
            version=VERSION, write_key=wk, tiny_block=tiny, escape=esc, **fields,
            blocking_facts=bf, memory_index=(len(blocks) if entry is not None else None),
            memory={"entries_before": len(blocks), "tiny_blocks_on_key": len(since)},
            state_errors=list(v3p.get("state_errors") or []), fact_errors=list(v3p.get("fact_errors") or []))
        if self.v5 is not None:                            # the v5 ask events of this check (window, branch, quote, result)
            rec["v4"]["v5_events"] = v5_events
        if entry is not None:
            blocks.append(entry)                               # last: the record is complete
        return rec

    def _judge(self, step, a_text: str, circuit: List[str], names: List[str], meter) -> Dict[str, dict]:
        t0 = time.time()
        values, errors, state_info = self._fact_values(step, list(names), circuit)
        d = self._tls.data
        given = self.given() or {}
        changed = sorted(n for n in names if isinstance((given.get(n) or {}).get("value"), bool)
                         and values[n]["value"] is not None and given[n]["value"] is not values[n]["value"])
        self._tls.info = {
            "version": TRACKER_VERSION, "applied": True, "code_predicates": list(names), "judge_skipped": True,
            "judge_values": None,
            "tracker_values": {n: {"value": v["value"], "source": v["source"]} for n, v in values.items()},
            "replaced": list(names), "changed": changed, "lookup_errors": errors, "state": state_info,
            "seconds": round(time.time() - t0, 3)}
        d["changed_vs_saved_judge"] = changed
        return {n: {"value": values[n]["value"], "evidence": values[n]["evidence"], "source": values[n]["source"]}
                for n in names}

    def _feedback(self, step, a_text, violated, current, judged, meter, rec) -> str:
        text = self._message_text(step, a_text, violated, current, judged, meter, rec)
        if self.on_message is not None:
            self.on_message(step, violated, text)
        return text

    def message_inputs(self, step) -> Dict[str, Any]:
        """The data the rule message of this check gets (tool, args, results, state, view); during a check only."""
        d = self._tls.data
        return d if d is not None else self._message_data(step)

    def message_record(self) -> Dict[str, Any]:
        """rec["v3"]["message"] of the check in progress on this thread (mode, built, fallback)."""
        return dict(self._tls.message or {})

    def _message_text(self, step, a_text, violated, current, judged, meter, rec) -> str:
        base = super()._feedback(step, a_text, violated, current, judged, meter, rec)     # TGR's own text
        mode = self.switches["messages"]
        if mode == "frozen":
            self._tls.message = {"mode": mode, "built": "frozen", "fallback": False}
            return base
        try:
            if mode == "simple":
                text = simple_message(base)
            else:
                d = self._tls.data
                if d is None:                                # a block with no fact (a rule on the action alone)
                    d = self._message_data(step)
                mod = importlib.import_module(FEEDBACK_MODULE)
                if self.v5 is None:
                    text = mod.build_message(self.domain, d["tool"], d["args"], violated, d["results"], d["state"],
                                             d["view"], self.rule_table, self.rule_set)
                else:                                        # v5: traced_reads re-evaluates facts, so v5 helpers must resolve
                    from tracker.extract.runtime_v5 import bind_v5
                    with bind_v5(*self.v5):
                        text = mod.build_message(self.domain, d["tool"], d["args"], violated, d["results"],
                                                 d["state"], d["view"], self.rule_table, self.rule_set,
                                                 fact_defs=self.facts_doc)
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"the {mode} message is empty or not a text ({type(text).__name__})")
            self._tls.message = {"mode": mode, "built": mode, "fallback": False}
            return text
        except Exception as e:  # noqa: BLE001 - counted; TGR's own message keeps TGR.step from retrying
            self._count("message_fallbacks")
            self._tls.message = {"mode": mode, "built": "frozen", "fallback": True,
                                   "error": f"{type(e).__name__}: {e}"[:400]}
            return base

    def commit(self, conv, rec: dict) -> None:
        """TGR's commit (a step executed through the cap override), plus: its memory entry is marked executed."""
        super().commit(conv, rec)
        if rec.get("action_allowed", True):
            return
        mark_executed(memory_of(conv), rec.get("v4") or {}, rec.get("step_index"))

    # --------------------------------------------------------------------------------------------- the fact pass
    def _state_view(self, history: List[dict], tool: str, args: Dict[str, Any]
                    ) -> Tuple[Any, Any, Optional[dict], Dict[str, Any]]:
        return FP.state_view(self.domain, history, tool, args, self.state_source)

    def _message_data(self, step) -> Dict[str, Any]:
        tool = RESPOND if step.kind == "respond" else step.name
        args = step.arguments if isinstance(step.arguments, dict) else {}
        d = new_data(tool, args)
        d["state"], d["view"], _, d["state_info"] = self._state_view(step.history, tool, args)
        return d

    def _run(self, name: str, entry: dict, st: Any, args: Dict[str, Any], view: Any, hook: Any
             ) -> Tuple[Optional[dict], Optional[dict]]:
        """(evaluator result, None) or (None, error). Hard stops pass through."""
        try:
            if self.v5 is None:
                return F.evaluate(entry, st, args, view=view, answers=hook, name=name), None
            from tracker.extract.runtime_v5 import bind_v5
            with bind_v5(*self.v5):
                return F.evaluate(entry, st, args, view=view, answers=hook, name=name), None
        except HARD_STOPS:
            raise
        except Exception as e:  # noqa: BLE001 - the fact takes its blocking value, counted
            return None, {"fact": name, "kind": "fact_error", "error": type(e).__name__,
                          "detail": f"{type(e).__name__}: {e}"[:400]}

    def _hook(self, inner: Any) -> CountingHook:
        h = CountingHook(inner, getattr(self._tls, "asks", None))
        if self.v5 is None:
            return h
        return _EventHook(inner, getattr(self._tls, "asks", None), getattr(self._tls, "v5_events", None))

    def _answer(self, name: str, entry: dict, st: Any, args: Dict[str, Any], view: Any, d: Dict[str, Any]
                ) -> Tuple[dict, str]:
        """A fact that needs a question, evaluated with its answers: (result, source kind)."""
        qs = d["questions"]
        if self.switches["meaning"] == "tiny":
            hook = self._hook(self.answers)
            r, err = self._run(name, entry, st, args, view, hook)
            qs["asked"].update(hook.asked)
            if err is not None:
                return self._error_result(entry, name, err, d), "fact_error"
            return r, ("question" if not r["problems"] else "blocking_value")
        gv = self._given_value(name)
        if gv is not None:
            hook = self._hook(Q.StandInAnswers({name: gv}))
            r, err = self._run(name, entry, st, args, view, hook)
            qs["asked"].update(hook.asked)
            d["standin"][name] = gv
            if err is not None:
                return self._error_result(entry, name, err, d), "fact_error"
            return r, ("saved_judge" if not r["problems"] else "blocking_value")
        # the saved judge value is unknown: the answer yes and the answer no; code decides only if both agree
        d["standin"][name] = None
        h1, h0 = self._hook(Q.StandInAnswers({name: True})), self._hook(Q.StandInAnswers({name: False}))
        r1, e1 = self._run(name, entry, st, args, view, h1)
        r0, e0 = self._run(name, entry, st, args, view, h0)
        qs["asked"].update(h0.asked)
        if e1 is not None or e0 is not None:
            return self._error_result(entry, name, e0 or e1, d), "fact_error"
        parts = {}
        for pid, p0 in (r0.get("parts") or {}).items():
            p1 = (r1.get("parts") or {}).get(pid) or {}
            same = p1.get("value") is p0.get("value") and p1.get("how") == p0.get("how")
            parts[pid] = p0 if same else dict(p0, value=None, how="saved_unknown")
        if r1["value"] is r0["value"] and r1["how"] == r0["how"]:
            res = dict(r0, parts=parts)
            return res, ("code" if r0["how"] == "combine" else "blocking_value")
        res = dict(r0, value=None, how="saved_unknown", parts=parts)
        return res, "saved_unknown"

    def _error_result(self, entry: dict, name: str, err: dict, d: Dict[str, Any]) -> dict:
        d["fact_errors"].append(err)
        self._count("fact_errors")
        return F.blocking_result(entry, err["kind"], err["detail"], name=name)

    def _needed(self, name: str, known: Dict[str, Optional[bool]], circuit: List[str], action: str) -> bool:
        """Some rule of the circuit that holds the fact is not decided by the known values."""
        for rid in circuit:
            r = self._rt_rules.get(str(rid))
            if r is None:                                      # not tabled (a temporal rule): always needed
                if name in self.aspm.rules[rid].atoms:
                    return True
                continue
            if name in r["facts"] and not rule_decided(r, known, action):
                return True
        return False

    def _rule_atom(self, tool: str) -> str:
        """The rule atom of a real call name. v5 rule sets carry tool_originals (atom -> real name) for tools whose
        real name is not snake_case; v4 rule sets do not, so the name is returned unchanged."""
        for atom, real in (self.rule_set.get("tool_originals") or {}).items():
            if real == tool:
                return atom
        return tool

    def _fact_values(self, step, names: List[str], circuit: Optional[List[str]]
                     ) -> Tuple[Dict[str, dict], List[dict], Optional[dict]]:
        """Every fact of `names` from the evaluator, on the state built WITH the pending call (the two passes, then
        the transfer escape). Returns ({name: {value, source, evidence}}, errors, state info); the check's data is
        kept on the thread."""
        t0 = time.time()
        tool = RESPOND if step.kind == "respond" else step.name
        args = step.arguments if isinstance(step.arguments, dict) else {}
        if circuit is None:
            atom = self._rule_atom(tool)
            circuit = self.aspm.circuit([atom]) if atom in self.aspm.action_predicates else []
        d = new_data(tool, args)
        self._tls.data = d
        st, view, serr, info = self._state_view(step.history, tool, args)
        d.update(state=st, view=view, state_info=info)
        entries = self.facts_doc["facts"]
        results: Dict[str, dict] = {}
        kinds: Dict[str, str] = {}
        if serr is not None:
            d["state_errors"].append(serr)
            self._count("state_errors")
            for n in names:
                results[n] = F.blocking_result(entries[n], serr["kind"], serr["detail"], name=n)
                kinds[n] = "state_error"
        else:
            probe = _EventProbe(self.switches["meaning"] == "saved_judge", getattr(self._tls, "v5_events", None))
            probed: Dict[str, dict] = {}
            for n in names:                                    # 1. every code part (the probe stops at a question)
                r, err = self._run(n, entries[n], st, args, view, probe)
                if err is not None:
                    results[n], kinds[n] = self._error_result(entries[n], n, err, d), "fact_error"
                    continue
                qid = FP.deferred_qid(r)
                if qid is not None:
                    probed[n] = r
                    d["first_question"][n] = qid
                else:
                    results[n], kinds[n] = r, ("code" if not r["problems"] else "blocking_value")
            d["questions"]["pending_facts"] = len(probed)
            known = {n: results[n]["value"] for n in results}
            remaining = [n for n in names if n in probed]
            while remaining:                                   # 2. the questions some rule still needs
                pick = next((n for n in remaining if not self.lazy or self._needed(n, known, circuit, tool)), None)
                if pick is None:
                    break
                remaining.remove(pick)
                results[pick], kinds[pick] = self._answer(pick, entries[pick], st, args, view, d)
                known[pick] = results[pick]["value"]
                d["questions"]["asked_facts"].append(pick)
            for n in remaining:                                # 3. no rule needs them: the blocking value
                results[n], kinds[n] = FP.skipped(entries[n], probed[n]), "lazy_skip"
                d["questions"]["skipped_facts"].append(n)
                d["questions"]["skipped_first_question"][d["first_question"][n]] += 1
        for n in names:                                        # the source kind, for the message builder
            results[n]["v3_source"] = kinds[n]
        d["results"], d["kinds"] = results, kinds
        out = {n: {"value": results[n]["value"], "source": kinds[n], "evidence": evidence_text(kinds[n], results[n])}
               for n in names}
        errors = [{"predicate": e["fact"], "error": e["detail"]} for e in d["fact_errors"]]
        if serr is not None:
            errors.insert(0, {"predicate": None, "error": f"state: {serr['kind']}: {serr['detail']}"})
        info = json.loads(json.dumps(dict(info or {}, seconds=round(time.time() - t0, 3)), default=str))
        self._escape(step, tool, out, d)
        return out, errors, info

    def _escape(self, step, tool: str, out: Dict[str, dict], d: Dict[str, Any]) -> None:
        """The transfer escape (block_memory.py): the transfer fact set true, in `out` and in the check's data."""
        fact = self.transfer_fact
        conv = getattr(self._tls, "conv", None)
        if tool != TRANSFER_TOOL or fact not in out or d["state_errors"] or conv is None:
            return
        esc = escape_candidate(self.domain, memory_of(conv), step.history, self.write_tools, id_paths=self.id_paths)
        if esc is None or out[fact]["value"] is True:
            return
        before = {"value_before": out[fact]["value"], "source_before": out[fact]["source"]}
        res = dict(d["results"][fact], value=True, how=ESCAPE, v3_source=ESCAPE)
        d["results"][fact], d["kinds"][fact] = res, ESCAPE
        out[fact] = {"value": True, "source": ESCAPE,
                     "evidence": f"v4 escape: {esc['tiny_blocks']} tiny blocks on the write "
                                 f"{esc['write_key'][0]} {esc['write_key'][1]} and no later executed attempt"}
        self._tls.escape = dict(esc, fact=fact, **before)
        self._count("escapes")

    # --------------------------------------------------------------------------------------------- blocking facts
    def _rule_blocking_facts(self, rid: Any, cur: Dict[str, Optional[bool]], tool: str) -> set:
        r = self._rt_rules.get(str(rid))
        if r is not None:
            rows = [row for row in r["rows"] if row.get("action") in (None, tool) and not row["holds"]
                    and all(cur.get(f) is None or cur[f] == v for f, v in row["values"].items())]
            s = set()
            for row in rows:
                s |= set(row.get("tipping_facts") or []) | {f for fs in row.get("flip_sets") or [] for f in fs}
            s |= {f for f in r["facts"] if f in cur and cur[f] is None}
            return s or {f for f in r["facts"] if f in cur}
        try:
            atoms = set(self.aspm.rules[rid].atoms) - set(self.aspm.action_predicates)
        except (KeyError, AttributeError):
            return set()
        entries = (self.facts_doc or {}).get("facts") or {}
        return {f for f in atoms if f in cur and (cur[f] is None or cur[f] == (entries.get(f) or {}).get(
            "blocking_value"))}

    def blocking_facts(self, rec: dict, tool: str, kinds: Optional[Dict[str, str]] = None) -> List[dict]:
        """The facts a block rests on; [] for an allowed check. Per violated rule: the rule table rows for this
        action that fit the values used (an unknown fits both) and do not hold; their tipping facts, plus the rule's
        unknown facts. A rule with no table entry: its facts that are unknown or at their blocking value. Each item
        {fact, value, source, text, rules}."""
        if rec.get("action_allowed", True):
            return []
        judged = rec.get("judge") or {}
        cur = {n: (v or {}).get("value") for n, v in judged.items()}
        found: Dict[str, List[str]] = {}
        for v in rec.get("violated_rules") or []:
            rid = v.get("rule_id")
            for f in sorted(self._rule_blocking_facts(rid, cur, tool)):
                found.setdefault(f, []).append(str(rid))
        kinds = kinds or {}
        return [{"fact": f, "value": cur.get(f), "source": kinds.get(f) or (judged.get(f) or {}).get("source"),
                 "text": f in self.text_facts, "rules": rids} for f, rids in sorted(found.items())]




# ----------------------------------------------------------------------------------------------- building
def default_facts_path(domain: str) -> str:
    return os.path.join(env.ROOT, *FACTS_REL.format(domain).split("/"))


def load_rule_table(domain: str, path: Optional[str] = None) -> dict:
    with open(path or os.path.join(env.ROOT, *RULE_TABLE_REL.format(domain).split("/")), encoding="utf-8") as f:
        return json.load(f)


_DOCS: Dict[Tuple[str, str], dict] = {}
_DOCS_LOCK = threading.Lock()


def load_checked_facts(domain: str, path: Optional[str] = None) -> dict:
    """The domain's v4 fact file (or `path`), validated once per process (0 problems, or FactFileProblem). The
    default file also fills TEXT_FACTS[domain]."""
    p = os.path.abspath(path or default_facts_path(domain))
    with _DOCS_LOCK:
        if (domain, p) not in _DOCS:
            if not os.path.isfile(p):
                raise FactFileProblem(f"{domain}: the v4 fact file {p} does not exist (the merge script builds it)")
            doc = FF.load_facts(domain, path=p)
            problems = FF.validate(doc, domain)
            if problems:
                raise FactFileProblem(f"{domain}: {len(problems)} v4 fact file problems: {problems[:3]}")
            _DOCS[(domain, p)] = doc
            if path is None:
                TEXT_FACTS[domain] = text_facts_of(doc)
        return _DOCS[(domain, p)]


def build(domain: str, tools: Optional[List[dict]] = None, *, facts: str = "v4", meaning: str = "saved_judge",
          messages: str = "frozen", lazy: bool = True, answers: Any = None,
          rules_dir: Optional[str] = None, facts_doc: Optional[dict] = None, facts_path: Optional[str] = None,
          rule_table_path: Optional[str] = None, v5: Optional[Tuple[Any, dict, dict]] = None) -> Tracker:
    """The guard of one domain: the frozen rule set (built with A and B), the v4 fact file (0 problems), the rule
    table. facts_doc / facts_path: tests only."""
    F.register_all()                                   # the built-in fact helpers (idempotent)
    check_switches(facts, meaning, messages, answers)
    if v5 is None and domain not in env.DOMAINS:      # v5: any domain; its files and O say what it is
        raise ValueError(f"unknown domain {domain!r}")
    rules_dir = rules_dir or os.path.join(env.data("rules"), domain)
    rs_path = os.path.join(rules_dir, "rule_set.json")
    rs = load_rule_set(rs_path)
    if rs["flags"]["a"] is not True or rs["flags"]["b"] is not True:
        raise ValueError(f"{NAME} needs a rule set built with A and B; {rules_dir} has {rs['flags']}")
    doc = facts_doc if facts_doc is not None else load_checked_facts(domain, facts_path)
    rt = load_rule_table(domain, rule_table_path)
    config = TGRConfig(actionable_feedback=True, judge_effort=JUDGE_EFFORT, epsilon=EPSILON)
    tgr = Tracker(rs, list(tools or []), config, domain, facts=facts, meaning=meaning, messages=messages, lazy=lazy,
                  answers=answers, facts_doc=doc, rule_table=rt, o=None if v5 is None else v5[0])
    tgr.v5 = v5
    if v5 is None:                                # v5: the database is the live one; no env package preload
        build_state([], None, domain=domain)      # load the τ-bench copy and data once, before worker threads
    fp = None if facts_doc is not None else os.path.abspath(facts_path or default_facts_path(domain))
    tgr.info = {"guard": NAME, "version": VERSION, "domain": domain, "switches": dict(tgr.switches), "lazy": lazy,
                "rules_dir": rules_dir, "rule_set_sha256": sha256(rs_path),
                "facts_file": None if fp is None else os.path.relpath(fp, env.ROOT),
                "facts_sha256": None if fp is None else sha256(fp),
                "text_facts": sorted(tgr.text_facts),
                "answers": (getattr(type(answers), "RECORD_NAME", None) or type(answers).__name__)
                if answers is not None else None,
                "backend": getattr(getattr(answers, "backend", None), "name", None)}
    return tgr
