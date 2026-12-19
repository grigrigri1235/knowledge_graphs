# replay

Offline driver. It feeds saved tau-bench conversations through a `Guard` step by step, writes one log line per check, handles the pending-answer rounds, and compares decisions with expectations (the end-to-end harness).
It runs at $0, never builds a paid client, and never needs a key. Files under `predicate_correctness/v5/`: `replay.py` (`python -m v5.replay`).

## Interface

```python
from dataclasses import dataclass

class ReplayError(Exception): ...               # bad arguments or bad input file; exit 2

@dataclass(frozen=True)
class SavedConv:
    id: str                    # "<set>/<domain>/<arm>/<task_index>#<row>"
    domain: str
    task_index: int | None
    messages: list[dict]       # OpenAI-style chat messages (see Files)

@dataclass(frozen=True)
class Select:
    limit: int | None = None            # first N after sorting
    tasks: tuple[int, ...] | None = None  # keep these task_index values only
    arms: tuple[str, ...] = ("none",)   # arm folder names under <domain>/

@dataclass
class ReplayResult:
    out_dir: str
    conversations: int
    checks: int
    decisions: dict[str, int]    # {"allow": n, "block": n, "pending": n}
    pending_keys: list[str]      # answer keys still missing, sorted, unique
    error_rows: int
    mismatches: list[str]        # from check_expectations; [] when none given
    exit_code: int               # 0, 1, 2, 3

def load_saved(path: str, *, select: Select | None = None, domain: str | None = None) -> list[SavedConv]: ...  # read episodes.jsonl files
def replay(convs: list[SavedConv], guard: "Guard", *, out_dir: str,
           expect: dict | None = None, set_answers: Mapping[str, str] = {}) -> ReplayResult: ...              # run every check, write files
def check_expectations(rows: list[dict], expect: dict) -> list[str]: ...  # [] = all met
def bind_live(inputs: "DomainInputs", o: "Ontology", env: object) -> "StateSource": ...  # [S48]  # online seam: live-DB state source
def main(argv: list[str] | None = None) -> int: ...                      # CLI, returns exit code
```

CLI: `python -m v5.replay --compiled DIR --data PATH --out DIR [--domain D] [--backend file|fake] [--answers DIR] [--policy allow|block|unclear] [--limit N] [--tasks 1,2] [--arm none] [--expect FILE]`

## Behavior

### $0 rules

| # | Rule |
|---|---|
| B1 | `main` calls `paid_gate.install()` before it reads any file or imports env code. Under pytest the conftest has already installed it; `install` must be safe to call twice. (F8.5, plan "$0 guard") |
| B2 | `--backend` accepts only `file` and `fake`. Any other value, including `real`, exits 2 at argument parsing. `replay.py` never imports or names `RealBackend`, never builds an OpenAI/Azure client, never imports `litellm`, never opens a socket. (U9, F8.5) |
| B3 | A `PaidCallRefused` raised anywhere stops the run at once with exit 2. It is never caught as an error row. (F8.5) |
| B4 | Replay reads only `--data`, `--compiled`, `--answers`, `--expect` and the domain's env data. It reads nothing under `data/facts`, `data/rule_tables`, `data/rules`, `data/questions`, `data/tool_table.json`. (G8.3) |
| B5 | `summary.json` carries `gate_refused` = `Gate.count()` at the end minus `Gate.count()` at the start of this run (only this run's refusals; the gate is process-wide). At a normal end it is 0. A non-zero value ends the run with exit 2. (F8.5) |

### Loading saved conversations

| # | Rule |
|---|---|
| B6 | `load_saved(path)`: `path` is one `episodes.jsonl` file, or a folder searched recursively for `episodes.jsonl`. Files are sorted by path; rows by line number. (G6.15, `data/partner_runs`) |
| B7 | Each line is one JSON object. `domain` and `arm` come from the folder names `<set>/<domain>/<arm>/episodes.jsonl`. `load_saved(domain=...)` given → a row folder whose domain differs raises `ReplayError` (never relabel); matching rows keep their domain. Else `domain` = the folder two levels above `episodes.jsonl`; fewer than three parent folders under the given root → `ReplayError`. [G3-A4] (G6.15) |
| B7a | With no `domain` given, a `path` folder that holds `episodes.jsonl` directly is an arm folder. That → `ReplayError`. The message asks for the set root (`<set>/<domain>/<arm>/episodes.jsonl`) or a domain. Reason: set and domain would then come from folders above the given root. (743ba54) |
| B8 | The conversation is the row's `executed` list when present, else `messages`. Blocked calls never ran, so they are not in `executed`. Arm other than `none` and no `executed` key → `ReplayError`. [B-X35] (G6.16) |
| B9 | `SavedConv.id` = `<set>/<domain>/<arm>/<task_index>#<row>`. The row number keeps ids unique when a task has several trials. |
| B10 | `Select.arms` defaults to `("none",)`: the saved run had no guard, so every call ran. Other arms are loaded only when asked for. (U8) |
| B11 | `Select.tasks` keeps listed `task_index` values. Then `Select.limit` keeps the first N in sorted order. The same input and selection always give the same list. (U8) |
| B12 | A line that is not JSON, a row without a list `executed`/`messages`, or an empty file → `ReplayError`, exit 2. A path that does not exist → `ReplayError`. |

### The loop

| # | Rule |
|---|---|
| B13 | For each conversation: `conv = conversation.parse(messages)`; then `guard.check(conv, step)` for every `step` in `conv.steps`, in order. [L12] Reads, writes and replies are all checked. (G6.32, F6.2) |
| B14 | A conversation that fails to parse, or whose check raises a `StateError` (replay of an executed call raises, or an env load error), stops that conversation. One row goes to `errors.jsonl`; checks already done stay in `checks.jsonl`. The run goes on with the next conversation. (G6.17, F6.98) |
| B15 | The saved trace is not changed by a block. A call the guard blocks here still counts as executed for the DB of later steps, because the saved agent ran it. Replay reports the decision only. (G6.16) |
| B16 | Conversations run one after another. One `Guard` (one answer cache) serves the whole run. No threads. (G6.11, G6.27) |
| B17 | Every check line is the `CheckRecord.to_json()` of the guard with `conv` prefixed. Lines are appended to `checks.jsonl` in conversation order, then step order. (G6.28) |
| B18 | The files of a run are written from scratch: `replay` first deletes the five files it owns in `out_dir` (see Files), never anything else. |

### Pending rounds (file answers)

| # | Rule |
|---|---|
| B19 | With `--backend file`, a question with no answer file yet makes the check `pending` (see guard B-table). The backend records the request; replay only counts. (U7, G6.9) |
| B19a | With `--backend file`, answers are read from `--answers`, or from `<out>/answers` when `--answers` is not given. A path that exists and is not a folder → `ReplayError`, exit 2. (743ba54) |
| B20 | A pending check is logged with decision `pending`, counted in `decisions["pending"]`, and its keys go to `pending_keys` and `pending.json`. The loop goes on: later steps are still checked, so one round collects every missing answer. (U7) |
| B21 | After the answers are filled in, the same command run again gives no `pending`. Same inputs and same answers give the same `checks.jsonl`, byte for byte. (U7) |
| B22 | A `StaleAnswer` (answer file does not match the question now asked) counts as pending and is listed in `pending_keys` with the suffix `:stale`. (U7) |
| B23 | `--backend fake` uses `FakeBackend({}, default=<callable built from --policy>)` [S3]; `--policy` is `allow`, `block` or `unclear`, default `allow`. It never gives `pending`. The exact raw reply per policy: `unclear` → `{"answer":"unclear"}`. `allow`/`block`: `main` builds `set_answers = {qid: policy for qid in guard.compiled.questions["questions"]}`, passed unchanged to every `guard.check`; NOT never flips them. `unclear`: `set_answers={}` and the FakeBackend default `{"answer":"unclear"}`. [G3-A5] `--policy` takes `allow|block|unclear`. [B-X36] `[1e:19]` (G8.1) |

### Exit codes

| # | Rule |
|---|---|
| B24 | Exit 2 if `ReplayError`, bad args, `PaidCallRefused` or `gate_refused > 0`. Else 3 if any check is `pending`. Else 1 if any error row or any expectation mismatch. Else 0. Higher priority first: 2, 3, 1, 0. (U7, F7.77 spirit) |
| B25 | A run with only allow and block decisions and no error row exits 0, whatever the allow/block mix. Replay is a measurement, not a gate on the policy. (U8) |

### End-to-end harness

| # | Rule |
|---|---|
| B26 | `--expect FILE` loads an expectation file (see Files). `check_expectations(rows, expect)` returns one text line for each unmet expectation; `[]` means all met. (F8.6) |
| B27 | An expectation `{"conv", "step", "decision"}` is met when the check line for that conversation and step has that decision. A missing line is a mismatch. (F8.6) |
| B28 | An expectation may add `"rule"`: that rule id must be in `failing_rules`; `"window"`: some entry of `questions` has this `window_kind`; `"question"`: some entry of `questions` has this question id (`qid`). [B-X37] (F8.6, F6.15) |
| B29 | The three outcomes the end-to-end test needs: a plain read gives `allow`; a bad write gives `block` with the expected rule; a question check shows a window type in `questions` (the window rule ran). All three are expressed with B27–B28. (F8.6) |
| B30 | `--expect` mismatches do not stop the run. They go to `summary.json["mismatches"]` and set exit 1 (B24). |

### Live-DB bind seam

| # | Rule |
|---|---|
| B31 | `bind_live(inputs, o, env)` returns `state.source_for(inputs, o, live_env=env)`. [S48] It does nothing else. The online runner (not built here) uses it so the guard reads the environment's own DB. (F6.93) |
| B32 | Replay's own `main` never calls `bind_live`; it uses the rebuilt or empty DB (`state.source_for(inputs, o)`) [S48]. The live path is covered by a test with a fake env object only. It is not tested against a real env. (F6.94, F6.100) |
| B33 | In `main`: `inputs = envload.load_domain(domain)`. `main` reads O with `v5.ontology.load(<compiled>/O.json)`, through the module attribute at call time, before `state.source_for(inputs, o)` and `Guard.load` [G3-A3]. A missing env package gives the empty DB; any other `EnvLoadError` ends the run with exit 2. `GuardLoadError` → exit 2, every problem printed. Conversation domain differs from compiled O domain → `ReplayError`, exit 2. [B-X34] (F6.95–F6.98, X.4) |
| B33a | `main` passes the build run folder to `Guard.load`: the parent folder of `--compiled`. `Guard.load` then reads `<parent>/compiled/` (guard B1). `main` reads `O.json` from `--compiled` itself. So `--compiled` is expected to be `<run>/compiled`. With any other folder name, `Guard.load` reads `<parent>/compiled/`, not the given folder. (743ba54) |

### Stand-in run

| # | Rule |
|---|---|
| B34 | The phase-3 stand-in is: `python -m v5.replay --compiled <run>/compiled --data data/partner_runs/<set>/airline --limit 10 --backend file --answers <dir> --out <dir>`. It needs no agent call and no user-simulator call. (U8) |
| B35 | Replay ports only the guard protocol seam of the online runner (`EpisodeGuard` in `guard`, `bind_live` here). It has no agent loop, no user simulator, no spend meters, no locks, no ledger. (U8, inv b 5.2) |
| B36 | Unit tests run on small fixed inputs: a two-message conversation and a fake guard. No test reads `data/partner_runs`. The stand-in is an acceptance run, not a unit test. (F8.4) |

## Files

Read:

| File | Keys / shape |
|---|---|
| `--data` `…/<set>/<domain>/<arm>/episodes.jsonl` | One JSON object per line. Keys used: `task_index` (int), `executed` (list of chat messages), `messages` (list of chat messages). Other keys (`reward`, `attempts`, `cost`, …) are ignored. |
| chat message | `role` (`system`/`user`/`assistant`/`tool`), `content` (str or null), `tool_calls` (list, optional), `tool_call_id` (str, tool messages). Parsed by `conversation`. |
| `--compiled DIR` | `<run>/compiled/` of a build run. `O.json` is read from it. `Guard.load` gets `<run>` (B33a). |
| `--answers DIR` | Answer files for `FileBackend`. Format owned by `backends`. |
| `--expect FILE` | JSON, below. |

Expectation file:

```json
{"expectations": [
  {"conv": "lib/library/none/0#0", "step": 3, "decision": "allow"},
  {"conv": "lib/library/none/0#0", "step": 5, "decision": "block", "rule": "2"},
  {"conv": "lib/library/none/0#0", "step": 7, "decision": "allow", "question": "K1", "window": "mention"}]}
```

Written, all in `--out` (sorted keys, indent 2, trailing newline for JSON files; one object per line for `.jsonl`):

| File | Content |
|---|---|
| `checks.jsonl` | One line per check: `{"conv": id, ...CheckRecord.to_json()}`. Keys: `conv, step, tool, action, decision, reason, rules, failing_rules, facts, questions, db, allows, errors, pending, message`. |
| `errors.jsonl` | One line per error row: `{"conv": id, "step": int \| null (the `Step.index` of the step whose check raised, the message index, same as `checks.jsonl`; null when the conversation failed to parse), "error": "<ExceptionName>", "text": str}`. |
| `pending.json` | `{"count": int, "keys": [str]}`; written only when `count > 0`; deleted otherwise. |
| `summary.json` | `{"conversations": int, "checks": int, "decisions": {"allow": n, "block": n, "pending": n}, "by_rule": {rule id: failing count}, "error_rows": int, "mismatches": [str], "gate_refused": int, "backend": "file"\|"fake", "exit_code": int}` |
| `replay.log` | Plain text, one line per conversation: id, steps, allow/block/pending counts. |

`checks.jsonl` example line:

```json
{"conv": "luna_train_v5/airline/none/12#0", "step": 2, "tool": "get_reservation_details", "action": "get_reservation_details",
 "decision": "allow", "reason": "no_rule", "rules": [], "failing_rules": [], "facts": {}, "questions": [],
 "db": "rebuilt", "allows": [], "errors": [], "pending": [], "message": null}
```

## Errors and exit codes

| Exit | Meaning |
|---|---|
| 0 | all conversations replayed; no pending, no error row, no mismatch |
| 1 | at least one error row or expectation mismatch |
| 2 | bad arguments, bad input file, env load error other than "no package", `GuardLoadError`, conversation domain differs from compiled O domain, `PaidCallRefused`, `gate_refused > 0` [B-X34] |
| 3 | at least one pending check; run again after the answers are written |

`ReplayError` (bad args or input) exits 2. No exit 4, 5 or 6: those belong to `build`.

## Not in scope

| Behavior | Module |
|---|---|
| deciding allow/block, record layout | `guard` |
| DB replay of executed calls | `state` |
| parsing chat messages | `conversation` |
| answer files, pending requests, stale check | `backends` |
| loading env data | `envload` |
| the $0 gate, refusal counter | `paid_gate` |
| building `compiled/` | `build`, `stage2` |
| the online agent loop and user simulator | not built (paid) |
| canned library-domain data and expectations for the end-to-end lane | the e2e lane |
| the new test suite plan, mutation pruning | test lane |

## Seam requests: settled by S3, S48, S50, S51, S7

| To | Settled |
|---|---|
| `paid_gate` | `install()` idempotent, returns the one `Gate`. [S51] |
| `backends` | `FakeBackend({}, default=<callable built from --policy>)`. `FileBackend(dir)` as before. `AnswerPending` and `StaleAnswer` carry `.key`. [S3] |
| `state` | `StateError` is the one fault class [S50]. `source_for(inputs, o)` gives the rebuilt or empty source [S48]. |
| `envload` | Read `inputs.has_package`; False means no package, empty DB. [S7, S50] |
| `conversation` | `parse(messages)` raises `ConversationError` on bad input (not changed by any S). |
| `guard` | `CheckRecord.to_json()` key order as in the guard contract (not changed by any S). |

## Context only

- F8.4: unit-test coverage list. It says what the test lane writes; B36 keeps replay's own tests small.
- context only: F8.9 test-suite plan, not replay behavior. [trace]

covers: F8.4, F8.6, F8.9 (context only: test-suite plan, not replay behavior)
