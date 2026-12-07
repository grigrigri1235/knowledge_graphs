# B: base/ (guard, state_tracker, fork, tests except check_copies) — reorg findings

Scope: predicate_correctness/base/{guard,state_tracker,fork,tests}. Read-only investigation. Tools: AST import graph +
symbol-level reachability from all v4 non-test modules (scripts in /tmp/claude-1000/s/780132543761/scratchpad/reorg/
graph_b.py, sym_b.py, reach_b.py). "<pkg>" = the new v4-only package (name is another agent's decision).

Conventions: LIVE-v4 = reached by v4 production code (or by v3 code that v4 imports and that stays after the merge).
LIVE-v4-via-v3 = only reached through a v3 module v4 imports; stays only if that v3 piece is merged (named in notes).
DEAD = not reached by v4, or only by v3-only code / old eval-v2 / state-tracking-experiment (Parts 2-10) CLIs.

Base never imports v3 or v4 (no upward import, no cycle). v3 and v4 import base heavily. v4 never imports base/guard/offline,
base/fork/find_points (only via offline_v3 top-level import), decide_again, p7_sample, replay_check, run_lookups, type_counts,
load_steps, tgr_to_aspm.

## 0. Key facts (read this first)

1. The "TGR baseline wrapper" base/guard/tgr_tracker.py is NOT the frozen TGR baseline. It is eval v2's "TGR + tracker"
   (class `TrackerTGR(TGR)`: TGR with code-type predicates replaced by lookups from lookups_<domain>.json). The frozen
   TGR baseline online is built by the PARTNER's own builder (`exp_core.run_online.build_guard("tgr", ...)`, called from
   run_online.py `build_guard("tgr_frozen")`) and offline by `GivenJudgeTGR` (base/fork/points_tgr.py). tgr_tracker.py is
   live for v4 only as the BASE CLASS of v3's `TrackerTGRv3` -> v4's `TrackerTGRv4`.
2. What v4 really inherits from TrackerTGR (v4 always passes `facts="v3"` to the v3 parent, tgr_tracker_v4.py:385):
   - `__init__` (stores domain, lookups, code_types, a thread-local `_tls`),
   - `_step` wrapper (resets `_tls.info`, calls TGR._step, writes `rec["tracker"]`: the default
     `{"version": "b", "code_predicates": [], "judge_skipped": False, "applied": False}` when `_judge` set nothing;
     v3's `_judge` sets `_tls.info` itself, v3's `_step` re-writes rec["tracker"] if no data).
   DEAD for v4: `TrackerTGR._judge`, `merge`, `tracker_values`, `tracker_evidence`, `check_frozen`, `FROZEN_SHA256`,
   `TGRTrackerGuard`, `build`, and `self.lookups` / `self.code_types` (only the `facts="v2"` branch of v3 reads them).
   The `rec["tracker"]` default shape (version "b") is part of the rows file / saved record format: keep it byte-identical.
3. lookups_airline.json / lookups_retail.json (eval v2 lookups) are loaded and passed into TrackerTGR on every v4 build
   (`L.load_lookups`, `L.check_lookups`) but v4 NEVER reads their values (facts="v3" path). They are DEAD for v4 once the
   `facts="v2"` mode, `check_lookups` call, and the pin lists (frozen.py lines 50-51, tgr_tracker_v3.py 149-150, run_online_v4.py
   ~770) go. Reading `output/predicate_types.json` is the same: v4 build only does `load_types()[domain]` to feed
   TrackerTGR(code_types) and a "predicates without a type" sanity check -> DEAD once v2 mode is gone (the data file stays in output/).
4. lookup_format.py is live only as the fact-expression LANGUAGE (validator `_Validator`, `parse`, `FUNCTIONS`, `VALUES`,
   `bindings`, `domain_kinds`, `LookupFormatError`, `LookupEvalError`), used by v3/state_tracker/facts_format_v3.py (which v4 uses).
   The lookups-FILE half (`load_lookups`, `check_lookup(s)`, `lookups_path`, `evaluate_detail`, `compile_lookup`'s file users,
   `main`) is dead for v4.
5. tool_table.json is LIVE (state.tool_table(); read by v3 tool_check, v4 tgr_tracker_v4 `changes_db`, v4_message_check,
   lookup_format.domain_kinds, and v3 frozen/pin lists).
6. replay.py is live ONLY for `RecordingState` (40 lines; facts_format_v3.evaluate() imports it lazily). That import drags
   `replay.py -> load_steps.py -> paths.add_code_path()` which inserts `from_shieldagent/code/` at sys.path[0] and imports
   `repro_core` from the Part-1 copy `code/`. This is the reason runner_path.py has its sha256 cross-copy check. After the
   move, `RecordingState` must be standalone and nothing should touch `from_shieldagent/code/` any more (that copy then
   has NO live user: only load_steps and tgr_to_aspm use it, both dead).
7. `from_shieldagent/` path strings live in one place (paths.py) except: runner_path.py (RUNNER_DIR, also sha cross-check),
   v3 questions.py (RUNNER_UTILS, reads runner/utility/utils.py as text for the endpoint), check_copies.py. The rename of
   from_shieldagent must change paths.py + runner_path.py (+ the two others) — everything else goes through `paths.*`.
8. The "no gold import" tests scan directories by NAME: v4/tests/test_v4_no_gold_import.py STRICT_DIRS =
   (base/guard, v3/guard, v4/guard, v4/state_tracker); v3/tests/test_no_gold_import.py SCAN_DIRS includes base/state_tracker,
   base/guard, base/fork. Anything moved out of these dirs silently escapes the scan. offline_v3 (base/fork) is scanned today;
   its new home must be scanned too. `rebuild_tasks.task()` reads τ-bench expected actions = LABELS; v3_labels uses it.

## 1. Inventory

Lines from wc. "Used by" = direct importers; "(v3)" = v3-only.

### base/guard/

| file | purpose | lines | status | used by | target |
|---|---|---|---|---|---|
| `__init__.py` | docstring only | 3 | dead (delete) | | n/a |
| `tgr_tracker.py` | eval v2 guard: `TrackerTGR(TGR)` + `TGRTrackerGuard` + `build` | 236 | PARTLY LIVE: only class shell (`__init__`, `_step`), `JUDGE_EFFORT`, `EPSILON`, `FrozenInputChanged`(v4 build check) ; rest dead | v3 tgr_tracker_v3 (base class + `T.check_frozen`, `T.JUDGE_EFFORT/EPSILON/FrozenInputChanged`), base points_tgr (`OfflineTrackerTGR`), run_online (`build("tgr_tracker")`), offline.py, v3_audit | merge `_step`/info shell into `<pkg>/guard/tracker.py` (v4 tracker, with a small `GivenJudgeTGR` mixin); delete the rest; constants JUDGE_EFFORT="medium", EPSILON=0.1 -> `<pkg>/guard/config.py` or tracker.py |
| `run_online.py` | eval v2 runner wrapper (Stage A, shards, job.json, JobProgress, soft stop gate, `main`) | 968 | MOSTLY DEAD. Live: `tools_sha256` (1 line), `build_guard("tgr_frozen")` branch, `JudgeRouter`, `CallCounter`. v4's runner has its own plan_units/shard_units/parse_shard/sha256_file/lock. | v4 run_online_v4 (4 symbols, lazy imports at lines 1338, 2372), v3 run_online_v3 | live 4 symbols -> `<pkg>/run/judge_router.py` (JudgeRouter, CallCounter) and `<pkg>/guard/frozen_tgr.py` (build tgr_frozen via partner builder; tools_sha256 -> there or into run_online). Delete the rest (main, Stage A paths, JobProgress, job file, task_list, FROZEN_RULES_SHA256 pins, check_frozen_rules_early) |
| `runner_path.py` | puts partner `runner/` on sys.path; sha256 cross-copy check vs `code/` | 59 | LIVE (`setup()`: 11 callers incl. v4 guards, runner, identity driver) but the sha cross-check + `SHARED_PACKAGES` branch is dead after pin removal | v3/v4 guards, run_online, tgr_tracker | becomes part of deepening #3: `<pkg>/env.py setup_imports()` (insert partner runner dir into sys.path, set dont_write_bytecode). `RunnerPathError`, `_sha256`, SHARED_PACKAGES deleted |
| `soft_stop.py` | $100 spend scanner + gate (eval v2) | 274 | PARTLY LIVE: `JsonlTail`, `SpendScanner`, `line_cost`, `is_episodes_file`, `_num` + constants `SOFT_STOP_USD/FINISH_IF_LEFT_USD/EVAL_V2_DIR` (SpendScanner default root). Dead for v4: `spent_report`, `spent_usd`, `decide`, `Gate`, `STAGE_B_DIRNAME` and the stage_b JSON branch of SpendScanner (only eval_v2/stage_b) | v4 soft_stop_v4 (4 symbols), v3 soft_stop_v3/run_online_v3, run_online | merge the live 4 into v4's soft_stop module (`<pkg>/run/spend.py`, with soft_stop_v4 contents). Drop stage_b branch only if eval_v2 dirs need not be scanned: careful, `SpendScanner(root=output/eval_v2)` default also used by v4 `V4SpendScanner._dry`/`_all` on eval_v4 roots, stage_b branch never triggers there |
| `write_guard.py` | process-wide audit hook: writes only under output/, forbids `~/ShieldAgent` (gold) | 174 | LIVE (v4 runner `install([OUTPUT_DIR])` line 2290; v4_offline_eval line 870; rebuild_check.safety_setup) | v4 run_online_v4, v4_offline_eval, rebuild_check, v3 | `<pkg>/safety/write_guard.py` (or `guard/`), keep intact. PC_DIR/OUTPUT_DIR computed by 3x dirname -> take from env module. FORBIDDEN_ROOTS stays `~/ShieldAgent` (the external gold repo, unrelated to the folder rename) |
| `offline.py` | Part 10 offline check (fake judge) of eval-v2 tracker vs Part 6/8 outputs | 261 | DEAD (imported by nobody; CLI only, needs p6/p8 outputs) | none | delete (or archive) |

### base/state_tracker/

| file | purpose | lines | status | used by | target |
|---|---|---|---|---|---|
| `__init__.py` | docstring | 4 | dead | | n/a |
| `paths.py` | PC_DIR, folder constants of from_shieldagent + output, DOMAINS, RUNS, helpers | 42 | LIVE (51 importers). Dead members: `add_code_path`, `steps_path`, `CODE_DIR`, `TESTS_DIR`, `SHA256SUMS`, `RUN_DOMAINS`(used by dead only), `RUNS_DIR`(live: episodes_path) | everything | folds into `<pkg>/env.py` (deepening #3). `RULES_DIR/POLICIES_DIR/TAU_DIR/SPLITS_FILE/RUNS_DIR` become partner-data paths from the renamed folder; `DOMAINS` becomes a parameter (future benchmarks) |
| `state.py` | Part 4: rolling state of a conversation: db replay with τ-bench tool code (`build_state`, `State`, `Tracker`, `load_db`, `run_tool`, `parse_output`, `tool_table`, `normalize_action`) | 487 | LIVE core (v3 message_view/tool_check/info_classes, v4 tgr_tracker_v4/direct_facts_v4/message_check/tests). Dead: `walk` (v3_p12/audit/p6/p7/p8 only), `infer_domain` (replay_check only) | many | `<pkg>/state/replay.py` (db replay) keep whole minus `walk`/`infer_domain`; `TOOL_TABLE_PATH` -> data dir |
| `tool_table.json` | per-domain tools, kinds, which tools change db (10.8 KB) | data | LIVE; read by path `STATE_TRACKER_DIR/tool_table.json` in state.py AND lookup_format.domain_kinds (2 readers) | | `<pkg>/state/tool_table.json`; one loader (`tool_table()`), `domain_kinds` calls it |
| `tau_copy.py` | loads τ-bench tool code, data, policy text from the partner copy with stdlib only, thread-safe, `preload()` | 157 | LIVE (state.py, v3 feedback/info_classes, v4 feedback/run_online/message_check/tests) | | `<pkg>/partner/taubench.py` (the τ-bench adapter; this is the seam to swap for tau2/tau3). Uses `paths.TAU_DIR`, `paths.POLICIES_DIR` |
| `lookup_format.py` | validator + evaluator of the "lookup" expression language + lookups file loader/checker | 421 | LIVE as language (see Key fact 4). Dead: `evaluate`, `main`, and for v4 the file half (`lookups_path`, `load_lookups`, `check_lookup(s)`, `evaluate_detail`, `_lookup_parts`; v3_audit uses `evaluate_detail`/`load_lookups` — only if v3_audit's v2-lookup audit is kept) | v3 facts_format_v3 (language), v3/v4 trackers (file half) | merge language half (lines 49-355, minus evaluate/main) into the facts-expression module (merged facts_format_v3 -> `<pkg>/facts/expr.py` or inside `facts_format.py`); `_Validator.domain_kinds` unchanged. Delete file half |
| `lookups_airline.json` (20 KB, 21 lookups) / `lookups_retail.json` (9.7 KB, 10 lookups) | eval v2 hand-written lookups per predicate | data | DEAD for v4 (see Key fact 3). Only referenced by pin lists, v3_audit, tgr_tracker v2 path | | delete from package; keep a copy under output/ (history) if the user wants. Do NOT delete before the v2 mode, check_lookups and 4 pin lists are removed |
| `predicate_types.py` | load/check output/predicate_types.json (types of 66 predicates) + render md | 270 | v4: only `load_types` (build sanity check + TrackerTGR code_types) -> DEAD after v2 mode is gone. type_counts/replay/run_lookups/p7 use it | v4 tgr_tracker_v4, v3 tgr_tracker_v3, base | delete (or keep `load_types` only if the "every predicate has a type" check is wanted: recommendation delete; the facts file checks `facts for every predicate`, TrackerTGRv3.__init__ "facts without a v3 entry") |
| `replay.py` | Part 6 replay: tracker vs judge values; also `RecordingState` | 626 | DEAD except `RecordingState` (+ `FROZEN_SHA256`/`DISAGREE`/`sha256`/`context` used only by dead p7_sample) | v3 facts_format_v3 (lazy import in evaluate()) | `RecordingState` -> `<pkg>/state/recording.py` (standalone, no repro_core import); rest delete |
| `load_steps.py` | Part 2: partner saved runs -> step records; expected counts; `render_history` import from `code/` | 539 | DEAD for v4 (dead users only). **Has the sys.path side effect (`add_code_path`) that gets dragged in via replay.py today** | replay, replay_check, p7_sample, type_counts, run_lookups, decide_again, guard/offline | delete/archive |
| `replay_check.py` | Part 4 replay validation CLI | 395 | DEAD | none | delete/archive |
| `run_lookups.py` | Part 5 lookups smoke run CLI | 213 | DEAD | none | delete/archive |
| `decide_again.py` | Part 8 decision re-run CLI (needs `tgr_to_aspm`) | 585 | DEAD | none | delete/archive |
| `p7_sample.py` | Part 7 review sample CLI | 650 | DEAD | none | delete/archive |
| `type_counts.py` | Part 3 counts CLI | 312 | DEAD | replay (dead) | delete/archive |
| `tgr_to_aspm.py` | copy of ShieldAgent `to_aspm` (uses `code/` copy `repro_core.ltlf`) | 49 | DEAD | decide_again | delete/archive |
| `README.md` | 22 KB doc of Parts 2-7 (parsing rules of outputs, State API) | doc | stale; v3 no_gold test lists it with a history-note allowlist (v3/tests/test_no_gold_import.py line 75) | | State API paragraph worth keeping -> `<pkg>/state/README.md` (short); rest archive |

### base/fork/

| file | purpose | lines | status | used by | target |
|---|---|---|---|---|---|
| `__init__.py` | docstring | 1 | dead | | n/a |
| `offline_v3.py` | THE offline replay base: dataset iterators over saved episodes (stage_a / ours / partner / stage_b), `SavedConversation`/`SavedCheck`, guard registry (`GUARDS`, `register_guard`, `guard_for`), `run_guard`, `result_of`, `decide`, hold-out/dev, ForbiddenTestGroup | 649 | LIVE (v4_offline_eval, v4_message_check, tgr_tracker_v4.register*, test_v4_guard). Dead for v4: `iter_checks`, `length_bin` (v3 p12), `compare_with_saved`, `miss_class`, `_tracker_view`, `TRACKER_KEYS`, `MISS_CLASSES`, `LISTED_MISS_CLASSES` (Gate 0 = v3_p9_run); stage_b branch (`_stage_b_tries`, `STAGE_B_DIR`, `BRANCH_GUARD`) not used by v4 DEV sets; `"v2"` guard registration | v4 offline eval/message_check/tracker, v3 offline/audit/p6-p12/labels | `<pkg>/offline/replay.py` (name: drop `_v3`). Split: (a) saved-data readers (datasets, SavedConversation/SavedCheck, line rules, splits/hold-out) = `offline/saved.py`; (b) guard registry/run_guard/result_of/decide = folds into deepening #2 (arm registry + guard session `open(domain, answers, mode=offline)`) |
| `points_tgr.py` | frozen TGR offline = `GivenJudgeTGR`; eval-v2 `OfflineTrackerTGR`; `OfflineGuards(domain)` builds both and checks frozen inputs; judge prompt/cache evidence helpers; `feedback_of` | 227 | LIVE through `OfflineGuards` -> `offline_guards()` -> registered "frozen" (used by v4_offline_eval `O.decide(ch,"frozen",...)` and by `SavedCheck.saved_judge()` via `own_judge_answer(guard_for("frozen"))`). Dead: `OfflineTrackerTGR` and tracker half of `OfflineGuards` (builds lookups, runs `check_frozen`, `L.check_lookups`, `load_types` for nothing), `judge_cache_key`, `judge_evidence_from_cache` (only used with `with_cache=True`; verify no v4 caller) | offline_v3, find_points, rebuild_check, v3_offline_eval, v3_audit (GivenJudgeTGR) | `<pkg>/guard/frozen_tgr.py` (GivenJudgeTGR, `feedback_of`, `saved_judge_answer`, `own_judge_answer`, NOT_RETURNED) — same module as the online tgr_frozen builder: "everything about the frozen TGR baseline" in one place. `OfflineGuards` becomes `frozen_tgr.build(domain)` (no pin checks, no tracker) |
| `schema.py` | ForkPoint dataclass (Stage B), path constants EVAL_V2_DIR/STAGE_A_DIR/STAGE_B_DIR, `AGENTS` profile map, `BRANCH_GUARD` | 109 | LIVE only for constants (`AGENTS`, `STAGE_A_DIR`, `EVAL_V2_DIR` used by offline_v3; ForkPoint dead) | offline_v3, find_points, rebuild(_check) | constants -> offline/saved.py; ForkPoint delete |
| `find_points.py` | eval v2 Stage B: find fork points (A vs B differ) CLI | 686 | DEAD module. Imported at top of offline_v3 only for `ALLOWED_MODELS`, `LLMCACHE_DIR`, `_find_cache_dir`, `load_splits` (+ `load_splits` duplicates load_steps.load_splits) | offline_v3, rebuild_check | move the 4 small items (ALLOWED_MODELS, LLMCACHE_DIR, `_find_cache_dir`, `load_splits`) into offline/saved.py; delete rest |
| `rebuild.py` | rebuild a conversation at a fork point (env replay) | 264 | DEAD (Stage B) | find_points, rebuild_check | delete/archive |
| `rebuild_check.py` | checks of fork points + safety shims | 516 | PARTLY LIVE: v4_offline_eval uses `_no_network`, `_NoLLM`, `_no_user`, `venv_available` (module-private helpers imported by name) and v3_audit/offline_eval/p6/p9 also `safety_setup`. Everything else (`check_point`, `check_points`, `write_md`, CHECKS...) dead | v4_offline_eval, v3 | the 4 shims (~40 lines) -> `<pkg>/offline/sandbox.py` with public names (`no_network`, `NoLLM`, `no_user`, `venv_available`, `safety_setup`). Delete rest |
| `rebuild_tasks.py` | τ-bench tasks via AST (`task`, `tasks`) + user-sim prompt copy (`user_system_prompt`, `GREETING`) | 86 | `task()/tasks()` LIVE via v3_labels (v4_offline_eval labels: expected actions); `user_system_prompt`, `GREETING` dead (rebuild) | v3_labels, v3_audit, rebuild | task reader -> labels/scoring side (it reads expected actions = gold-like labels from the venv's task files: must stay out of scanned guard dirs); delete prompt copy. **Hard-codes** `~/venvs/tau-bench/lib/python3.12/site-packages/tau_bench` (VENV_TAU) -> `env.py` |

### base/tests/

| file | purpose | lines | status | target |
|---|---|---|---|---|
| `__init__.py` | empty | 1 | n/a | delete |
| `check_copies.py` | other agent's scope (partner SHA256SUMS check) | 159 | other agent (to be removed per decision) | n/a |
`base/tests/` has no other test. paths.TESTS_DIR points to it and is dead.

## 2. Moves / merges (old -> new)

Package `<pkg>` layout proposal for my area (names to align with other agents):

```
<pkg>/env.py                     (deepening #3) ROOT, out(step,...), setup_imports(), python(kind), DOMAINS/domain param,
                                 partner folder paths (RULES, POLICIES, TAU, SPLITS, RUNS), VENV task dir
<pkg>/partner/taubench.py        <- base/state_tracker/tau_copy.py (whole)
<pkg>/state/replay.py            <- base/state_tracker/state.py (minus walk, infer_domain)
<pkg>/state/tool_table.json      <- base/state_tracker/tool_table.json
<pkg>/state/recording.py         <- base/state_tracker/replay.py:RecordingState (standalone)
<pkg>/facts/expr.py (or inside merged facts module) <- base/state_tracker/lookup_format.py lines 49-355
<pkg>/guard/frozen_tgr.py        <- base/fork/points_tgr.py:{GivenJudgeTGR, feedback_of, saved_judge_answer, own_judge_answer, judge_names,
                                    judge_prompt, NOT_RETURNED, DEFAULT_FEEDBACK} + run_online.py:build_guard('tgr_frozen'), tools_sha256
<pkg>/guard/tracker.py           <- v3 tracker + v4 tracker + base/guard/tgr_tracker.py:{TrackerTGR.__init__/_step shell, JUDGE_EFFORT, EPSILON}
<pkg>/guard/session.py           deepening #2 (open(domain, answers, mode)) — absorbs offline_v3.run_guard/result_of/guard_for/register_guard
<pkg>/run/judge_router.py        <- base/guard/run_online.py:{JudgeRouter, CallCounter}
<pkg>/run/spend.py               <- base/guard/soft_stop.py:{JsonlTail, SpendScanner, line_cost, is_episodes_file, _num} + v4 soft_stop_v4
<pkg>/safety/write_guard.py      <- base/guard/write_guard.py (whole)
<pkg>/offline/saved.py           <- base/fork/offline_v3.py (datasets, SavedConversation/SavedCheck, splits, hold-out) + schema consts +
                                    find_points:{ALLOWED_MODELS, LLMCACHE_DIR, _find_cache_dir, load_splits}
<pkg>/offline/sandbox.py         <- base/fork/rebuild_check.py:{_no_network, _NoLLM, _no_user, venv_available, safety_setup}
labels side                      <- base/fork/rebuild_tasks.py:{tasks, task, TASK_FILES, _value}   (outside scanned guard dirs)
```

Specific moves:
- base/guard/tgr_tracker.py: TrackerTGR shell -> merged tracker (chain TrackerTGR -> TrackerTGRv3 -> TrackerTGRv4 collapses to one class
  on `TGR`; `_rebind` of `_v3_values`/`_v3_answer`/`_v3_feedback` code objects disappears). Keep `_NoLLMJudge`/`GivenJudgeTGR` concept
  as one mixin (`set_given`/`given`/`_judge` raising `JudgeCallRefused` when none given; today duplicated in v3 `_NoLLMJudge` and
  points_tgr `GivenJudgeTGR`).
- base/guard/run_online.py: delete all but 4 symbols (see table). `v4/run_online_v4.py` lines 1338 and 2372 become direct imports.
  The `tgr_frozen` info dict (`built_by`, `class`, `copy_name`, `rule_set_sha256`, `judge_effort`, `epsilon`, `history_chars`) goes into
  run.json/job info; `built_by_v4` text mentions the old path: change text only (check tests asserting it, test_v4_run_online).
- base/guard/soft_stop.py: v4's soft_stop_v4 imports it and ALSO hashes it (`run_json()` line 1056: `v2_soft_stop_sha256` =
  sha256 of base/guard/soft_stop.py). After the merge that key has no file: drop the key (changes run.json shape, not rows).
- base/fork/offline_v3.py: rename (no `_v3`), see above. It registers "frozen" and "v2" at import; "v2" (`OfflineTrackerTGR`) can go
  (v4 rows carry `"v2": None`, v4_offline_eval line 851). v3_offline_eval/v3_audit still use "v2" — they are v3 and go.
- base/fork/points_tgr.py: `OfflineGuards` builds the tracker half too: running `L.check_lookups`, `tgr_tracker.check_frozen()` and `load_types`
  on every offline start. Dropping that removes pin reads without changing any decision (the "frozen" arm never used them).
- base/state_tracker/lookup_format.py + facts_format_v3: facts_format_v3 imports `_Validator` (a private) and `L.FUNCTIONS/VALUES/bindings`:
  merge so no private reach-in remains (deepening #1).
- Delete/archive set (no v4 reachability): guard/offline.py; state_tracker/{load_steps,replay_check,run_lookups,decide_again,p7_sample,
  type_counts,tgr_to_aspm,predicate_types(except maybe load_types)}.py; replay.py except RecordingState; fork/{find_points,rebuild,
  schema.ForkPoint}.py; rebuild_check except shims. ~5,900 of 9,423 lines are dead.

## 3. Hazards

H1. **sys.path / import-order side effects (deepening #3).** `tgr_tracker.py` calls `runner_path.setup()` AT IMPORT; `points_tgr` imports
   `tgr_tracker` "to set up the runner path"; `offline_v3` imports `points_tgr` for the same reason; `v4_message_check` imports `offline_v3`
   "(sets up the runner path)"; `v4_offline_eval` imports `points_tgr` "(runner path)". The runner modules (`method_tgr`, `repro_online`,
   `repro_core`, `repro_runtime`, `exp_core`) are importable only after that. Any reorder breaks `from method_tgr.runtime import ...`.
   Replace with one explicit `env.setup_imports()` called by every entry point, and make `frozen_tgr`/`tracker` call it at their import top.
H2. **`from_shieldagent/code/` poisoning.** `load_steps` (via `replay` via facts_format_v3 `evaluate()` lazy import) inserts
   `from_shieldagent/code/` at sys.path[0]. Today this is harmless only because `repro_core`/`repro_runtime` were already imported from `runner/`.
   After the move (RecordingState standalone) nothing may call `paths.add_code_path`. The `code/` partner copy can be dropped from the repo
   (no live user) — tell the area that owns from_shieldagent.
H3. **Data files read at runtime by path (not import):** `tool_table.json` (2 readers: state.py `TOOL_TABLE_PATH`, lookup_format.domain_kinds, each
   joins `paths.STATE_TRACKER_DIR`; v3 frozen.py/tool_check hard-code the string "base/state_tracker/tool_table.json"); `lookups_*.json` (pin
   lists + loader); `output/predicate_types.json` (load_types + pin lists); `from_shieldagent/{rules/<domain>/rule_set.json (+manifest.json read by v4
   runner line ~2395), splits/splits.json, policies/*, tau_bench/*, runs/<run>/<domain>/tgr/episodes.jsonl}`; `output/eval_v2/stage_a/<agent>/<guard>/
   episodes*.jsonl`, `output/online/<tag>/...`, `output/_llmcache/<tag>/structured`, `output/eval_v2/stage_b/` (offline datasets; the dev
   check's four data sets read the first three families); `~/venvs/tau-bench/lib/python3.12/site-packages/tau_bench/envs/*/tasks_*.py`
   (rebuild_tasks, hard-coded interpreter path, python3.12).
H4. **Hash/pin references to base files** that must be removed with the code: `FROZEN_SHA256` (tgr_tracker.py 3 entries incl. both lookups and
   types json), `FROZEN_RULES_SHA256` (run_online.py), runner_path sha cross-check, `v2_soft_stop_sha256` (soft_stop_v4.run_json), v3
   frozen.py path lists (include base/state_tracker/{state,tau_copy,replay,lookup_format}.py, base/guard/{tgr_tracker,soft_stop,run_online}.py,
   base/fork/points_tgr.py, lookups_*.json, predicate_types.json), tgr_tracker_v3.py lines 148-150, run_online_v3/v4 hashed-file lists
   (lines 535 / 770 include predicate_types.json and SHA256SUMS), `check_frozen_v3`, test_v4_v3_untouched.py (pins v3 + base/fork/offline_v3 hashes).
   Test `test_v4_no_gold_import.py` asserts the literal `"base/guard/tgr_tracker.py"` is in the scanned set (line 390) and line 349.
H5. **Behaviour-preserving requirements:** (a) `rec["tracker"]` default dict (version "b") from `TrackerTGR._step`; (b) `TrackerTGR._tls` thread-local
   info protocol between `_judge` and `_step`; (c) class MRO: today `TrackerTGRv3(TrackerTGR, _NoLLMJudge)`, `TrackerTGR(TGR)`; `super()._judge` ordering
   with `facts="v3"` never reaching TrackerTGR._judge; (d) `GivenJudgeTGR._judge`/`_NoLLMJudge._judge` differ in behaviour when no values given
   (RuntimeError vs `JudgeCallRefused`, and `asked()` / `standin_calls` counters) — merge must keep each caller's exact exception and counters;
   (e) offline_v3 guard objects are cached per (name, domain) (`_GUARD_OBJECTS`) and `OfflineGuards` per domain (`_OFFLINE`): global singletons
   shared by 8 worker threads (set_given is thread-local) — keep thread-safety when moving into `open(...)`.
H6. **Global-name coupling.** `offline_v3.GUARDS` registry mutated by `tgr_tracker_v4.register()`/`register_tiny()` (called by drivers, lazily imports offline_v3 to avoid a cycle:
   offline_v3 must NOT import the tracker). In the new arm registry keep registration explicit (`register_all()`). `write_guard` keeps
   process-global state (`_state`, `REFUSED`, audit hook cannot be removed): `installed()` is read by v4 run.json.
H7. **Path computation duplication:** `PC_DIR = dirname x3` in paths.py, write_guard.py, runner_path.py (+ check_copies); `OUTPUT_DIR` in write_guard.py duplicates
   paths.OUTPUT_DIR. Move the file depth and these change; all three must derive from env.py.
H8. **no-gold scans by directory name** (Key fact 8): the new directory names for guard/, state/, offline/ must be added to STRICT_DIRS/SCAN_DIRS or the
   test no longer protects anything. `labels` side code (rebuild_tasks.task) must stay OUTSIDE those dirs or be allowlisted explicitly. The dev check
   rows file is deterministic: importing order does not affect it, but `PYTHONHASHSEED=0` is required (sets/dicts of predicate names).
H9. **Class `SavedCheck.saved_judge_detail` uses the "frozen" guard object** to build the judge prompt for own judge evidence (`PT.own_judge_answer(guard_for("frozen"...)`): the frozen guard
   (GivenJudgeTGR) must remain obtainable offline without constructing the tracker.
H10. v4 runner (`run_online_v4.py` line 2372) imports `base.guard.run_online` lazily AFTER `runner_path.setup()` and sets `models._base_client` etc. — the JudgeRouter
   `build()` mutates `exp_core.models.CACHE_ROOT` (partner global) temporarily. Keep as is; port as a unit.
H11. Another area must know: `v4_offline_eval` imports private names `RC._no_network, RC._NoLLM, RC._no_user, RC.venv_available` from rebuild_check;
   `v3_p9_run` / `v4_message_check` import `O._jn` (private); `facts_format_v3` imports `L._Validator` (private); `v4/guard/tgr_tracker_v4.py` uses `V3.T.check_frozen()`,
   `V3.T.FrozenInputChanged`, `V3.T.JUDGE_EFFORT/EPSILON`. All must be re-pointed during the merge.
H12. `base/state_tracker/README.md` is referenced by tests as an allowed history note (v3 no_gold ALLOWED list line 75) and by code docstrings; moving/deleting it needs the test
   allowlist update (v3 test is deleted anyway; v4 test `test_v4_no_gold_import.py` has its own list: check).

## 4. Open decisions (with recommendation)

D1. Keep `output/predicate_types.json` check ("every predicate has a type") after removing v2 mode? Recommend: drop (type table is an eval-v2 artifact; the
    v4 facts file already asserts a fact for every predicate). Then `predicate_types.py` is deleted entirely and the json stays in output/.
D2. lookups_*.json: delete from the package? Recommend: delete from the code package, leave a copy under output/ (or git history). v3_audit (v3, deleted) was the only
    reader besides v2 mode. Confirm v4_offline_eval's imports from v3_audit (`_rule_ids, load_tables, part_of`) don't need them (they do not use lookups).
D3. offline "v2" guard (eval-v2 tracker replay of saved tgr_tracker data): drop. Saved `tgr_tracker` data sets stay readable as DATA (rows carry `"v2": None`). Recommend drop.
D4. Stage B dataset (`output/eval_v2/stage_b/`), nano and `val`/hold-out families in offline_v3: v4 DEV_SETS use only luna train sets; hold-out keys are still used
    (`L.is_holdout_ckey`). Recommend: keep dataset code for stage_a/ours/partner (+ val hold-out constants) and drop the stage_b branch (-70 lines); revisit if Stage B is ever replayed.
D5. Where does `RecordingState` live? Recommend `<pkg>/state/recording.py` (stdlib only, no repro_core), not inside facts, so the state layer stays testable alone.
D6. `run_online.py` frozen-arm builder: recommend ONE module `guard/frozen_tgr.py` holding both online (partner builder call + info dict) and offline (GivenJudgeTGR, feedback_of,
    saved/own judge answer) — all frozen-TGR knowledge in one place; the `direct`/`none` arms stay in the arm registry.
D7. `soft_stop` dead members (Gate, decide, spent_*, stage_b scan): recommend delete; the `$100` rule is eval-v2 only (v4 has its own limits in soft_stop_v4).
D8. `write_guard` FORBIDDEN_ROOTS `~/ShieldAgent`: recommend keep as an env-var configurable path (`GOLD_ROOT`), because the gold repo location is outside the repo and the
    folder rename does not affect it; add a test that it still refuses.
D9. base/state_tracker/README.md and Part 2-10 CLIs (load_steps, replay_check, run_lookups, decide_again, p7_sample, type_counts, tgr_to_aspm, offline.py, find_points, rebuild*):
    delete, or `archive/` outside the package (git history keeps them anyway)? Recommend delete; their outputs stay in output/ (user's rule). If the paper/report cites them by
    path, keep a tiny `archive/README` mapping to git commit 8f6acc7.
D10. The `from_shieldagent/code/` Part-1 copy (repro_core/repro_runtime subset) has no live user after H2: recommend dropping it from the renamed partner folder (saves size, kills the
    two-copy ambiguity and runner_path's reason to exist). Needs the from_shieldagent-area agent's agreement.
