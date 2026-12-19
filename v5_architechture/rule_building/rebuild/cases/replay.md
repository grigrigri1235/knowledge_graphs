# Cases: replay (prefix RP)

Conventions. Saved data is written by the test into tmp_path as `<set>/<domain>/<arm>/episodes.jsonl`. Messages are tiny OpenAI-style chats (user, assistant with one `tool_calls`, tool result). "fake guard" = object with `check(conv, step, set_answers={})` returning an object with `to_json()` (CheckRecord-shaped dict, key order per guard contract); it records calls. `seam:` marks the monkeypatch seam used. Rows ids: `lib/library/none/<task>#<row>`.

Reviewer rules (Opus, final):
- Every seam is a public name the contract uses: `v5.state.source_for` (B31, B33), `v5.guard.Guard.load` (Files `--compiled`), `v5.envload.load_domain` (B33), `v5.paid_gate.install` (B1), `v5.conversation.parse` (B13). So `replay.py` must call them through the module attribute at call time (`from v5 import state` then `state.source_for(...)`), never a `from ... import name` copy, or the monkeypatch does not reach it. Same for `v5.ontology.load` (provisional, AMENDMENT A1).
- No case reads anything under `predicate_correctness/data/`. All data is written into `tmp_path` (B36).
- Slice C cases patch `v5.paid_gate.install` to return a fake gate (`refused()` -> `[]`, `count()` -> 0) unless the case says otherwise. Reason: the conftest's real gate is process-wide and may hold refusals from other tests.
- Blocked ids (wait for the main session ruling in `RB/p2/g3/notes/replay.md`): A1 blocks RP-081..RP-094, RP-096..RP-101 only as far as they need the O seam; test writers write them against the provisional `v5.ontology.load` seam. A2 blocks RP-025, RP-088. A3 blocks RP-085.

## Slice A: load_saved, Select, check_expectations, bind_live

| id | input | expected | facts |
|---|---|---|---|
| RP-001 | `load_saved(file)` on one `episodes.jsonl` at `S/library/none/` with 2 rows (task_index 0, 1), each with `executed` | 2 SavedConv; ids `S/library/none/0#0`, `S/library/none/1#1`; domain `library` | G6.15, B6, B9 |
| RP-002 | `load_saved(folder)` with two sets `b/…` and `a/…` each holding an episodes.jsonl | files searched recursively, sorted by path: `a/` convs come before `b/` | G6.15, B6 |
| RP-003 | rows in one file: lines in order task 5, task 2, task 9 | rows kept in line-number order within file; `#row` equals 0,1,2 | B6, B9 |
| RP-004 | row has both `executed` (1 msg) and `messages` (3 msgs) | `SavedConv.messages` is the `executed` list | B8, G6.16 |
| RP-005 | row has only `messages`, arm `none` | messages used | B8 |
| RP-006 | arm `none` row with `executed: []` and non-empty `messages` | `executed` still used (present key, empty list) → messages `[]` | B8 (reading: "present") |
| RP-007 | path `S/library/arm_x/episodes.jsonl`, arm_x requested via `Select(arms=("arm_x",))`, row has no `executed` | `ReplayError` | B8, B-X35 |
| RP-008 | same arm_x file, row has `executed` | loaded; id contains `arm_x` | B8, B9 |
| RP-009 | folder with `none/` and `arm_x/` episodes, default `Select()` | only `none` rows loaded | B10, U8 |
| RP-010 | same folder, `Select(arms=("none","arm_x"))` | both loaded | B10 |
| RP-011 | `Select(tasks=(1,))` over tasks 0,1,2 | only task_index 1 | B11 |
| RP-012 | `Select(limit=2)` over 4 convs | first 2 in sorted order | B11 |
| RP-013 | `Select(tasks=(1,2), limit=1)` over tasks 0,1,2,3 | tasks filter first, then limit → only task 1 | B11 |
| RP-014 | `Select(limit=0)` | `[]` (reading: first 0) | B11 |
| RP-015 | call `load_saved` twice with same input and selection | equal lists | B11 |
| RP-016 | `Select(tasks=(99,))` matching nothing | `[]`, no error | B11 |
| RP-017 | row lacks `task_index` | load succeeds; `task_index is None`; id starts with `S/library/none/` and ends with `#0`. Do not assert the task slot text. | B9 (OP1: LEAD) |
| RP-018 | a line that is not JSON | `ReplayError` | B12 |
| RP-019 | row where `executed` is a string, no `messages` | `ReplayError` | B12 |
| RP-020 | row with neither `executed` nor `messages` | `ReplayError` | B12 |
| RP-021 | empty episodes.jsonl (0 bytes) | `ReplayError` | B12 |
| RP-022 | path that does not exist | `ReplayError` | B12 |
| RP-023 | row with extra keys `reward`, `cost`, `attempts` | ignored; load succeeds | Files |
| RP-024 | unicode content in messages (`"Zoë 日本"`) | preserved exactly in `messages` | B6 |
| RP-025 | BLOCKED A2. file path without `<set>/<domain>/<arm>` folders | behavior waits for A2 (proposed: `load_saved(path, select=..., domain=None)`; with `domain` given it is used; without it and no folder → `ReplayError`) | B7 (OP2: AMENDMENT A2) |
| RP-026 | `check_expectations` rows with a line `{"conv":"c","step":3,"decision":"allow"}`, expect same | `[]` | B27, F8.6 |
| RP-027 | expect decision `block`, row says `allow` | one mismatch text, non-empty, mentions `c` and step 3 | B27 |
| RP-028 | expectation for conv/step with no row | one mismatch line | B27 |
| RP-029 | expect with `"rule":"2"`, row `failing_rules:["2","5"]` | `[]` | B28 |
| RP-030 | expect `"rule":"2"`, row `failing_rules:["5"]` | one mismatch | B28 |
| RP-031 | expect `"window":"mention"`, row `questions:[{"qid":"K1","window_kind":"mention"}]` | `[]` | B28 |
| RP-032 | expect `"window":"mention"`, row questions has only window_kind `fresh` | one mismatch | B28 |
| RP-033 | expect `"question":"K1"`, row questions has qid `K1` | `[]` | B28 |
| RP-034 | expect `"question":"K9"`, none | one mismatch | B28 |
| RP-035 | expect with decision+rule+window+question all met on the same row | `[]` | B28, B29 |
| RP-036 | 3 unmet expectations | exactly 3 lines, in expectation order | B26 |
| RP-037 | `{"expectations": []}` | `[]` | B26 |
| RP-038 | same step number in two different convs; expectation names one conv | matched by conv id, not step only | B27 |
| RP-039 | one expectation unmet on both rule and window | exactly 1 line (one line per unmet expectation, B26) | B26 |
| RP-040 | `bind_live(inputs, o, env)`; seam: monkeypatch `v5.state.source_for` with a recorder returning a sentinel | returns the sentinel; recorder got `(inputs, o, live_env=env)` and nothing else was called | B31, S48 |
| RP-041 | `bind_live` with fake env object whose methods raise if touched | env is only passed through, never touched; sentinel returned | B31, B32 |

## Slice B: replay loop, files, exit codes, no-network

Fake guard returns for each step a record dict `{step, tool, action, decision, ...}`; the test controls decision per (conv index, step index). `conversation.parse` is the real one (conversation module, same group).

| id | input | expected | facts |
|---|---|---|---|
| RP-042 | 1 conv, 3 steps, all allow | `guard.check` called 3 times, in `conv.steps` order, with the Step objects of the parsed conv | B13, L12 |
| RP-043 | conv with a read, a write, and a final assistant reply | all three kinds are checked (calls = number of steps) | B13, G6.32, F6.2 |
| RP-044 | 2 convs | all checks of conv 1 before any of conv 2; one guard instance used for both | B16, G6.11 |
| RP-045 | result for 2 convs, 3+2 steps (allow x4, block x1) | `conversations==2`, `checks==5`, `decisions=={"allow":4,"block":1,"pending":0}`, `error_rows==0`, `exit_code==0` | B25, B16 |
| RP-046 | decisions only allow/block with many blocks | exit 0 | B25, U8 |
| RP-047 | `checks.jsonl` lines | one JSON per line; each begins with key `conv`, then the record keys in `to_json()` order; conv = SavedConv.id | B17, G6.28 |
| RP-048 | lines order | conv order then step order | B17 |
| RP-049 | run with no error | `errors.jsonl` exists and is empty (0 bytes); `error_rows==0`. Only `pending.json` is conditional in Files. | Files, B18 (OP3: settled) |
| RP-050 | guard.check raises `state.StateError("x")` at step 1 of conv A | one line in errors.jsonl `{"conv":A.id,"step":1,"error":"StateError","text":"x"}`; step 0 stays in checks.jsonl; steps after 1 of A not checked | B14, G6.17 |
| RP-051 | same, with conv B after A | B is fully checked; `error_rows==1`; exit 1 | B14 |
| RP-052 | `conversation.parse` raises `ConversationError` for conv A (seam: monkeypatch `v5.conversation.parse` or give invalid messages) | error row with `step: null`, `error:"ConversationError"`; no checks for A; next conv runs | B14, F6.98 |
| RP-053 | `guard.check` raises `PaidCallRefused` at step 0 of conv A, conv B follows | stops at once: no further `guard.check` call (B is not checked); no error row in `errors.jsonl`. Test accepts `PaidCallRefused` propagating from `replay`, or `ReplayResult.exit_code==2` with `error_rows==0`. | B3, F8.5 (OP4: settled) |
| RP-054 | guard.check raises `ValueError` (not `StateError`) | `ValueError` propagates from `replay`; it is not an error row and not a decision. B14 names only parse errors and `StateError` as error rows. | B14 (OP5: LEAD) |
| RP-055 | a blocked step in the middle of the saved trace | later steps are still checked; guard is called with the same untouched `conv` object (messages equal before/after) | B15, G6.16 |
| RP-056 | pending record for step 1 with `pending:["k1"]` | decision `pending` counted; `pending_keys==["k1"]`; later steps checked | B19, B20, U7 |
| RP-057 | pending keys `["b","a","a"]` over several checks | `pending_keys==["a","b"]` sorted, unique | B20, result doc |
| RP-058 | pending present | `pending.json` has `{"count":2,"keys":["a","b"]}` (count equals number of keys), sorted keys, indent 2, trailing newline | B20, Files |
| RP-059 | run with pending, then run again (new guard, no pending) into the same out_dir | `pending.json` is deleted | Files, B18 |
| RP-060 | pending run | `exit_code==3` | B24 |
| RP-061 | stale answer: record `decision:"pending"`, `pending:["k2:stale"]` | `pending_keys==["k2:stale"]` (replay copies the key as is, adds no second suffix); `decisions["pending"]==1`; exit 3 | B22, fact_eval B5 (OP6: settled) |
| RP-062 | pending and error row in one run | exit 3 (priority 3 over 1) | B24 |
| RP-062a | pending and an `expect` mismatch in one run | exit 3; `mismatches` has 1 line | B24, B30 |
| RP-062b | error row and an `expect` mismatch, no pending | exit 1 | B24 |
| RP-063 | `summary.json` | keys exactly `conversations, checks, decisions, by_rule, error_rows, mismatches, gate_refused, backend, exit_code`; sorted keys, indent 2, trailing newline; `gate_refused==0`; by_rule counts failing rules over all checks (`{"2":2}`) | B5, Files |
| RP-064 | summary `backend` field when called through `replay()` directly | key present; value is `"file"` or `"fake"`. Do not assert which. | Files (OP7: LEAD) |
| RP-065 | `replay.log` | one line per conversation containing id, number of steps, and the allow/block/pending counts | Files |
| RP-066 | out_dir has stale `checks.jsonl`, `errors.jsonl`, `summary.json`, `replay.log`, `pending.json` and an unrelated `keep.txt` | after run the five owned files are fresh (no old lines); `keep.txt` untouched | B18 |
| RP-067 | out_dir does not exist (parent exists) | created; files written | B18 (OP8: LEAD) |
| RP-068 | determinism: same convs + same fake guard run twice into two dirs | `checks.jsonl` bytes identical, `summary.json` identical | B21, G6.28 |
| RP-069 | `expect` with unmet expectation passed to `replay` | `mismatches` has 1 line; `summary.json["mismatches"]` has same; exit 1; run still completes all convs | B26, B30 |
| RP-070 | `expect` all met | `mismatches==[]`, exit 0 | B29 |
| RP-071 | end-to-end three outcomes: read→allow, bad write→block with failing_rules ["2"], question check with questions `[{"qid":"K1","window_kind":"mention"}]` | expectations from B29 style all met, `[]` | B29, F8.6 |
| RP-072 | zero convs | `conversations==0`, `checks==0`, exit 0; `summary.json` written; `checks.jsonl` and `errors.jsonl` exist and are empty; no `pending.json` | B25, B18 |
| RP-073 | fake guard `check(conv, step, set_answers={})` records kwargs | every call gets `conv` and `step` positionally or by name; if `set_answers` is passed it is the same mapping on every call. Nothing else asserted. | B13, B16 (OP9: see A3) |
| RP-074 | replay never touches network or paid client: during `replay()` with fake guard, `socket.socket.connect` and `litellm`/`openai` modules are not newly imported | `"litellm" not in sys.modules` before/after delta | B2, F8.5 |
| RP-075 | `replay.py` module and source text | module has no attribute `RealBackend`; source contains no `RealBackend`, `litellm`, `AzureOpenAI`; no line matches `^\s*(import|from)\s+(socket|openai|litellm)\b`. (Plain word `socket` in a comment is allowed.) | B2 |
| RP-076 | `main` with `--backend real` | `SystemExit`/return code 2 at argument parsing; nothing written to `--out` | B2 |
| RP-077 | `main` with `--policy maybe` | exit 2 | B23 |
| RP-078 | `main` with missing required `--compiled` (or `--data`, `--out`) | exit 2 | B24 |
| RP-079 | `main` order. seams: monkeypatch `v5.paid_gate.install`, `v5.replay.load_saved`, `v5.envload.load_domain`, `v5.guard.Guard.load` with recorders into one shared list (any may raise after recording to end the run) | `install` is the first entry in the list | B1 |
| RP-080 | real `v5.paid_gate.install` (not patched); call `main` twice in one process with the other Slice C seams | both calls return an int; no exception from the second install. Do not assert the code (the real gate may hold refusals from other tests). | B1, S51 |

## Slice C: main (CLI)

Seams: monkeypatch `v5.guard.Guard.load`, `v5.envload.load_domain`, `v5.state.source_for`, `v5.paid_gate.install` as noted.

| id | input | expected | facts |
|---|---|---|---|
| RP-081 | `main` happy path. seams: `v5.guard.Guard.load` → fake guard (records `dir`, `backend`, `state_source`); `v5.envload.load_domain` → recorder returning inputs with `domain="library"`, `has_package=False`; `v5.state.source_for` → recorder returning sentinel; `v5.ontology.load` → fake O with `domain="library"` (A1). Data tmp folder `S/library/none/episodes.jsonl` | exit 0; `load_domain` got `"library"`; `source_for` got `(inputs, o)` with no `live_env` (or `live_env=None`); `Guard.load` got `dir` = `--compiled` and `state_source` = sentinel; out dir has `checks.jsonl`, `errors.jsonl`, `summary.json`, `replay.log`, no `pending.json` | B31-B33, B34 |
| RP-082 | `main --backend fake` (no `--policy`) | the backend passed to `Guard.load` is a `v5.backends.FakeBackend`; `complete("any_key", {})` returns a `str` and raises nothing; summary `backend=="fake"` | B23 |
| RP-083 | `main --backend file --answers DIR` | backend is a `FileBackend`; `summary["backend"]=="file"` | B19 |
| RP-084 | `main --backend fake --policy unclear` | backend `complete(...)` for any key returns text whose JSON equals `{"answer":"unclear"}` | B23 |
| RP-085 | BLOCKED A3. `main --backend fake --policy block` / `allow`; default equals `allow` | how the policy reaches the guard waits for A3 | B23, B-X36 (OP9/OP10: AMENDMENT A3) |
| RP-086 | `main --limit 1 --tasks 1` over tasks 0,1,2 | only task 1 replayed; `conversations==1` | B11, CLI |
| RP-087 | `main --arm none` default vs `--arm arm_x` | arm_x loaded only when asked | B10 |
| RP-088 | BLOCKED A2. `main --domain library` and data path without domain folder | accepted; convs get domain `library` | B7, CLI (A2) |
| RP-089 | `main --expect f.json` with a mismatch | exit 1; `summary["mismatches"]` non-empty | B30 |
| RP-090 | `main` where fake guard returns a pending record | exit 3; `pending.json` written | B24 |
| RP-091 | `main` where `envload.load_domain` returns inputs with `has_package=False` (missing env package is not an error, S7) | run goes on: `source_for` gets those inputs; exit is not 2 | B33, S7 |
| RP-092 | `main` where `load_domain` raises `EnvLoadError` (other) | exit 2; message printed to stderr | B33 |
| RP-093 | `main` where `Guard.load` raises `GuardLoadError` with `problems=["p1","p2"]` | exit 2; stderr/stdout shows both `p1` and `p2` | B33 |
| RP-094 | `main` where conversation domain (`airline`) differs from compiled O domain (`library`) | exit 2 | B33, B-X34 |
| RP-095 | `main` with `--data` nonexistent | exit 2 | B12 |
| RP-096 | `main` where fake guard raises `PaidCallRefused` | exit 2; no error row | B3 |
| RP-097 | `main` where the patched install returns a fake gate with one refusal (`refused()` -> list of 1, `count()` -> 1) | exit 2; `summary.json["gate_refused"]==1` (an int, not a list) | B5, B24 |
| RP-098 | `main` never calls `replay.bind_live` (monkeypatch it to raise) | exit 0 | B32 |
| RP-099 | `main` reads nothing under `data/facts`, `data/rule_tables`, `data/rules`, `data/questions`, `data/tool_table.json` (monkeypatch `builtins.open`/`pathlib.Path.read_text` recorder, cwd tmp) | no path containing those fragments opened | B4, G8.3 |
| RP-100 | `main` re-run after answers filled: two runs with same inputs, first guard pending, second not | second exit 0; `pending.json` gone | B21 |
| RP-101 | `main` exit priority: pending + gate_refused>0 | exit 2 | B24 |
| RP-102 | `main` returns the code (int) and does not call `sys.exit` itself when given `argv` list | return value is int | Interface |
| RP-103 | `main --tasks 1,x` | exit 2 | B24 (bad args) |
| RP-104 | `main --limit abc` | exit 2 | B24 (bad args) |

## Trace rows

| fact | cases |
|---|---|
| F8.4 | RP-045, RP-074, RP-075, RP-081 (B36: small fixed inputs; context only) |
| F8.5 | RP-053, RP-074, RP-075, RP-076, RP-096, RP-097 |
| F8.6 | RP-026..RP-039, RP-069..RP-071, RP-089 |
| F8.9 | context only, no case |
| G6.15 | RP-001..RP-003 |
| G6.16 | RP-004, RP-055 |
| G6.17 | RP-050 |
| G6.28 | RP-047, RP-048, RP-068 |
| G6.32 | RP-043 |
| G6.11 | RP-044 |
| G8.3 | RP-099 |
| F6.98 | RP-052 |
| U7 | RP-056..RP-061, RP-100 |
| U8 | RP-009, RP-046, RP-087 |
| S48 | RP-040, RP-081 |
| B1..B36 | see inline per-case column |

## Open points (reviewer rulings; details in `RB/p2/g3/notes/replay.md`)

- OP1 `task_index` missing: LEAD. Do not assert the id slot text (RP-017).
- OP2 `--domain` override: AMENDMENT A2. Blocks RP-025, RP-088.
- OP3 empty `errors.jsonl`: settled. Files lists only `pending.json` as conditional, B18 rewrites the five files. So it is written, empty (RP-049, RP-072).
- OP4 `PaidCallRefused` in `replay()`: settled by B3. It stops the run at once and is never an error row. RP-053 accepts propagation or `exit_code==2`.
- OP5 unexpected exception from `guard.check`: LEAD. It propagates (RP-054).
- OP6 `:stale` owner: settled. `fact_eval` B5 writes `key + ":stale"` into `FactResult.pending`; the guard copies it to `CheckRecord.pending`. Replay copies keys as is (RP-061).
- OP7 `summary.backend` from `replay()` directly: LEAD. Value in {file, fake}, not asserted further (RP-064).
- OP8 `out_dir` missing: LEAD. Create it (RP-067).
- OP9/OP10 allow/block policy: AMENDMENT A3. Blocks RP-085.
- New, reviewer: how `main` gets O (needed by `source_for(inputs, o)` before `Guard.load`, and by the domain check): AMENDMENT A1. Provisional seam `v5.ontology.load(<compiled>/O.json)`.

## Session C amendment tests (`test_replay_sc_ar.py`)

| id | case | expected | source |
|---|---|---|---|
| RP-SC-1 | main, gate with count 1 at start and end, clean run | `gate_refused` 0, exit not 2 | B5 delta |
| RP-SC-2 | StateError at third step | errors row `step` == `Step.index` (not list position) | errors.jsonl step |
