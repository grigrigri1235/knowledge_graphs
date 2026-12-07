# D. Scoring area (v3/scoring + v4/scoring): reorg findings

Read-only survey. Paths relative to `predicate_correctness/`. "live" = reached from a v4 entry point (CLI, runner, test).
Symbol closure for v3 was computed by AST (top-level names + `alias.attr` cross-module refs, seeded from every v3 symbol v4 code or tests touch).
Lazy `from x import y` inside functions was followed. Line counts are physical lines.

## 0. Headline

- v4 scoring is not "v3 copied": the ONLY v3 scoring modules v4 imports are `v3_p12_offline`, `v3_labels`, `v3_audit`, `v3_p9_run`, `v3_offline_eval` (and through them `v3_p8_dryrun`), all inside the OFFLINE dev check (`v4_offline_eval`, `v4_dev_check`, tests). The ONLINE side (`v4_online_metrics` ...) imports no v3 scoring; only `v3.state_tracker.tool_check`.
- Live v3 scoring code is about 900 of 11,400 lines (details in 1.1). p6, p7, online_metrics, online_interim are 100 % dead; labels is ~53 % live (392/738), the others 3-20 %.
- The live v3 part is: dev-conversation selector + hold-out firewall (labels), per-check write labels (tau-bench expected actions), decision-audit tables (`Ana`, `sec_audit`, `sec_classes`), the `WalkStates` state feeder, judge/LLM call counters, `two_keys`, store reader.
- Core for paper runs = online side (metrics, interim, diagnosis, report, b1_summary, after_run.sh, interim.sh) + the independent recompute in tests. Offline side (offline_eval, dev_check, dev_answers, cases, message_check) is the pre-registered dev gate. `form_check` and `freeze` are one-off.

## 1. Inventory

### 1.1 v3/scoring (all go away as a folder; live part merges into v4 modules)

| file | lines | purpose | live? (who uses what) | target |
|---|---|---|---|---|
| `__init__.py` | 7 | docstring | no | delete |
| `v3_audit.py` | 1980 | p4 decision audit: classes, tables, variants, figures | live 22 of 104 symbols (~90 lines): `part_of`, `_rule_ids`, `load_tables`, `index_table`, `decision_class`, `match_expected`, `main_id`, `canon`, `_norm`, `rel`, `sha256_file`, consts `INDEX LABELS TABLE FIG_DIR STAGE_B HOLDOUT_FORK_MARK DOMAINS MAIN_ID_KEYS CLASSES`. Used by v4_offline_eval (`part_of`, `_rule_ids`, `load_tables`) and transitively by labels/offline_eval | `decision_audit.py` (CLASSES, decision_class, match_expected, load_tables, part_of, rule_ids) |
| `v3_labels.py` | 738 | p5 write labels from tau-bench expected actions + hold-out firewall | live 41 of 62 (~390 lines). Direct: `HoldOutData`, `is_holdout_ckey`, `load_index`, `load_tool_labels`, `conversation_labels`, `task_key`, `world_values`. Transitive: `write_label`, `classify`, `divergence_roles`, `forbidden_by_database`, `world_value`, `match_kind`, `ran_flags`, `executed_calls`, `task_actions` (-> `base.fork.rebuild_tasks`), ... Dead: `build_labels`, bootstrap helpers, `p11_7_misses`, text/const tables | `labels.py` (merged with the hold-out guard) |
| `v3_offline_eval.py` | 2145 | p11 offline analysis (rows, variants, figures, gates, report) | live 17 of 110 (~210 lines): `Ana` (78), `sec_audit` (39), `sec_classes` (51), `bucket`, `_groups`, `_inc`, `_plain`, `_vals`, `_setters`, `_short`, `BUCKETS`, `BUCKET_SHORT`, `FIG_DIR`, `install_counters` (3 lines, calls p9). `P4_MATCH` is read by `bucket`; `P4_JSON` (`output/eval_v3/p4_audit.json`) is opened inside `sec_audit` (line 958) for a `_p4_check` that v4 pops and discards, so the merged module can drop that read | `decision_audit.py` |
| `v3_p12_offline.py` | 1384 | p12 tiny-question dev/hold-out run | live 13 of 68 (~110 lines): `DEV_SETS`, `DEV_LIMIT`, `AGENT`, `select_conversations("dev")`, `read_store`, `two_keys`, `_exists`, `rel`; holdout lock (`HoldoutLocked`, `require_unlocked`, `HOLDOUT_SETS`) is only reached by the holdout branch of `select_conversations` (v4 never takes it) | `offline_eval.py` (selection, DEV_SETS); `two_keys` -> `dev_check.py`; `read_store` -> `dev_stores.py` |
| `v3_p9_run.py` | 805 | p9 guard run + tests | live 4 of 36 (~60 lines): `WalkStates` (39), `same_state`, `COUNT`, `install_judge_counters` | `walk.py` (or the guard session, see 3.3) |
| `v3_p8_dryrun.py` | 980 | p8 dry run (budgets, cost) | live 5 of 55 (~25 lines): `side_conversations` (19), `STRONG_DATASETS`, `PAID_DATASETS`, `HOLDOUT_DATASETS`, `HOLDOUT_REAL_DATASETS` (reached through `select_conversations`) | `offline_eval.py` (`dev_conversations`) |
| `v3_p6_agreement.py` | 1022 | p6 tool-check agreement | dead (0 syms). Only imported lazily from dead v3 functions. Its `code_helpers` import "registers helper names", but nothing on the v4 path imports it | delete |
| `v3_p7_structure.py` | 969 | p7 structure tests | dead (0 syms) | delete |
| `v3_online_metrics.py` | 1201 | v3 live-run metrics | dead (v4 metrics is a copy; text refs only) | delete |
| `v3_online_interim.py` | 160 | v3 halfway check | dead (only v3 scripts `b3_interim.sh`, `b3/tools/identity_check.sh`) | delete |

Total live v3 scoring about 900 lines. `v3.state_tracker` deps pulled by it: `tool_check` (A, L, online_metrics, recompute), `facts_format_v3` (`F.combine_value/parse_combine/load_facts/combine_ids` in L and `two_keys`), lazy `base.fork.{offline_v3, rebuild_tasks, rebuild_check, points_tgr}`, `base.guard.write_guard`. Another area owns these.

### 1.2 v4/scoring

Class: CORE = needed to produce/score paper runs; GATE = pre-registered dev gate, rerunnable regression; ONE-OFF = analysis/provenance.

| file | lines | purpose | class | target (suffix dropped) |
|---|---|---|---|---|
| `__init__.py` | 7 | docstring (still says this folder may load gold code: it does not) | - | keep, fix text |
| `v4_online_metrics.py` | 2107 | every pre-registered number from live episode lines (loading, pooling with v3 baseline run, bootstrap, harm, blocks/write, cost, claims, JSON+md). stdlib. `run`, `compare-points` CLI. Imports only `v3.state_tracker.tool_check` | CORE | `online_metrics.py` (see 3.1 for the split option) |
| `v4_online_interim.py` | 419 | halfway harm check, stop rules, `halfway.json`, `--write-stop`. Imported by runner (`INTERIM_MODULE`), by `v4_interim.sh` | CORE | `online_interim.py` |
| `v4_interim.sh` | 145 | watcher loop (300 s) calling the interim module | CORE | `online_interim_watch.sh` |
| `v4_after_run.sh` | 178 | after-run chain: wait pids, freeze check, metrics, recompute, compare-points, diagnosis, progress.md append | CORE | `after_run.sh`; drop freeze block (lines ~121-131) |
| `v4_diagnosis.py` | 723 | loss/win/harm classes, self-checks (guide 11/12). Reads frozen rule sets `from_shieldagent/rules`, `questions_v4.json` | CORE | `diagnosis.py` |
| `v4_report.py` | 1501 | numbers report (`tracker_v4_report.md`, `v4_paired.png`), spend, TEST guard, prints code sha256 table | CORE | `report.py`; delete sha table (line ~1402) |
| `v4_b1_summary.py` | 342 | B1 pass check (section 13), imported lazily by the runner B1 gate (`summarize(run_dir)["check"]`) | CORE | `b1_summary.py` |
| `v4_offline_eval.py` | 1289 | offline dev run: guard (standin/fake/count/saved/real backends) on the 200 dev conversations, dev spend ledger, stores, rows/meta/summary/report | GATE (also the determinism-critical entry) | `offline_eval.py`, split (3.2) |
| `v4_dev_check.py` | 349 | pass marks D1-D5 on rows | GATE | `dev_check.py` |
| `v4_dev_answers.py` | 192 | count/price the tiny calls of a real dev run (fake passes) | ONE-OFF (pre-run costing; reuse = `offline_eval --backend count`) | keep as `dev_answers.py` or fold into offline_eval CLI |
| `v4_cases.py` | 429 | made-up case sets through each tiny question (28/30 rule) | GATE (rerun if questions change) | `cases.py` |
| `v4_message_check.py` | 1564 | P10 block-message audit (own DB, raw leak scan, regex line parser, pass marks P10.1-10); also exports `fixable_line_problems` (D5) | GATE + ONE-OFF mix | split: `message_lines.py` (regexes, `fixable_line_problems`, `missing_leaks`, ~450 lines, needed by offline_eval/tests) + `message_check.py` (OwnDB, RawScan, Checker, run, render) |
| `v4_form_check.py` | 666 | DB-only form census; stdlib; reads `~/opt/tau-bench-59a200c/...` only | ONE-OFF (test `test_v4_form_check` guards purity) | `analysis/form_check.py` or keep flat |
| `v4_freeze.py` | 256 | sha256 manifest write/check | DELETE (decision: no code-hash checks) | delete, with `test_v4_freeze.py`. `output/eval_v4/v4_freeze.json` (+ `.superseded_*`, `freeze_list.txt`) sit under output/: leave as old result files (open decision 12) |

Who imports what inside v4 scoring: `b1_summary`, `diagnosis`, `report`, `online_interim` -> `online_metrics`; `report` -> `diagnosis`; `dev_check`, `dev_answers`, `cases` -> `offline_eval` (cases/dev_answers use it as a utility bag: `say rel write_json read_jsonl outputs DevLedger install_ledger check_real_flags hard_stops UNCLEAR_STATUSES _Q _QV ...`); `offline_eval` -> `message_check` (lazy, `fixable_line_problems`); `message_check` imports no other scoring module.

## 2. Moves/merges (old -> new)

Names assume the flat `scoring/` package under the merged v4 package; "online/" and "offline/" subpackages are an option (open decision 4).

1. `v3_labels.py` live 41 syms + `v3_audit.py:{HOLDOUT_FORK_MARK,STAGE_B,INDEX,LABELS,canon,main_id,MAIN_ID_KEYS,match_expected}` -> `labels.py`. Includes the hold-out firewall (`HoldOutData`, `is_holdout_ckey`, `HOLDOUT_DATASETS`, `HOLDOUT_FORK_MARK`). One module owns "what is dev vs hold-out". Reason: label code and firewall are the same concern; v4_dev_check and v4_offline_eval both guard with it.
2. `v3_audit.py:{CLASSES,decision_class,load_tables,index_table,part_of,_rule_ids}` + `v3_offline_eval.py:{Ana,sec_audit,sec_classes,bucket,_groups,_inc,_plain,BUCKETS,BUCKET_SHORT,P4_MATCH,_vals,_setters,_short}` -> `decision_audit.py` (~330 lines). Copy verbatim: it only feeds the md/summary, but it reads row keys `r["v3"]`, `r["fz"]`, `r["v2"]`, `r["saved"]` (see hazard H1). Drop the `FIG_DIR` constant and `figures`.
3. `v3_p9_run.py:{WalkStates,same_state}` -> `walk.py` (or merge into guard session, 3.3). `v4_message_check.Walk` is a near-duplicate of `WalkStates` (no verify, no counters): one class with `verify_every=0` replaces both. `COUNT` + `install_judge_counters` (+ `v4_message_check.install_safety`, `v4_offline_eval.safety_v4`, `E.install_counters`) -> one `offline_safety.py` / part of env module: three copies of "refuse LLM/network, count judge calls, write guard" today.
4. `v3_p12_offline.py:{DEV_SETS,DEV_LIMIT,AGENT,select_conversations(dev only),rel}` + `v3_p8_dryrun.py:{side_conversations,STRONG_DATASETS}` -> `offline_eval.py:dev_conversations()`. Drop `HOLDOUT_SETS`, `require_unlocked`, `HoldoutLocked`: keep only a constant tuple of hold-out dataset names in `labels.py`.
5. `v3_p12_offline.py:read_store` -> `dev_stores.py` (new, below). `two_keys` + `_exists` -> `dev_check.py:mark_two_keys` (needs `facts_format.combine_value/parse_combine/combine_ids`; the fact-helper area keeps those).
6. `v4_offline_eval.py` split (1289 lines):
   - `dev_ledger.py`: `DevLedger`, `lock_ledger`, `unlock_ledger`, `ledger_locked`, `dev_room`, `ledger_budget`, `install_ledger`, `check_real_flags`, `MAIN_CHAT_FLAG`, `DEV_LIMIT_USD/CALLS`, `PARTIAL_LINE_USD`, `hard_stops` (~200 lines; used by cases, dev_answers, tests).
   - `dev_stores.py`: `DevOnlyStore`, `StoredKeys`, `dev_stores`, `read_records`, `merged_records`, `memory_store`, `StoreOnlyV4`, `fake_backend`, `fake_policy` (~200).
   - `offline_eval.py`: `make_hook`, guard glue, `Ctx`, `conv_rows`, `worker_init`, shards/threads, `phase_run`, `summarize`, `render`, `main`.
   - Small utilities (`say`, `rel`, `utc`, `write_json`, `write_jsonl`, `read_jsonl`, `sha256_file`, `outputs`, `tag_of`) -> the env/paths module (deepening #3). Today 6 scoring files each define their own `say`/`sha256_file`/`rel` (`v4_offline_eval`, `v4_message_check`, `v4_report`, v3 ones).
7. `v4_message_check.py` -> `message_lines.py` + `message_check.py` (see 1.2). `offline_eval.fix_check` then imports `message_lines` only: no import-time `base.fork.offline_v3` / runner path.
8. `v4_freeze.py` -> delete. Also delete: `v4_online_metrics`: nothing; `v4_report.py` sha table + `sha256_file`; `v4_offline_eval.OWN_FILES`, `v4_message_check.OWN_FILES` and `meta["sha256"]` + render lines (~1520); `v4_offline_eval.main` calls `check_manifest()` and `G3.check_frozen_v3()` (lines 1265-1276); `v4_message_check.main` `check_manifest()` (1531); `v4_after_run.sh` freeze block; runner `FREEZE_MODULE`; `tgr_tracker_v4.FREEZE_MODULE`; `test_v4_freeze.py`, `test_v4_v3_untouched.py`. KEEP `rows_sha256`/`keys_sha256` (data fingerprints in meta) and `task_file_sha256` baseline identity in online metrics (data, not code; decision 5).
9. `v4_online_metrics.py`: drop `V3T`/`tgr_tracker_v3` (see H2); rename `STEP_DEV` (dropped, name-only) away; `message_call`/`attempt_args` fallback paths stay.
10. Dead shims to delete while merging (all "agent coordination" leftovers): `_accepted(fn, want)` reflection (offline_eval 550-565) and its use in `make_questions_v4`, `build_guard_v4`; `getattr(G4, "register")`, `getattr(G4, "load_checked_facts_v4", None)` with JSON fallback, `getattr(_G4(), "FEEDBACK_MODULE", ...)`; `fix_check` `# agent A7` import dance; `MAIN, STANDIN, FROZEN = "v3", "v3sj", "fz"` (value kept, name changed, H1).
11. Runner/test touch points to update (other areas): `guard/run_online_v4.py` `INTERIM_MODULE`, `B1_SUMMARY_MODULE`, `FREEZE_MODULE` (strings), `WATCHER_SCRIPT`, `freeze_required_files()` lists scoring files; `tests/test_v4_run_online.py` L349 asserts `'MAIN_CHAT_FLAG = "--i-am-the-main-chat"'` is in the offline_eval source text (will live in `dev_ledger.py` now), L292, L590, L623; `test_v4_devcheck.py` imports `OE.*` (many ledger/store names) and `v3.scoring.v3_labels`; `test_v4_report.py`, `test_v4_metrics.py`, `test_v4_interim.py`, `test_v4_feedback.py` (imports `M.Checker`, `OwnDB`, `own_me`, `missing_leaks`, `fixable_line_problems`, `arg_strings`, `touched_records`, `user_texts`, `RAW_MAX_USERS` from message_check), `test_v4_cases_window.py`, `test_v4_form_check.py` (spec_from_file by path), `test_v4_no_gold_import.py`.

### Proposed layout (flat; option: group `online_*` and `offline`/`dev` into subpackages)

```
scoring/
  online_metrics.py      CORE   (optionally + records.py, stats.py, see 3.1)
  online_interim.py      CORE
  online_interim_watch.sh CORE
  after_run.sh           CORE
  diagnosis.py           CORE
  report.py              CORE
  b1_summary.py          CORE
  labels.py              firewall + write labels (hold-out guard)
  decision_audit.py      Ana/sec_audit/sec_classes (offline report tables)
  offline_eval.py        GATE: the dev run (uses guard session `open(mode=offline|capture)`)
  dev_ledger.py          spend ledger + real-mode flags
  dev_stores.py          answer stores, fake/count/saved backends
  walk.py                state feeder (or inside guard session)
  dev_check.py           GATE: D1-D5
  cases.py               GATE: made-up cases
  dev_answers.py         ONE-OFF costing (or `offline_eval --count-only`)
  message_lines.py       regexes, fixable_line_problems, missing_leaks
  message_check.py       GATE/ONE-OFF: P10 audit
  analysis/form_check.py ONE-OFF
tests/audit_online_recompute.py   (stays in tests, independent)
```

### Live/dead column for v4 files (who imports or runs it)

- `online_metrics`: imported by interim, diagnosis, report, b1_summary, tests (metrics, interim, report, recompute); CLI via `after_run.sh` (`run`, `compare-points`). Runner (`run_online_v4`) lists it in `freeze_required_files` only.
- `online_interim`: runner imports by string (`INTERIM_MODULE`), `v4_interim.sh` runs it, tests. `b1_summary`: runner B1 gate by string; `test_v4_report`, `test_v4_run_online`. `diagnosis`/`report`: `after_run.sh` (diagnosis), CLI by hand (report), `test_v4_report`; `diagnosis` also mentions `after_run`.
- `after_run.sh`: no code invokes it; started by hand (`nohup bash ...`) per docs (`code_change_map.md`, `preregistration_v4.md`) after a run starts; `test_v4_metrics` references it. `interim.sh`: started by the runner's printed command (watcher), by hand.
- `offline_eval`: CLI (dev check), imported by dev_check, dev_answers, cases, test_v4_devcheck, test_v4_cases_window; `soft_stop_v4` mentions it. `dev_check`, `cases`: CLI + test_v4_devcheck. `dev_answers`: CLI by hand + test_v4_devcheck only. `message_check`: CLI by hand, `offline_eval.fix_check` (lazy), `test_v4_feedback`. `form_check`: CLI by hand + `test_v4_form_check` (spec_from_file); not imported by code. `freeze`: runner/guard by string, `after_run.sh`, `test_v4_freeze`.

## 3. Deepening notes

### 3.1 Episode-record reads (raw keys) and one reader module

Raw line keys read today, all via `.get("...")` on dicts, scattered over 5 scoring files + recompute:
- line: `step`, `env`|`domain`, `task_index`, `trial`, `arm`|`guard`, `task_split`, `task_group`, `partner_split`, `task_set`, `error`, `reward`, `cost`, `usage_roles{role:{calls,cost}}`, `calls`, `done`, `n_exec_steps`, `unit_attempt`, `conversation_id`, `messages[2+2i].tool_calls[0].function{name,arguments(json str)}`, `reward_info{actions[{name,kwargs}], info{r_outputs}}`, `direct_facts{facts_failure}`.
- attempt (`rec["attempts"][i]`): `action`, `kwargs` (known trap: mutable, hence `message_call`), `blocked`, `cap_override`, `feedback`, `observation`, `guard{action_allowed, feedback_text, usage{n_llm_calls,cache_hits}, tiny_questions{backend_calls}, v3{facts,questions{asked,asked_facts},state_errors,fact_errors,blocking_facts}, v4{escape,reasks,fast_path,ask_keys,unclear_allowed,missing,blocking_facts,where}}`.
- Run folder: `run.json` (`ident{tasks,max_steps,tasks_file_sha256}`, `baseline{run_dir,run_id,arms,task_file_sha256,missing_tasks}`, `step`, `run_id`), `episodes*.jsonl`, `dropped_groups*.jsonl`, `ledger/units_*.jsonl` (`end` time), tiny answer lines (`is_answers_file`), `halfway.json`, `STOP`, `pids.txt`, `<baseline>/<arm>/episodes*.jsonl`.
- Writer is the runner (`guard/run_online_v4.py`); no shared schema. Key `rec["v3"]` in guard records is read as `g.get("v3") or g.get("v4")` (`tracker_info`).
- Proposal: `scoring/records.py` with accessors (`arm_of`, `success_of`, `line_cost`, `attempts`, `message_call`, `attempt_args`, `tracker_info`, `v4_extra`, `expected_actions`, `conv_calls`, `conv_tiny`) imported by online_metrics, diagnosis, report, interim, b1_summary. These are currently inside `v4_online_metrics` (functions at lines 389-460, 904-1260). Pure move, no behaviour change.
- INDEPENDENCE: `tests/audit_v4_online_recompute.py` (1280 lines) deliberately re-implements loading, arms, bootstrap draw order, harm, blocks/write; its only repo import is `v3.state_tracker.tool_check` (pre-registered write-tool table: shared data, not logic). Do NOT make it import `scoring.records`/`online_metrics`. After dropping V3T it needs its own edit (`V3T`, `ARMS`, `OLD_ARMS`, `POINT_PAIRS` at lines 85-120). `test_v4_recompute.py` compares both outputs: keep as the regression. `after_run.sh` runs it as a script (`python -B tests/audit_...py`), so keep it runnable without package context. Also keep its interpreter stdlib-only.

### 3.2 Offline eval: what v4_offline_eval actually needs from the v3 chain

`Ctx.__init__`: `L.load_index()`, `L.load_tool_labels()` (data: `output/eval_v3/p1_check_index.jsonl`, `tool_labels.jsonl`, read-only). `conv_rows`: `L.is_holdout_ckey`, `L.conversation_labels(conv, index, tool_labels, call_of=O.call_of)`, `L.task_key`, `L.world_values`, `A.part_of`, `A._rule_ids`, `E._vals/_setters/_short`, `P9.WalkStates`, `O.decide(ch,"frozen",judged)` (frozen TGR arm). `summarize`: `E.Ana(rows, A.load_tables())` (data `output/eval_v3/rule_table_{airline,retail}.json`), `E.sec_audit`, `E.sec_classes`, `E.BUCKETS`. `select`: `P12.select_conversations("dev")`. `safety_v4`: `E.FIG_DIR`, `E.install_counters`, `P9.COUNT`.
After merge, offline_eval has no dependence on any v3 module; one-way: guard + labels + decision_audit + base.fork. `Ana`/`sec_*` affect only `*_summary.json` and `.md`, not the rows (rows are written before `summarize`). BUT the rows DO depend on the capture/message path: with `--backend standin`, every block row gets `main["fix"]` from `fix_check` (capture -> `FB.explain` -> `message_check.fixable_line_problems`), so the message_check split and the capture replacement are on the identical-rows path (H1b). Rows are deterministic from: saved conversations, labels, guard decisions, v4 stores.

### 3.3 Deepening #2 (guard session): where scoring builds/drives guards

| place | what it does | replaced by session |
|---|---|---|
| `offline_eval.build_guard_v4(domain, meaning, answers)` (606) | `G4.build(domain, **_accepted(G4.build, {meaning, messages="rule", lazy=True, require_freeze=False, answers}))`; `meaning` is `"tiny"` (hooks) or `"saved_judge"` | `open(domain, answers, mode=offline)`; `require_freeze` goes away with freeze; reflection `_accepted` goes away |
| `offline_eval.run_guard_v4(tgr, ch, judged, blocks, conv_cls, make_step_fn)` (622) | `tgr.set_given(judged)`; `make_step(history, msg, n_exec)`; `Conversation(trace=past)`; sets `conv.v4_blocks`; calls private `tgr._step(conv, step)`; copies back `v4_blocks`; `trace_len_before`; `O.result_of(rec, "tgr_tracker_v4")` | `session.check(ch.history, ch.msg, ch.n_exec, past, judged)`; session owns block memory (`conv.v4_blocks` is a per-conversation arm-local list kept in `conv_rows` `blocks={"main":[], "standin":[]}`) |
| `offline_eval.attach_capture(g)` / `take_capture(g)` / `fix_check` (644-690) | monkeypatches `g._feedback`, thread-local `g._v4cap`, reads `g._v3tls.data` / `g._message_data(step)` / `g.rule_table` / `g.rule_set` / `FB.explain` | `mode=capture` + `session.last_message_inputs` (violated, tool, args, results, state, view; also `text`, `message`) |
| `message_check.capture_class()` + `run()` (458, 1143) | subclasses `G.TrackerTGRv4`, `_feedback` override stores `{violated, data, text, message=_v3tls.message}`, then `g.__class__ = Capture` (class swap on a built guard); `g.switches["messages"]` flipped between frozen/rule/simple per check; `g.captured`; `g.state_source = Walk(conv)` | same session `mode=capture`; need an explicit way to render the same check under messages=frozen|rule|simple (a session method `message_variants`) or keep `switches` public on the session |
| `message_check.build_guard(domain)` (451) | `G.build(domain, meaning="saved_judge", messages="rule", require_freeze=False)` | `open(domain, mode=capture)` |
| `message_check.run` -> `O.run_guard(g, history, msg, n_exec, past, judged)` (`base/fork/offline_v3.py:564`) | same as run_guard_v4 minus `conv.v4_blocks` (so message_check runs WITHOUT block memory; v4_offline_eval WITH it) | one `session.check`; behaviour difference at transfer-escape checks must be decided (H6) |
| `offline_eval.Ctx.guard()` | per-thread `{(arm, domain): guard}`; arm `main` (tiny, hook) / `standin` (saved_judge) | arm registry `{name: factory}` (offline: `main`, `standin`, `frozen`; today `frozen` goes via `O.decide(ch,"frozen")` in base) |
| `offline_eval.worker_init` | `_QV4()` import "registers helper names"; `G4.register()` try/except | `register_all()` explicit (deepening #1) |
| `offline_eval.conv_rows` | `gm.state_source = WalkStates(...)`, reset to None in `finally` | session `state_source` set by the session from the saved conversation |

All of them read `_v3tls`, `_message_data`, `_feedback`, `switches`, `state_source`, `rule_table`, `rule_set` of the guard (private names carrying "v3"). Session must expose the replacement for these; the `Capture` type disappears from scoring.
Also `offline_eval.make_hook` / `QuestionsV4` / `ChainStore` / `RealBackendV4` / `DevOnlyStore`: the answers side of `open(domain, answers)`: store + backend + ledger wiring is offline-eval infrastructure (`dev_stores.py`), keep out of the session.

### 3.4 Deepening #3 (env/paths) hits in scoring

- `PC_DIR = dirname(dirname(dirname(abspath(__file__))))` in: `v4_offline_eval`, `v4_dev_check`, `v4_dev_answers`, `v4_cases`, `v4_message_check`, `v4_online_metrics` (+ `M.PC_DIR` reused by diagnosis/report/b1/interim), `v4_report` (`REPO_DIR`), `v4_form_check`; `base.state_tracker.paths` (`OUTPUT_DIR`, `LOGS_DIR`, `DOMAINS`, `rule_set_path`) in offline_eval/message_check.
- `sys.path.insert` / `if __package__ in (None, "")` bootstrap in: `v4_b1_summary`, `v4_diagnosis`, `v4_online_interim`, `v4_report`, `v4_online_metrics` (line 229), `v4_cases`, `v4_dev_answers`, `v4_dev_check`, `v4_message_check`, `v4_offline_eval`, `v4_freeze` (importlib). `v4_form_check` is run by path (`python -B v4/scoring/v4_form_check.py`).
- Hard-coded interpreters: `v4_after_run.sh` (`PY=/home/azureuser/miniconda3/bin/python3`), `v4_interim.sh` (`DEF_PY`, `PC=/home/azureuser/code_projects/predicate_correctness`), and docstring commands. Two interpreter kinds are in use: miniconda stdlib python for online scoring (metrics, interim, diagnosis, report w/ matplotlib, b1_summary, recompute), `~/venvs/tau-bench/bin/python` for offline (needs tau_bench + runner copies: `method_tgr`, `repro_online`, `repro_runtime`, `repro_core`). Online scoring modules must stay stdlib-only.
- `output/...` literals: `eval_v4/dev`, `eval_v4/cases/answers.jsonl`, `eval_v4/questions_answers_v4.jsonl`, `eval_v3/questions_answers.jsonl`, `eval_v3/p1_check_index.jsonl`, `eval_v3/tool_labels.jsonl`, `eval_v3/rule_table_{dom}.json`, `eval_v4/message_check_v4.md`, `logs/v4_message_check_details.json`, `eval_v4/dev_check.{md,json}`, `eval_v3/B2/B2_20261023T155537Z_c842d895` and `eval_v3/B3/B3_20261023T190740Z_9bf882c0` (hard-coded baseline run ids in `BASELINE_PLAN`), `docs/reports/` (report default; `FIG_DIR` also `docs/reports/figures`), `docs/planning/tracker_v4/progress.md` (after_run, append-only). Data under `output/eval_v3` stays (old results stay as files) so these paths must stay valid data inputs even though the code folders are renamed.

## 4. Hazards

H1. Rows file identity. Row keys are `MAIN = "v3"`, `STANDIN = "v3sj"`, `fz`, `v2`; `Ana`, `two_keys` (`r.get("v3")`), `dev_check`, `decision_audit.sec_*`, tests (`OE.MAIN`) use them. Rename the Python constants but keep the string VALUES unless the user accepts a changed rows file (then `rows_sha256` of old vs new differ; "rows must stay identical" rule). Also `rows` contain `"saved"`, `"label"`, `"judge"` etc. built from labels: any change of `labels.py` logic changes rows.
H1b. SILENT failures on the rows path: `fix_check` converts any exception to `{"ok": False, "problems": ["checker error ..."]}`; `_decide` turns a guard error into a `None` result (counted in meta `errors:`); `worker_init` turns a v4-docs load failure into `docs={}` (world values dropped from rows). A broken move therefore CHANGES ROWS instead of crashing. Only a rows diff (`rows_sha256`) plus meta `errors:` counts detect it: run the standin dev check before and after every step of the move.
H2. Dropping `tgr_tracker_v3` is NOT cosmetic in online scoring: `ARMS`/`STEP_ARMS` (6 arms) drive "complete group = every arm present without error", `BASELINE_ARMS`, `POINT_PAIRS` incl. `(V4, V3T)`, claim key `v4_vs_tgr_tracker_v3`, report row `("v3")`, interim cost thresholds comment, diagnosis (`rec["v3"]`). Removing the arm can enlarge the complete-group set (groups lost today to an error line of that arm) and so changes B2v4/B3v4/Hv4 numbers and CIs vs the saved metrics. Recommendation: re-run metrics on saved folders before/after and diff; recompute (`audit_v4_online_recompute.py`) needs its own edit (lines 85-120, 175).
H3. Hash seed and processes: dev check is `PYTHONHASHSEED=0` + `multiprocessing` `spawn` with `run_shard` pickled by module-qualified name and `_W` module global; all of `offline_eval` top-level names used by workers must stay importable and function-level (no lambdas in the pickled task). `main()` aborts if the seed is not 0. Splitting modules must keep `worker_init`'s import side effects (guard registration) in the worker process.
H4. Import-time side effects: `v4_message_check` imports `base.fork.offline_v3` at top (sets runner sys.path: `method_tgr`, `repro_online`, `repro_core`, `repro_runtime`) and `base.state_tracker.{paths,state,tau_copy}`; `offline_eval` relies on `base.fork.points_tgr` (`# runner path`) before importing `repro_runtime.calls`, and `from method_tgr.runtime import Conversation` / `repro_online.guards import make_step` lazily. These are partner-runner copies (`from_shieldagent/runner`): partner-rename area must give a stable import path / `setup_imports()`.
H5. Registration at import: `import v4.state_tracker.questions_v4` and `G4.register()` register `_v4` helper names; `v3.state_tracker.code_helpers` registered by importing p6 (nobody does on the v4 path: ok). New `register_all()` must be called in `worker_init` and in every script (`message_check` Checker loads `FB, F, MV, TC` lazily and relies on registrations done by the guard build).
H6. Capture/block-memory mismatch (see 3.3): message_check and offline_eval run the same guard with different block memory (`conv.v4_blocks`). Checked: `tgr_tracker_v4._blocks` (line ~235) creates `conv.v4_blocks` when missing, so `O.run_guard` runs WITH a fresh empty memory per call (no cross-check memory); offline_eval passes the per-conversation list. Verified in code, effect on message_check numbers unmeasured. A single `session.check` forces one rule; message_check numbers (not rows) may change at transfer checks.
H7. Gold firewall mechanics: `test_v4_no_gold_import.py` hard-codes `v4/scoring/v4_*.py|sh`, `v4/scripts/v4_*`, `ALLOWED_SCORING_TEXT = ("v3/scoring/v3_", "v4/scoring/v4_")`, and the module-name regex `(base|v3|v4)\.scoring`. After suffix drop and the v3 deletion those globs match nothing, so the test would silently scan nothing: rewrite them to the new paths FIRST. STRICT dirs (guard, state_tracker) must still not import `scoring`, but runner imports scoring modules by STRING (`INTERIM_MODULE`, `B1_SUMMARY_MODULE`): rule 4 whitelist text must be updated. If `build_guard`/session code moves from scoring into guard, make sure it does not import scoring or labels. `labels.py` (tau-bench expected actions) is not gold, but it lives in scoring; keep it out of guard. Gold files stay outside any importable folder.
H8. Partner-folder rename hits scoring in 4 literals: `v4_online_metrics.SPLITS_FILE` (`from_shieldagent/splits/splits.json`: the partner test group, "test 66" refusal) and `PARTNER_RUNS` (`from_shieldagent/runs`, saved-val path refusal `is_saved_val_path`, `HOLDOUT_MARK = "luna_val"`), `v4_diagnosis.RULES_DIR` (`from_shieldagent/rules`, frozen rule sets), plus docstring in `__init__`. Must come from the env/paths module. The hold-out firewall in online scoring is path-name based (`luna_val`, run folder under `output/eval_v3` refused): renaming datasets would break it silently.
H9. Hard-coded baseline in code: `BASELINE_PLAN` run ids and `B3_FILL_TASKS`, `B3_N_TRAIN`, `EXPECTED_REFUSAL`, `H_PROFILE`, `STEP_*` names `B1v4/B2v4/B3v4/Hv4` (version suffix in STEP names is also in on-disk folder names `output/eval_v4/B2v4/`, run.json `step`, and every old line's `"step"` field; `make_conv` refuses unknown steps, so renaming step strings means old lines are refused unless an alias map is added). Future benchmarks (tau2/tau3): domain tuple `("airline","retail")`, task files, splits, `STEP` plans all need to become config; `DOMAINS` is read from `paths.DOMAINS` in offline but literal in online.
H10. `rec["v3"]` key (guard record layout) is read by metrics/diagnosis/b1/interim/recompute; the v4 guard writes it ("v4 keeps writing it"). Renaming it in the writer requires dual-key readers for old saved lines.
H11. `v4_offline_eval.safety_v4` allows writes under `E.FIG_DIR` (`docs/reports/figures`): offline eval writes no figures; drop from the allow list (no effect on rows).
H12. `test_v4_run_online.py` asserts file content strings of `v4_offline_eval.py` and file existence of `v4/scoring/*` (L292, L349, L590, L623): other-area owner must retarget.
H13. Provenance fields in meta/md that mention hashes and paths of scripts (`OWN_FILES`, `sha256` table in message_check md and report) disappear; saved `.md` outputs referencing `scoring/v4_*.py` paths are historical text.
H14. `after_run.sh` appends to `docs/planning/tracker_v4/progress.md` (outside `predicate_correctness/`); path computed from `PC_DIR/..`: moving the repo layout breaks it.
H15. `base.fork.offline_v3` (not mine) is shared by labels (`O.call_of`), message_check, offline_eval (`iter_conversations`, `SavedConversation`, `run_guard`, `decide`, `result_of`, `DEV`, `_jn`): it is the "saved conversation" API and probably belongs next to the offline eval after `base/` is dissolved; whoever owns it must keep `call_of`, `decide(ch,"frozen",judged)`, `result_of`.

## 4b. Fit with the paper plan (next_time.md)

Paper runs are on new benchmarks (tau2 telecom, tau3 banking/airline/retail, Thinkingbox, 1 try, many agents), arms No guard / LLM guard / PolicyGuard / LeanGuard / ToolGuard / FORGE / Rules + Judge / METHOD; metrics: guard $ per 1,000 conversations and ratio to Rules + Judge, guard LLM calls/tokens, success, illegal writes (from gold actions), bootstrap CI with margins -0.10 / +0.05. So only part of `online_metrics` is reusable as is: bootstrap/percentile/compare/verdict, harm-from-expected-actions, cost and call counts, `read_jsonl`, complete groups, record accessors. Tied to the old B2v4/B3v4/Hv4 plan and likely to be rewritten/generalised (not merely renamed): `BASELINE_PLAN` (pooling with v3 saved runs), `STEP_*`/`STEP_ARMS`, `B3_FILL_TASKS`, `EXPECTED_REFUSAL`, the halfway rule (`online_interim`), B1 gate (`b1_summary`), `SPLITS_FILE` test-66 refusal, report text keyed to guide sections, diagnosis R1-R5 classes. Classification CORE above = for the current v4 runs; for the new paper runs, `records.py` + stats + harm + cost are the portable core. I did not find the planned run list in code; confirm with the user which of B2/B3/H are still to be rerun.

## 5. Open decisions for the user (with recommendation)

1. Row keys `"v3"`/`"v3sj"` in the rows file: keep values (rows identical, constants renamed `MAIN_ARM/STANDIN_ARM`) or rename and accept new rows? Recommend KEEP values (hard requirement says identical rows); add a comment.
2. Drop `tgr_tracker_v3` from online scoring: make arm lists data-driven from `run.json`/`BASELINE_PLAN` (v3-run lines of that arm ignored) and re-run before/after on saved folders to see what changes in complete groups. Recommend do it, accept changed numbers only if the diff is explained by the dropped arm's error lines; keep old saved metrics files untouched.
3. Step names `B1v4/B2v4/B3v4/Hv4` and arm names `direct_facts_v4`, `tgr_tracker_v4` are data (folder names, `run.json`, line fields). Recommend keep as data-compatible aliases when reading old output, new runs may use plain names (`B2`, `direct_facts`, `tracker`). Needs the runner owner's agreement.
4. Layout: flat `scoring/` vs `scoring/online/` + `scoring/offline/` (+ `analysis/`). Recommend subpackages (`online/`: metrics, interim, diagnosis, report, b1_summary, records, shell; `offline/`: eval, labels, decision_audit, dev_*, cases, message_*, walk), because there are ~19 files.
5. Split `online_metrics.py` (2107 lines) into `records.py` + `stats.py` (bootstrap/percentile/compare/verdict) + `metrics.py`? Recommend split only `records.py` (shared with diagnosis/report/interim/b1); stats/metrics later, no behaviour risk now.
6. One-offs: `form_check` (keep under `analysis/`), `dev_answers` (fold into `offline_eval --count-only`, delete file), `message_check` P10 audit (keep, it is also a regression for D5 and test_v4_feedback). `freeze`: delete as decided. Recommend as written.
7. `task_file_sha256` in baseline identity check (`online_metrics.baseline_spec`, runner `run.json`): data hash, not code hash. Recommend KEEP (it protects pooled baseline lines). Same for `rows_sha256`.
8. `--approved` / `--i-am-the-main-chat` real-mode gate and the dev ledger: keep as is (money guard, not a hash check) in `dev_ledger.py`.
9. Unifying block memory in `session.check` (H6): recommend session ALWAYS carries block memory (the live guard does); accept that `message_check` numbers can shift on transfer checks and regenerate `message_check_v4.md`.
10. `after_run.sh` / `interim.sh`: keep as bash, read interpreter from env (`PC_PY_ONLINE`, `PC_PY_OFFLINE`) via the env module; remove freeze step. Recommend yes.
11. Where does `labels.py` live relative to the gold rule: it is scoring (reads tau-bench expected actions + saved conversations). Recommend keep under scoring and extend the no-gold test with "guard/state_tracker never import scoring.labels".
12. `output/eval_v4/v4_freeze.json` and its `.superseded_*` copies: the brief lists `v4_freeze.json` for removal but it lives under `output/` (old results stay as files). Recommend leave the files (inert once no code reads them) and delete only the code that reads/writes them.
