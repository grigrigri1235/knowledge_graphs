"""Real name -> O action, select rules, evaluate, allow/block, check log; episode protocol object.

Seams (contract guard, notes LEAD-1): every other module is reached through its module
object at call time (`stage2.load`, `formula.parse_condition`, `window.windows`,
`conversation.parse`, `fact_eval.FactBook`, `helpers.HelperSet.from_o`), so tests can patch them.
Fail closed: any fault inside a check gives a block, never an allow (B14, B19).
"""
from __future__ import annotations

import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from v5 import conversation, fact_eval, formula, helpers, stage2, window
from v5.paid_gate import PaidCallRefused

if TYPE_CHECKING:
    from v5.backends import Backend
    from v5.conversation import Conversation, Step
    from v5.questions import Answer
    from v5.stage2 import Compiled
    from v5.state import StateSource


_PREFIX = "BLOCKED by policy guardrail:"
_MSG_UNKNOWN_TOOL = _PREFIX + " unknown tool {tool}."      # notes LEAD-2
_MSG_GUARD_ERROR = _PREFIX + " guard error."               # notes LEAD-2
_PENDING_TEXT = "Guard answer pending: this step cannot be decided until the answer arrives."
_WINDOW_TYPE = "generic_v5"                                # notes LEAD-3
_HOWS = ("combine", "skip", "blocking_value", "allow", "pending")
_SENT_RE = re.compile(r"^S(\d+)$")
_IMPLIES = " IMPLIES "
# Exceptions that always propagate (B14, B24a). SystemExit: lead's call (review-1 fix 4).
# Every other BaseException inside a check becomes a block, never an allow.
_PASS_THROUGH = (PaidCallRefused, KeyboardInterrupt, SystemExit)


def _is_id(rid: Any) -> bool:
    """Rule id: a non-empty ASCII digit string ("²" is not one)."""
    return isinstance(rid, str) and rid.isascii() and rid.isdigit()


class GuardLoadError(Exception):
    """compiled/ unusable. `.problems` lists every problem found."""

    problems: list[str]

    def __init__(self, message: str, problems: "list[str] | None" = None) -> None:
        self.problems = list(problems) if problems is not None else [message]
        text = message if self.problems == [message] else \
            message + ": " + "; ".join(self.problems)
        super().__init__(text)


@dataclass(frozen=True)
class CheckRecord:
    step: int
    tool: str
    action: str | None
    decision: str  # "allow" | "block" | "pending"
    reason: str | None
    rules: list[str]
    failing_rules: list[str]
    facts: dict[str, dict]
    questions: list[dict]
    db: str | None
    allows: list[dict]
    errors: list[str]
    pending: list[str]
    message: str | None

    def to_json(self) -> dict:
        return {
            "step": self.step,
            "tool": self.tool,
            "action": self.action,
            "decision": self.decision,
            "reason": self.reason,
            "rules": list(self.rules),
            "failing_rules": list(self.failing_rules),
            "facts": {k: _plain(v) for k, v in self.facts.items()},
            "questions": [_plain(q) for q in self.questions],
            "db": self.db,
            "allows": [_plain(a) for a in self.allows],
            "errors": list(self.errors),
            "pending": list(self.pending),
            "message": self.message,
        }


def _plain(v: Any) -> Any:
    """Copy into JSON-plain shapes: tuples and sets become lists, dicts are copied."""
    if isinstance(v, Mapping):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, (set, frozenset)):
        return sorted(_plain(x) for x in v)
    return v


def _sentence_key(s: str) -> tuple:
    m = _SENT_RE.match(s) if isinstance(s, str) else None
    return (0, int(m.group(1)), "") if m else (1, 0, str(s))


def _err_text(e: BaseException) -> str:
    text = str(e)
    return f"{type(e).__name__}: {text}" if text else type(e).__name__


def _walk(args: Any, path: str) -> tuple[bool, Any]:
    """Value at a dotted `path` in `args`; (False, None) when missing.
    Maps only, like `state._at_path` (review-1 fix 6)."""
    cur = args
    for seg in path.split("."):
        if isinstance(cur, Mapping) and seg in cur:
            cur = cur[seg]
        else:
            return False, None
    return True, cur


def _arg_paths(tool: Any) -> list[str]:
    raw = getattr(tool, "args", None) or []
    out: list[str] = []
    for a in raw:
        p = a if isinstance(a, str) else getattr(a, "path", None)
        if isinstance(p, str) and p not in out:
            out.append(p)
    return out


@dataclass(frozen=True)
class _Rule:
    id: str
    action: str
    tree: Any
    sentences: tuple[str, ...]


class Guard:
    def __init__(self, *, _compiled: "Compiled", _rules: "dict[str, _Rule]",
                 _circuits: "dict[str, list[str]]", _factbook: Any, _backend: Any,
                 _state_source: Any, _words: "set[str] | None") -> None:
        self._compiled = _compiled
        self._rules = _rules
        self._circuits = _circuits
        self._factbook = _factbook
        self._backend = _backend
        self._state_source = _state_source
        self._words = _words
        self._cache: dict[str, str] = {}   # B16: one answer cache per Guard

    # ------------------------------------------------------------------ load
    @classmethod
    def load(cls, dir: str, *, backend: "Backend", state_source: "StateSource",
             words: "set[str] | None" = None) -> "Guard":
        """Read compiled/, validate, build (B1-B4). No key, no client, no call."""
        root = Path(dir)
        cdir = root / "compiled"
        if not (cdir / "build_ok.json").is_file():
            raise GuardLoadError("build not passed")

        try:
            compiled = stage2.load(cdir)
        except (PaidCallRefused, GuardLoadError, KeyboardInterrupt, SystemExit):
            raise
        except BaseException as e:  # CompiledFormatError, missing file, anything
            probs = getattr(e, "problems", None)
            probs = [str(p) for p in probs] if probs else [_err_text(e)]
            raise GuardLoadError("compiled/ unusable", probs) from e

        problems: list[str] = []
        try:
            found = stage2.check(compiled)
            if isinstance(found, list):
                problems.extend(str(p) for p in found)
            else:   # review-1 fix 3: a non-list return is not "no problems"
                problems.append(f"stage2.check returned {type(found).__name__}, not a list")
        except _PASS_THROUGH:
            raise
        except BaseException as e:
            problems.append(f"stage2.check failed: {_err_text(e)}")

        rules, circuits = cls._read_rules(compiled, problems)
        if problems:
            raise GuardLoadError("compiled/ unusable", problems)

        o = compiled.o
        book = fact_eval.FactBook(compiled, o, helpers.HelperSet.from_o(o))
        return cls(_compiled=compiled, _rules=rules, _circuits=circuits, _factbook=book,
                   _backend=backend, _state_source=state_source, _words=words)

    @staticmethod
    def _read_rules(compiled: Any, problems: list[str]
                    ) -> "tuple[dict[str, _Rule], dict[str, list[str]]]":
        rs = getattr(compiled, "rule_set", None)
        if not isinstance(rs, Mapping):
            problems.append("rule_set.json: not an object")
            return {}, {}
        raw_rules = rs.get("rules")
        if not isinstance(raw_rules, list):
            problems.append("rule_set.json: rules is not a list")
            raw_rules = []
        rules: dict[str, _Rule] = {}
        reported: set[str] = set()
        for i, r in enumerate(raw_rules):
            rid = r.get("id") if isinstance(r, Mapping) else None
            if not _is_id(rid):
                problems.append(f"rules[{i}]: id {rid!r} is not a digit string")
                continue
            if rid in rules or rid in reported:
                problems.append(f"rule {rid}: duplicate id")
                continue
            twin = next((o for o in (*rules, *reported) if int(o) == int(rid)), None)
            if twin is not None:   # review-1 fix 2: "1" and "01" are one integer
                problems.append(f"rule {rid}: same number as rule {twin}")
                reported.add(rid)
                continue
            logic = r.get("logic")
            if not isinstance(logic, str) or _IMPLIES not in logic:
                problems.append(f"rule {rid}: logic is not '<action> IMPLIES (<condition>)'")
                reported.add(rid)
                continue
            action, cond_text = logic.split(_IMPLIES, 1)
            action, cond_text = action.strip(), cond_text.strip()
            try:
                tree = formula.parse_condition(cond_text)
            except _PASS_THROUGH:
                raise
            except BaseException as e:
                problems.append(f"rule {rid}: logic does not parse: {_err_text(e)}")
                reported.add(rid)
                continue
            sents = r.get("sentences", [])
            if sents is None:
                sents = []
            if not isinstance(sents, list):
                problems.append(f"rule {rid}: sentences is not a list")
                reported.add(rid)
                continue
            rules[rid] = _Rule(rid, action, tree, tuple(str(s) for s in sents))

        raw_circ = rs.get("circuits")
        if not isinstance(raw_circ, Mapping):
            problems.append("rule_set.json: circuits is not an object")
            raw_circ = {}
        circuits: dict[str, list[str]] = {}
        for action, ids in raw_circ.items():
            if not isinstance(ids, list):
                problems.append(f"circuit {action}: not a list")
                continue
            sel: list[str] = []
            for rid in ids:
                if not _is_id(rid):
                    problems.append(f"circuit {action}: rule id {rid!r} is not a digit string")
                    continue
                rule = rules.get(rid)
                if rule is None:
                    if rid not in reported:  # bad rules are reported once, above
                        problems.append(f"circuit {action}: rule {rid} not in rules")
                    continue
                if rule.action != action:
                    problems.append(f"rule {rid}: logic action {rule.action!r} differs from "
                                    f"circuit key {action!r}")
                    continue
                if rid not in sel:
                    sel.append(rid)
            circuits[str(action)] = sorted(sel, key=int)  # B4

        # review-1 fix 1: a rule outside its circuit, or a circuit key that is not an
        # O action, is never selected. Both would turn into `no_rule` allows (B19, F1.9).
        names = rs.get("action_names")
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            problems.append("rule_set.json: action_names is not a list of strings")
        else:
            known = set(names)
            for action in raw_circ:
                if action not in known:
                    problems.append(f"circuit {action!r}: not an O action name")
        # F4-3: a circuit key must also be a tool of compiled.o, else the real tool's
        # calls never select it and get `no_rule` allows.
        try:
            o_names = {getattr(t, "name", None) for t in compiled.o.tools}
        except TypeError:
            problems.append("compiled O: tools is not a list")
        else:
            for action in raw_circ:
                if action not in o_names:
                    problems.append(f"circuit {action!r}: not a tool of O.json")
        # A rule whose action has no circuit key, or whose circuit leaves it out, is a
        # problem (GD-015 ruling).
        for rid, rule in rules.items():
            ids = raw_circ.get(rule.action)
            if not isinstance(ids, list) or rid not in ids:
                problems.append(f"rule {rid}: not in circuits[{rule.action!r}]")
        return rules, circuits

    @property
    def compiled(self) -> "Compiled":
        return self._compiled

    # ----------------------------------------------------------------- check
    def check(self, conv: "Conversation", step: "Step",
              set_answers: "Mapping[str, Answer]" = {}) -> CheckRecord:
        """Decide `step` (a `conv.steps` item); read-only on conv; set_answers goes into every EvalContext."""
        if not any(s is step or s == step for s in conv.steps):
            raise ValueError("step is not in conv.steps")

        ss = self._state_source
        rec = _Draft(step=step.index, tool=step.name, db=getattr(ss, "label", None))
        try:
            pending = self._select(step, rec)
        except _PASS_THROUGH:
            raise
        except BaseException as e:   # B14; also internal aborts (fact_eval._Abort)
            return rec.guard_error(_err_text(e))
        if rec.done is not None:
            return rec.done

        db = ss.at(conv, step)   # B12: state errors pass through, not caught

        try:
            return self._evaluate(conv, step, pending, db, set_answers, rec)
        except _PASS_THROUGH:
            raise
        except BaseException as e:   # B14; also internal aborts (fact_eval._Abort)
            return rec.guard_error(_err_text(e))

    def _select(self, step: Any, rec: "_Draft") -> Any:
        """Stage 1: action, rules, Pending. Sets `rec.done` when the check ends here."""
        if step.kind == "reply":
            action, tool = "respond", None
            rec.tool = "respond"
        elif step.kind == "call":
            tool = self._compiled.o.tool_by_real(step.name)   # once per check (F3.31)
            # [1e:14]; AR-C2-R1: the tool of kind `respond` is the reply action, not a
            # callable tool, so a call named `respond` that resolves to it is a miss.
            if tool is None or getattr(tool, "kind", None) == "respond":
                rec.done = rec.build("block", "unknown_tool",
                                     _MSG_UNKNOWN_TOOL.format(tool=step.name))
                return None
            action = tool.name
        else:
            raise ValueError(f"unknown step kind {step.kind!r}")
        rec.action = action

        ids = self._circuits.get(action)
        if not ids:
            rec.done = rec.build("allow", "no_rule", None)
            return None
        for rid in ids:
            if rid not in self._rules:
                raise KeyError(f"rule {rid} not loaded")
        rec.rules = list(ids)

        if step.kind == "reply":
            text = step.args.get("text") if isinstance(step.args, Mapping) else None
            # F4-4: the O reply tool has the arg `text` (B5), so Pending.args holds it.
            args = {"text": text} if isinstance(text, str) else {}
            return window.Pending(action="respond", args=args, reply_text=text)
        call = getattr(step, "call", None)
        raw = call.args if call is not None else step.args
        if raw is None:   # B31, B-X22
            rec.errors = ["args_error"]
            rec.done = rec.build("block", "guard_error", _MSG_GUARD_ERROR)
            return None
        args: dict[str, Any] = {}
        for path in _arg_paths(tool):
            found, val = _walk(raw, path)
            if found:
                args[path] = val
        return window.Pending(action=action, args=args, reply_text=None)

    def _evaluate(self, conv: Any, step: Any, pending: Any, db: Any,
                  set_answers: Mapping, rec: "_Draft") -> CheckRecord:
        o = self._compiled.o
        words = self._words
        memo: list = []

        def windows():   # B31: lazy, at most one window.windows call per check
            if not memo:
                memo.append(window.windows(conv, step, pending, o, words=words))
            return memo[0]

        ctx = fact_eval.EvalContext(db=db, pending=pending, windows=windows,
                                    backend=self._backend, set_answers=dict(set_answers),
                                    cache=self._cache)

        # Stage 2: atoms in rule order then atom order, no repeats; one evaluate call.
        rule_atoms: dict[str, list[str]] = {}
        names: list[str] = []
        for rid in rec.rules:
            al = list(formula.atoms(self._rules[rid].tree))
            rule_atoms[rid] = al
            for a in al:
                if a not in names:
                    names.append(a)
        results = self._factbook.evaluate(list(names), ctx)

        values: dict[str, bool] = {}
        seen_q: set = set()
        seen_f: set = set()
        any_pending = False
        bug: str | None = None
        for name in names:
            if name not in results:
                bug = bug or f"{name}: no result from FactBook"
                continue
            r = results[name]
            how, val = r.how, r.value
            rec.facts[name] = {"value": val, "how": how}
            _log_nested(r, name, rec, seen_q, seen_f)
            if r.fault is not None:
                rec.errors.append(f"{name}: {getattr(r.fault, 'kind', r.fault)}")
            keys = tuple(r.pending or ())
            for k in keys:
                if k not in rec.pending:
                    rec.pending.append(k)
            if how not in _HOWS:
                bug = bug or f"{name}: bad how {how!r}"
            elif keys:
                any_pending = True
                if val is not None and type(val) is not bool:
                    bug = bug or f"{name}: value {val!r} is not a bool"
            elif how == "pending":
                bug = bug or f"{name}: pending with no answer keys"
            elif type(val) is not bool:
                bug = bug or f"{name}: value {val!r} is not a bool"
            else:
                values[name] = val

        if bug is not None:
            return rec.guard_error(bug)
        if any_pending:   # stage 3: pending wins over a block found [1e:17]
            return rec.build("pending", "pending", None)

        failing: list[str] = []
        for rid in rec.rules:
            vals = {a: values[a] for a in rule_atoms[rid]}
            ok = formula.eval_condition(self._rules[rid].tree, vals)
            if ok is True:
                continue
            if ok is False:
                failing.append(rid)
                continue
            raise TypeError(f"rule {rid}: condition gave {ok!r}, not a bool")
        if not failing:
            return rec.build("allow", None, None)
        rec.failing_rules = failing
        return rec.build("block", "rule_failed", self._block_message(failing))

    def _block_message(self, failing: list[str]) -> str:
        """B10: fixed text, rule ids in integer order, sentence union sorted by number."""
        sents: list[str] = []
        for rid in failing:
            for s in self._rules[rid].sentences:
                if s not in sents:
                    sents.append(s)
        sents.sort(key=_sentence_key)
        return f"{_PREFIX} rule {', '.join(failing)} ({', '.join(sents)})."


def _log_nested(r: Any, name: str, rec: "_Draft", seen_q: set, seen_f: set) -> None:
    """R4 / fact_eval B22a: log questions and allows of r, then of r.inner, depth first,
    each fact name once per check."""
    if name in seen_f:
        return
    seen_f.add(name)
    q = r.question
    if q is not None and q.qid not in seen_q:
        seen_q.add(q.qid)
        rec.questions.append(_question_dict(q))
    if r.allowed_unclear:
        rec.allows.append({"fact": name, "qid": q.qid if q is not None else None,
                           "value": r.value})
    for sub in (getattr(r, "inner", None) or ()):
        _log_nested(sub, sub.name, rec, seen_q, seen_f)


def _question_dict(q: Any) -> dict:
    calls = [{"wording": c.wording, "window": c.window, "cached": c.cached, "status": c.status}
             for c in (q.calls or ())]
    return {"qid": q.qid, "branch": q.branch, "outcome": q.outcome, "answer": q.answer,
            "calls": calls, "quote": q.quote, "window_kind": q.window_kind,
            "window_type": getattr(q, "window_type", None) or _WINDOW_TYPE}


class _Draft:
    """Fields of one CheckRecord as the check fills them."""

    def __init__(self, *, step: int, tool: str, db: str | None) -> None:
        self.step, self.tool, self.db = step, tool, db
        self.action: str | None = None
        self.rules: list[str] = []
        self.failing_rules: list[str] = []
        self.facts: dict[str, dict] = {}
        self.questions: list[dict] = []
        self.allows: list[dict] = []
        self.errors: list[str] = []
        self.pending: list[str] = []
        self.done: CheckRecord | None = None

    def build(self, decision: str, reason: str | None, message: str | None) -> CheckRecord:
        return CheckRecord(
            step=self.step, tool=self.tool, action=self.action, decision=decision,
            reason=reason, rules=list(self.rules),
            failing_rules=list(self.failing_rules) if decision == "block" else [],
            facts={k: dict(v) for k, v in self.facts.items()},
            questions=list(self.questions), db=self.db, allows=list(self.allows),
            errors=list(self.errors), pending=list(self.pending), message=message)

    def guard_error(self, text: str) -> CheckRecord:
        self.failing_rules = []
        self.errors = [*self.errors, text]
        return self.build("block", "guard_error", _MSG_GUARD_ERROR)


# ------------------------------------------------------------- episode seam
class EpisodeGuard:
    def __init__(self, guard: Guard, *,
                 make_conversation: "Callable[[list[dict]], Conversation] | None" = None) -> None:
        self._guard = guard
        self._make = make_conversation   # None -> conversation.parse at call time (LEAD-1)

    def new_episode(self) -> dict:
        """Fresh state (B23)."""
        return {"records": []}

    def check(self, state: dict, executed: list[dict], msg: dict, index: int, pos: int = 0,
              replies: "Sequence[dict]" = ()) -> dict:
        """Check step (len(executed), pos) of `msg` (B24, B24a, B25; R5: one call per check).

        `msg` is cut to calls 0..pos; `replies` are the tool messages of calls 0..pos-1 (they ran).
        """
        try:
            messages = list(executed) + [msg] + list(replies)
            make = self._make if self._make is not None else conversation.parse
            conv = make(messages)
            at = len(executed)   # LEAD-7: steps of the assistant message
            steps = [s for s in conv.steps if s.index == at and s.pos == pos]
            if not steps:
                rec = self._error_record(index, "no_steps")   # LEAD-6
            else:
                recs = [self._guard.check(conv, s, {}) for s in steps]
                rec = next((r for r in recs if r.decision != "allow"), recs[-1])  # LEAD-5
        except _PASS_THROUGH:
            raise
        except BaseException as e:   # B24a; also internal aborts
            rec = self._error_record(index, _err_text(e))

        record = rec.to_json()
        record["step"] = index   # LEAD-7: the episode's message index
        blocked = rec.decision != "allow"
        if not blocked:
            feedback = ""
        elif rec.decision == "pending":   # B25
            feedback = _PENDING_TEXT
        else:
            feedback = rec.message if isinstance(rec.message, str) and rec.message \
                else _MSG_GUARD_ERROR
        return {"blocked": blocked, "feedback_text": feedback,
                "decision": rec.decision, "record": record}

    def _error_record(self, index: int, text: str,
                      message: str = _MSG_GUARD_ERROR) -> CheckRecord:
        ss = getattr(self._guard, "_state_source", None)
        return CheckRecord(step=index, tool="", action=None, decision="block",
                           reason="guard_error", rules=[], failing_rules=[], facts={},
                           questions=[], db=getattr(ss, "label", None), allows=[],
                           errors=[text], pending=[], message=message)

    def commit(self, state: dict, rec: dict) -> None:
        """Call ran: advance state (B26). Only the record is stored."""
        state["records"].append(rec["record"])


class OnlineGuard(EpisodeGuard):
    """EpisodeGuard plus the keys `repro_online.episode.run_episode` reads (B28)."""

    def check(self, state: dict, executed: list[dict], msg: dict, index: int, pos: int = 0,
              replies: "Sequence[dict]" = ()) -> dict:
        t0 = time.monotonic()
        out = super().check(state, executed, msg, index, pos=pos, replies=replies)
        out["action_allowed"] = not out["blocked"]
        out["usage"] = {"cost_usd": 0.0, "n_llm_calls": 0}   # $0 guard
        out["seconds"] = time.monotonic() - t0
        return out


def online_guard(guard: Guard, *,
                 make_conversation: "Callable[[list[dict]], Conversation] | None" = None) -> OnlineGuard:
    """Wrap `guard` for the live loop (multicall_interface.md)."""
    return OnlineGuard(guard, make_conversation=make_conversation)
