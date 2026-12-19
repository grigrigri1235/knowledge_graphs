# v4 inventory, part b: runner, questions, scoring, scripts

Read at tag `v5-old`. Paths are under `predicate_correctness/`. Interfaces only. No code bodies.
Slice: `tracker/runner/` (17 files, 4,212 lines), `tracker/questions/` (4 files, 2,475 lines), `tracker/scoring/` (17 files, 11,899 lines), `scripts/` (9 files, 1,458 lines), `pyproject.toml`.
Part a (another agent) covers guard, facts, state, view, env and `vendor/tgr` hooks. Several pieces here call into those. They are named, not described.

Stage names used below: guard host, formula language, fact eval, state, runner, offline replay, env loader, $0 guard (the user-decided contract), not needed.

## 0. Paid-call paths (read this first)

Every path below can spend money or open the network. The rebuild needs a $0 guard over each one.

| # | path | where | what guards it in v4 |
|---|---|---|---|
| P1 | `questions.RealBackend.answer` -> `answer_backends.make_client()` | OpenAI SDK client, `azure.identity.ManagedIdentityCredential`, scope `https://ai.azure.com/.default`, `base_url` read as text from `vendor/tgr .../utility/utils.py` (`RUNNER_UTILS`), `max_retries=0`, timeout 420 s | `approval_flag=True` required; `check_real_mode(approved, max_usd, max_calls)` (approval words 8+ chars, no `<...>`, budget <= `HARD_CEILING_USD`=95, refuses if `block_network()` already ran); `Budget.reserve/spend` hard stop |
| P2 | agent and user simulator in the online runner | `run.py` `_cmd_run_locked`: `exp_core.models.activate(profile,"guard")`, `models.make_completion("agent"/"user")`, `tau_bench.envs.user.completion` replaced, `get_env(d, user_strategy="llm", user_provider="azure")` | sandbox / `--dry-run`: `models._base_client = _NoClient()` (any use fails), `block_network()`, net recorder. Real: `--i-am-the-main-chat`, `--approval`, `real_start_problems`, stdout must be the log file |
| P3 | the TGR judge LLM (arms `direct`, `tgr_frozen`) | `repro_runtime.calls.shared_llm()` routed by `JudgeRouter` | offline: `rebuild_check._NoLLM` put in `repro_runtime.calls._llm`; `walk.install_judge_counters()` counts then refuses |
| P4 | `--backend real` in offline CLIs | `scoring/offline/offline_eval.py`, `scoring/offline/cases.py` (build `RealBackend(..., approval_flag=True)`) | `check_real_flags` (main-chat flag, `--approved`, `--max-usd`, `--max-calls`), dev limits $2.0 / 5,100 calls, `DevLedger` + flock. Note: `offline_eval.safety(block_net=False)` on the real backend leaves the network open |
| P5 | litellm price-map fetch at import | `tau_bench` -> `litellm` | `os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP","True")` in `runner/common.py` and `scoring/offline/rebuild_check.py` |
| P6 | urllib3 IPv6 probe socket at import | `tau_bench` -> `litellm` -> `urllib3` | `sandbox.preload_urllib3_without_probe()` after the block |
| P7 | v5 `FileBackend` / stand-in loop | `tracker/extract/backends` (out of this slice), driven by `scripts/v5_standin.py` | $0 by design (files only). Listed so the gate lane checks it |

The v4 $0 pieces are spread over five places: `questions/answer_backends.block_network`, `runner/sandbox.py`, `runner/write_guard.py`, `scoring/offline/rebuild_check.py`, `offline_eval.safety` + `walk.install_judge_counters` + `message_check.install_safety`. The rebuild should have one module for this. See section 5.

## 1. `tracker/runner/` (online runner, 4,212 lines)

v4's online runner for the pre-registered paid steps B1v4, B2v4, B3v4, Hv4 on τ-bench (retail, airline). Most of it is paid-run governance: spend caps, stop rules, approval words, locks, watcher. The arm `tracker_v5` was added on top of the v4 arm `tgr_tracker_v4`.

### 1.1 Entry and CLI: `run_online_v4.py` (50), `cli.py` (200)
- What: thin shim plus argparse. Refuses dropped steps and flags before argparse with a reason.
- Entry: `python -B -m tracker.runner.run_online_v4 <cmd>`.
- Subcommands: `tasks-file [--check]`, `b3-tasks-file [--check]` (rebuild and compare task files, read only); `new-id --step S`; `run`; `baseline-check --step S`; `b1-check --run-id R [--out-root]`.
- `run` flags: `--step {B1v4,B2v4,B3v4,Hv4}` (req), `--run-id` (req, regex `^(B1v4|B2v4|B3v4|Hv4)_\d{8}T\d{6}Z_[0-9a-f]{8}$`), `--shard i/n` (n <= 6), `--workers 1-8` (default 6), `--approval/--approved WORDS`, `--task-ids retail:5,airline:3` (sandbox only), `--tries N` (sandbox only), `--arms a,b` (sandbox only), `--out-root` (default `output/eval_v4`; a sandbox is any root under `output/eval_v4/dryrun`), `--dry-run`, `--i-am-the-main-chat`.
- Functions: `refuse_dropped_argv(argv)`, `main(argv=None)`.
- Exit: `RunRefused(SystemExit)` carries the refusal message (non-zero).
- Called by: `scripts/dry_all.sh`, `scripts/proof_gates.sh` (G4), the user's main chat.
- Stage: runner. Paid: P2, P1, P3.

### 1.2 Run command: `run.py` (486)
- What: `cmd_run(a, argv) -> dict` does refusals, installs write guard and network block (sandbox/dry), takes the shard lock, then orchestrates: load vendor TGR runner copy (`tenv.setup_imports("tgr")`, `repro_runtime`, `exp_core.models`, `repro_online.episode`), check role models and tool-schema sha vs the rule set, build arms, build the answers hook, run units on `GroupPool`, write lines, ledger, halfway backup.
- Public: `v4_switches() -> dict`, `build_v4_guard(domain, tools_info, answers, meter, arm=V4_ARM)`, `build_arm(arm, domain, tools_info, answers=None, meter=None) -> (guard, info)`, `cmd_run(a, argv) -> dict`.
- v5 hook points: `build_arm` with `arm == "tracker_v5"` wraps answers with `answers.make_v5_answers(answers, domain)`; `run_unit` wraps the episode in `tracker.state.live_db.bind(env)` for the v5 arm (live database, spec 6.7 online). The guard object is a TGRGuard-like class with `new_episode()`, `check(state, executed, msg, index)`, `commit`.
- Episode: `repro_online.episode.run_episode(env, agent_completion, tools, wiki, guard, task_index, max_num_steps=30)`.
- Writes: run folder `output/eval_v4/<step>/<run_id>/`: `run.json`, `episodes*.jsonl` (one line per unit), errors, `ledger/`, `locks/shard*.lock`, `questions/answers*.jsonl`, `STOP`, `halfway.json`, `watcher_command.txt`; caches `output/_llmcache`; logs `output/logs/v4_<step>_<run_id>_s<i>.log`.
- Called by: `cli.main`.
- Stage: runner (the guard-host seam is `build_arm` + `check()`). Paid: P2, P1, P3.

### 1.3 Constants: `common.py` (163)
- What: steps, arms, models, limits, paths. Stdlib only. Sets `LITELLM_LOCAL_MODEL_COST_MAP=True` at import.
- Public: `RunRefused(SystemExit)`, `sha256_file`, `sha256_text`, `canonical(x)`, `utc_stamp(t=None)`; constants `ARMS`, `V4_ARM="tgr_tracker_v4"`, `V5_ARM="tracker_v5"`, `LLM_ARMS=("direct","tgr_frozen")`, `ROLE_MODELS` (profiles `luna-dev`, `nano-agent-luna`), `ALLOWED_MODELS=("gpt-6-luna","gpt-5-nano")`, `QUESTION_MODEL,QUESTION_EFFORT="gpt-6-luna","low"`, `MAX_STEPS=30`, `UNIT_ATTEMPTS=2`, `MAX_SHARDS=6`, `MAX_WORKERS=8`, `STEPS`, `BASELINES`, `WANT_UNITS`, task file paths with pinned sha256 (`data/tasks/online_tasks.json`, `data/tasks/b3_tasks.json`).
- Stage: runner (only a few constants survive: max steps, model names). Most is v4 pre-registration.

### 1.4 Plan, tasks, pool, locks, files: `plan.py` (112), `tasks.py` (304), `pool.py` (202), `locks.py` (76), `run_files.py` (218)
- What: run id and paths; task selection from τ-bench test/train task files and `data/splits.json`; the unit plan (domain, task, trial, arm) and sharding; a thread pool that runs (task, try) groups when the soft stop allows; flock shard and step locks; the run folder reader/writers.
- Public (plan): `new_run_id(step,t=None)`, `check_run_id(step,run_id)`, `is_sandbox(out_root)`, `resolve_paths(out_root,step,run_id,shard)->dict`, `plan_identity(...)`, `ensure_run_json(path,ident,extra)->(dict,bool)` (atomic link, refuses a different plan), `load_step_tasks(step)`, `step_tasks_file(step)`.
- Public (tasks): `load_splits`, `interleave`, `tau_test_tasks()`, `tau_train_tasks()`, `build_tasks_doc()`, `build_b3_tasks_doc()`, `load_tasks_file(path, want_sha256)`, `load_b3_tasks_file`, `select_tasks(doc, step, task_ids)`, `select_b3_tasks`, `b1_tasks`, `parse_task_ids("retail:5,airline:3")`, `step_task_split`, `arm_order`, `unit_arms`, `plan_units(tasks,tries,first_try=0,step=None,only=None)`, `parse_arms`, `shard_units`, `parse_shard("i/n")`, `shard_suffix`, `refuse_dropped`.
- Public (pool): `GroupPool(units, run_unit, can_start, workers, prior_errors=None, dropped=(), on_result=None, on_stop=...)` with `.run()->dict`, `.left_open()`; `PoolAborted`.
- Public (locks): `shard_lock_path`, `acquire_shard_lock(path, run_id)->fd` (raises `RunRefused`), `shard_lock_held`, `release_shard_lock`, `step_lock_path`, `step_flock`.
- Public (run_files): `RunFiles(run_dir, step_dir=None).scan()`, `.v4_state_errors()`; `unit_key`, `state_error_checks`, `write_line(path, rec)` (JSONL append), `write_atomic_json`, `write_runner_stop(run_dir, stop, reason, **extra)` (O_EXCL), `halfway_backup(...)`, `others_live`, `ledger_line(path, event, where, unit)`, `interim_module()`.
- Called by: `run.py`, `cli.py`, `gates.py`.
- Stage: runner. `write_line`, `write_atomic_json`, `plan_units`/`GroupPool` shapes are reusable. Task selection, sha pins, B-steps and shards are v4 pre-registration: not needed.

### 1.5 Answers seam: `answers.py` (195)
- What: ties each tiny-question answer to its conversation and check (`where`, thread-local). Builds the run's answers hook and the v5 hook.
- Public: `questions_module()`, `conversation_id(run_id, arm, domain, task, trial, attempt)->str`, `unit_where(run_id, step, domain, task, trial, arm, attempt)->dict` (keys `run_id, step, domain, task, trial, arm, check`), `set_conversation(where, answers=None)`, `set_check(index, answers=None)->dict`, `current_where()`, `current_conversation()`, `ConversationStore(inner)` (`get/put/keys/store_of`; adds conversation id and `where` to each new record), `AskLog(path).on_ask(key, qid, fact, part, cached)`, `make_answers_hook(sandbox, store_path, approval, max_usd, max_calls, log, fake_policy="yes", asks_path=None, memory=False, qmod=None, approval_flag=False, doc=None) -> (Questions, TinyMeter)`, `V5QuestionRefused(KeyError)`, `make_v5_answers(hook, domain, data_dir=None, qmod=None)`.
- Rules: sandbox -> `FakeBackend(policy)`; real -> `RealBackend`. `approval_flag` in a sandbox is refused. Store path must not be a project answers file. Doc model/effort must equal `gpt-6-luna`/`low`. `make_v5_answers` reads `data/v5/<domain>/questions.json` (via `guard.arms.v5_files`), refuses if `model`, `effort` or `price` differ from the run's backend doc, and refuses any question id outside that doc (fail closed: the fact takes its blocking value).
- Called by: `run.py`; `scripts/v5_e2e.py` (indirectly through offline_eval/arms).
- Stage: guard host (run-time question wiring) and runner. The "file answers backend for Haiku-as-luna" contract plugs in here. Paid: P1 via `RealBackend`.

### 1.6 Meters and judge routing: `meters.py` (176), `judge_router.py` (85)
- What: per-thread cost of tiny questions and of the TGR judge; one judge LLM object and cache folder per LLM arm; agent/user call counter.
- Public: `TinyMeter(backend)` (`start_episode, start_check, check_failed, check()->dict, episode()->dict`), `is_tiny_call_failure(e)`, `is_api_fact_error(err)`, `TinyQuestionCallFailed`, `tracker_part(rec)`, `finish_check(rec, meter)->dict` (adds `usage.cost_usd`, `tiny_questions`), `JudgeMeter` (`install(calls_module)`, `start_episode`, `episode`), `JudgeRouter(cache_dirs)` (`build, install, use(guard), route`), `CallCounter` (`wrap(role, fn)`).
- Stage: `CallCounter` is useful for the $0 guard (count calls, assert 0). The rest: not needed (cost metering of paid runs). Paid: P3 (judge routing).

### 1.7 Spend and stop rules: `soft_stop.py` (1,297), `gates.py` (195), `safety.py` (164)
- What: pre-registered money caps ($30 v4 cap, per-step limits, p90 reserve), cost and error stop rules, halfway harm rule, orphan-unit spend, backup checks; the B1v4 pass gate and v3 baseline check; approval words, main-chat flag, role models, watcher liveness.
- Public (soft_stop, main): `SoftStop(step, *, cap_usd=30, ...)` (`can_start_step, check_stops, can_start_group, can_start_unit, report, run_json`), `SpendScanner`, `V4SpendScanner`, `StepSpend`, `QuestionsScanner`, `BackupSpend`, `OrphanSpend`, `JsonlTail.read_new(path, final, bad)`, `line_cost(rec)`, `stop_reasons(...)`, `halfway_check(...)`, `p90_cost`, `group_start_ok`, `step_start_ok`, `live_steps`, `pid_alive`.
- Public (gates): `b1_check(run_dir)`, `b1_summary_check`, `b1_gate(out_root, real)`, `baseline_info(step)`, `baseline_check(step, ...)`.
- Public (safety): `watcher_command`, `watcher_live`, `approval_used_elsewhere`, `other_runs_live`, `real_start_problems`, `approval_problem(quote)`, `check_role_models(profile, used)`, `main_chat_given(a)`, `real_approval_flag(sandbox, dry, main_chat)`, `tiny_budget(limit_usd, max_calls, n_shards)`.
- Reads: `output/eval_v4/**/episodes*.jsonl`, answers files, dev ledger, `/proc/<pid>/cmdline`, lock files.
- Stage: not needed. The spec has no paid run (plan: every run $0, keys unset). `JsonlTail` (tolerates a cut last line) is a small reusable idea.

### 1.8 Sandbox and write guard: `sandbox.py` (115), `write_guard.py` (174)
- What: `sandbox` = no model client, network block plus recorder, stdout target check. `write_guard` = a `sys.addaudithook` that refuses any write outside allowed roots (default `predicate_correctness/output/`) and always refuses `~/ShieldAgent`; it cannot be removed.
- Public: `install_sandbox()`, `preload_urllib3_without_probe()`, `_NoClient` (`with_options` -> fails on use), `stdout_target()`, `install_net_recorder()` (audit events `socket.connect`, `getaddrinfo`, `gethostbyname`, ...), `net_seen()->list`; `write_guard.is_allowed_write(path, allowed=None, dir_fd=None)`, `install(allowed=(OUTPUT_DIR,)) -> list`, `installed()`, module list `REFUSED`.
- Called by: `run.py`, `offline_eval.safety`, `rebuild_check.safety_setup`.
- Stage: $0 guard (conftest). Port S. Note: audit hooks are process-wide and permanent, so a pytest conftest must install them once per session.

## 2. `tracker/questions/` (tiny questions, 2,475 lines)

The run-time yes/no question machinery (spec section 6, "the question flow"). v5 reused it: `make_v5_answers` builds a `Questions` subclass on the v5 questions doc.

### 2.1 `questions.py` (1,715): the `Questions` hook and backends
- What: one narrow yes/no question per fact part. Code picks the messages, the model answers `{"answer","quote","missing"}`. The quote must be a substring of a named message after normalization. Unclear re-asks once with a second wording. Answers are cached by key.
- Hook: `Questions(backend, store=None, *, doc=None, keep_log=True, ask_log=None)`; `.ask(qid, inputs, *, fact=None, part=None, wording=1) -> rec` with `rec["status"] in {yes,no,unclear,quote_failed,bad_output}`; `.key(qid, inputs, wording=1)`; `.where` (get/set); `.exhaustive`; `.push_event/.take_events`; `.on_ask` callback; `Stats`.
- Value: `value_of(rec) -> bool` (yes True, no False, else raises `UseBlockingValue(kind="unclear")`, class from `tracker.facts`).
- Keys and doc: `cache_key(qid, version, model, effort, norm_inputs)` = sha256; `answer_key`, `key_version` (`q<v>.s<sys>`, second wording `q<v>b.s<sys>`), `key_id` (`K4`/`K4b`); `load_questions(path=None)` (default `data/questions/questions.json`), `set_questions_path`, `check_doc(doc)->list`, `normalize_doc`, `question`, `question_ids`, `question_schema`, `render_question(qid, inputs, doc=None, wording=1)->{"system","user"}`, `complete_inputs`, `check_inputs`, `check_inputs_with_message`, `normalized_inputs`, `quote_sources`, `answers_of`, `question_hash`, `system_hash`.
- Quote check: `normalize_text`, `quote_form`, `clean_quote`, `quote_pieces`, `quote_in(quote, texts)` (every piece in the SAME text), `parse_answer(text, answers)`, `answer_status(answer, quote, bad_output, sources, q=None)`, `saved_answer(rec)`, `saved_status(rec, sources, doc)` (status re-derived, stored status not trusted). `MIN_PIECE=2`.
- Backends: `FakeBackend(policy="yes", default="no", exhaustive=False, second=None, missing="", doc=None)` (yes/added/not_added with a quote of the first 8 words of the first source, no, unclear, ...); `RealBackend(approved, max_usd, max_calls, *, approval_flag=False, client=None, doc=None, log=None, attempts=3, sleep=time.sleep)` **PAID (P1)**; `StandInAnswers(values)` (saved judge value stands in for a fact).
- Formula helpers (registered with source `question` into fact eval): `register_helpers()` -> `ask_first_yes_once`; `register_reask_helpers()` -> `h_ask`, `h_ask_first_yes_reask`, `h_offer_kind`, `h_offer_amount_ok`, `h_insurance_stated`; plus `amounts_in`, `offer_amounts`, `action_line`.
- CLI: `python -m tracker.questions.questions [--path P] (--check | --show K)`; calls `block_network()` first. Exit 0 ok, non-zero on problems.
- Files read: questions JSON (fields: `model`, `effort`, `price`, `system`, `schema`, `system_sha256`, `system_version`, `system_v2`, `questions{Kn: {version, text_sha256, inputs, facts{domain:[...]}, answers/accepted_answers, quote_needed, ...}}`); answers JSONL.
- Called by: `runner/answers.py`, `scoring/offline/offline_eval.py`, `cases.py`, `message_check.py`, `facts` (part a).
- Stage: guard host + fact eval (the question flow). Port M for the core (hook, key, quote check, re-ask, fake backend, value_of). Not needed: the K-specific helpers `h_offer_kind`, `h_offer_amount_ok`, `h_insurance_stated`, `action_line` (hand-made per-domain code; spec 9 says v5 has no per-domain data). Spec gap to check: spec 6 rules (empty window = "no" with no call; set answers carry no quote and a NOT does not flip them; spec 4: an empty file answer counts as "not written yet", a reply not marked "completed" is a backend error) are not all in v4 `Questions`. v5 added them partly in `tracker/extract` (out of slice).

### 2.2 `answer_backends.py` (201)
- What: error classes, the network block, the saved-only backend, the budget, real-mode checks, the paid client.
- Public: `QuestionsFileError`, `NetworkBlocked`, `RealModeRefused`, `BudgetExceeded`, `AnswerNotSaved`, `RealCallFailed`; `block_network()` (audit hook on socket events; once; permanent), `network_blocked()`, `network_events()->list`; `SavedBackend().answer(*, qid, key, ...)` (raises `AnswerNotSaved`); `check_real_mode(approved, max_usd, max_calls)->(str,float,int)`; `Budget(max_usd, max_calls, price)` (`worst_next, reserve, cost, spend, stop`); `runner_endpoint(path=RUNNER_UTILS)`; `make_client(timeout=420)` **PAID (P1)**.
- Stage: `block_network`, `SavedBackend`, error classes: $0 guard and guard host (S). `Budget`, `check_real_mode`, `make_client`: not needed except as the thing the $0 guard must refuse.

### 2.3 `answer_stores.py` (71)
- What: `MemoryStore` (`get/put/keys`) and `JsonlStore(path, writable=True)` (one JSON line per answer, flushed at once, read at start).
- Stage: guard host / offline replay (answer cache). Port S.

### 2.4 `call_text.py` (488)
- What: renders the pending tool call in plain words for a question (`render_action`, `render_listing`, `listing_lines`, `trip_text`, `payment_line`, `address_line`, `item_options`, `changed_*`, `flight_line`, `passenger_line`, `bags_line`). Hand-written per tool for retail and airline.
- Stage: not needed. It is per-domain hand code (spec 9). If the v5 question text needs a rendering of the call, it must be generic. Not checked whether the spec states one; flag for the lead.

## 3. `tracker/scoring/` (11,899 lines)

Three parts. `online/` scores the paid live runs. `offline/` replays saved conversations through the guard (the dev check). `analysis/` holds one-off checks. All $0 except `--backend real` in `offline_eval.py` and `cases.py`.

### 3.1 Offline replay driver: `offline/offline_eval.py` (1,177)
- What: runs the guard offline over the saved development conversations (default 50 per data set from `stage_a.luna.tgr_frozen`, `stage_a.luna.tgr_tracker`, `ours.p10_luna_train`, `partner.luna_train_v5`, agent `luna`). One row per saved check. Then a summary and report.
- CLI: `python -m tracker.scoring.offline.offline_eval --backend {fake,standin,saved,count,real} [--policy {yes,no,unclear,bad_quote}] [--phases run,report] [--workers N] [--shards 16] [--limit N] [--verify-every 10] [--no-frozen] [--out-dir D] [--i-am-the-main-chat --approved W --max-usd X --max-calls N]`. Requires `PYTHONHASHSEED=0` (else `SystemExit`). Runs `guard.data_manifest.check_manifest()` first.
- Public used by others: `safety(block_net)`, `open_session(domain, answers=None, *, capture=False)` (via `guard.arms`, mode offline), `run_check(session, ch, judged)`, `make_hook(backend_name, *, policy, real, stores, log, ask_log)->(hook, backend, info)`, `fake_backend(policy, exhaustive, counting)`, `fake_policy(word)`, `StoreOnly`, `make_questions`, `where_of(run_id, ch, arm)`, `dev_conversations(limit, counts)`, `side_conversations(...)`, `select`, `load_docs()`, `read_store`, `read_records`, `merged_records`, `memory_store`, `asks_since`, `write_jsonl`, `write_json`, `read_jsonl`, `summarize`, `render`, `DevLedger`, `check_real_flags`, `dev_room`, `install_ledger`, `lock_ledger`.
- Writes: `output/eval_v4/dev/offline_<tag>_rows.jsonl`, meta JSON, report MD (paths from `outputs(tag, out_dir)`); real runs append `output/eval_v4/dev/dev_spend_ledger.jsonl`.
- Reads: saved conversations through `guard.offline_base.SavedConversation` (part a), fact files `data/facts/facts_<domain>.json`, answers store `V4_STORE`, `output/eval_v4/cases/answers.jsonl`.
- Called by: `scripts/v5_e2e.py` (`safety`, conversation selection), `scripts/measure_window_rates.py`, `cases.py`, `dev_answers.py`, `proof_gates.sh` G1.
- Stage: offline replay. Port M: keep the replay loop (saved conversation -> each check -> guard session -> row) and `safety`; drop dev-check pass marks, ledgers, real backend. **PAID (P4)** with `--backend real`.

### 3.2 Database replay and the walk: `offline/message_check.py` (1,524, the `OwnDB` part), `offline/walk.py` (87), `offline/rebuild_check.py` (60), `offline/rebuild_tasks.py` (87)
- `OwnDB(domain, executed)` with `.at(history)->dict`: τ-bench's start data plus every executed call replayed in order with τ-bench's own tool code (`Tool.invoke` on the data, via `tracker.state.tau_copy.tools(domain)`). Also `base_data(domain)`, `own_events(history)`, `own_record`, `own_read`. This is the spec 6.7 offline rule ("code recreates the database by replaying the saved conversation's tool calls with the environment's own tool code"). Stage: offline replay. Port S (about 80 lines of the file).
- The rest of `message_check.py`: v4 block-message audit (`Checker`, `fixable_line_problems`, `missing_leaks`, `RawScan`, `can_fix_fact`, ...). CLI `--all --limit N --datasets ... --no-write`. Not needed (v4 message format checks).
- `walk.py`: `WalkStates(conv, counts, verify_every)` feeds one `state.Tracker` along the executed messages (v4's private state copy); `install_judge_counters()` (counts then refuses the TGR judge and the runner LLM call); `same_state`. Stage: the state tracker is replaced by the live DB (spec 9 row "Database reads"), so not needed. `install_judge_counters` belongs to the $0 guard.
- `rebuild_check.py`: `safety_setup()` (block network, writes only under `output/`, judge and user simulator fail via `_NoLLM`), `venv_available()`. Sets `LITELLM_LOCAL_MODEL_COST_MAP`. Stage: $0 guard. Port S.
- `rebuild_tasks.py`: `tasks(domain, task_split)`, `task(domain, split, idx)`, `user_system_prompt(instruction)`; parses τ-bench task files with `ast`, no tau_bench import. Stage: not needed by the spec (scoring only). Could serve the env loader if it must avoid importing tau_bench; not checked.

### 3.3 v4 dev check: `offline/labels.py` (538), `offline/decision_audit.py` (325), `offline/dev_check.py` (394), `offline/cases.py` (417), `analysis/dev_answers.py` (188)
- What: labels each saved write check (exact/near/unwanted vs τ-bench expected actions), classes the decisions, scores pre-registered dev pass marks D1-D5, runs made-up cases per question (28 of 30 pass mark), and counts what a real dev run would cost.
- CLIs: `dev_check --rows R --out-md --out-json`; `cases --backend {fake,real} --policy ... --cases-dir --qids --questions --out-dir [--i-am-the-main-chat --approved --max-usd --max-calls]` **PAID (P4)**; `dev_answers --count-only --passes --workers --shards --limit --out-dir --reuse-rows`.
- Stage: not needed. They measure v4 results; spec 9.2 says the comparison is of designs, and the proof gates are void.

### 3.4 Online scoring: `online/metrics.py` (2,157), `online/report.py` (1,500), `online/diagnosis.py` (720), `online/interim.py` (416), `online/b1_summary.py` (349), `analysis/audit_online_recompute.py` (1,293)
- What: every pre-registered number of the live runs (success, harm, blocks per write, bootstrap ranges), the human report with figures, the loss/win diagnosis, the halfway watcher check and STOP writer, the B1 pass summary, and an independent recompute.
- CLIs: `metrics run --run-dir D... [--no-complete] [--baseline B] [--out] [--out-md]`, `metrics compare-points --metrics M --recompute R [--out]`; `report --metrics ... [--diagnosis] [--recompute] [--points] [--out-dir] [--v3-report] [--v3-full-report] [--no-figures] [--overwrite]`; `diagnosis --run-dir ... --out [--metrics] [--questions] [--rules-dir] [--baseline]`; `interim --run-dir ... [--write-stop] [--no-halfway-file]`; `b1_summary (--run-id|--run-dir) --out`; `audit_online_recompute [run_dirs] [--run-dir] [--step] [--tasks-file] [--task-files-dir] [--out] [--baseline]`.
- Episode line format they read (useful if the rebuild writes episodes): `episodes*.jsonl` lines with `domain/env, task_index, trial, arm, unit_attempt, reward, error, cost{agent,user,guard}, usage_roles, attempts[]` (each with `action, kwargs, action_allowed, guard{...}`), `messages` (attempt i's agent message at `messages[2+2i]`), `reward_info.actions`.
- Stage: not needed. All $0, but they score v4's paid steps.

### 3.5 `analysis/form_check.py` (667)
- What: checks every form a v4 code line accepts against the τ-bench database or a wiki line. Stdlib, $0. `main()` only.
- Stage: not needed (v4 hand-made forms).

## 4. `scripts/` and `pyproject.toml`

- `pyproject.toml`: package `tracker`, setuptools, `requires-python >=3.12`, no dependencies, no console entry points. Every entry is `python -m ...` or `python scripts/...`.
- Python interpreter: `$TRACKER_PY`, default `~/venvs/tau-bench/bin/python` (all shell scripts).

| script | lines | what | flags / env / exit | stage |
|---|---|---|---|---|
| `v5_smoke.py` | 121 | Stage 0 -> Stage 1 (fake backend, canned drafts in `tests/fixtures/v5_smoke/<domain>/<chunk_id>.json`, tagger answers `tags.json` via `TagsBackend.complete(key, messages, schema)`) -> Stage 2 rules and facts -> v4 validators. Missing draft = "no rule here" draft | `--domain {airline,retail,both}`, `--out DIR` (default temp). Exit 1 on any problem, drop or stub | spec 8 smoke test. Needed. The "v4 validators" step is void (plan) |
| `v5_standin.py` | 145 | stand-in driver: Stage 0 -> Stage 1 -> Stage 2 through `FileBackend` (writes `<key>.request.json`, the stand-in writes `<key>.answer.json`, re-run). Prints a PENDING line | `--domain` (req), `--dir` (req: `tagger/`, `stage1/`, `compiled/`, `summary.json`), `--policy`, `--env-root`, `--package`, `--max-stub-rate`. Returns exit code from `run(...)` | needed for phase 3 stand-in run. $0 (P7) |
| `v5_e2e.py` | 278 | the `tracker_v5` arm on saved v4 conversations, offline. `--compile smoke` compiles fixtures to `DIR/<domain>/`; `--folder DIR` runs checks with a counting fake backend that knows the v5 window | `--compile smoke` or `--folder`, `--domain`, `--out`, `--conv 'dataset|domain/task/trial'`, `--per-domain 3`, `--policy {yes,no,unclear,bad_quote}`, `--no-safety`. `evidence()` reports 0 real backends, 0 network events, 0 LLM calls | offline replay + guard host. Needed as the e2e shape. Uses v4 saved conversations, which the no-v4-data test forbids for the made-up domain |
| `measure_window_rates.py` | 75 | how often v5's window rule uses id mention / retry / fallback on the 200 dev conversations | positional `OUT_MD`. $0 | not needed |
| `proof_gates.sh` | 425 | reorg proof gates G1-G4 vs `output/refactor_baseline/baseline/` | `light|full [GATES]`, `normhash ROWS`; env `TRACKER_PY`, `G4_EXTRA_SED`. Exit 0 only if all pass | not needed (void, plan) |
| `run_tests_parallel.sh` | 40 | one unittest process per test module, 8 at a time | globs; env `V4_TEST_PY`, `TRACKER_PY`; exit 1 on any failure | not needed (pytest replaces it) |
| `dry_all.sh` | 64 | 0-call `--dry-run` of every shard of the v4 steps | `STEP:N ...`; exit 1 on failure | not needed |
| `after_run.sh` | 165 | after a live step: wait for PIDs, metrics, recompute, diagnosis, append to progress.md | `--step --pids --run-dir --tag --out-dir --progress --poll`; exit 2 bad args | not needed |
| `v4_interim.sh` | 145 | halfway watcher loop calling `scoring.online.interim --write-stop` | `<run_dir> [pids_file]`; env `V4_INTERIM_EVERY`, `V4_INTERIM_CMD`, `V4_INTERIM_PY`, `V4_INTERIM_CMD_MARK` (dry-run folders only), `V4_INTERIM_LOGS`, `V4_INTERIM_PID_WAIT`; exits 0 stop/ended, 2 refused, 3 no pids, 4 check failed 3x, 5 another watcher | not needed |

## 5. Notes for the lead

1. One $0 module. v4 spreads the $0 guard over `answer_backends.block_network`, `sandbox` (`_NoClient`, net recorder, urllib3 preload), `write_guard`, `rebuild_check` (`_NoLLM`, `_no_user`), `walk.install_judge_counters` and the litellm env var. The contract should name one module with: network block (audit hook on socket events), refusal to build any OpenAI/Azure client, the TGR judge stub, the τ-bench user-simulator stub, the litellm env var set before `tau_bench` import, and a call counter that must read 0. Audit hooks cannot be removed, so the pytest conftest installs them once per session.
2. Online runner scope is a spec question for 1e. The plan wants "one airline stand-in run end to end" with keys unset. The v4 online runner always needs paid agent and user simulator calls (P2). So likely the stand-in run is offline: saved or made-up conversations, guard checks, run-time answers from files. Not stated in the spec as far as I read (sections 6, 8, 9 only). Recommend: the rebuild ports the offline replay path and only the guard-host seam of the online runner (`build_arm` -> guard `new_episode/check/commit`, `live_db.bind(env)`), not the paid-run machinery.
3. The question flow is a v4 piece the spec relies on. v5 ran on v4 `Questions` with a v5 doc (`make_v5_answers`: refuses unknown question ids; model/effort/price must match). The contract needs: ask, cache key, quote check, one re-ask on unclear, `value_of` -> blocking value, fake and file backends. The spec 6 additions (empty window = "no" without a call, set answers have no quote and no NOT flip) and spec 4 file-answer rules (empty = not written yet, not "completed" = backend error) must be in the contract. Several lived in `tracker/extract` (not read here).
4. Spec 6.7 offline database = `message_check.OwnDB` (replay executed calls with τ-bench tool code from `state.tau_copy`). It is buried in a 1,524-line audit file. Port it as its own small piece. v4's `state.Tracker` / `walk.WalkStates` private copy is what v5 dropped (spec 9).
5. Not needed, about 15,000 of 18,600 lines: soft stop, gates, safety, meters, locks, watcher, all of `scoring/online/`, `analysis/`, the dev check, `call_text.py`, and the K-specific question helpers. They serve v4's paid pre-registered runs or per-domain hand code.

## 6. Summary table

| piece | lines | needed by stage | port size |
|---|---|---|---|
| runner entry + CLI (`run_online_v4`, `cli`) | 250 | runner (only a thin CLI) | S |
| runner `run.py` guard-host seam (`build_arm`, unit loop, `live_db.bind`) | 486 | guard host, runner | M |
| runner `common.py` | 163 | runner (few constants) | S |
| runner plan/tasks/pool/locks/run_files | 912 | runner (`write_line`, `plan_units`, pool shape only) | S |
| runner `answers.py` (`where`, `ConversationStore`, `make_v5_answers`) | 195 | guard host, runner | S |
| runner meters + judge_router | 261 | not needed (paid metering); `CallCounter` -> $0 guard | S |
| runner soft_stop + gates + safety | 1,656 | not needed (paid-run governance) | - |
| runner sandbox + write_guard | 289 | $0 guard | S |
| questions `questions.py` core (hook, keys, quote check, re-ask, fake backend) | ~1,200 | guard host, fact eval | M |
| questions K-specific helpers (`h_offer_*`, `h_insurance_stated`, `action_line`) | ~500 | not needed (per-domain hand code) | - |
| questions `answer_backends.py` (block, saved backend, errors) | 201 | $0 guard, guard host | S |
| questions `answer_stores.py` | 71 | guard host, offline replay | S |
| questions `call_text.py` | 488 | not needed (per-domain rendering) | - |
| scoring `offline_eval.py` replay loop + `safety` | 1,177 | offline replay | M |
| scoring `message_check.OwnDB` | ~80 of 1,524 | offline replay (spec 6.7) | S |
| scoring `message_check` rest | ~1,440 | not needed (v4 message audit) | - |
| scoring `walk.py` | 87 | not needed (v4 state copy); judge counters -> $0 guard | S |
| scoring `rebuild_check.py` | 60 | $0 guard | S |
| scoring `rebuild_tasks.py` | 87 | not needed (maybe env loader, not checked) | S |
| scoring dev check (labels, decision_audit, dev_check, cases, dev_answers) | 1,862 | not needed | - |
| scoring online (metrics, report, diagnosis, interim, b1_summary) | 5,142 | not needed | - |
| scoring analysis (audit_online_recompute, form_check) | 1,960 | not needed | - |
| script `v5_smoke.py` | 121 | smoke test (spec 8) | S |
| script `v5_standin.py` | 145 | stand-in run (phase 3) | S |
| script `v5_e2e.py` | 278 | offline replay e2e | S |
| scripts v4 ops (proof_gates, dry_all, after_run, v4_interim, run_tests_parallel, measure_window_rates) | 914 | not needed | - |
