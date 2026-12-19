# replay review 1 (Opus code reviewer)

Code: `predicate_correctness/v5/replay.py` at `89e663a`. Contract `RB/contracts/replay.md`, notes A1-A3 (user-confirmed).
Tests: `pytest tests/v5 -k replay` → 119 passed, 3 failed (RP-050, RP-070, RP-071: with the arbiter, not judged here).

## Verdict: FIX

Small fixes. The $0 core is right: `main` calls `paid_gate.install()` first (line 313). `--backend` is `choices=("file","fake")`, so `real` exits 2 at parsing. No `RealBackend`, `openai`, `litellm` or socket use. Importing `v5.replay` pulls in no network library (checked `sys.modules`; only `socket`, which `paid_gate` imports to block it). `PaidCallRefused` is not caught in the loop; `main` maps it to exit 2. `GuardLoadError` prints every problem. File set, B18 delete-then-write, `pending.json` only when keys exist, exit priority 2>3>1>0, `bind_live`, and A1-A3 seams all match.

## Fix list

1. `replay.py:313` — `install()` is called without `forbid_reads`. B4 says replay reads nothing under `data/facts`, `data/rule_tables`, `data/rules`, `data/questions`, `data/tool_table.json`. paid_gate B19 says callers pass these five fragments; `install()` has no default. Today B4 holds only because the code happens not to read them; nothing enforces it in a CLI run. Fix: `paid_gate.install(forbid_reads=(<the five fragments>))`, same as build B5.

2. `replay.py:243` + `166-173` — `gate_refused` is the process-wide cumulative count, not the refusals of this run. Any refusal recorded earlier in the same process (pytest session, a caller that runs build then replay) makes a clean replay exit 2. Fix: take `start = gate.count()` at the top of `main` (and of `replay()` when it installs the gate itself); report `end - start`, as build B5 does [A1-X5]. Contract B5 says `Gate.refused()` (a list); notes already suggest `Gate.count()`. Lead: amend B5 to "end minus start of `Gate.count()`".

3. `replay.py:338-342` — `except (AttributeError, KeyError, TypeError): set_answers = {}` is a silent fail-open. If `g.compiled.questions` is not the expected shape, `--policy block` quietly stops setting answers and falls through to the FakeBackend default `{"answer":"block"}`, which is not a valid `Answer` (`yes|no|unclear`, questions contract). The run then reports allow/block counts that do not reflect the requested policy, exit 0. Fix: drop the try/except. `compiled.questions["questions"]` is fixed by stage2 Files; a wrong shape should raise (or become `ReplayError`, exit 2).

## Notes (no fix required)

- `replay.py:106-107` — with `domain=` given and `path` a file, the arm filter is skipped. Needed for A2 (the parent folder is not an arm). Side effect: `S/airline/react/episodes.jsonl --domain airline` loads arm `react` without `--arm react` (B10). B8 still demands `executed`, so no wrong data. Lead may accept.
- `replay.py:333` — `--backend file` without `--answers` uses `<out>/answers`. Contract silent. Fine, but say it in the CLI help or contract.
- `replay.py:317` — `--help` returns 0. Fine.
- On `PaidCallRefused` inside `replay()`, `summary.json` is not written (files from B18 are already deleted). B3 says stop at once, so this is acceptable.

## Missing cases (ideas for the lead)

- RP-102: `main` installs the gate with the five B19 fragments (patched `install` records `forbid_reads`).
- RP-103: gate with refusals before the run (`count()` 3 at start, 3 at end) → `gate_refused == 0`, exit 0.
- RP-104: `--policy block` with a compiled whose `questions` has the wrong shape → exit 2, not a silent fallback.
- RP-105: `--tasks` / `--limit 0` selects no conversation → define the exit (now 0 with `conversations==0`; contract silent).
- RP-106: file path + `--domain` where the parent folder is a non-`none` arm name (pins the note above).
