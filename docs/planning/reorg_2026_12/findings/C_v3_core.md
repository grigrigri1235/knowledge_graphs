# C: v3 guard + state_tracker vs v4 guard + state_tracker (merge analysis)

Scope: predicate_correctness/v3/{guard,state_tracker}, v4/{guard,state_tracker}. Read-only. Static AST usage scans
(scripts in /tmp/claude-1000/s/780132543761/scratchpad/c/) plus reading. Static results are marked "verify" where a
module-level table (SCREENS, HELPERS) could hide a use. Target package names below are `guard/` and `state_tracker/`
under predicate_correctness/ (the caller may rename; other areas decide the top level).

## 0. Key findings (read first)
1. v4 reuses v3 almost completely and the coupling is real: `TrackerTGRv4(TrackerTGRv3)`, three v3 methods re-run with
   `_rebind` (`_v3_values` with `_Probe`->`_ProbeV4`; `_answer` with `_CountingHook`->`_CountingHookV4`; `_feedback` with
   `FEEDBACK_MODULE`), v4 questions subclass v3 `Questions/RealBackend/FakeBackend/Stats`, v4 helpers call ~100 private
   names of v3 `message_view`/`questions`/`info_classes`/`feedback_v3`.
2. feedback_v4 is a full self-contained COPY of feedback_v3 (59 functions byte-identical, 8 changed, 31 added). It does NOT
   import feedback_v3 (the `from v3.guard import feedback_v3 as FB` hit is inside a docstring). feedback_v3 is used only by
   direct_facts_v4 (9 private names) and by v4 tests as a baseline. soft_stop_v4 is likewise a self-contained copy
   (no v3 import). run_online_v4 is a copy + imports v3 only for the dropped tgr_tracker_v3 arm, the `direct` arm
   (`direct_facts_v3.direct_guard/load_policy`), `frozen.check_manifest`, `questions.block_network/network_events`, stores.
3. direct_facts_v4 is pinned to the v3 fact files by design: `FACTS_SOURCE = "v3"`, the "v4" provider is a stub that
   raises `FactsSourceNotReady`. It also calls `V3.TrackerTGRv3._state_view(_StateCtx(...))` unbound (fake self). The arm is
   not in the paper's arm list (next_time.md / outline). Dropping the v3 fact files forces a decision here (OD-1).
4. v3 fact files are NOT dead yet: read by direct_facts_v4, by `v4_merge_overlays.py` (builds the v4 file, one-shot),
   and by tests (test_v4_listing, code_facts, go_ahead, feedback via `F.load_facts(domain)` default path = v3 file;
   test_v4_guard compares fixture bytes to `F.facts_path`; test_v4_question_texts reads facts_v3).
   v4 fact files differ from v3: airline 28/42 facts identical, retail 12/24 identical.
5. Name collision when `_v4` suffixes are dropped: registered helper names `ask`, `ask_first_yes`, `offer_kind`,
   `offer_amount_ok`, `user_named_airport` exist in BOTH v3 and v4 (`*_v4`). Only `ask_first_yes` is used by the v4 fact
   files (2 parts: airline `cancellation_context_established` part d = K7, `insured_cancellation_condition_met` part b =
   K6). The other 4 v3 names are dead. The v3 `ask_first_yes` has no re-ask / on_unclear (v4's has) so it is NOT
   interchangeable (behaviour). See OD-3.
6. Helper-name pattern matching depends on the `_v4` suffix: `tgr_tracker_v4.TEXT_HELPER_RE`
   (`listing_\w*_v4|go_ahead_\w*_v4`) decides "text facts" -> tiny block -> transfer escape; `feedback_v4` lists
   (`ASK_HELPERS`, `LISTING_HELPERS`, `GO_AHEAD_HELPERS`, `CLASH_HELPERS`, `INSURANCE_HELPERS`,
   `PAYMENT_NAMED_HELPERS`) and `part_kind(expr)` match helper names in the expr strings. A rename must change the
   fact JSON exprs, these regexes/lists and the tests together, or the escape/advice behaviour silently changes.
   Better: replace name matching by registry metadata (a `kind` tag set at registration), see section 2 (M-fact).
7. All 12 questions in questions_v4.json have `system_version` 2. So the v3 "system 1" render path (`_v3_shim`, `Q.render`,
   `V3_SYSTEM_SHA256`, `v3_identity_problems_v4`) and the `ChainStore` fallback to the v3 answers file
   (`output/eval_v3/questions_answers.jsonl`, 13 MB) can never hit: v4 key = sha256(id, "q<ver>.s2", ...) and v3 key used
   different versions (K4 v2 vs v4, K13 v2 vs v5, others v1 vs v2+). Safe to drop in code (keep the file as a result).
   Verify with a one-off script that no v4 key equals a v3 key before deleting.
8. Behaviour traps for the offline dev check (rows must stay identical): `_Probe` (first pass) makes v3 `ask_first_yes`
   build inputs from the V3 questions doc (`_doc_of(hook)` falls back to `load_questions()` = v3 doc when the hook has no
   `.doc`). K6 and K7 have the same inputs/quote_from in v3 and v4 docs, so switching the fallback to the v4 doc is
   safe for these two; no other v3 question is asked by a v4 fact.

## 1. Inventory (every file in my area)

Live = reached from v4 non-test code (core = v4/guard + v4/state_tracker; "scoring" = v4/scoring+scripts; "tests").

### v3/guard
| file | lines | purpose | live? | target |
|---|---|---|---|---|
| __init__.py | 3 | pkg | - | delete |
| tgr_tracker_v3.py | 785 | v3 guard `TrackerTGRv3(TrackerTGR,_NoLLMJudge)`: probe/lazy/answer passes, state+view build, v3 record part, build(), FROZEN_SHA256 pins, offline registry | LIVE (v4 subclasses it; 38/44 symbols reached) | merge into guard/tracker.py + guard/fact_pass.py (section 2); delete pins, v2 path, register*, build |
| feedback_v3.py | 961 | v3 block-message builder | only direct_facts_v4 (9 privates) + tests-as-baseline; superseded by feedback_v4 | delete (OD-1: if direct_facts_v4 kept, switch it to block_message.py, whose copies are identical except `traced_reads` which only adds a NotDefinedYet catch) |
| direct_facts_v3.py | 552 | v3 "Direct + facts" arm AND `direct_guard/load_policy` of the plain `direct` arm | `direct_guard`, `load_policy` (+ `DirectInputChanged`, `POLICY_SHA256`, `sha256_bytes`, `_abs`) live via run_online_v4 `direct` arm; rest only test_v4_direct_facts | keep ~30 lines -> guard/direct.py; delete the rest |
| run_online_v3.py | 1710 | v3 runner | v4 uses it only for the tgr_tracker_v3 arm (`build_arm`, `make_answers_hook`, `TinyMeter`) + identity driver + v3_untouched test | delete |
| soft_stop_v3.py | 603 | v3 spend limits | not imported by v4 | delete |

### v3/state_tracker
| file | lines | purpose | live? | target |
|---|---|---|---|---|
| __init__.py | 5 | pkg | - | delete |
| facts_format_v3.py | 1189 | THE fact evaluator: helper registry, expr validator/compiler, combine parser, `Context`, `evaluate`, `blocking_result`, fact-file loader + validator, CLI | LIVE (83/86 symbols; dead: `summary`, `main`, `PROBLEM_KINDS`; `unregister_name` tests-only) | split: state_tracker/fact_eval.py (registry, CheckContext, compile, combine, evaluate) + state_tracker/fact_file.py (load_facts, validate*, facts_path, fact_rules, CLI) |
| message_view.py | 1765 | message view (`MessageView`, `build_view`), normalization/form/date utils, screens, ~43 registered structure helpers | LIVE 129/160 symbols from v4 facts+code | split: message_view.py (view+normalize), text_forms.py (public utils), structure_helpers.py (helpers still called) |
| questions.py | 1776 | tiny questions: JSON loader/validator, render, stores, backends (Fake/Saved/Real), Budget, network block, `Questions` hook, `StandInAnswers`, render_action/listing/trip, helper impls `h_ask*` | LIVE 124/137 | split into questions.py, answer_backends.py, answer_stores.py, call_text.py (section 2) |
| info_classes.py | 467 | where an id/amount came from (disclosure facts + block messages) | LIVE 29/29 | state_tracker/info_classes.py |
| code_helpers.py | 291 | 15 db/event/arguments helper names (looked_up, owner_of, price_difference, ...) | LIVE 22/25 (dead: HELPERS/NAMES/register_all as tables) | state_tracker/helpers_db.py |
| tool_check.py | 363 | τ-bench write tool as objective label (TOOL_CHECKS, TOOL_FACTS, check) | not core; used by v4_message_check, v4_online_metrics, audit_v4_online_recompute | keep as is -> state_tracker/tool_check.py (or scoring/, owner of scoring decides); drop `main` if any |
| frozen.py | 341 | sha256 manifest of eval_v2 data + METHOD_FILES + partner runs/rules/splits; `--build/--check` | `check_manifest` live in run_online_v4, v4_offline_eval, v4_message_check; 13/33 symbols dead (build side) | shrink to guard/data_manifest.py: `check_manifest()` over data entries only (OD-4) |
| rule_table.py | 306 | builds rule_table_<domain>.json from a rule set (flip sets) | not imported by v4 (the table is data produced earlier); needed to port to new domains | keep -> state_tracker/rule_table.py; drop manifest check and the hard-coded `output/eval_v3` out dir |
| facts_v3_airline.json / facts_v3_retail.json | 2206 / 1051 | v3 fact definitions | read by direct_facts_v4, v4_merge_overlays, tests | delete if OD-1 = drop direct_facts_v4 and tests move to v4 files |
| questions_v3.json | 486 | v3 question texts (16 questions) | `Q.load_questions()` (v3 doc): run_online_v4 v3 arm, `_doc_of` probe fallback, test fixtures, `v3_identity_problems_v4`, build_questions_A4.py, v4_merge_overlays.py | delete |

### v4/guard
| file | lines | purpose | live? | target |
|---|---|---|---|---|
| tgr_tracker_v4.py | 640 | `TrackerTGRv4`, hooks with `wording`, write key, block memory, escape, rec["v4"], build(), freeze_status, offline registry | LIVE | guard/tracker.py + guard/block_memory.py + guard/record.py + guard/session.py (section 2) |
| feedback_v4.py | 1606 | block message builder (copy of v3 + v4 lines) | LIVE | guard/block_message.py |
| direct_facts_v4.py | 685 | Direct + facts arm (copy of v3, FACTS_SOURCE "v3") | arm `direct_facts_v4`; uses v3 files | OD-1 (recommend delete) |
| run_online_v4.py | 2750 | live runner (other area) | LIVE | runner area; my notes in section 3 |
| soft_stop_v4.py | 1077 | spend limits (copy; self-contained) | LIVE | guard/soft_stop.py (runner area) |
| __init__.py | 3 | pkg | - | - |

### v4/state_tracker
| file | lines | purpose | live? | target |
|---|---|---|---|---|
| questions_v4.py | 1386 | v4 tiny questions: doc normalize/validate, render_v4, QuestionsV4/RealBackendV4/FakeBackendV4/StatsV4, ChainStore, helpers ask_v4/ask_first_yes_v4/offer_*_v4/insurance_stated_v4 | LIVE | merged into questions.py/answer_backends.py/answer_stores.py/call_text.py |
| questions_v4.json | 926 | question texts, 12 questions, systems 1+2 | LIVE (data, by path) | state_tracker/questions.json |
| facts_v4_airline.json / retail.json | 2211 / 1063 | the facts | LIVE (by path) | state_tracker/facts_airline.json / facts_retail.json |
| helpers_v4.py | 391 | 11 helpers (anchors, trip, other-person, user_not_found, offer_db_kinds, ...) | LIVE; 20 private MV/IC reach-ins | state_tracker/helpers_misc.py |
| helpers_go_ahead_v4.py | 645 | 6 go-ahead/clash/insurance candidate helpers | LIVE; 31 reach-ins; `_ASK_OVERRIDE` test seam (module global) | state_tracker/helpers_go_ahead.py |
| listing_v4.py | 1056 | 6 listing helpers (agent listing vs call) | LIVE; 16 reach-ins | state_tracker/helpers_listing.py |
| __init__.py | 0 | pkg | - | - |
(tests: question_texts = v4/tests/test_v4_question_texts.py, a test of the question JSON, not a module.)

## 2. Moves / merges (old -> new)

### M-fact: fact definitions, evaluation, loading (deepening #1)
- facts_format_v3.py -> state_tracker/fact_eval.py: `Helper`, `register_name`, `registered_names`, `unregister_name`
  (tests), `compile_expr/_Validator`, `parse_combine/combine_*`, `Context` (renamed `CheckContext`), `evaluate`,
  `blocking_result`, errors (`UseBlockingValue`, `MissingArgument/Field/Object/Input`, `NotDefinedYet`, `FactEvalError`,
  `UnknownName`). Reason: the one evaluator; every helper takes `ctx`.
- facts_format_v3.py -> state_tracker/fact_file.py: `load_facts`, `facts_path`, `rule_table_path`, `fact_rules`,
  `validate*`, `validate_part`, `validate_entry`, CLI `main/summary`. `facts_path` must point at `facts_<domain>.json`
  (today `FACTS_DIR` = the module dir, `RULE_TABLE_DIR = OUTPUT_DIR/eval_v3`).
- `CheckContext` public API (replaces ~100 reach-ins): `tool()`, `args()`/`arg(key)`, `domain`, `db(kind,id)`,
  `initial_db()`, `view()`, `state`, `ask(qid, inputs, ...)` (wraps `Q._hook(ctx)`+bookkeeping), `note()`, `fact`,
  `part_id`, `item`. Mapping of today's privates: `MV._view`->`ctx.view()`, `MV._tool`/`Q._pending_tool`->`ctx.tool()`,
  `MV._db`->`ctx.db`, `MV._state`->`ctx.state`, `MV._domain`->`ctx.domain`, `MV._initial_db(domain)`->`ctx.initial_db()`,
  `Q._hook(ctx)`->`ctx.ask`. Counts: helpers_v4 19, helpers_go_ahead 29, listing 17, questions_v4 14, info_classes 7,
  direct_facts_v4 9.
- Registration: today by import side effect in 7 modules (code_helpers, message_view, questions, questions_v4,
  listing_v4, helpers_go_ahead_v4, helpers_v4) and `tgr_tracker_v4` imports them "for the registry"; tests `import ... F401`.
  New: `state_tracker/__init__.py: register_all()` (idempotent) called by `guard.session.open` and tests. Each helper
  module exposes a HELPERS table + `register(reg)`. Add a `kind` tag per helper ("question","listing","go_ahead","clash",
  "insurance","payment_named", ...) in the registry and let `text_facts_of` / `part_kind` use it instead of regexes.
- Dead in v3 and to delete: `PROBLEM_KINDS`, v3 `ask/offer_kind/offer_amount_ok/user_named_airport` registrations.

### M-view: message view + text utilities
- message_view.py: keep `Entry`, `MessageView`, `build_view`, `normalize`, `plain`, `deaccent`, `form_spans`, `has_form`,
  `text_has_value`, `dates_in`, `text_names_date`, `is_strict_no`, `is_failure`, `FIND_TOOLS`, `*_TOOLS`.
- New state_tracker/text_forms.py: the underscore names v4 reaches into become public: `BRAND_WORDS`, `NEG_BEFORE`,
  `unique_word_forms`, `method_kind`, `exact_payment_forms`, `amount_text`, `bag_counts`, `RES6`, `form_re`, `id_list`,
  `ref_hit`, `change_details`, `names_change_detail`, `airports`, `ORDER_ID`, `D_ISO/D_NUM/D_MDY/D_DMY` (info_classes),
  `UID`. `must()` goes to CheckContext/fact_eval.
- Helpers still called by v4 fact files (keep, structure_helpers.py): me, user_typed, user_messages, obtained,
  obtained_user_ids, named_reservations, had_flight_status, eligible_for_compensation, changed_or_cancelled,
  n_passengers, amount_fits, compensation_users, prohibited_case, screen_reply, screened_user_messages,
  payment_named_exactly, another_user_pick, reply_holds_other_user_data, reply_discloses_user_data, reminder_candidates,
  reply_after, call_details, call_key_ids (via call_details), shown_forms, tool_output_has.
- Static-dead (v3-only facts or no caller; delete after "verify"): agent_wrote, agent_messages, messages_naming,
  reply_is_no, no_after, payment_confirm_pairs (retail v4 uses it? v4 facts do not; verify), pending_reply, screen,
  listing_candidates, confirm_pairs, other_person_screen, data_output_exists, user_named_airport, route_user_messages,
  route_listing_pairs, insurance_pick, change_listings, change_listing_pairs, reconstruct, screen_hits, `_names_airport`,
  `_methods_named`, `SOURCE`, `LISTING_LIMIT`, `HELPERS`/`register_all` (as tables). NOT dead although flagged: `_alts`
  and the `SCREENS` word lists (used by screen_reply/screened_user_messages; my scan cut SCREENS edges). Verify
  `SCREEN_FOR_QUESTION`, `K5_SCREEN_REMOVED`, `REMOVED_BY_SET3`, `REMOVED_SCREENS` (documentation tables?).
- message_view <-> info_classes cycle: info_classes imports MV at module level; MV imports IC inside 2 functions. Fix by
  moving the date regexes + `_initial_db`/`_airports` to text_forms.py / a data module that both import.

### M-questions: questions / answers backends + stores
Target modules (all names without v3/v4):
- state_tracker/questions.py: doc loader+validator (from questions_v4: `normalize_doc_v4`, `check_doc_v4`, `load_questions_v4`,
  `question_v4`, `key_*`, `schema_v4`, `render_v4`, `complete_inputs_v4`, quote check `quote_pieces_v4/quote_in_v4`,
  `parse_answer_v4`, `answer_status_v4`, `saved_*`), the `Questions` hook class (QuestionsV4 absorbs v3 `Questions`:
  inherited `where`, `exhaustive`, `_as_read`, `_finish` pieces), `StandInAnswers`, `Stats`, `value_of`, and the helper
  impls `ask`, `ask_first_yes` (v4 re-ask semantics; see OD-3), `offer_kind`, `offer_amount_ok`, `insurance_stated`.
- state_tracker/answer_backends.py: `FakeBackend` (v4-aware), `SavedBackend`, `RealBackend` (+`parse_answer`,
  `make_client`, `runner_endpoint`), `Budget`, `check_real_mode`, `block_network/network_blocked/network_events`,
  exceptions (`BudgetExceeded`, `NetworkBlocked`, `RealModeRefused`, `AnswerNotSaved`, `RealCallFailed`,
  `QuestionsFileError`). Reason: all of these are re-exported by questions_v4 today (lines 119-140).
- state_tracker/answer_stores.py: `MemoryStore`, `JsonlStore`, (`ChainStore` only if OD-5 keeps v3 fallback).
- state_tracker/call_text.py: render of the pending call for questions: `render_action`, `render_listing`, `trip_text`,
  `_detail_lines`, `listing_lines`, `payment_line`, `item_options`, `changed_*`, `RETAIL_PHRASE/AIRLINE_PHRASE`, `action_line`.
  Used by questions_v4 (`Q.trip_text/render_action/render_listing/item_options/_safe/RETAIL_PHRASE/AIRLINE_PHRASE`) and
  listing_v4 (`Q.changed_flights/options/passengers`, `Q.item_options`). Domain literals live here (retail/airline phrase
  tables): the port to new benchmarks must make these data-driven.
- Delete from v3 questions: `h_ask`, `h_offer_kind`, `h_offer_amount_ok`, `_first_yes_soft`, `_value`, `question_ids`,
  `HELPERS`, `register_helpers`, `sample_inputs`, `main`, `STATUSES`, v3 `_CANCEL_WORD/_DELAY_WORD`; the v3-system-1 render
  path, `_v3_shim`, `V3_SYSTEM_SHA256`, `v3_identity_problems_v4`, `FakeBackendV3`; v3 `load_questions` + `QUESTIONS_PATH`.
- Private names v4 uses from v3 questions (become public/internal in the merged module): `_hook`, `_standin_value`,
  `_safe`, `_as_messages`, `_qkey`, `_pending_tool`, `_first_words`, `_PER_PERSON`, `amounts_in`, `normalize_text`,
  `message_text`, `quote_form`, `clean_quote`, `estimate_tokens`, `MAX_OUTPUT_TOKENS`, `INPUT_TYPES`, `sha256_text`,
  `question_hash`, `system_hash`, `cache_key`, `normalized_inputs`, `check_inputs`.

### M-helpers: info classes + db/event helpers
- info_classes.py -> state_tracker/info_classes.py (unchanged; fix MV privates -> text_forms; `_output_owner` used by
  helpers_v4 becomes public).
- code_helpers.py -> state_tracker/helpers_db.py.
- helpers_v4.py -> helpers_misc.py; helpers_go_ahead_v4.py -> helpers_go_ahead.py; listing_v4.py -> helpers_listing.py.

### M-msg: feedback / block messages
- feedback_v4.py -> guard/block_message.py (drop `_v4` suffixes in names and in `ASK_HELPERS` etc., see item 6).
  Keep `use_fact_file` (test hook) or replace by passing the facts doc. Drop `PC_DIR`/`V4_FACTS_DIR` recompute (use env/paths).
- feedback_v3.py -> deleted (all 71 symbols superseded; 59 identical copies live in feedback_v4).
- Functions direct_facts_v4 takes from feedback_v3 exist identically in feedback_v4 (`HIDDEN_OTHER, PART_RAN, VALUE_SOURCES,
  _Log, _TracedState, _arg_line, _db_lines, _event_done, _payment_owner, expr_info, jtext, logged_in_user, record_owner,
  words`) except `traced_reads` (v4 adds a `NotDefinedYet` catch returning (None, [])).

### M-tracker: guard (deepening #2)
Everything that `_rebind`, `V3.*`, `_Probe*`, `_CountingHook*` do is merged into one class, no subclass, no global swap.
- guard/tracker.py: one `Tracker(TGR)` merging `TrackerTGR._step/__init__`(base/guard/tgr_tracker.py: sets `_tls.info`,
  `domain`; lookups/code_types are v2-only and die), `_NoLLMJudge` (keep only `set_given/given`; its `_judge`,
  `JudgeCallRefused`, `standin_calls` die with facts=v2), `TrackerTGRv3` (`_step/_judge/tracker_values/_feedback/_count`)
  and `TrackerTGRv4` (`_step/_v3_values` escape hook/`_v3_part`/`commit`/`blocking_facts`).
- guard/fact_pass.py: `_state_view`, `_message_data`, `_run`, `_given_value`, `_answer`, `_error_result`, `_needed`,
  `_v3_values`, `_skipped`, `rule_decided`, `fact_summary`, `evidence_text`, `_deferred_qid`, `_word`, `simple_message`,
  `Probe` (ask accepts `**kw` incl. `wording`), `CountingHook` (logs asks into the check's ask log; replaces the global
  `_SINK` threading.local), `Deferred`, constants `KINDS(+escape)`, `DEFERRED`, `STANDIN_OFFER`, `CLOSING_*`.
  This removes `_ProbeV4/_CountingHookV4/_rebind/_V3_*` and the identity tests (`test_v4_guard` lines 686-690).
- guard/block_memory.py: `write_tools`, `write_key`, `memory_of`, `executed_positions`, `escape_candidate`, escape consts
  (`ESCAPE_MIN_TINY`, `TRANSFER_*`, `OBJECT_ID_KEYS`). Session owns the list (today `conv.v4_blocks` set from outside by
  offline eval and tests).
- guard/record.py: `v4_fields`, `text_facts_of`, `_missing_records`, `_note_flags`, `_notes_of`, rec["v3"]/rec["v4"] layout.
  Keep both rec keys (runner `TRACKER_PART_KEYS=("v3","v4")`, metrics read them; old output files have them).
- guard/session.py: `open(domain, answers, mode=live|offline|capture)` -> `new_conversation()`, `check()`,
  `last_message_inputs`; `build()` (rules, rule table, facts doc, lookups; no pins). Arm registry {name: factory} replaces
  `register()/register_tiny()` + base/fork/offline_v3 registry, `_accepts` reflection and v4_offline_eval's `tgr._step`.
  Seams to absorb: `set_given(judged)` (offline), `state_source` (`P9.WalkStates` in v3/scoring/v3_p9_run.py), capture of
  `_v3tls.data`/`_message_data(step)`/`_feedback` wrapper (v4_offline_eval `attach_capture`, v4_message_check `Capture`
  subclass), `counters`, `.info`, `.rule_table`, `.rule_set` (read by scoring).
- Keep switches `meaning` (saved_judge|tiny), `messages` (frozen|rule|simple), `lazy`. Drop switch `facts` entirely (v2
  and v3 gone; v4 is the only value) and `FACTS`, `DEFAULT_SWITCHES`, `MEANINGS` stays. `v4_full` = lazy False variant.
- Becomes DEAD once the tgr_tracker_v3 arm is dropped: v3 `build`, `register`, `register_tiny`, `VARIANTS`,
  `check_frozen_v3`, `FROZEN_SHA256`, `FrozenInputChangedV3`, `JudgeCallRefused`, `_NoLLMJudge._judge`, facts="v2"
  branches (`_judge`, `tracker_values`), `facts_v3` loader `load_checked_facts` (v4 has `load_checked_facts_v4`),
  `check_switches` (v3 version; v4 wrapper `check_switches_v4` calls it with "v3"), `FactFileProblem` stays (reused),
  `NOT_RETURNED`, `RULE_TABLE_REL` stays (path of rule table data), `sha256` (only for pins/info).
  In run_online_v4: `V3_ARM*`, `NOT_RUNNABLE_ARMS`, `make_v3_answers_hook`, `v3_runner_module`, `BASELINES` v3 runs,
  `questions_store_v3`; in soft_stop_v4 `tgr_tracker_v3` entries of `ALL_ARMS/B3_FILL_ARMS/arm caps`.

### M-direct: the `direct` arm
- direct_facts_v3.py `direct_guard`, `load_policy` -> guard/direct.py (~30 lines): builds the partner's `DirectGuard`
  with `policy` read from the policy text. Needs `runner_path.setup()` (partner copy, other area). Drop `POLICY_SHA256`,
  `DirectInputChanged`, `check_direct_inputs`, SHA256SUMS parsing (a pin); run_online_v4 already compares
  `load_policy(d)` to the τ-bench wiki text.

### M-manifest: frozen.py
- guard/data_manifest.py: `read_manifest`, `sha256_file`, `check_manifest` limited to the eval_v2 data entries (OD-4),
  `ManifestMissing/Changed`. Drop `MANIFEST_SHA256` self-pin, `METHOD_FILES` (code), `--build` side (`build_entries`,
  `load_splits`, `task_groups`, `run_file_ok`, `group_stats`, `main`) unless the user wants a rebuild tool. Paths
  `from_shieldagent/...` in the manifest must be rewritten when the partner folder is renamed (other area), and the
  manifest rebuilt once.

## 3. Hazards (things other areas must know)
1. Import cycles: message_view <-> info_classes (lazy imports); questions -> message_view (lazy) -> facts_format;
   tgr_tracker_v4 imports 4 v4 helper modules only for registration side effects; `from v3.state_tracker import
   code_helpers # F401 (registers names)` in tgr_tracker_v3/feedback_v3/feedback_v4/tests. Tests that import a helper
   module to "register" (test_v4_code_facts, test_v4_fix2, test_v4_questions) break silently without `register_all()`.
2. Global-name coupling: `_rebind` (to be deleted); module globals `_REGISTRY`, `_STATE["version"]`, `_COMPILED`, `_DOCS`
   (tracker), `TEXT_FACTS` (filled as side effect of `load_checked_facts_v4`, read by whom? only inside tracker; verify),
   `_SINK` thread-local ask log shared between tracker and hook, `_DEFS/_FACT_SOURCE` in feedback_v4, `_ASK_OVERRIDE` in
   helpers_go_ahead_v4 (test seam: replace with an injectable `ctx.ask`), `_INITIAL`/`_BASE` db caches (MV, info_classes),
   `_DOC_LOCK/_DEFAULT = {"path": QUESTIONS_V4_PATH}` + `set_questions_path_v4` (global question-file switch used by tests).
3. Tests that assert internals (to delete/rewrite): `test_v4_guard` (`G._V3_VALUES.__code__ is V3...`, `_feedback.__globals__`),
   `test_v4_v3_untouched` (pins), `test_v4_guard` fixture bytes == `F.facts_path`, `test_v4_questions` (`Q4.FakeBackendV3 is Q.FakeBackend`,
   v3 identity), `test_v4_direct_facts` (DF3), `test_v4_feedback` (FB3 baseline), `test_v4_devcheck` stub with `_v3tls`.
   v3/tests fixtures `Ctx, MIA, OLIVIA` (test_v3_message_view.py) are not imported by v4 code; copy to tests/fixtures.
4. Data files read at runtime by path (must follow the moves and the partner rename): facts_v4_<d>.json (via
   `paths.PC_DIR + "v4/state_tracker/..."` in tgr_tracker_v4, `V4_FACTS_DIR` in feedback_v4, `load_v4_docs` in offline eval,
   `FACTS_DIR` in facts_format); questions_v4.json (`QUESTIONS_V4_PATH`, module dir); rule tables
   `output/eval_v3/rule_table_<d>.json` (tracker `RULE_TABLE_REL`, facts_format `RULE_TABLE_DIR`, message_check); rule sets
   `from_shieldagent/rules/<d>/rule_set.json` (`paths.RULES_DIR`); answers `output/eval_v4/questions_answers_v4.jsonl`,
   `output/eval_v3/questions_answers.jsonl` (v3 read-only fallback); manifest
   `output/eval_v3/manifest_eval_v2_data.sha256`; policies `from_shieldagent/policies/*_wiki.txt`; partner
   `from_shieldagent/runner/utility/utils.py` READ AS TEXT by `runner_endpoint()` to get the Azure endpoint
   (`RUNNER_UTILS`) - a hidden coupling to the partner folder name/layout; τ-bench data via `base.state_tracker.state.load_db`
   and `tau_copy.policy_text/tools_info` (info_classes, message_view).
5. sys.path/`__package__` hacks: every file here has the `if __package__ in (None, "")` insert; `runner_path.setup()` at import
   in tgr_tracker_v3, direct_facts_*, feedback_v4, rule_table puts the partner runner on sys.path; `method_tgr.*`,
   `repro_online.*`, `repro_runtime.*` imports then resolve only after setup. TrackerTGRv3 subclasses partner `TGR`
   (method_tgr.runtime) through base `TrackerTGR`: the merged tracker keeps depending on partner code (rename of
   from_shieldagent must keep `runner_path` working). Base-area dependencies of my modules: base.state_tracker
   {lookup_format (L._Validator, errors, check_lookups, load_lookups), paths, predicate_types.load_types, state.build_state,
   load_db, tool_table, tau_copy}, base.guard.tgr_tracker {TrackerTGR, check_frozen, JUDGE_EFFORT, EPSILON, FrozenInputChanged,
   sha256}, base.fork.offline_v3 (guard registry, run_guard, result_of, call_of, decide).
6. v4/scoring still imports v3.scoring (v3_p12_offline, v3_p9_run (WalkStates, COUNT), v3_labels, v3_audit, v3_offline_eval)
   and `check_frozen_v3` (v4_offline_eval line 1276, v4_message_check?). Deleting v3/ requires the scoring area to move
   `WalkStates`, `select_conversations`, labels etc. first. `v4_offline_eval` also reads tracker privates (list in M-tracker).
7. Helper `_v4` suffix removal (item 6 in section 0) and collision of 5 names (item 5): two-step rename, tests included.
8. Port-readiness: domain literals ("retail"/"airline") in message_view (6), questions (5), listing_v4 (7), tool_check (4),
   feedback_v4 (5), tracker (2: TRANSFER_FACTS dict, base tool_table), info_classes (2). Tool-name lists (FIND_TOOLS, RETAIL_ORDER_TOOLS,
   AIRLINE_*_TOOLS, CATALOG_*), REQUEST_TOOLS and phrase tables are domain data: put them in a per-domain config that
   CheckContext exposes (`ctx.domain_info`), not module constants.
9. Behaviour to protect in the offline dev check: lazy order of `_v3_values` (probe first, then questions in `names`
   order while `_needed`), stand-in double evaluation (answers yes/no) in `_answer`, `rec["tracker"]` shapes, escape
   after commit ordering, `v4_blocks` append last. These are moved verbatim; do the merge as a pure move first, simplify later.

## 4. Open decisions (recommendation)
- OD-1 `direct_facts_v4` arm: keep or drop? Not in the paper arm list; pinned to v3 facts; stub v4 provider never written.
  Recommend DROP (code, tests, arm in run_online_v4/soft_stop_v4). If KEEP: port provider to the v4 fact file (changes what
  that arm shows; its old results stay in output/) and rebase on block_message.py; costs ~300 lines + tests.
- OD-2 v3 fact files / questions_v3.json: after OD-1=drop, delete both and rewrite the 6 tests that read the v3 file to use
  the v4 files (or fixtures); retire `v4_merge_overlays.py` and `build_questions_A4.py` (one-shot builders that read v3 base).
  Recommend delete.
- OD-3 K6/K7 helper: keep the v3 plain `ask_first_yes` semantics (name it `ask_first_yes_plain`, behaviour identical) vs move
  the two parts to the re-ask helper (`ask_first_yes`, v4's). Recommend keep plain under a new name for the pure merge,
  decide the unification later with a dev rerun.
- OD-4 manifest scope: brief says keep only the eval_v2 DATA check. Recommend entries = output/eval_v2 (736 files) and
  output/online/p10_* (16), drop code entries (base/*, runner/*) and optionally partner data (rules 6, runs 32, splits 1)
  - keep them if you want the partner data protected (they are data). Rebuild once after the folder rename.
- OD-5 `ChainStore` + v3 answers file fallback + `system 1` render path: dead for the 12 current questions. Recommend delete
  (after the key-collision check); keep the answers files as results.
- OD-6 `messages="simple"` and `meaning`/`lazy` variants: used by v4_message_check and test_v4_guard only. Recommend keep
  `messages` (frozen|rule|simple) because the message check compares them; drop nothing else.
- OD-7 `tool_check.py` home: it is a scoring label tool (no core imports). Recommend state_tracker/tool_check.py only if
  scoring area agrees, else scoring/tool_labels.py.
- OD-8 Where the rule table + facts + questions JSON live: recommend state_tracker/data/ (facts_<d>.json, questions.json)
  and a domain-parameterised rule table path from the env module (deepening #3), instead of `output/eval_v3/`.

## 5. Suggested order of work (each step keeps the dev-check rows identical)
1. Delete the tgr_tracker_v3 arm paths in run_online_v4/soft_stop_v4 + v3 baseline readers (runner area); delete identity driver,
   v3_untouched test, pins (`check_frozen_v3`, `FROZEN_SHA256`, v4 freeze gate).
2. Pure move: merge tgr_tracker_v3 + v4 into tracker/fact_pass (no logic change), remove `_rebind`; run dev check.
3. Merge questions (v3 base + v4) into questions/answer_backends/answer_stores/call_text; drop dead v3 questions parts.
4. Introduce `CheckContext` and replace the ~100 reach-ins module by module; public `text_forms`; `register_all()`.
5. Rename (drop `_v4`) with the registry `kind` tags; update facts JSON exprs, feedback lists, tests.
6. Session/arm registry (deepening #2) replacing offline `_step`/`_v3tls` reach-ins.
