"""Build driver: python -m v5.build."""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from v5 import (backends, envload, formula, ontology, paid_gate, splitter, stage1,
                stage0, stage2, tagger)


FORBID_READS = ("data/facts", "data/rule_tables", "data/rules",
                "data/questions", "data/tool_table.json")
NO_DRAFT = {"rules": [], "no_rule_reason": "smoke: no draft"}
_BUILD_FILES = ("O.json", "stage0.log", "build.log", "warnings.jsonl", "summary.json")


@dataclass(frozen=True)
class BuildConfig:
    domain: str
    out_dir: Path
    policy_path: Path | None = None
    env_root: Path | None = None
    tags_path: Path | None = None
    backend: str = "file"  # "file" | "canned" | "real"
    drafts_dir: Path | None = None
    max_stub_rate: float = 10.0  # percent
    smoke: bool = False


@dataclass(frozen=True)
class BuildResult:
    exit_code: int  # 0, 1, 2, 3, 5 or 6
    summary: dict


class BuildArgError(ValueError):
    """Bad command-line value."""


class _Stop(Exception):
    """Internal: stop the build with a code and a reason."""

    def __init__(self, code: int, reason: str):
        super().__init__(reason)
        self.code = code
        self.reason = reason


def _new_summary(max_rate: float) -> dict:
    return {
        "exit_code": 0, "failed": False, "pending": False, "reasons": [],
        "stage1_status": None, "rules": 0, "dropped_rules": [],
        "dropped_helpers": [], "lost_sentences": {}, "stubs": [],
        "stub_rate": 0.0, "max_stub_rate": max_rate, "rules_reaching_stub": 0.0,
        "uncited_sentences": {}, "unknown_effect_tools": [], "unchecked_reads": 0,
        "stage0_fallback_lines": 0, "problems": [], "gate_refused": 0,
    }


class _Run:
    def __init__(self, cfg: BuildConfig):
        self.cfg = cfg
        self.out = Path(cfg.out_dir)
        self.s = _new_summary(cfg.max_stub_rate)
        self.log: list[str] = []
        self.warnings: list[dict] = []
        self.stdout: list[str] = []
        self.cleared = False
        self.o = None
        self.saved = False

    def note(self, event: str, detail: str = "") -> None:
        self.log.append(f"build: {event}: {detail}")

    def warn(self, stage, chunk, part, kind, detail) -> None:
        self.warnings.append({"stage": stage, "chunk": chunk, "part": part,
                              "kind": kind, "detail": detail})

    def add_warnings(self, stage: str, items) -> None:
        for w in items or []:
            if isinstance(w, dict):
                self.warn(w.get("stage", stage), w.get("chunk"), w.get("part"),
                          w.get("kind", "warning"), w.get("detail", ""))
            else:
                self.warn(stage, None, None, "warning", str(w))

    def write_text(self, name: str, text: str) -> None:
        (self.out / name).parent.mkdir(parents=True, exist_ok=True)
        (self.out / name).write_text(text, encoding="utf-8")

    def write_logs(self) -> None:
        self.write_text("build.log", "\n".join(self.log) + ("\n" if self.log else ""))
        self.write_text("warnings.jsonl", "".join(
            json.dumps(w, ensure_ascii=False) + "\n" for w in self.warnings))

    def write_summary(self) -> None:
        self.write_text("summary.json", json.dumps(self.s, indent=2, ensure_ascii=False) + "\n")


def _clear(run: _Run) -> None:
    out = run.out
    if out.exists():
        entries = list(out.iterdir())
        if entries and not (out / "build.log").exists():
            raise _Stop(2, "out dir is not a build dir")
    run.cleared = True
    out.mkdir(parents=True, exist_ok=True)
    for n in _BUILD_FILES:
        p = out / n
        if p.is_file():
            p.unlink()
    comp = out / "compiled"
    if comp.exists():
        shutil.rmtree(comp)
    t = out / "tagger"
    for n in ("request.json", "answer.txt"):
        if (t / n).is_file():
            (t / n).unlink()


def _load_tags_table(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise _Stop(2, "bad tags file")
    if not isinstance(data, dict):
        raise _Stop(2, "bad tags file")
    return data


def _make_backends(run: _Run, chunks):
    """Return (tagger backend, stage1 backend); the canned stage1 one is finished by _stage1_backend."""
    cfg = run.cfg
    backend = "canned" if cfg.smoke else cfg.backend
    if backend == "real":
        b = backends.RealBackend()
        return b, b
    if backend == "canned":
        return _canned(run, None), None
    return (backends.FileBackend(run.out / "tagger"),
            backends.FileBackend(run.out / "stage1"))


def _canned(run: _Run, chunks):
    cfg = run.cfg
    d = cfg.drafts_dir
    mapping: dict[str, str] = {}
    if d is not None and Path(d).is_dir():
        tp = Path(d) / "tags.json"
        if tp.is_file():
            mapping[f"tag_{cfg.domain}"] = tp.read_text(encoding="utf-8")
    for ch in chunks or []:
        if not ch.sentences:
            continue
        p = Path(d) / f"{ch.id}.json" if d is not None else None
        if p is not None and p.is_file():
            mapping[f"stage1_{ch.id}"] = p.read_text(encoding="utf-8")
        else:
            mapping[f"stage1_{ch.id}"] = json.dumps(NO_DRAFT)
    return backends.CannedDraftBackend(mapping)


def _stage1_backend(run: _Run, chunks, current):
    cfg = run.cfg
    if (cfg.smoke or cfg.backend == "canned"):
        return _canned(run, chunks)
    return current


def _absorb_stage1(run: _Run, s1) -> None:
    s = run.s
    s["dropped_rules"] = [dict(d) for d in s1.dropped_rules]
    s["dropped_helpers"] = [dict(d) for d in s1.dropped_helpers]
    s["lost_sentences"] = {k: list(v) for k, v in s1.lost_sentences.items()}
    s["stubs"] = [{"stage": 1, "chunk": d.get("chunk"), "kind": d.get("kind"),
                   "name": d.get("name"), "reason": d.get("reason")} for d in s1.stubs]
    s["unchecked_reads"] = int(s1.unchecked_reads)
    s["unknown_effect_tools"] = list(s1.o.unknown_effect_tools())
    run.add_warnings("stage1", s1.events)
    _rate(run, s1)


def _rate(run: _Run, s1) -> None:
    names = {r["name"] for r in run.s["stubs"]}
    denom = s1.added_parts
    run.s["stub_rate"] = (len(names) / denom * 100.0) if denom else 0.0


def _save_o(run: _Run, o) -> None:
    run.out.mkdir(parents=True, exist_ok=True)
    ontology.save(o, run.out / "O.json")
    run.saved = True


def _kind(o, name):
    try:
        return o.kind(name)
    except Exception:
        return None


def _finish_stage2(run: _Run, s1, chunks, c, problems) -> None:
    s = run.s
    rule_ids = c.rule_set.get("rule_ids", {})
    kept = list(rule_ids.values())
    s["rules"] = len(kept)
    by_id = {r.id: r for r in s1.rules}
    for d in c.drops:
        r = by_id.get(d.rule_id)
        s["dropped_rules"].append({
            "id": d.rule_id, "action": r.action if r else "",
            "sentences": list(r.sentences) if r else [],
            "reason": d.reason, "problems": []})
    for st in c.stubs:
        s["stubs"].append({"stage": 2, "chunk": None,
                           "kind": _kind(c.o, st.name),
                           "name": st.name, "reason": st.reason})
    names = {r["name"] for r in s["stubs"] if r["stage"] == 1}
    names |= {st.name for st in c.stubs if st.counts_in_rate}
    s["stub_rate"] = (len(names) / s1.added_parts * 100.0) if s1.added_parts else 0.0
    kset = set(kept)
    reach = set(s1.rules_reaching_stub or [])
    rules_l = c.rule_set.get("rules", [])
    hit = sum(1 for e in rules_l if e.get("rule_id") in reach or reach & set(e.get("folded", [])))
    s["rules_reaching_stub"] = (hit / len(rules_l) * 100.0) if rules_l else 0.0
    cid = {sid: ch.id for ch in chunks for sid in ch.sentence_ids}
    lost = set(s["lost_sentences"])
    unc: dict[str, list[str]] = {}
    for row in c.rule_set.get("dispositions", []):
        if row.get("disposition") == "no_rule":
            ch = cid.get(row["sentence"])
            if ch is not None and ch not in lost:
                unc.setdefault(ch, []).append(row["sentence"])
    s["uncited_sentences"] = unc
    extra = [f"stub: {st.name}: {st.reason}" for st in c.stubs
             if st.reason.startswith("unbound name")]
    s["problems"] = list(problems) + extra
    run.add_warnings("stage2", c.warnings)


def _gates(run: _Run, problems: list[str]) -> int:
    s = run.s
    reasons: list[str] = []
    code = 0
    if s["dropped_rules"]:
        reasons.append("dropped rule")
    if s["lost_sentences"]:
        reasons.append("lost chunk")
    if s["stage1_status"] == "incomplete":
        reasons.append("stage 1 incomplete")
    if s["rules"] == 0:
        reasons.append("no rules")
    if reasons:
        code = 6
    if s["stub_rate"] > run.cfg.max_stub_rate:
        reasons.append("stub rate above limit")
        code = code or 5
    if problems:
        reasons.append("cross-file problem")
        code = code or 1
    s["reasons"] = reasons
    if run.cfg.smoke:
        if code == 0 and s["stubs"]:
            code = 1
        elif code in (5, 6):
            code = 1
    return code


def _execute(run: _Run, gate, start_count: int) -> None:
    cfg, s = run.cfg, run.s
    run.note("start", f"domain={cfg.domain}")
    run.note("backend", "canned" if cfg.smoke else cfg.backend)
    if cfg.env_root is None and not os.environ.get("TAU_BENCH_DIR"):
        raise _Stop(2, "env load: TAU_BENCH_DIR not set")  # before _clear: keep compiled/
    _clear(run)
    run.note("clear", str(run.out))
    if cfg.drafts_dir is not None and not (cfg.smoke or cfg.backend == "canned"):
        run.warn("build", None, None, "ignored_flag",
                 "--drafts-dir is only used with the canned backend.")
    try:
        inputs = envload.load_domain(cfg.domain, env_root=cfg.env_root,
                                     policy_path=cfg.policy_path)
    except envload.EnvLoadError as e:
        raise _Stop(2, f"env load: {e}")
    if not inputs.has_package:
        raise _Stop(2, f"env load: no env package for {cfg.domain}")
    table = _load_tags_table(cfg.tags_path) if cfg.tags_path is not None else None
    tag_b, s1_b = _make_backends(run, None)
    try:
        if table is not None:
            tags = tagger.get_tags(cfg.domain, inputs.tool_schemas, table=table, backend=None)
        else:
            tags = tagger.get_tags(cfg.domain, inputs.tool_schemas, table=None, backend=tag_b)
    except (backends.AnswerPending, backends.StaleAnswer):
        raise _Stop(3, "pending at tagger")
    except backends.BackendError:
        raise _Stop(2, "aborted at tagger")
    run.note("tags", f"source={tags.source}")
    if tags.request is not None:
        run.write_text("tagger/request.json",
                       json.dumps(tags.request, indent=2, ensure_ascii=False) + "\n")
    if tags.answer is not None:
        run.write_text("tagger/answer.txt", tags.answer)
    o, log0 = stage0.build_o(inputs, tags)
    run.o = o
    run.write_text("stage0.log", "".join(line + "\n" for line in log0))
    fb = 0
    for line in log0:
        parts = line.split(": ", 2)
        if len(parts) >= 2 and parts[1] in stage0.FALLBACK_EVENTS:
            fb += 1
            run.warn("stage0", None, parts[2].split(": ")[0] if len(parts) > 2 else None,
                     parts[1], line)
    s["stage0_fallback_lines"] = fb
    run.note("stage0", f"lines={len(log0)}")
    chunks = splitter.split(inputs.policy_text)
    run.note("split", f"chunks={len(chunks)}")
    s1_b = _stage1_backend(run, chunks, s1_b)
    s["unknown_effect_tools"] = list(o.unknown_effect_tools())
    try:
        s1 = stage1.run_stage1(chunks, o, s1_b)
    except stage1.Stage1Pending as e:
        s["stage1_status"] = e.status
        if e.partial is not None:
            run.o = e.partial.o
            _absorb_stage1(run, e.partial)
        raise _Stop(3, f"pending at {e.chunk_id}")
    except stage1.Stage1Aborted as e:
        s["stage1_status"] = e.status
        if e.partial is not None:
            run.o = e.partial.o
            _absorb_stage1(run, e.partial)
        if isinstance(e.__cause__, paid_gate.PaidCallRefused):
            raise _Stop(2, "paid call refused")
        raise _Stop(2, f"aborted at {e.chunk_id}")
    s["stage1_status"] = s1.status
    run.o = s1.o
    _save_o(run, s1.o)
    _absorb_stage1(run, s1)
    run.note("stage1", f"status={s1.status}")
    problems = [str(p) for p in ontology.validate(s1.o, content_check=formula.content_problems)]
    c = stage2.compile(s1.o, s1.rules, chunks, warnings=[])
    run.note("stage2", f"drops={len(c.drops)}")
    check = list(stage2.check(c))
    run.note("check", f"problems={len(check)}")
    problems += check
    stage2.write(c, run.out / "compiled")
    _finish_stage2(run, s1, chunks, c, problems)
    code = _gates(run, problems)
    run.note("gate", f"code={code}")
    s["exit_code"] = code


def run_build(cfg: BuildConfig) -> BuildResult:
    """Run the whole build; never raises for build faults, returns the exit code."""
    run = _Run(cfg)
    s = run.s
    gate = None
    start = 0
    code = 0
    try:
        gate = paid_gate.install(forbid_reads=FORBID_READS)
        start = gate.count()
        _execute(run, gate, start)
        code = s["exit_code"]
    except _Stop as e:
        code = e.code
        s["reasons"] = [e.reason]
    except paid_gate.PaidCallRefused:
        code = 2
        s["reasons"] = ["paid call refused"]
    except Exception as e:  # B10
        code = 2
        s["reasons"] = [f"internal error: {type(e).__name__}"]
    refused = 0
    if gate is not None:
        try:
            refused = max(0, gate.count() - start)
        except Exception:
            refused = 0
    s["gate_refused"] = refused
    if refused and code != 2:
        code = 2
        s["reasons"] = ["paid call refused"]
    elif refused and "paid call refused" not in s["reasons"]:
        s["reasons"].append("paid call refused")
    s["exit_code"] = code
    s["failed"] = code in (1, 2, 5, 6)
    s["pending"] = code == 3
    try:
        _report(run)
        run.note("end", f"exit={code} refused={refused}")
        if run.cleared and run.o is not None and not run.saved:
            _save_o(run, run.o)
        if run.cleared:
            run.write_logs()
            run.write_summary()
        if code == 0 and run.cleared:
            comp = run.out / "compiled"
            comp.mkdir(parents=True, exist_ok=True)
            (comp / "build_ok.json").write_text(json.dumps({"exit_code": 0}), encoding="utf-8")
    except OSError:
        pass
    return BuildResult(exit_code=code, summary=s)


def _report(run: _Run) -> None:
    s = run.s
    for d in s["dropped_rules"]:
        run.stdout.append(f"DROPPED RULE {d['id']} {d['action']}: {d['reason']}")
    if "stub rate above limit" in s["reasons"]:
        run.stdout.append(f"STUB RATE {s['stub_rate']:.2f}% above limit {s['max_stub_rate']:.2f}%")
    for r in s["reasons"]:
        if r.startswith("pending at "):
            run.stdout.append(f"PENDING at {r[len('pending at '):]}")


def _parse_rate(text: str) -> float:
    try:
        v = float(text)
    except ValueError:
        raise BuildArgError(f"--max-stub-rate: not a number: {text!r}")
    if not math.isfinite(v) or v < 0:
        raise BuildArgError(f"--max-stub-rate: must be a finite number >= 0: {text!r}")
    return v


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise BuildArgError(message)


def parse_args(argv: Sequence[str]) -> BuildConfig:
    """Parse and check flags; raise BuildArgError on any bad value."""
    p = _Parser(prog="python -m v5.build", allow_abbrev=False, description="Build the v5 rule files for one domain ($0).")
    p.add_argument("--domain", required=True)
    p.add_argument("--out")
    p.add_argument("--policy")
    p.add_argument("--env-root")
    p.add_argument("--tags")
    p.add_argument("--backend", choices=("file", "canned", "real"), default="file")
    p.add_argument("--drafts-dir")
    p.add_argument("--max-stub-rate", default="10")
    p.add_argument("--smoke", action="store_true")
    ns = p.parse_args(list(argv))
    rate = _parse_rate(ns.max_stub_rate)
    backend = "canned" if ns.smoke else ns.backend
    drafts = Path(ns.drafts_dir) if ns.drafts_dir else None
    if drafts is None and backend == "canned":
        drafts = Path("tests/fixtures/v5_smoke") / ns.domain
    if ns.out:
        out = Path(ns.out)
    elif ns.smoke:
        out = Path(tempfile.mkdtemp(prefix=f"v5_smoke_{ns.domain}_"))
    else:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out = Path("output") / f"build_{ns.domain}_{ts}"
    return BuildConfig(
        domain=ns.domain, out_dir=out,
        policy_path=Path(ns.policy) if ns.policy else None,
        env_root=Path(ns.env_root) if ns.env_root else None,
        tags_path=Path(ns.tags) if ns.tags else None,
        backend=backend, drafts_dir=drafts, max_stub_rate=rate, smoke=ns.smoke)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry: parse_args, run_build, print the report lines, return the exit code."""
    try:
        cfg = parse_args(sys.argv[1:] if argv is None else argv)
    except BuildArgError as e:
        print(f"build: bad argument: {e}", file=sys.stderr)
        return 2
    except SystemExit as e:  # -h
        return int(e.code or 0)
    run_result = run_build(cfg)
    # report lines are rebuilt from the summary so they match the file
    run = _Run(cfg)
    run.s = run_result.summary
    _report(run)
    for line in run.stdout:
        print(line)
    if run_result.exit_code == 2:
        for r in run_result.summary.get("reasons", []):
            print(f"build: {r}", file=sys.stderr)
    print(f"build: exit {run_result.exit_code}")
    return run_result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
