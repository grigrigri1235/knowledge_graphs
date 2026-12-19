# build

The build driver. It runs tagger, Stage 0, splitter, Stage 1 and Stage 2 in order for one domain, writes one run folder, applies the gates and sets the exit code.
Files under `predicate_correctness/v5/`: `build.py` (run as `python -m v5.build`). Every run is $0: no flag can make a paid call.

## Interface

```python
@dataclass(frozen=True)
class BuildConfig:
    domain: str                      # domain name, e.g. "airline"
    out_dir: Path                    # run folder
    policy_path: Path | None = None  # passed to envload.load_domain
    env_root: Path | None = None     # passed to envload.load_domain
    tags_path: Path | None = None    # tag table JSON; None = ask the tagger; read in run_build after install() [A1-X17]
    backend: str = "file"            # "file" | "canned" | "real"
    drafts_dir: Path | None = None   # canned backend: <chunk_id>.json drafts, tags.json
    max_stub_rate: float = 10.0      # percent
    smoke: bool = False

@dataclass(frozen=True)
class BuildResult:
    exit_code: int                   # 0, 1, 2, 3, 5 or 6
    summary: dict                    # same content as <out_dir>/summary.json

def run_build(cfg: BuildConfig) -> BuildResult:
    """Run the whole build; never raises for build faults, returns the exit code."""

def parse_args(argv: Sequence[str]) -> BuildConfig:
    """Parse and check flags; raise BuildArgError on any bad value."""

def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry: parse_args, run_build, print the report lines, return the exit code."""

class BuildArgError(ValueError): ...
```

Fields used from `envload.DomainInputs`: `tool_schemas`, `has_package`. [S7]
Calls used from other modules (seams, not changed here): `paid_gate.install`, `envload.load_domain`, `tagger.get_tags`, `stage0.build_o`, `ontology.save`, `ontology.load`, `splitter.split`, `stage1.run_stage1`, `stage2.compile/check/write`, `backends.FileBackend/CannedDraftBackend/RealBackend`.

## CLI

| flag | default | meaning |
|---|---|---|
| `--domain NAME` | required | domain to build; one domain per run (F1.7) |
| `--out DIR` | `output/build_<domain>_<UTC yyyymmddThhmmssZ>` | run folder; created if missing; a rerun into a finished folder clears the old build files first (B3) |
| `--policy FILE` | envload default for the domain | policy text file |
| `--env-root DIR` | envload default | root that holds the domain's DB tables, tool schemas and env code |
| `--tags FILE` | none (ask the tagger) | tag table JSON `{real tool name: entry}`; with it no tagger model call is made: build calls `tagger.get_tags(domain, tool_schemas, table=<the parsed dict>)` (tagger B1) and passes the returned `TagResult` to Stage 0 [D-G2-1] (G3.12). Read in `run_build` after `install()`. Missing file, bad JSON or not an object → exit 2, reason `bad tags file`, before the tagger. [A1-X17] |
| `--backend {file,canned,real}` | `file` | `file`: answers are files in `<out>/tagger/` and `<out>/stage1/` (stand-in mode). `canned`: ready-made drafts from `--drafts-dir`. `real`: refused (B6) |
| `--drafts-dir DIR` | `tests/fixtures/v5_smoke/<domain>` | only with `canned`: `<chunk_id>.json` drafts and `tags.json` |
| `--max-stub-rate PCT` | `10` | stub-rate limit in percent. A rate exactly at the limit passes (F7.74) |
| `--smoke` | off | shorthand for `--backend canned`, plus the smoke exit rule (B21). `--out` then defaults to a temp folder |
| `-h`, `--help` | | print usage, exit 0 |

No flag names a model, a key, an endpoint or a spend limit. Unknown flags are errors (exit 2).

## Exit codes

| code | meaning | `failed` | `pending` | summary written |
|---|---|---|---|---|
| 0 | build finished, no gate fired (F7.68) | false | false | yes |
| 1 | `stage2.check` or `ontology.validate` found a problem (and nothing higher fired) | true | false | yes |
| 2 | aborted (backend or network error, `PaidCallRefused`, internal error), bad arguments, or env missing (B11, B11a) | true | false | yes, except for bad arguments, `out dir is not a build dir` and `env load: TAU_BENCH_DIR not set` (nothing touched) |
| 3 | pending: a file answer is missing, blank or stale | false | true | yes |
| 4 | not used (kept free so 5 and 6 keep their v4 numbers) | | | |
| 5 | stub rate above the limit | true | false | yes |
| 6 | a rule dropped, a lost chunk, Stage 1 status not `complete`, or 0 rules | true | false | yes |

When several gates fire, the highest code wins: 6 over 5 over 1 (F7.77). Codes 2 and 3 end the build before the gates, so they never combine with 1, 5 or 6.

## Behavior

| # | rule |
|---|---|
| B1 | Order of work: install `paid_gate`, check the env root (B11a), clear old files, `load_domain`, tags, Stage 0, split, Stage 1, Stage 2 compile, `stage2.check`, write `compiled/`, gates, write `summary.json`, then (exit 0 only) write `compiled/build_ok.json` = `{"exit_code": 0}` as the last step. [A1-X3] [69e288d] Each stage sees O as the stage before left it. (F2.1, F2.2, F2.3, F1.7) |
| B2 | One run builds one domain. The build makes the rule files once per domain; the guard (Stage 3) is not part of the build and is never run here. (F1.7, F2.1, F2.2) |
| B3 | Before any stage runs, delete `O.json`, `stage0.log`, `build.log`, `warnings.jsonl`, `summary.json` and every file under `compiled/` (`compiled/build_ok.json` included [A1-X3]). Also delete `tagger/request.json` and `tagger/answer.txt`; keep `<key>.request.json` and `<key>.answer.json` [A1-X16]. Clear `compiled/` only when `--out` is empty or holds `build.log`; otherwise exit 2, reason `out dir is not a build dir` [A1-X15]; on that exit the build writes no file into `--out` [AR-G2-B1]. Do not delete `tagger/` or `stage1/` (they hold the file answers a stand-in run needs). A failed build therefore never leaves an old pass. (F4.162, F7.79, C7.4) |
| B4 | The build log `build.log` is plain text, one line per notable step: `build: <event>: <detail>`. No timestamps, so the file is the same on every run. Events: `start`, `backend`, `clear`, `tags`, `stage0`, `split`, `stage1`, `stage2`, `check`, `gate`, `end`. (F2.19) |
| B5 | `paid_gate.install(forbid_reads=…)` runs first, before any file read or backend is built, so a refusal is counted from the start. `forbid_reads` passes the five path fragments of paid_gate B19, listed by name there [A1-X6]. Build takes `Gate.count()` right after `install()` and again at the end. A higher end count → exit 2, reason `paid call refused`, even when no exception reached the build. Summary key `gate_refused` (int) = end minus start. [A1-X5] The refusal count goes to `build.log` at `end`. (F8.5 context, G8.3) |
| B6 | `--backend real` makes `RealBackend`, whose first call raises `PaidCallRefused` through `paid_gate`. The build catches it, writes the summary and exits 2 with reason `paid call refused`. No network, client or litellm call is made. [1e:22] |
| B7 | `--backend file`: tagger and Stage 1 answers are read from `<out>/tagger/<key>.answer.json` and `<out>/stage1/<key>.answer.json`; the request is written beside it as `<key>.request.json`. A missing, blank or stale answer raises `AnswerPending` or `StaleAnswer`. (F4.159, F8.1 context, U7) |
| B8 | On `AnswerPending` or `StaleAnswer` the build stops, writes everything built so far and the summary, prints `PENDING at <chunk>` (`tagger` if it is the tagger), and exits 3. `stage1_status` is `pending at <chunk>`. Pending is not a failure. Stage 1 pending arrives as `Stage1Pending` → B8, exit 3; tagger pending (`AnswerPending`/`StaleAnswer`) → `stage1_status` null, reason `pending at tagger`, stdout `PENDING at tagger`. [A1-X7, A1-X9] (F4.157, F4.159, G7.2) |
| B9 | Any other backend or network error stops the build, writes the files so far, sets `stage1_status` to `aborted at <chunk>` (or null if Stage 1 had not started), and exits 2. It never counts as a drop and never reaches the gates. Stage 1 abort arrives as `Stage1Aborted` → B9, exit 2; reason `paid call refused` when `__cause__` is `PaidCallRefused`. Tagger abort → reason `aborted at tagger`, plus `paid call refused` when `__cause__` is `PaidCallRefused` [AR-G2-B2]. [A1-X7, A1-X9] (F7.50, F4.158, G7.2) |
| B10 | An unexpected exception inside a stage is handled like B9 with reason `internal error: <ExceptionClass>`: exit 2, `failed: true`. This covers `TaggerError`, `Stage0Error`, `Stage2Error`, `DraftCheckError`, `OntologyFormatError` and any other exception. Exit 1 means only a cross-file problem. The build never exits with a bare traceback after the run folder exists. [L1, A1-X8] `[drafter choice]` |
| B11 | An envload error (`EnvLoadError`) stops the build before any stage. It exits 2 with reason `env load: <message>`; the summary is still written. `has_package` false → stop before the tagger, exit 2, reason `env load: no env package for <domain>`. [A1-X10] [1e:2] (F6.96 context) |
| B11a | `--env-root` not given and `TAU_BENCH_DIR` unset → exit 2, reason `env load: TAU_BENCH_DIR not set`. Build checks this right after `paid_gate.install`, before B3 clears anything. So `compiled/` and every other file in `--out` stay as they were. No `summary.json` and no `build.log` is written on this exit. [69e288d] (retro C6) |
| B12 | Gates run only when the build reaches its end (Stage 2 and `stage2.check` done). A failed build still writes every file it has. `compiled/build_ok.json` is written only on exit 0, after the summary; a build that does not exit 0 leaves no `compiled/build_ok.json`; that file is what tells the guard. Tests: exit 1, 5, 6 and a crash after the `compiled/` write each leave no `build_ok.json`. [A1-X3] (F7.67) |
| B13 | Gate 6: any dropped rule, any lost chunk or lost sentence, `stage1_status` = `incomplete`, or `rules` = 0 → exit 6 with one reason each. `dropped_rules` = `Stage1Result.dropped_rules`, then one entry per `Compiled.drops` item: `{id: rule_id, action, sentences}` taken from the matching `Stage1Result.rules` entry, plus its `reason` and `problems: []`. `rules` = the rules left after Stage 2 drops. Test: a Stage 2 drop alone → exit 6. [A1-X4] A respond-rule drop counts as a dropped rule and keeps its own reason text from `draft_checks`/`stage2`. (F7.18, F7.20, F7.28, F7.70, F0.7, F7.64) |
| B14 | A rule dropped inside a chunk that is later lost still counts: the gate reads the list `dropped_rules` kept across the whole Stage 1 run, not the rules of finished chunks. Gate 6 reads the merged `dropped_rules` list of B13. [A1-X4] (F7.30) |
| B15 | A dropped helper is not a dropped rule. It goes to `dropped_helpers` and never fires gate 6 by itself. (G7.5, C7.1) |
| B16 | A lost chunk is listed with its sentence ids under `lost_sentences` and fires gate 6. The old rule "run continues, exit 0" is gone. (F7.28, F7.70) |
| B17 | Gate 5: `stub_rate > max_stub_rate`, compared on the exact value, never a rounded one → exit 5. Prints `STUB RATE <x.xx>% above limit <y.yy>%`. Equal passes. (F7.69, F7.74, F7.75, C7.8) |
| B18 | `stub_rate` = distinct stubbed added parts (Stage 1 and Stage 2) / (items + subtypes the drafts added) × 100. Numerator: distinct `name`s of Stage 1 stubs plus Stage 2 stubs with `counts_in_rate` true. [A1-X11] Denominator 0 → rate 0. The JSON holds the exact float; the printed line has 2 decimals. (F7.72, F7.73, G7.4, F5.37) |
| B19 | `--max-stub-rate` that is not a number or not finite (`nan`, `inf`, `abc`) is refused at argument parsing: exit 2, message on stderr, no file touched. A negative value is also refused `[drafter choice]`. It never turns the gate off. (F7.76, G7.3) |
| B20 | Gate 1: `stage2.check` returns a non-empty problem list → every problem is copied to `problems`, exit 1. Gate 1 fires when `stage2.check(c)` is non-empty or `ontology.validate` returned problems (B37). [AR-G2-B3] Unbindable-stub lines in `problems` never fire it (smoke B21 aside). [A1-X12] (G2.10, F7.78) |
| B21 | Smoke mode (`--smoke`): backend is `canned`, tags come from `<drafts-dir>/tags.json`, `tags.json` is a tagger answer `{"tools": [...]}`, served as key `tag_<domain>`. For each chunk id with sentences and no draft file, build serves `stage1_<id>` the draft `{"rules": [], "no_rule_reason": "smoke: no draft"}` in the `draft_format` shape (not a drop, not a lost chunk). [A1-X13] Any problem, any drop or any stub exits 1 (gate codes 5 and 6 are mapped to 1; `reasons` keeps the real reasons). A clean smoke run exits 0. No model call, no guard. (F8.7, F8.8) |
| B22 | When gates 1, 5 and 6 all fire the exit code is 6, and `reasons` lists every fired gate, not just the winner. `failed` is true for exit 1, 2, 5 and 6, false for 0 and 3. (F7.77, F7.78) |
| B23 | `dropped_rules` has one entry per drop: `{id, action, sentences, reason, problems}`. The build prints one `DROPPED RULE <id> <action>: <reason>` line per entry of the merged list of B13. [A1-X4] (F7.82) |
| B24 | `rules_reaching_stub` = rules with at least one stubbed part / all kept rules × 100 (0 when no rules). It is a report only. (F7.83) |
| B25 | `uncited_sentences`: per chunk, the sentence ids no kept rule cites. A sentence cited only by an exception rule counts as cited. Sentences of lost chunks are left out (they are in `lost_sentences`). A rule that was never written raises no drop; its sentences show up here only if no other kept rule cites them. Build derives `uncited_sentences` from `Compiled.rule_set["dispositions"]`: rows with `no_rule`, grouped by chunk, lost chunks left out. Absent when Stage 2 did not run. [L10][A2-X2] Warn only; never fails the build. (F7.84, F7.85, F7.49) |
| B26 | `unknown_effect_tools`: real names of write tools whose effect is unknown, from `O.unknown_effect_tools()` [S13]. `unchecked_reads`: integer count of reads the field check could not type, taken from `Stage1Result.unchecked_reads` only; stage2 runs no field check [S35]. Report only. (F7.86, F7.87, C7.3) |
| B27 | `stage0_fallback_lines`: count of `stage0.log` lines whose event is in `stage0.FALLBACK_EVENTS` (ignored table rows, unclear tools). The Stage 0 log itself stays in the run folder. (F3.78, F3.79) |
| B28 | No report key alone fails the build. Only the gates in B13, B17, B20 do. (F7.88) |
| B29 | Stage 2 stubs join `summary["stubs"]` (rows per the summary table) and the stub-rate numerator (B18). [A1-X11, L4] Each stub with an unbindable name is also a line in `problems`. A stub never blocks the build by itself. (F5.37, C5.2, G5.8) |
| B30 | Every fix-up or warning from any stage becomes one line in `warnings.jsonl`. The file is always created, empty if there were none. The build adds its own lines (`stage: "build"`) for ignored flags and other build-level warnings. `--drafts-dir` without `canned` → warning `ignored_flag`. [A1-X17] (G7.6, C7.5) |
| B31 | A failed build ends with an error: non-zero exit, `failed: true` in the summary. The guard is told by the files, not by the build: the build never writes a guard-readable pass over a failed run. A build that does not exit 0 leaves no `compiled/build_ok.json`; that file is what tells the guard. [A1-X3] (F1.10, F0.6) |
| B32 | The summary always has every key in the table below, in that order, even on abort or pending. A key not reached holds its empty value (`null`, `[]`, `{}`, `0`). (G7.7, F7.78) |
| B33 | The Stage 1 status in `stage1_status` is one of `complete`, `incomplete`, `aborted at <chunk>`, `pending at <chunk>`, or null when Stage 1 never started (tagger pending or aborted: null, see B8, B9). [A1-X9] `incomplete` = at least one lost chunk and no abort or pending. (F4.157, G4.5, G7.12) |
| B34 | The build never reads v4 data, never imports `tau_bench`, and never runs the guard or an agent. (F8.5 context, G8.3) |
| B35 | A test must cover the exit at exactly the limit (rate = limit → 0) and just above it (→ 5). (F7.80) |
| B36 | A person reads the report lines and the summary. The build does not accept a per-rule "accept list" and has no count limit for drops; one drop fails it. (F7.81, G7.9) |
| B37 | After Stage 1, build calls `ontology.validate(final_o, content_check=formula.content_problems)`. Every problem goes to `problems` and fires exit 1. Stage 2 does not validate O. [S22, A1-X18, L5] |
| B38 | `--backend canned`: build reads `drafts_dir` into the `CannedDraftBackend` mapping: `<chunk id>.json` → key `stage1_<chunk id>`, `tags.json` → key `tag_<domain>`; a chunk with no draft file is served the smoke no-draft draft of B21. [S4, A1-X13] |
| B39 | `stage0_fallback_lines` is counted with `stage0.FALLBACK_EVENTS`; the refusal count printed at `end` is `Gate.count()`, end minus start as in B5. [S52, S51, A1-X5] |

## Files

Run folder `<out>/`:

| path | written by | content |
|---|---|---|
| `O.json` | build (via `ontology.save`) | the ontology from Stage 0, as grown by Stage 1 |
| `stage0.log` | build | lines `stage0: <event>: <tool>: <detail>` from `stage0.build_o` |
| `tagger/` | backends (file) | `<key>.request.json`, `<key>.answer.json`. Build also writes `request.json` (the S1 dict) when `TagResult.request` is not None and `answer.txt` when `TagResult.answer` is not None [S53, Session C seam] |
| `stage1/` | backends (file) | same, one pair per chunk [A1-X13] |
| `compiled/` | `stage2.write` | rule files; format owned by `stage2`; the guard reads this folder. `compiled/build_ok.json` = `{"exit_code": 0}` is written by build last, only on exit 0 [A1-X3] |
| `build.log` | build | see B4 |
| `warnings.jsonl` | build | see below |
| `summary.json` | build | see below |

`warnings.jsonl`, one JSON object per line, keys in this order:

| key | type | note |
|---|---|---|
| `stage` | str | `tagger`, `stage0`, `stage1`, `stage2` or `build` |
| `chunk` | str or null | chunk id |
| `part` | str or null | part name, e.g. an item path or rule id |
| `kind` | str | short fixed name, e.g. `fixup`, `reason_with_rules` |
| `detail` | str | one plain sentence |

Example: `{"stage": "stage1", "chunk": "C3", "part": "rule 4", "kind": "fixup", "detail": "quote marks in a name were removed"}`

`summary.json`: one JSON object, indent 2, keys in this order:

| key | type | meaning |
|---|---|---|
| `exit_code` | int | 0, 1, 2, 3, 5 or 6 |
| `failed` | bool | true for exit 1, 2, 5, 6 |
| `pending` | bool | true for exit 3 |
| `reasons` | list[str] | every fired gate or stop reason, fixed text (below) |
| `stage1_status` | str or null | B33 |
| `rules` | int | kept rules |
| `dropped_rules` | list[obj] | `{id: str, action: str, sentences: list[str], reason: str, problems: list[str]}` |
| `dropped_helpers` | list[obj] | `{name: str, chunk: str, reason: str}` |
| `lost_sentences` | obj | `{chunk_id: [sentence ids]}` for lost chunks; copied from `Stage1Result.lost_sentences` [S34] |
| `stubs` | list[obj] | `{stage: 1 or 2, chunk: str or null, kind: str or null, name: str, reason: str}`. Stage 1 rows copy `Stage1Result.stubs` (S34) and add `stage: 1`. Stage 2 rows: `stage: 2`, `chunk: null`, `kind` from the O record. [A1-X11, A2-X3, L4] |
| `stub_rate` | float | percent, exact |
| `max_stub_rate` | float | the limit used |
| `rules_reaching_stub` | float | percent |
| `uncited_sentences` | obj | `{chunk_id: [sentence ids]}` |
| `unknown_effect_tools` | list[str] | real tool names |
| `unchecked_reads` | int | |
| `stage0_fallback_lines` | int | |
| `problems` | list[str] | `stage2.check` problems, unbindable-stub lines and `ontology.validate` problems (B37) |
| `gate_refused` | int | `Gate.count()` at end minus at start (B5) [A1-X5] |

Reason strings (fixed, one per fired cause):

| reason | exit |
|---|---|
| `dropped rule` | 6 |
| `lost chunk` | 6 |
| `stage 1 incomplete` | 6 |
| `no rules` | 6 |
| `stub rate above limit` | 5 |
| `cross-file problem` | 1 |
| `aborted at <chunk>` | 2 |
| `paid call refused` | 2 |
| `bad tags file` | 2 [A1-X17] |
| `out dir is not a build dir` | 2 [A1-X15] |
| `aborted at tagger` | 2 [A1-X9] |
| `pending at tagger` | 3 [A1-X9] |
| `env load: <message>` | 2 |
| `env load: TAU_BENCH_DIR not set` | 2, nothing written (B11a) [69e288d] |
| `env load: no env package for <domain>` | 2 [A1-X10] [1e:2] |
| `internal error: <ExceptionClass>` | 2 |
| `pending at <chunk>` | 3 |

Example (clean airline run, abridged):

```json
{"exit_code": 0, "failed": false, "pending": false, "reasons": [],
 "stage1_status": "complete", "rules": 41, "dropped_rules": [], "dropped_helpers": [],
 "lost_sentences": {}, "stubs": [], "stub_rate": 0.0, "max_stub_rate": 10.0,
 "rules_reaching_stub": 0.0, "uncited_sentences": {"C7": ["S60"]},
 "unknown_effect_tools": [], "unchecked_reads": 0, "stage0_fallback_lines": 2, "problems": [], "gate_refused": 0}
```

stdout lines: `DROPPED RULE …`, `STUB RATE …`, `PENDING at …`, then last line `build: exit <n>`. Argument errors go to stderr. On exit 2, `main` also prints each reason to stderr as `build: <reason>`, before the last stdout line. [83b25f9]

## Errors and exit codes

| exception | raised by | handled |
|---|---|---|
| `BuildArgError` | `parse_args` | `main` prints it to stderr, returns 2, touches no file |
| `PaidCallRefused` | `paid_gate` via `RealBackend` or any guarded path | B6, exit 2 |
| `AnswerPending`, `StaleAnswer` (tagger only) | `backends` | B8, exit 3 [A1-X7] |
| `Stage1Pending` | `stage1` | B8, exit 3 [A1-X7] |
| `BackendError` (tagger only) | `backends` | B9, exit 2 [A1-X7] |
| `Stage1Aborted` | `stage1` | B9, exit 2; reason `paid call refused` when `__cause__` is `PaidCallRefused` [A1-X7] |
| `EnvLoadError` | `envload` | B11, exit 2. Unset `TAU_BENCH_DIR` is caught by build first (B11a) [69e288d] |
| `TaggerError`, `Stage0Error`, `Stage2Error`, `DraftCheckError`, `OntologyFormatError`, any other exception | any stage | B10, exit 2, reason `internal error: <Class>` [L1, A1-X8] |

`run_build` returns a `BuildResult` in all of these cases. Only `parse_args` raises to its caller.

## Not in scope

| behavior | module |
|---|---|
| reading DB, schemas, policy | `envload` |
| tag intake and prompt | `tagger` |
| O building and Stage 0 log events | `stage0` |
| chunks | `splitter` |
| per-chunk loop, drop/stub decisions, lost-chunk detection, reason texts for drops | `stage1`, `draft_checks` |
| rule files, their formats and the cross-file check | `stage2` |
| answer files, canned drafts, refusal of real calls | `backends`, `paid_gate` |
| the guard, replay, run-time questions | `guard`, `replay`, `questions` |
| any paid-run approval path | none (U9: not built) |

## Seam requests: settled by S4, S13, S34, S35, S51, S52, S53

Nothing open from the decisions; one conflict is listed in the editor reply (stubs shape).

| to | settled request |
|---|---|
| `stage1` | `Stage1Result` fields build reads: `status` (B33 strings), `rules`, `events`, `lost_sentences` (dict), `dropped_rules`, `dropped_helpers`, `stubs`, `added_parts`, `rules_reaching_stub`, `unchecked_reads`. No `LostChunk`. [S34] |
| `stage2` | `Compiled` keeps its own fields (`o, policy_text, rule_set, facts, questions, rule_table, drops, stubs, warnings`). Build derives rule and stub counts from `rule_set` and `stubs` (`counts_in_rate`); `check(c) -> list[str]` problems. [S35] |
| `stage0` | export `FALLBACK_EVENTS: frozenset[str]`; build counts fallback lines with it. [S52] |
| `ontology` | `O.unknown_effect_tools() -> list[str]` (real names), granted. [S13] |
| `backends` | build reads `drafts_dir` into the `CannedDraftBackend` mapping (B38). `FileBackend(dir)` is built per stage folder. [S4] |
| `paid_gate` | `install()` is idempotent per process and returns the one `Gate`; build prints `Gate.count()`. [S51] |
| `tagger` | `TagResult.request: dict | None`; build writes it to `tagger/request.json` with `answer.txt`. [S53] |

## Context

Context only (no testable rule here): F0.1 (what the build is for), F0.9 and F8.1 (no real model has run the pipeline), F8.2, F8.3, F9.13 (report claims), F1.8 (no person reads every rule: why gates exist), F7.71 (old exit 0 on drops, replaced by B13). F2.1–F2.3 and F2.19 appear in B1, B2, B4.

covers: F3.78, F3.79, F4.162, F5.37, F7.18, F7.20, F7.28, F7.30, F7.49, F7.50, F7.64, F7.67, F7.68, F7.69, F7.70, F7.71 (context only: F7.71 superseded by F7.70 (B13, B14)) [trace], F7.72, F7.73, F7.74, F7.75, F7.76, F7.77, F7.78, F7.79, F7.80, F7.81, F7.82, F7.83, F7.84, F7.85, F7.86, F7.87, F7.88, F0.1 (context only: aim and status text, no behavior), F0.6, F0.7, F0.9 (context only: aim and status text, no behavior), F1.7, F1.8 (context only: aim and status text, no behavior), F1.10, F2.1, F2.2, F2.3, F2.19, F8.1, F8.2 (context only: aim and status text, no behavior), F8.3 (context only: aim and status text, no behavior), F8.7, F8.8, F9.13 (context only: aim and status text, no behavior)
