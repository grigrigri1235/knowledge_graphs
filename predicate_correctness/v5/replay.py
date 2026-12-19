"""Offline driver over saved conversations (python -m v5.replay).

Other modules are reached through the module object at call time (not by
`from ... import name`), so test seams on `v5.state.source_for`,
`v5.guard.Guard.load`, `v5.envload.load_domain`, `v5.paid_gate.install`,
`v5.conversation.parse` and `v5.ontology.load` take effect.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from v5 import backends, conversation, envload, guard as guard_mod, ontology, paid_gate, state

if TYPE_CHECKING:
    from v5.envload import DomainInputs
    from v5.guard import Guard
    from v5.ontology import O
    from v5.state import StateSource

_OWNED = ("checks.jsonl", "errors.jsonl", "pending.json", "summary.json", "replay.log")


class ReplayError(Exception): ...


@dataclass(frozen=True)
class SavedConv:
    id: str
    domain: str
    task_index: int | None
    messages: list[dict]


@dataclass(frozen=True)
class Select:
    limit: int | None = None
    tasks: tuple[int, ...] | None = None
    arms: tuple[str, ...] = ("none",)


@dataclass
class ReplayResult:
    out_dir: str
    conversations: int
    checks: int
    decisions: dict[str, int]
    pending_keys: list[str]
    error_rows: int
    mismatches: list[str]
    exit_code: int


# ------------------------------------------------------------------ loading

def _episode_files(path: str) -> list[Path]:
    p = Path(path)
    if not p.exists():
        raise ReplayError(f"path does not exist: {path}")
    if p.is_file():
        return [p]
    files = sorted(p.rglob("episodes.jsonl"), key=lambda f: str(f))
    if not files:
        raise ReplayError(f"no episodes.jsonl under {path}")
    return files


def _read_rows(f: Path) -> list[dict]:
    try:
        text = f.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise ReplayError(f"cannot read {f}: {e}") from e
    rows: list[dict] = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError as e:
            raise ReplayError(f"{f}:{n}: not JSON: {e}") from e
        if not isinstance(row, dict):
            raise ReplayError(f"{f}:{n}: row is not an object")
        rows.append(row)
    if not rows:
        raise ReplayError(f"{f}: empty file")
    return rows


def load_saved(path: str, *, select: Select | None = None,
               domain: str | None = None) -> list[SavedConv]:
    """Read episodes.jsonl files."""
    sel = select or Select()
    out: list[SavedConv] = []
    for f in _episode_files(path):
        arm = f.parent.name
        dom_dir = f.parent.parent
        set_dir = dom_dir.parent
        if domain is None and Path(path).is_dir() and f.parent == Path(path):
            raise ReplayError(f"{f}: root is an arm folder; pass the set root "
                              f"(<set>/<domain>/<arm>/episodes.jsonl) or a domain")
        if domain is None and not (arm and dom_dir.name and set_dir.name):
            raise ReplayError(f"{f}: path has no <set>/<domain>/<arm> folders; pass a domain")
        if domain is not None and dom_dir.name != domain:
            raise ReplayError(f"{f}: rows are domain {dom_dir.name!r} but "
                              f"--domain is {domain!r}; refusing to relabel")
        dom = dom_dir.name if domain is None else domain
        explicit = domain is not None and Path(path).is_file()
        if arm not in sel.arms and not explicit:
            continue
        for k, row in enumerate(_read_rows(f)):
            if "executed" in row:
                msgs = row["executed"]
            elif arm != "none":
                raise ReplayError(f"{f} row {k}: arm {arm!r} row has no 'executed'")
            else:
                msgs = row.get("messages")
            if not isinstance(msgs, list):
                raise ReplayError(f"{f} row {k}: no list of messages")
            ti = row.get("task_index")
            if isinstance(ti, bool) or not isinstance(ti, int):
                ti = None
            out.append(SavedConv(f"{set_dir.name}/{dom}/{arm}/{ti}#{k}", dom, ti, msgs))
    if sel.tasks is not None:
        keep = set(sel.tasks)
        out = [c for c in out if c.task_index in keep]
    if sel.limit is not None:
        out = out[:max(0, sel.limit)]
    return out


# ------------------------------------------------------------- expectations

def check_expectations(rows: list[dict], expect: dict) -> list[str]:
    """[] = all met."""
    index: dict[tuple, dict] = {}
    for r in rows:
        index.setdefault((r.get("conv"), r.get("step")), r)
    bad: list[str] = []
    for e in (expect or {}).get("expectations", []):
        conv, step = e.get("conv"), e.get("step")
        label = f"conv {conv} step {step}"
        row = index.get((conv, step))
        if row is None:
            bad.append(f"{label}: no check line")
            continue
        why: list[str] = []
        if "decision" in e and row.get("decision") != e["decision"]:
            why.append(f"decision {row.get('decision')!r}, expected {e['decision']!r}")
        if "rule" in e and str(e["rule"]) not in [str(x) for x in row.get("failing_rules") or []]:
            why.append(f"rule {e['rule']!r} not in failing_rules {row.get('failing_rules')!r}")
        qs = [q for q in row.get("questions") or [] if isinstance(q, dict)]
        if "window" in e and not any(q.get("window_kind") == e["window"] for q in qs):
            why.append(f"no question with window_kind {e['window']!r}")
        if "question" in e and not any(q.get("qid") == e["question"] for q in qs):
            why.append(f"no question {e['question']!r}")
        if why:
            bad.append(f"{label}: " + "; ".join(why))
    return bad


# ------------------------------------------------------------------- replay

_FORBID_READS = ("data/facts", "data/rule_tables", "data/rules", "data/questions",
                 "data/tool_table.json")


def _dump(obj) -> str:
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def _gate_count(gate) -> int:
    count = getattr(gate, "count", None)
    if callable(count):
        return int(count())
    refused = getattr(gate, "refused", None)
    if callable(refused):
        return len(refused())
    return 0


def replay(convs: list[SavedConv], guard: "Guard", *, out_dir: str,
           expect: dict | None = None, set_answers: dict | None = None,
           backend_name: str = "file", gate=None,
           gate_start: int | None = None) -> ReplayResult:
    """Run every check, write files."""
    os.makedirs(out_dir, exist_ok=True)
    for name in _OWNED:
        try:
            os.remove(os.path.join(out_dir, name))
        except FileNotFoundError:
            pass
    if gate is None:
        gate = paid_gate.install(forbid_reads=_FORBID_READS)
    if gate_start is None:
        gate_start = _gate_count(gate)  # only refusals during this replay count

    rows: list[dict] = []
    err_rows: list[dict] = []
    log_lines: list[str] = []
    decisions = {"allow": 0, "block": 0, "pending": 0}
    by_rule: dict[str, int] = {}
    pending: set[str] = set()

    with open(os.path.join(out_dir, "checks.jsonl"), "w", encoding="utf-8") as checks_f:
        for sc in convs:
            counts = {"allow": 0, "block": 0, "pending": 0}
            nsteps = 0
            try:
                conv = conversation.parse(sc.messages)
            except conversation.ConversationError as e:
                err_rows.append({"conv": sc.id, "step": None,
                                 "error": type(e).__name__, "text": str(e)})
                log_lines.append(f"{sc.id} steps=0 allow=0 block=0 pending=0 error=ConversationError")
                continue
            failed = None
            for step in conv.steps:
                try:
                    if set_answers:
                        rec = guard.check(conv, step, set_answers)
                    else:
                        rec = guard.check(conv, step)
                except state.StateError as e:
                    err_rows.append({"conv": sc.id, "step": step.index,
                                     "error": type(e).__name__, "text": str(e)})
                    failed = type(e).__name__
                    break
                d = rec.to_json()
                line = {"conv": sc.id, **d}
                rows.append(line)
                checks_f.write(json.dumps(line, ensure_ascii=False) + "\n")
                nsteps += 1
                dec = d.get("decision")
                if dec in decisions:
                    decisions[dec] += 1
                    counts[dec] += 1
                for r in d.get("failing_rules") or []:
                    by_rule[str(r)] = by_rule.get(str(r), 0) + 1
                pending.update(str(k) for k in d.get("pending") or [])
            tail = f" error={failed}" if failed else ""
            log_lines.append(f"{sc.id} steps={nsteps} allow={counts['allow']} "
                             f"block={counts['block']} pending={counts['pending']}{tail}")

    with open(os.path.join(out_dir, "errors.jsonl"), "w", encoding="utf-8") as f:
        for e in err_rows:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    pending_keys = sorted(pending)
    if pending_keys:
        with open(os.path.join(out_dir, "pending.json"), "w", encoding="utf-8") as f:
            f.write(_dump({"count": len(pending_keys), "keys": pending_keys}))
    mismatches = check_expectations(rows, expect) if expect else []
    gate_refused = _gate_count(gate) - gate_start
    if gate_refused > 0:
        code = 2
    elif decisions["pending"] > 0 or pending_keys:
        code = 3
    elif err_rows or mismatches:
        code = 1
    else:
        code = 0
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        f.write(_dump({"conversations": len(convs), "checks": len(rows), "decisions": decisions,
                       "by_rule": by_rule, "error_rows": len(err_rows), "mismatches": mismatches,
                       "gate_refused": gate_refused, "backend": backend_name, "exit_code": code}))
    with open(os.path.join(out_dir, "replay.log"), "w", encoding="utf-8") as f:
        f.write("".join(s + "\n" for s in log_lines))
    return ReplayResult(out_dir, len(convs), len(rows), decisions, pending_keys,
                        len(err_rows), mismatches, code)


def bind_live(inputs: "DomainInputs", o: "O", env: object) -> "StateSource":
    """Online seam: live-DB state source."""
    return state.source_for(inputs, o, live_env=env)


# ---------------------------------------------------------------------- CLI

def _int_list(text: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in text.split(",") if x.strip() != "")
    except ValueError as e:
        raise argparse.ArgumentTypeError(f"bad task list: {text!r}") from e


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m v5.replay")
    p.add_argument("--compiled", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--domain")
    p.add_argument("--backend", choices=("file", "fake"), default="file")
    p.add_argument("--answers")
    p.add_argument("--policy", choices=("allow", "block", "unclear"), default="allow")
    p.add_argument("--limit", type=int)
    p.add_argument("--tasks", type=_int_list)
    p.add_argument("--arm", default="none")
    p.add_argument("--expect")
    return p


def _fake_default(policy: str):
    reply = json.dumps({"answer": policy})

    def default(_request) -> str:
        return reply
    return default


def _load_expect(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise ReplayError(f"cannot read expectations {path}: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("expectations", []), list):
        raise ReplayError(f"{path}: expected {{'expectations': [...]}}")
    return data


def main(argv: list[str] | None = None) -> int:
    """CLI, returns exit code."""
    gate = paid_gate.install(forbid_reads=_FORBID_READS)
    gate_start = _gate_count(gate)
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    try:
        arms = tuple(a for a in args.arm.split(",") if a) or ("none",)
        select = Select(limit=args.limit, tasks=args.tasks, arms=arms)
        convs = load_saved(args.data, select=select, domain=args.domain)
        expect = _load_expect(args.expect) if args.expect else None
        o = ontology.load(os.path.join(args.compiled, "O.json"))
        build_dir = os.path.dirname(os.path.abspath(args.compiled))
        for c in convs:
            if c.domain != o.domain:
                raise ReplayError(f"conversation {c.id} domain {c.domain!r} differs "
                                  f"from compiled domain {o.domain!r}")
        inputs = envload.load_domain(o.domain)
        source = state.source_for(inputs, o)
        if args.backend == "fake":
            backend = backends.FakeBackend({}, default=_fake_default(args.policy))
        else:
            ans = args.answers if args.answers else os.path.join(args.out, "answers")
            if os.path.exists(ans) and not os.path.isdir(ans):
                raise ReplayError(f"--answers is not a directory: {ans}")
            backend = backends.FileBackend(Path(ans))
        g = guard_mod.Guard.load(build_dir, backend=backend, state_source=source)
        set_answers: dict = {}
        if args.backend == "fake" and args.policy in ("allow", "block"):
            try:
                qs = g.compiled.questions["questions"]
                set_answers = {qid: args.policy for qid in qs}
            except (AttributeError, KeyError, TypeError) as e:
                raise ReplayError(f"cannot read compiled questions for --policy "
                                  f"{args.policy}: {e!r}") from e
        res = replay(convs, g, out_dir=args.out, expect=expect, set_answers=set_answers,
                     backend_name=args.backend, gate=gate, gate_start=gate_start)
    except paid_gate.PaidCallRefused as e:
        print(f"paid call refused: {e}", file=sys.stderr)
        return 2
    except guard_mod.GuardLoadError as e:
        for p in getattr(e, "problems", None) or [str(e)]:
            print(f"guard load problem: {p}", file=sys.stderr)
        return 2
    except (ReplayError, envload.EnvLoadError, ontology.OntologyFormatError, OSError) as e:
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print(f"replay: {res.conversations} conversations, {res.checks} checks, "
          f"{res.decisions}, exit {res.exit_code}")
    return res.exit_code


if __name__ == "__main__":
    sys.exit(main())
