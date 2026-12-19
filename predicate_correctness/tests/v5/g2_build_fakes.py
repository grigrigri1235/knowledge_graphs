"""Shared fakes for the G2 `build` tests. Stdlib + pytest only. No network, no paid call.

Import style in test files (tests/v5 has no __init__.py, so pytest puts the folder on sys.path):
    from g2_build_fakes import World, install_default_fakes, make_cfg, ...

Gives:
- Stand-ins: FakeChunk/make_chunk, FakeSentence, FakeRule/make_rule, make_o (real O, empty),
  FakeGate, RecorderBackend (FileBackend/CannedDraftBackend/RealBackend stand-in),
  make_domain_inputs, make_tag_result, make_stage1_result, make_rule_set,
  make_compiled, make_drop, make_stub, make_stage1_stub, make_dropped_rule.
- World: one object that holds the knobs (chunks, results, raises, gate counts) and the
  `calls` order log. `install_default_fakes(monkeypatch, tmp_path, **overrides)` builds a
  World, patches every `v5.<module>.<func>` build calls, and returns it.
  Change `world.<attr>` (or pass it as an override) before `run_build`.
- Files: make_cfg(tmp_path, **kw), out_dir helper, seed_old_build(out), read_summary(out),
  read_warnings(out), read_log(out), SUMMARY_KEYS (B32 order), run_main(argv, capsys).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

SUMMARY_KEYS = [
    "exit_code", "failed", "pending", "reasons", "stage1_status", "rules", "dropped_rules",
    "dropped_helpers", "lost_sentences", "stubs", "stub_rate", "max_stub_rate",
    "rules_reaching_stub", "uncited_sentences", "unknown_effect_tools", "unchecked_reads",
    "stage0_fallback_lines", "problems", "gate_refused",
]  # contract B32 order, 19 keys

FORBID_READS = {"data/facts", "data/rule_tables", "data/rules", "data/questions", "data/tool_table.json"}


# ---------------------------------------------------------------- stand-in data
@dataclass(frozen=True)
class FakeSentence:
    id: str
    text: str = "text"


@dataclass(frozen=True)
class FakeChunk:
    """Stand-in for splitter.Chunk (the skeleton's `id` property raises)."""
    index: int
    title: str
    sentences: tuple
    id: str = ""

    @property
    def sentence_ids(self):
        return tuple(s.id for s in self.sentences)


def make_chunk(cid: str = "C1", sentence_ids=("S1", "S2"), title: str = "T") -> FakeChunk:
    return FakeChunk(index=int(cid[1:]) - 1, title=title,
                     sentences=tuple(FakeSentence(s) for s in sentence_ids), id=cid)


@dataclass
class FakeRule:
    id: str = "C1.r1"
    chunk: str = "C1"
    action: str = "A"
    sentences: list = field(default_factory=lambda: ["S1"])


def make_rule(rid="C1.r1", chunk="C1", action="A", sentences=("S1",)) -> FakeRule:
    from v5.draft import Rule
    return Rule(id=rid, chunk=chunk, action=action, condition="ok_item", sentences=list(sentences),
                description=None, exception_of=None, exception_subtype=None)


def make_o(domain: str = "airline", tag: str = "o0"):
    """Real (empty) O. `tag` marks which stage returned it (tests compare identity)."""
    from v5.ontology import O
    o = O.__new__(O)  # no ctor call: skeleton O has none
    for k, v in dict(schema_version=1, domain=domain, about=None, types=[], subtypes=[],
                     tools=[], items=[], _tag=tag).items():
        try:
            object.__setattr__(o, k, v)
        except Exception:  # pragma: no cover
            pass
    from v5.ontology import Item, Tool
    o.tools.append(Tool(name="A", writes=False, kind="respond", args=[]))
    o.items.append(Item(name="ok_item", kind="code", provenance="added", sentences=["S1"], derived_from=[],
                        extra={"expr": "True", "value_type": "boolean", "broken": False,
                               "broken_reason": None}))
    return o


def make_domain_inputs(domain="airline", has_package=True, tool_schemas=None):
    from v5.envload import DomainInputs
    return DomainInputs(domain=domain, policy_text="# T\nOne. Two.\n", has_package=has_package,
                        tables={}, tool_schemas=[{"name": "t"}] if tool_schemas is None else tool_schemas)


def make_tag_result(source="tagger", request=None, answer=None, tags=None, log=None):
    from v5.tagger import TagResult
    return TagResult(source=source, tags=tags or {}, log=log or [], request=request, answer=answer)


def make_dropped_rule(rid="R1", action="A", sentences=("S1",), reason="r", problems=()):
    return {"id": rid, "action": action, "sentences": list(sentences), "reason": reason,
            "problems": list(problems)}


def make_stage1_stub(name="X", chunk="C1", kind="fact", reason="stub"):
    return {"chunk": chunk, "kind": kind, "name": name, "reason": reason}


def make_rule_set(n_rules=2, chunk_sentences=None, dispositions=None) -> dict:
    """rule_set.json shape. Default: n kept rules citing S1..Sn, one disposition 'rule' each."""
    rules = [{"id": str(i + 1), "rule_id": f"C1.r{i + 1}", "model_id": f"C1.r{i + 1}", "chunk": "C1",
              "description": "", "action": "A", "condition": "", "logic": "",
              "sentences": [f"S{i + 1}"], "actions": ["A"], "folded": []} for i in range(n_rules)]
    if dispositions is None:
        dispositions = [{"sentence": f"S{i + 1}", "disposition": "rule", "rule_ids": [str(i + 1)],
                         "reason": "", "model_rule_ids": [f"C1.r{i + 1}"]} for i in range(n_rules)]
    return {"flags": {"a": True, "b": True, "label": "v5"}, "domain": "airline", "rules": rules,
            "rule_ids": {r["id"]: r["rule_id"] for r in rules}, "predicates": {}, "action_names": [],
            "circuits": {}, "sentences": [], "dispositions": dispositions}


def make_stage1_result(o=None, status="complete", rules=None, lost_chunks=(), lost_sentences=None,
                       dropped_rules=(), dropped_helpers=(), stubs=(), added_parts=10,
                       rules_reaching_stub=(), unchecked_reads=0, events=(), drafts=None, calls=1):
    from v5.stage1 import Stage1Result
    return Stage1Result(
        status=status, o=o if o is not None else make_o(tag="o1"),
        rules=[make_rule("C1.r1", sentences=("S1",)), make_rule("C1.r2", sentences=("S2",))] if rules is None else rules,
        lost_chunks=list(lost_chunks), lost_sentences=dict(lost_sentences or {}),
        dropped_rules=list(dropped_rules), dropped_helpers=list(dropped_helpers), stubs=list(stubs),
        added_parts=added_parts, rules_reaching_stub=list(rules_reaching_stub),
        unchecked_reads=unchecked_reads, events=list(events), drafts=dict(drafts or {}), calls=calls)


def make_drop(rule_id="C1.r1", chunk="C1", reason="r"):
    from v5.stage2 import Drop
    return Drop(rule_id=rule_id, chunk=chunk, reason=reason)


def make_stub(name="x_field", reason="unbound name x_field", counts_in_rate=False):
    from v5.stage2 import Stub
    return Stub(name=name, reason=reason, counts_in_rate=counts_in_rate)


def make_compiled(o=None, rule_set=None, drops=(), stubs=(), warnings=()):
    from v5.stage2 import Compiled
    return Compiled(o=o if o is not None else make_o(tag="o2"), policy_text="",
                    rule_set=make_rule_set() if rule_set is None else rule_set, facts={}, questions={},
                    rule_table={}, drops=list(drops), stubs=list(stubs), warnings=list(warnings))


# ---------------------------------------------------------------- gate and backends
class FakeGate:
    """count() returns start on the first call, then end on later calls."""

    def __init__(self, start=0, end=0):
        self.start, self.end, self.n = start, end, 0

    def count(self):
        self.n += 1
        return self.start if self.n == 1 else self.end

    def refused(self):
        return []

    def reset_counter(self):
        pass


class RecorderBackend:
    """Stand-in for FileBackend / CannedDraftBackend / RealBackend. Records ctor args."""
    instances: list = []
    raises: Exception | None = None

    def __init__(self, *args, **kwargs):
        self.args, self.kwargs = args, kwargs
        self.mapping = args[0] if args and isinstance(args[0], dict) else kwargs.get("drafts")
        type(self).instances.append(self)

    def complete(self, key, request):
        if self.raises is not None:
            raise self.raises
        return ""

    def pending(self):
        return []


def make_backend_class(name="Rec", raises=None):
    return type(name, (RecorderBackend,), {"instances": [], "raises": raises})


# ---------------------------------------------------------------- world
class World:
    """All knobs for the default fake world, plus the ordered `calls` log.

    Set an attribute to a value, or to an Exception instance/class to make that stage raise.
    Hooks (callables) run inside the fake before it returns: on_install, on_load_domain.
    """

    def __init__(self, tmp_path: Path | None = None):
        self.calls: list[str] = []
        self.args: dict[str, Any] = {}          # name -> last args/kwargs seen
        self.o0 = make_o(tag="o0")
        self.domain_inputs = make_domain_inputs()
        self.tag_result = make_tag_result()
        self.chunks = [make_chunk("C1", ("S1", "S2"))]
        self.stage1 = make_stage1_result()      # value or exception
        self.compiled = make_compiled()
        self.check_result: list[str] = []
        self.stage0_log: list[str] = []
        self.warnings0: list = []
        self.validate_result: list = []
        self.unknown_effect_tools: list[str] = []
        self.gate = FakeGate()
        self.raise_in: dict[str, BaseException] = {}   # func name -> exception to raise
        self.on_install = None
        self.on_load_domain = None
        self.forbid_reads: list = []
        self.write_files = {"rule_set.json": "{}"}     # written by fake stage2.write under out_dir

    def _enter(self, name, *a, **k):
        self.calls.append(name)
        self.args[name] = (a, k)
        exc = self.raise_in.get(name)
        if exc is not None:
            raise exc


def install_default_fakes(monkeypatch, tmp_path: Path | None = None, **overrides) -> World:
    """Patch every v5.<module>.<func> that build.py calls; return the World. One call."""
    import v5.backends as backends
    import v5.envload as envload
    import v5.ontology as ontology
    import v5.paid_gate as paid_gate
    import v5.splitter as splitter
    import v5.stage0 as stage0
    import v5.stage1 as stage1
    import v5.stage2 as stage2
    import v5.tagger as tagger

    w = World(tmp_path)
    for k, v in overrides.items():
        if not hasattr(w, k):
            raise AttributeError(f"unknown World knob {k}")
        setattr(w, k, v)
    ps = monkeypatch.setattr

    def install(*a, **k):
        w._enter("install", *a, **k)
        w.forbid_reads = list(k.get("forbid_reads", a[0] if a else ()))
        if w.on_install:
            w.on_install()
        return w.gate

    def load_domain(domain, **k):
        w._enter("load_domain", domain, **k)
        if w.on_load_domain:
            w.on_load_domain()
        return w.domain_inputs

    def get_tags(domain, tool_schemas, **k):
        w._enter("get_tags", domain, tool_schemas, **k)
        return w.tag_result

    def build_o(inputs, tags):
        w._enter("build_o", inputs, tags)
        return w.o0, list(w.stage0_log)

    def split(text):
        w._enter("split", text)
        return list(w.chunks)

    def run_stage1(chunks, o, backend):
        w._enter("run_stage1", chunks, o, backend)
        if isinstance(w.stage1, BaseException):
            raise w.stage1
        return w.stage1

    def compile_(o, rules, chunks, **k):
        w._enter("compile", o, rules, chunks, **k)
        return w.compiled

    def check(c):
        w._enter("check", c)
        return list(w.check_result)

    def write(c, out_dir):
        w._enter("write", c, out_dir)
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        paths = []
        for name, text in w.write_files.items():
            p = out / name
            p.write_text(text)
            paths.append(p)
        return paths

    def validate(o, *, content_check=None):
        w._enter("validate", o, content_check=content_check)
        return list(w.validate_result)

    def save(o, path):
        w._enter("save", o, path)
        Path(path).write_text(json.dumps({"domain": getattr(o, "domain", "")}))

    ps("v5.paid_gate.install", install, raising=False)
    ps("v5.envload.load_domain", load_domain, raising=False)
    ps("v5.tagger.get_tags", get_tags, raising=False)
    ps("v5.stage0.build_o", build_o, raising=False)
    ps("v5.splitter.split", split, raising=False)
    ps("v5.stage1.run_stage1", run_stage1, raising=False)
    ps("v5.stage2.compile", compile_, raising=False)
    ps("v5.stage2.check", check, raising=False)
    ps("v5.stage2.write", write, raising=False)
    ps("v5.ontology.validate", validate, raising=False)
    ps("v5.ontology.save", save, raising=False)
    ps("v5.ontology.O.unknown_effect_tools", lambda self: list(w.unknown_effect_tools), raising=False)
    ps("v5.backends.FileBackend", make_backend_class("FileBackend"), raising=False)
    ps("v5.backends.CannedDraftBackend", make_backend_class("CannedDraftBackend"), raising=False)
    ps("v5.backends.RealBackend", make_backend_class("RealBackend"), raising=False)
    return w


# ---------------------------------------------------------------- run folder helpers
def make_cfg(tmp_path: Path, **kw):
    """BuildConfig with out_dir = tmp_path/'out' (not created). kw overrides any field."""
    from v5.build import BuildConfig
    kw.setdefault("domain", "airline")
    kw.setdefault("out_dir", Path(tmp_path) / "out")
    return BuildConfig(**kw)


def seed_old_build(out: Path, *, build_ok=True, extra: dict[str, str] | None = None) -> Path:
    """Fill `out` as a finished earlier build (the B3 files plus compiled/ files)."""
    out = Path(out)
    (out / "compiled").mkdir(parents=True, exist_ok=True)
    (out / "O.json").write_text("{}")
    (out / "stage0.log").write_text("old\n")
    (out / "build.log").write_text("build: start: old\n")
    (out / "warnings.jsonl").write_text("")
    (out / "summary.json").write_text(json.dumps({"exit_code": 0}))
    (out / "compiled" / "rules.json").write_text("{}")
    if build_ok:
        (out / "compiled" / "build_ok.json").write_text('{"exit_code": 0}')
    for rel, text in (extra or {}).items():
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return out


def read_summary(out: Path) -> dict:
    return json.loads((Path(out) / "summary.json").read_text())


def read_warnings(out: Path) -> list[dict]:
    text = (Path(out) / "warnings.jsonl").read_text()
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def read_log(out: Path) -> list[str]:
    return (Path(out) / "build.log").read_text().splitlines()


def log_events(out: Path) -> list[str]:
    """Event names in build.log order (`build: <event>: <detail>`)."""
    return [m.group(1) for line in read_log(out) if (m := re.match(r"build: (\w+)", line))]


def real_env_root() -> Path:
    """tau-bench v1 envs root for XG tests (envload B4: tests always pass env_root).
    TAU_BENCH_DIR if set, else the v1 root named in seam_decisions S5."""
    import os
    return Path(os.environ.get("TAU_BENCH_DIR") or "/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs")


def run_main(argv, capsys):
    """Call v5.build.main(argv); return (exit_code, stdout_lines, stderr_text)."""
    from v5 import build
    code = build.main(list(argv))
    cap = capsys.readouterr()
    return code, cap.out.splitlines(), cap.err
