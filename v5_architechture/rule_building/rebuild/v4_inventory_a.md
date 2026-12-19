# v4 inventory, slice A: guard, facts, state, view, env, and the vendor/tgr seams

Source: tag `v5-old`, read with `git show`. vendor/tgr: the working tree (no file there names `tracker`).
Scope: `tracker/guard/`, `tracker/facts/`, `tracker/state/`, `tracker/view/`, `tracker/env.py`. `tracker/extract/` (v5) skipped.
Interfaces only. No code bodies. Line counts are whole files.
Stage names used: guard host, formula language, fact eval, state, runner, offline replay, env loader, Stage 2 (compile), not needed.

## 0. Top facts for the lead

1. **Paid paths are reachable without API keys.** vendor/tgr builds its client in `utility/utils.py` from Azure Managed Identity (`ManagedIdentityCredential`, `https://ai.azure.com/.default`). On this Azure VM that works with no key set. So "keys unset" is not a $0 guard. The $0 guard must block at the client (see section 6).
2. v4's guard is a subclass of the vendor `method_tgr.runtime.TGR`. vendor/tgr never imports tracker code. It calls tracker code only through overridden TGR methods (`_judge`, `_feedback`, `_step`, `commit`) and the episode guard protocol (`new_episode`, `check`, `commit`).
3. About half the slice is v4 per-domain code (retail and airline helpers, screens, payment forms, listing checks, info classes). The spec (section 9: "Per-domain data: none") does not need it. The parts the spec needs are: the expression engine, combine, the fact evaluator, the rule table, the state with replay and live read, the message view core, text normalization, the env-package loader, and the TGR host.
4. Several v4 pieces read v4 hand-made data: `data/tool_table.json`, `data/facts/facts_<domain>.json`, `data/rules/<domain>/rule_set.json`, `data/policies/<domain>_wiki.txt`. Spec section 8 has a "no-v4-data test". Any port must take these from O and the Stage 2 files instead.

## 1. guard/

### 1.1 guard/tracker.py (630) — the v4 guard class
What: `Tracker(TGR)`: the vendor TGR runtime with every fact set by the fact evaluator, no LLM judge. TGR's own rule circuit, `mln.decide`, trace and commit run unchanged. It adds the two-pass fact pass, the block memory, the transfer escape and the record parts.
Interface:
- `class Tracker(TGR)`: `__init__(rule_set, tools, config, domain, *, facts='v4', meaning='saved_judge', messages='frozen', lazy=True, answers=None, facts_doc=None, rule_table=None, ...)`; `set_given(judged)`, `given()`, `last_data()`, `message_inputs(step)`, `message_record()`, `commit(conv, rec)`, `blocking_facts(rec, tool, kinds=None)`.
- Overrides of vendor hooks: `_judge(step, a_text, circuit, names, meter) -> {name: {value, evidence, source}}`; `_feedback(...) -> str`; `_step(conv, step) -> rec`.
- `build(domain, tools=None, *, facts, meaning, messages, lazy, answers, rules_dir, facts_doc, facts_path, ...) -> Tracker`.
- `load_rule_table(domain, path=None) -> dict`; `load_checked_facts(domain, path=None) -> dict` (validated once per process); `default_facts_path(domain)`; `check_switches(facts, meaning, messages, answers=None)`; `sha256(path)`.
- Errors: `FactFileProblem(RuntimeError)`.
- Switches: `meaning` in (`saved_judge`, `tiny`); `messages` in (`frozen`, `simple`, `rule`); `lazy` bool.
- Record keys added to TGR's rec: `rec["tracker"]`, `rec["v3"]`, `rec["v4"]`, `rec["blocking_facts"]` (layout in record.py). Fact `source` values: code, question, saved_judge, saved_unknown, lazy_skip, blocking_value, state_error, fact_error, escape.
- Reads: `data/facts/facts_<domain>.json`, `data/rules/<domain>/rule_set.json`, a rule table JSON.
- Imports `tracker.extract.runtime_v5` (v5) and `tracker.questions` (other slice).
Called by: guard/session.py; runner/common.py; scoring/offline/offline_eval.py, message_check.py. Called by vendor through the TGR hooks.
Stage: **guard host**. The spec keeps "the code that checks a rule against a step" from v4 (sec 9.2). The v5 guard needs: rules by action, fact eval per item, question pass with lazy skip, blocking value on error. Block memory, transfer escape and the `meaning=saved_judge` stand-in are v4 only (see 1.4, 1.6).
Paid: none in this file. It replaces TGR's paid `_judge`. But it passes the answers hook through, and that hook can be paid (questions slice). If `TGRConfig.actionable_feedback` were False, the vendor `_feedback` fallback is a paid call (see 5.1).

### 1.2 guard/session.py (187) — one way to build and run the tracker
What: wraps `tracker.build` with a mode and the block-memory policy. The runner, the offline eval and the message check all go through it.
Interface: `open(domain, answers=None, mode='live', **switches) -> Session`; `switches_of(mode, answers=None, **switches) -> dict`.
`Session.__init__(domain, answers, mode, tools=None, memory=None, capture=None, **switches)`; properties `info`, `config`, `rule_table`, `rule_set`, `counters`, `state_source` (get/set); `new_conversation(conv=None)`; `check(history, msg, past, *, n_exec, judged=None, messages=None) -> rec`; `commit(conv, rec)`; `last_message_inputs`.
Constants: `MODES = (live, offline, capture)`; `MEMORY = (conversation, call)`; `LIVE_SWITCHES = {facts: v4, meaning: tiny, messages: rule}` (stored in run.json).
Calls vendor: `method_tgr.runtime.Conversation`, `repro_online.guards.make_step`.
Called by: guard/arms.py.
Stage: **guard host** (live) and **offline replay** (offline mode). The mode split is a spec gap: the spec says online vs offline but names no session object. Port size S.

### 1.3 guard/fact_pass.py (230) — answer hooks and small pure helpers
What: the two-pass fact evaluation. Pass 1 runs every fact with a probe hook that stops at the first question, so code parts run first. Pass 2 answers questions only for facts whose rules are not yet decided.
Interface:
- `class Deferred(F.UseBlockingValue)`; `class Probe(standin)` with `.ask(qid, inputs, *, fact=None, part=None, **kw)`, `.value_for(fact)`.
- `class CountingHook(inner, log=None)`: wraps an answers hook; `.ask`, `.value_for`, `.stats`, `.doc`, `.standin`, `.exhaustive`.
- `state_view(domain, history, tool, args, state_source=None) -> (state, view, state_error | None, counts)`.
- `rule_decided(rule, known, action) -> bool`; `skipped(entry, probed) -> dict`; `deferred_qid(res)`; `wording_of(qid, kw) -> (base qid, wording)`; `simple_message(text)`; `evidence_text(kind, res)`; `fact_summary(kind, res)`; `word(v)`.
- Answers-hook protocol (used here and by questions): `ask(qid, inputs, *, fact, part, **kw)` and `value_for(fact)`. Hard stops of the hook (budget, network, real mode, answer not saved) pass through.
Called by: guard/tracker.py, record.py.
Stage: **guard host**. The lazy rule (`rule_decided`) and the probe pass are not described in sec 6. Spec gap: does the guard skip a question whose rule is already decided by code items? Goes to 1e if contracts keep it.

### 1.4 guard/block_memory.py (176) — write keys and the transfer escape
What: remembers blocked writes per conversation, keyed `[tool, object id]`. After N tiny blocks on the same key since its last execution, it may set the domain's transfer fact true (the "transfer escape").
Interface: `write_tools(domain)` (reads `tool_table.json`); `write_tools_from(o)`; `object_id_paths_from(o)`; `transfer_fact_from(o)`; `write_key(domain, tool, args, writes=None, id_paths=None) -> [tool, id] | None`; `kstr(key)`; `memory_of(conv) -> list` (on `conv.v4_blocks`); `executed_positions(...)`; `escape_candidate(domain, blocks, history, writes, minimum=ESCAPE_MIN_TINY, id_paths=None)`; `record_block(...)`; `mark_executed(blocks, v4, step_index)`.
Called by: guard/tracker.py.
Stage: **not needed by the spec**. Sec 6 does not describe a block memory or a transfer escape. If the lead wants it, it is a spec gap for 1e.

### 1.5 guard/record.py (160) — record layout
What: builds `rec["v3"]` and the v4 fields TGR's record carries. Scoring reads these keys from rows files.
Interface: `text_facts_of(doc) -> frozenset`; `v4_fields(asks, results, entries) -> dict` (reasks, unclear_allowed, missing, fast_path, ask_keys); `new_data(tool, args) -> dict`; `v3_part(version, switches, lazy, d, message, seconds) -> dict`.
Called by: guard/tracker.py. Read by scoring (other slice).
Stage: **guard host** (log format). The spec needs logs: "the guard logs every such allow", "logs the check as an empty window". The v4 key layout is not in the spec. Spec gap: the guard log format. Port S, rewrite not port.

### 1.6 guard/block_message.py (1628) — the block message from the rule
What: builds the text the agent gets when a step is blocked. Per failing fact it finds the parts that would flip it and writes evidence and advice lines. Much of it is retail/airline specific (payment descriptions, login, catalog, insurance, listing kinds).
Interface: `build(messages, domain, tool, args, violated_rules, facts, state, view, rule_table, rule_set, missing=None, fact_defs=None) -> str`; `build_message(...) -> str`; `build_simple(...) -> str`; `explain(...) -> dict` (the plan); `render(plan) -> str`; `advice_lines(items)`, `advice_class(items)`; `analyse_fact(domain, name, result, current, unknown, fact_defs=None)`; `part_ways(entry, result, current)`; `fact_evidence(...)`; `fact_advice(...)`; `kind_line(...)`; `missing_records(name, result, extra=None)`; `traced_reads(entry, pid, state, args, view, name)`; `action_text(domain, tool, args, v5=False)`; `request_tools`, `called_tools`, `user_quote`, `logged_in_user`, `record_owner`, `strict_no`, `payment_desc`, `payment_parts`, `safe_value`, `missing_line`, `clash_record`, `part_kind`, `expr_info`; `fact_definitions(domain, fact_defs=None)`, `use_fact_file(domain, source=None)`, `fact_file_path(domain)`, `tool_schemas(domain)`; text helpers `words`, `shown_value`, `jtext`, `path_text`.
Error: `MessageInputError(ValueError)`.
Calls vendor: `method_tgr.feedback` (TGR's actionable message), `method_tgr.rules.to_aspm`.
Called by: guard/tracker.py (`_feedback`, messages=rule); scoring/offline/message_check.py, offline_eval.py.
Stage: **not needed by the spec** as written. The spec does not describe the block message text. The guard must still send some message: vendor `fb.actionable` (TGR's own, $0) covers that. Spec gap: which message v5 sends. Recommend TGR's own (`messages=frozen`).

### 1.7 guard/arms.py (247) — the arm registry
What: `{arm name: factory}`. Every guard of a run or an offline check is built here. Arms: `none`, `direct`, `tgr_frozen`, `tgr_tracker_v4`, `tracker_v5`.
Interface: `build(arm, domain, *, mode='live', tools_info=None, answers=None, **switches) -> (guard, info)`; unknown arms are refused before import. `offline_guard(arm, domain, **switches)`; `register_offline(names=None)`.
v5 parts: `v5_files(domain, data_dir=None) -> {dir, o, rules_dir, rule_table, facts, questions}`. Files under `data/v5/<domain>/`: `O.json` (else `O0.json`), `rule_set.json`, `rule_table_<domain>.json`, `facts.json`, `questions.json`, optional `policy.txt` (gives "today"; missing means today is None and facts that need it block). `build_v5_tracker(domain, tools_info, answers, *, mode, data_dir=None, **kw)`: validates facts against O kinds, refuses v4 helpers in a v5 facts file, refuses a non-v5 answers hook (`answers.v5_doc is True` required). `offline_v5_source(domain, o, policy_text=None)`: state source with `.label` in (`rebuilt`, `empty_db`). `_env_package_missing(domain, e)`: only a `FileNotFoundError` under `envs/<domain>/`, or a `ModuleNotFoundError` of the package itself, means "no package". `v4_helpers_used(fdoc, scope_helpers)`.
Calls vendor: `repro_online.guards.build('none', ...)`.
Called by: runner/run.py, runner/answers.py, scripts/v5_e2e.py, scoring/offline/*.
Stage: **runner** (arm selection) and **env loader** (`_env_package_missing`, `offline_v5_source`). The v5 file set and the empty-db rule are spec (sec 6 end; sheet 6.7). Port: v5 parts S; v4 arms dropped.
Paid: `direct` and `tgr_frozen` live arms are paid (see 1.8, 1.9).

### 1.8 guard/direct.py (62) — the `direct` baseline arm
What: the partner's DirectGuard (one LLM call per step with the whole policy), with a sha256-checked policy loader.
Interface: `direct_guard(domain, effort='medium')`; `load_policy(domain) -> str` (`data/policies/<domain>_wiki.txt`); `DirectInputChanged(RuntimeError)`; `sha256_bytes(b)`.
Calls vendor: `repro_online.guards.DirectGuard`.
Called by: arms.py, runner/run.py.
Stage: **not needed by the spec** (a baseline arm). **PAID: one LLM call per agent step.**

### 1.9 guard/frozen_tgr.py (233) — the frozen TGR baseline
What: the partner's TGR unchanged, online with its own judge, offline with given judge values. Also rebuilds the judge prompt and cache key to read saved judge answers.
Interface: `build_online(domain, tools_info, rules_dir=None) -> (guard, info)`; `build_offline(domain, rules_dir=None) -> GivenJudgeTGR`; `class GivenJudgeTGR(TGR)` with `set_given(judged)`, `asked()` (its `_judge` raises `RuntimeError` when no values were given); `config() -> TGRConfig`; `judge_names(tgr, circuit)`; `judge_prompt(tgr, history, a_text, circuit, names) -> (system, user)`; `judge_cache_key(system, user, model, effort, max_output_tokens=None)`; `judge_evidence_from_cache(tgr, cache_dir, history, rec, model)`; `own_judge_values(rec)`, `own_judge_answer(...)`, `saved_judge_answer(rec)`, `feedback_of(rec)`; `rules_dir_of(domain)`, `tools_sha256`, `sha256_file`.
Calls vendor: `method_tgr.prompts`, `method_tgr.runtime` (TGR, TGRConfig, JUDGE_SCHEMA, load_rule_set), `repro_core.llm.llm_config` (reads `repro_core/config.json`), `repro_core.taubench_steps.render_history`, `repro_online.guards.make_step`.
Called by: arms.py, runner/run.py, offline_base.py, scoring/offline/rebuild_check.py.
Stage: **not needed by the spec** (baseline). `GivenJudgeTGR` is a useful pattern for a $0 test double of TGR. **PAID: `build_online` builds a TGRGuard whose `_judge` makes LLM calls.**

### 1.10 guard/offline_base.py (698) — saved-check reader for offline eval
What: iterates saved conversations and guard checks of the eval-v2 data sets. Runs a registered guard on one saved check with the saved judge values and compares with the saved decision. Enforces the train/val/test split.
Interface: `iter_conversations(datasets=None, part=None, counts=None)`; `iter_checks(datasets=None, judged_only=False, part=None)`; dataclasses `DatasetSpec`, `SavedConversation`, `SavedCheck` (`.history`, `.msg`, `.tool`, `.args`, `.state`, `.saved_judge()`, `.saved_decision`, `.blocked`, `.cap_override`, ...); `register_guard(name, factory, replace=False)`, `guard_for(name, domain)`; `run_guard(tgr, history, msg, n_exec, past, judged) -> rec`; `decide(check, guard=None, judged=None)`; `compare_with_saved(check, result)`; `miss_class(check, cmp, error=None)`; `split_name`, `side_of`, `length_bin`, `history_length`, `call_of(msg)`, `load_splits`, `cache_of_run_file`.
Errors: `ForbiddenTestGroup`, `DataProblem`, `NotDecidable`, `RunFileConflict`.
Reads: saved `episodes.jsonl` / `run_*.json` under `output/eval_v2`, `output/online`, `splits.json`, the judge cache under `output/_llmcache`.
Calls vendor: `method_tgr.runtime.Conversation`, `repro_core.taubench_steps` (`_args`, `render_history`), `repro_online.guards.make_step`.
Called by: scoring/offline/* (labels, walk, message_check, offline_eval).
Stage: **offline replay**, but only the "feed a saved conversation step by step" core. The data-set registry, splits and v4 comparison are not needed. Port S for the core, rest dropped.
Paid: none (reads caches only).

### 1.11 guard/data_manifest.py (324) — sha256 freeze of eval-v2 data
What: writes and checks a `sha256sum`-format manifest of eval data and refuses runs that touch the test group.
Interface: `check_manifest(manifest_path=None, root=None, expected_sha256=...)`; `read_manifest`, `write_manifest` (refuses if the file exists), `format_manifest`, `build_entries`, `load_splits`, `task_groups`, `run_file_ok`, `group_stats`, `sha256_file`, `group_of`. Errors `FrozenError`, `ManifestMissing`, `ManifestChanged`. File: `data/manifests/eval_v2_data.sha256`.
CLI `python -m tracker.guard.data_manifest --build|--check`. Exit: 0 ok; 1 check failed; 2 build refused (manifest exists).
Called by: fact_file.py, rule_table.py, runner/run.py, scoring/offline/*.
Stage: **not needed by the spec** (sec 8 proof gates are void per plan).

### 1.12 guard/schema.py (15)
Paths and agent / branch maps for offline readers. Constants only. **Not needed.**

## 2. facts/

### 2.1 facts/expr.py (405) — the expression language
What: validator for the "lookup format" (a Python subset, checked with `ast`), the name bindings and the arithmetic step. v5 added arithmetic and `min max abs round exists`.
Interface: `parse(expr) -> ast.Expression`; `validate(expr, kinds=None) -> dict` (info: names, helpers, kinds); `bindings(state, args=None) -> dict`; `arith(op, a, b=None)`; `domain_kinds(domain)` (reads `data/tool_table.json`, v4 data).
Constants: `FUNCTIONS` = db(2), db_all(1), shown(2), shown_all(1), events(0-1; kw tool, ok), date, len, sum, any, all, min(1-2), max(1-2), abs, round(1-2), exists. `VALUES = (args, today)`. `KIND_FUNCTIONS` (first arg a kind constant). `ARITH`, `ARITH_SYMBOLS`.
Errors: `LookupFormatError(ValueError)`, `LookupEvalError(RuntimeError)`.
Called by: fact_eval.py, block_message.py; extract/language_spec.py, ontology.py, stage2_facts.py; scoring.
Stage: **formula language**. Sec 9.2: "The formula language is v4's, with the additions." Port M. `domain_kinds` must come from O, not tool_table.

### 2.2 facts/fact_eval.py (1038) — the fact evaluator
What: helper registry, fact-expression compiler (validate, rewrite field access so missing args / objects / fields map to blocking value or `if_nonexistent`), combine parser, `CheckContext` for helpers, and `evaluate()`.
Interface:
- Registry: `register_name(name, func, min_args, max_args, keywords=(), source=None, doc='') -> Helper`; `unregister_name`; `registered_names()`; `register_all()` (idempotent); `class Helper(NamedTuple: name, func, min_args, max_args, keywords, source, doc)`; `class HelperScope(helpers, override=())` + context manager `scoped(scope)` (per-O helper set; used by v5).
- Compile: `validate_expr(expr, kinds=None, values=()) -> dict`; `compile_expr(...) -> (code, info)` (cached by text, kinds, values, registry version); `compile_entry(entry, name, kinds=None) -> {part id: (code, info)}`; `helper_use_problems(part_source, helpers)`; `wrap_args(x)`.
- Combine: `parse_combine(text) -> tree` (grammar: OR / AND / NOT over part ids, parentheses); `combine_ids(tree)`; `combine_value(tree, values) -> bool | None`.
- Eval: `evaluate(entry, state, args=None, view=None, answers=None, *, name=None) -> dict` with keys `value` (always bool), `source`, `how` (combine | blocking_value), `parts` ({pid: value, source, who, reads, how, detail, notes}), `items` (for_each), `deciding_item`, `evidence`, `reads`, `problems` ([{kind, part, item, detail}]), `problems_ignored`. `blocking_result(entry, kind, detail='', *, name=None)`. `effective_who(entry, part)`; `must(obj, what)`; `initial_db(domain)` (τ-bench start data).
- `class CheckContext` (the only thing a helper sees): `.of(state, view, args, domain, answers)`, `.note`, `.arg`, `.call_args`, `.view`, `.maybe_view`, `.answers`, `.tool`, `.db(kind, oid)`, `.initial_db`, `.ask_first_yes(qid, candidates, **kw)`.
- `class RecordingState(state)`: wraps a State and logs reads (`db_get`, `shown_get`, `db_all`, `shown_all`, `events_where`).
- Errors: `NotDefinedYet`, `UnknownName(LookupFormatError)`, `FactEvalError(LookupEvalError)`, `MissingInput`, `UseBlockingValue(detail, kind)`, `MissingArgument`, `MissingField`, `MissingObject` (part takes `if_nonexistent`), `CombineError`.
- Constants: `SOURCES = (database, event, arguments, structure, question)`; `ITEM = "item"` (for_each).
Called by: nearly every piece in this slice; extract/* (v5); questions/questions.py; scoring/offline/*.
Stage: **fact eval** (core) and **formula language** (validator, rewrite, runtime error table of sec 4). Port L. This is where the sec 4 "blocking value" rows (None compares, division by zero, huge numbers, NaN, bool not a number) live. Sheet 9.2 notes v5 edited this engine.
Paid: none in the code. `CheckContext.ask_first_yes` and question parts call the answers hook, which may be paid.

### 2.3 facts/fact_file.py (391) — load and validate fact files
What: loads a facts doc and lists its problems against the rule set, the rule table and the known kinds.
Interface: `load_facts(domain, path=None) -> dict`; `validate(doc, domain, *, rule_set=None, rule_table=None, kinds=None, partial=False) -> [problem str]`; `validate_entry(fact, e, sentences, rule_info, kinds=None)`; `validate_part(fact, pid, part, fact_sources, kinds=None, values=())`; `fact_rules(rule_table) -> {fact: {rules, blocking}}`; `summary(doc)`; `facts_path(domain)`, `rule_table_path(domain)`.
Format (v4 schema 1): top `_about, domain, schema_version, facts` (+ `part`); fact `sources, parts, combine, start, update, who, evidence, policy, rules, blocking_value, missing, reading, fixed, reason, v2` (+ `for_each {arg, if_empty}`); part `source, plain, expr, question, about` (+ `if_nonexistent`, `who`). `WHO = (agent, ask, user_only, none)`.
CLI `main(argv)`. Exit: 1 if problems, else 0.
Called by: tracker.py, arms.py; extract/stage2_facts.py; scripts/v5_smoke.py, v5_standin.py; scoring.
Stage: **Stage 2 output check** and **fact eval** (loader). Port M. Many v4 fields (`reading`, `v2`, `who`, `start`, `update`) are not in `specs/O_format.md`-era v5 facts; the v5 contract should define its own schema and drop these.

### 2.4 facts/rule_table.py (305) — the rule table
What: for each rule and each true/false combination of its facts, whether the rule holds and every smallest flip set. Gives each fact's blocking value.
Interface: `build_table(rule_set) -> dict`; `build_for_path(rule_set_path)`; `rule_entry(rule, aspm, sentences, dispositions)`; `holds(formula, action_predicates, action, values) -> bool`; `polarity(tree) -> {atom: {+1, -1}}`; `smallest_flip_sets(test, facts, values)`; `combinations(facts)`; `flip`; `counts`; `render(table)`; `rule_set_paths(rules_dir)`, `table_path(name, out_dir)`; `sha256_*`.
Calls vendor: `method_tgr.rules` (formula parse, `to_aspm`).
CLI `main(argv)`. Exit 0.
Called by: extract/stage2_facts.py, stage2_rules.py; scoring.
Stage: **Stage 2 (compile)** writes it; **guard host** reads it. Sec 5: "Code fills the blocking value, the rules and the missing-row value." Port M. Depends on vendor `method_tgr.rules` parsing.

### 2.5 facts/tool_check.py (363) — τ-bench write tool as a label
What: runs a pending write call on a deep copy of the state's database and labels which tool-internal check failed.
Interface: `check(state, call=None, keep_output=False) -> dict`; `run_on_copy(state, tool, args)`; `which_check(tool, output, args)`; `label_output(state, tool, args, output)`; `is_write_tool(domain, tool)` (reads `tool_table.json`). Error `NotAWriteTool(ValueError)`. Constants are retail/airline check names.
Called by: scoring (labels, message_check, metrics, audit).
Stage: **not needed by the spec**. It is a v4 scoring label with per-domain tables.

### 2.6 facts/helpers_db.py (288), helpers_code.py (390), helpers_go_ahead.py (619), info_classes.py (468) — v4 domain helpers
What: hand-written helpers for retail and airline: login user, price difference, bag math, airport forms, trip fit, go-ahead anchors and clash checks, payment-method forms, compensation, disclosure classes. Each module has `register()` / `register_helpers()` (idempotent) and a `HELPERS` table. Helpers take `ctx: CheckContext` first.
Generic bits worth keeping as ideas: `helpers_db.pairs`, `distinct`, `starts_with`, `list_arg`, `looked_up`.
Called by: fact_eval.register_all (BUILTIN_HELPERS), block_message.py, message_view.py.
Stage: **not needed by the spec**. Sec 9: per-domain data is "None" and the model writes helpers. v5's `build_v5_tracker` already refuses any v4 helper in a v5 facts file.

## 3. state/

### 3.1 state/state.py (505) — the rolling state and replay
What: the state before a step: a database copy, objects shown in tool outputs, events (executed calls with ok / fail), today. `Tracker` builds it by feeding chat messages and replaying each executed call with τ-bench's tool code.
Interface:
- `class State(domain, db, kinds=None, today=None)`: `db_get(kind, oid)`, `db_all(kind)`, `shown_get(kind, oid)`, `shown_all(kind)`, `events_where(tool=None, ok=None)`, `add_shown(...)`, `summary()`; attribute `pending` = `{tool, args, kind}`.
- `class Tracker(domain, strict=False, db=None, kinds=None, spec=None, today=None)`: `feed(messages)`, `feed_message(msg)`, `finish() -> State`, `apply_call(tool, args, saved=..., step=None, tool_call_id=None, args_error=None)`.
- `build_state(history, action=None, domain=None, strict=False) -> State`; `walk(executed, domain=None, stops=None, strict=False)` (many steps in one pass).
- `load_db(domain)`; `run_tool(domain, db, name, args)`; `is_failure(output) -> bool` (not text, or starts with "Error" / "Unknown action"); `outputs_equal(replayed, saved)`; `parse_output(domain, tool, args, output, spec_table=None)`; `normalize_action(action)`; `infer_domain(history)`; `policy_today(domain)`, `today_from_text(text)`, `parse_date(text)`; `tool_table()` (reads `data/tool_table.json`).
- Error: `ReplayMismatch` (strict only).
Called by: fact_pass, block_message, offline_base, block_memory, expr, live_db, tool_check; scoring/offline/walk.py.
Stage: **state** and **offline replay** (sec 6: "Offline ... recreates the database by replaying the saved conversation's tool calls with the environment's own tool code"). `is_failure` is the spec's "done" test (sec 6 step 1). Port M. Kinds and tool spec must come from O (`kinds_from_o`, `spec_from_o`), not `tool_table.json`.
Paid: none. Runs local τ-bench tool code.

### 3.2 state/live_db.py (185) — the live database as a state source (v5)
What: reads the database the env holds at the moment of the check. A thread-local binding carries the env.
Interface: context manager `bind(env_or_data)`; `current_db()`; `class LiveState(State)` (`db` read through `provider` at every read); `class NoReplayTracker(Tracker)` (never runs a tool); `kinds_from_o(o)`; `spec_from_o(o)`; `build_live_state(history, action=None, domain=None, provider=current_db, o=None, policy_text=None, today=None) -> LiveState`; `live_source(domain, provider=current_db, o=None, policy_text=None, today=None) -> callable(history, tool, args) -> State`; `offline_source()`. Error `NoLiveDb`.
Called by: arms.py, runner/run.py (binds the env around each episode).
Stage: **state** (online). Sec 6 and 9: the guard reads the live database. Port S.

### 3.3 state/tau_copy.py (153) — τ-bench loader without import
What: loads τ-bench's tool classes and data files from the installed package as files, without importing the package (whose `__init__` imports litellm). Also reads policy texts.
Interface: `tools(domain) -> {name: Tool class}`; `tools_info(domain) -> [schema]`; `load_data_fresh(domain)`; `preload(domain)` (main thread, before workers); `policy_path(domain)`, `policy_text(domain)` (`data/policies/`). Constants `PKG_DIR`, `ENVS_DIR`.
Called by: state.py, arms.py (`_env_package_missing`), runner/run.py.
Stage: **env loader**. Sec 6 end: "no package" means the env folder does not exist; any other load error stops the guard. Port S.
Paid: none, by design. It exists so that loading tools does not import litellm. The rebuild should keep that property and test it.

## 4. view/ and env.py

### 4.1 view/message_view.py (1258) — message view, text helpers, screens
What: the core is `MessageView`: one `Entry` per message of the executed history with refs, role, text, normalized text, and tool call info. The rest is v4 retail/airline helpers (screens, payment forms, `me()`, compensation, airports, bag counts).
Core interface: `build_view(history, pending=None, state=None, domain=None) -> MessageView`; `class Entry(ref, role, text, hist_index, tool=None, args=None, ok=None, call_id=None, call_index=None, call_text=None)` with `.norm`, `.plain`; `class MessageView`: `text(ref)`, `norm(ref)`, `plain(ref)`, `role(ref)`, `refs(role)`, `user_refs()`, `agent_refs()`, `tool_refs()`, `data_tool_refs()`, `prefix(n_history, pending=None, state=None)`; `reconstruct(view)`; `is_failure(output)`; `register_all()`.
Domain part: `user_typed`, `tool_output_has`, `obtained`, `user_messages`, `reply_after`, `is_strict_no`, `screen_text`, `screened_user_messages`, `screen_reply`, payment helpers, `me`, airline compensation helpers, `call_key_ids`, `call_details`, ...
Called by: fact_pass, block_message, listing, helpers_*, info_classes; extract/window.py (v5 window rule); questions/questions.py; scoring.
Stage: core → **guard host** (the window rule of sec 6 needs user / agent messages with tool calls removed, and the pending reply). Port S for the core. Domain part: **not needed by the spec**.

### 4.2 view/listing.py (1043) — "details listed" check
What: v4 retail/airline check that the agent listed each detail of a write before it ran.
Interface: `register_helpers()`; `h_listing_ok`, `h_listing_missing_count`, `h_listing_window`, `h_listing_anchors`, `h_listing_reason_ok`, `h_listing_reason_candidates`; `line_specs`, `line_present`, `listing_missing`, `span_refs`, `payment_check`, `payment_named`, ...
Calls `tracker.questions`.
Stage: **not needed by the spec** (per-domain; the v5 confirmation question replaces it).

### 4.3 view/text_forms.py (214) — text normalization
What: pure text functions. No view, no state.
Interface: `to_text`, `deaccent`, `normalize` (accents, quotes, markdown removed, spaces collapsed, lower case), `plain` (as normalize, case kept), `form_re(form, case=False)`, `has_form(norm_text, form)` (whole token), `form_spans`, `scalar`, `value_forms`, `dates_in`, `month_days_in`, `text_has_value`, `text_names_date`; date pattern constants.
Called by: message_view.py.
Stage: **guard host** helpers. The window rule needs whole-token, case-ignored id matching with its own token rule (sec 6 step 3: no letter, digit or "_" next to the id). v4's `form_re` treats "_" differently for letters-only forms. So do not port blindly; the contract must state the sec 6 rule. Quote check needs "word for word inside one message"; the spec does not say whether normalization applies. Spec gap for 1e. Port S.

### 4.4 tracker/env.py (142) — paths and import setup
What: the one place for paths, interpreters and `sys.path` setup. Standard library only.
Interface: constants `ROOT`, `DATA`, `OUTPUT`, `VENDOR`, `TGR_ROOT` (vendor/tgr), `VENV_PY`, `OUT_STEPS`, `DOMAINS`, `RUNS`; `data(*parts)`, `out(step, *parts)` (unknown step raises `ValueError`); `tau_bench_dir()`; `setup_imports(kind)` with kind `tgr` (puts vendor/tgr at `sys.path[0]`) or `tau` (appends venv site-packages); `python(kind='tau')`; `child_env(**extra)` (PYTHONPATH, PYTHONHASHSEED=0); `rule_set_path(domain)`, `episodes_path`, `steps_path`.
Env vars read: `TAU_BENCH_DIR`, `TRACKER_PY`. Env var set: `LITELLM_LOCAL_MODEL_COST_MAP=True` (setdefault; stops litellm fetching prices over the network).
Called by: 29 import sites (runner, scoring, extract, scripts, this slice).
Stage: **env loader** (paths and import roots). Port S. `setup_imports("tgr")` is the hook the $0 conftest should wrap: after it, vendor code is importable and its LLM clients can be built.

## 5. vendor/tgr seams

No vendor file imports tracker code. All calls go one way at import time (tracker → vendor). At run time vendor calls back through overridden methods.

### 5.1 method_tgr/runtime.py (159) — TGR, the host the tracker subclasses
`TGRConfig` (dataclass): `actionable_feedback=True`, `judge_effort='medium'`, `aux_effort='low'`, `epsilon=0.1`, `history_chars=24000`, `gibbs_threshold=16`, `attempts=3`.
`Conversation` (dataclass): `trace: list` (v4 adds `v4_blocks`).
`TGR(rule_set, tools, config)`: `step(conv, step) -> rec` (retries up to `attempts`), `_step`, `_actions`, `_judge`, `_feedback`, `commit(conv, rec)`, `_finish`. `load_rule_set(path)`.
Hook points v4 overrides: `_judge` (fact values), `_feedback` (message), `_step` (record parts), `commit`.
Rule set format: needs `flags.a`, `flags.b`, `predicates`, rules (parsed by `method_tgr.rules.to_aspm`).
**PAID paths inside TGR:**
- `_judge` → `method_tgr.llm.structured(stage="tgr_judge")`. v4 overrides it; the frozen arm does not.
- `__init__` when `rule_set.flags.a` is False → `repro_runtime.vocab.build(...)` (LLM).
- `_actions` when `flags.a` is False → `repro_runtime.extract.extract(...)` (LLM).
- `_feedback` when `config.actionable_feedback` is False → `repro_runtime.calls.structured(stage="explain")` (LLM).
So a v5 rule set must carry `flags.a = True` and the config must keep `actionable_feedback = True`, or the host makes paid calls. The contract should assert both.

### 5.2 method_tgr/rules.py (267), feedback.py (50)
`rules`: formula parsing, `to_aspm(rule_set)`, `RESPOND`. Used by tracker.py, block_message.py, rule_table.py. $0.
`feedback.actionable(kind, name, violated, aspm, current, judged, predicates) -> str`: TGR's own block message. $0.
Stage: **guard host** and **Stage 2** (rule parse). Keep as vendor, unchanged.

### 5.3 repro_runtime/mln.py (114)
`mln.decide(aspm, circuit, action, current, past, epsilon, gibbs_threshold)`: the allow / block decision. $0. Runs inside `TGR._step`. Stage: **guard host**. Spec gap: sec 6 says a broken rule blocks; TGR blocks by `P(µ=1) − P(µ=0) ≥ −ε` over the trace. The contract must say whether v5 uses mln or plain "any rule false blocks".

### 5.4 repro_core/taubench_steps.py (82), repro_online/guards.py (121), repro_online/episode.py (126)
- `Step` dataclass; `make_step(executed, msg, index) -> Step` (kind `tool_call` or `respond`, history = executed messages only); `render_history(history, max_chars=None)`; `_args(raw)`.
- Guard protocol used by the episode loop: `new_episode() -> state`, `check(state, executed, msg, index) -> rec`, `commit(state, rec)`. Classes `NoGuard`, `DirectGuard` (**PAID**), `ShieldGuard` (**PAID**), `TGRGuard` (**PAID** judge). `build(name, domain, tools_info, rules_dir=None)`.
- `run_episode(env, agent_completion, tools_info, wiki, guard, task_index, max_num_steps=30, cap=3)`: a blocked call is not executed; its tool reply is `rec["feedback_text"]` (default "BLOCKED by policy guardrail."); after `cap` consecutive blocks the next attempt runs (`cap_override`). **PAID**: `agent_completion` and the τ-bench user simulator.
Stage: **runner** (other slice owns the runner; listed here because the guard must speak this protocol).

### 5.5 LLM clients (all PAID)
- `utility/utils.py`: module-level `client = OpenAI(base_url=endpoint, api_key=token_provider)` with Azure Managed Identity. Also imports `anthropic`. Importing this module builds the client.
- `policy_pipeline/llm.py`: `_get_client()` imports `utility.utils`; `LLM.call(stage, system, user, schema, schema_name, effort, sample)` → `client.responses.create`. Disk cache by key; a hit makes no call.
- `repro_core/llm.py`: `llm_config()` (reads `repro_core/config.json`), `structured_llm(raw_dir)`, `run_tool_loop(...)` → `client.responses.create`.
- `method_tgr/llm.py`: `structured(meter, *, stage, system, user, schema, schema_name, effort, max_output_tokens=None)`.
- `repro_runtime/calls.py`: `shared_llm()`, `structured(...)`, `Meter`.
- `repro_core/taubench_run.py`: `make_completion(role)` → `client.chat.completions.create`; patches τ-bench `completion` for agent and user.
- `exp_core/models.py`: `base_client()`, `make_completion(role_name)`, `run_tool_loop(...)`.
- τ-bench package itself: user simulator calls `litellm.completion` unless patched.

## 6. $0 guard: what it must cover (input for the conftest)

1. Block import or construction of `utility.utils` (or make `policy_pipeline.llm._get_client`, `exp_core.models.base_client`, `repro_core.taubench_run.make_completion` raise). Managed Identity means unset keys do not help.
2. Block `openai.OpenAI`, `openai.AzureOpenAI`, `anthropic.Anthropic` construction and `litellm.completion`.
3. Block sockets (network). This also catches `ManagedIdentityCredential` token fetches (they hit the IMDS endpoint 169.254.169.254).
4. Assert TGR host config: `flags.a is True`, `actionable_feedback is True`. Otherwise TGR calls vocab / extract / explain.
5. Disk LLM caches (`output/_llmcache`, the `cache_dir` in `repro_core/config.json`) turn a call into a file read. A cache miss is a paid call. Tests must not depend on a cache being warm.
6. The answers hook (questions slice) is the v5 run-time paid path. It must refuse unless a file backend is used.

## 7. Spec gaps found in this slice (for 1e)

- Block message text: v4 has three modes; the spec names none. Recommend TGR's own `feedback.actionable`.
- Decision rule: TGR's `mln.decide` with epsilon over the trace vs "any rule false blocks". Not stated.
- Lazy question skip (only ask when the rule is not decided by code items). Not stated.
- Block memory and transfer escape. Not in the spec. Recommend drop.
- Guard log format (what "the guard logs" means: file, keys). Not stated.
- Quote check normalization (exact bytes vs normalized text). Not stated.
- Id token rule: v4 `text_forms.form_re` differs from sec 6 for letters-only forms around "_". The spec rule wins; flag so no one ports v4's.

## 8. Table

| piece | lines | needed by stage | port size |
|---|---|---|---|
| guard/tracker.py | 630 | guard host | L |
| guard/session.py | 187 | guard host, offline replay | S |
| guard/fact_pass.py | 230 | guard host | M |
| guard/block_memory.py | 176 | not needed (not in spec) | — |
| guard/record.py | 160 | guard host (log; rewrite) | S |
| guard/block_message.py | 1628 | not needed (use TGR's own message) | — |
| guard/arms.py (v5 parts) | 247 | runner, env loader | S |
| guard/direct.py | 62 | not needed (baseline; PAID) | — |
| guard/frozen_tgr.py | 233 | not needed (baseline; PAID online) | — |
| guard/offline_base.py | 698 | offline replay (core only) | S |
| guard/data_manifest.py | 324 | not needed (proof gates void) | — |
| guard/schema.py | 15 | not needed | — |
| facts/expr.py | 405 | formula language | M |
| facts/fact_eval.py | 1038 | fact eval, formula language | L |
| facts/fact_file.py | 391 | Stage 2 check, fact eval loader | M |
| facts/rule_table.py | 305 | Stage 2, guard host | M |
| facts/tool_check.py | 363 | not needed (v4 scoring label) | — |
| facts/helpers_db.py | 288 | not needed (v4 domain) | — |
| facts/helpers_code.py | 390 | not needed (v4 domain) | — |
| facts/helpers_go_ahead.py | 619 | not needed (v4 domain) | — |
| facts/info_classes.py | 468 | not needed (v4 domain) | — |
| state/state.py | 505 | state, offline replay | M |
| state/live_db.py | 185 | state (online) | S |
| state/tau_copy.py | 153 | env loader | S |
| view/message_view.py (core) | 1258 | guard host (window, quote) | S |
| view/listing.py | 1043 | not needed (v4 domain) | — |
| view/text_forms.py | 214 | guard host (token match) | S |
| env.py | 142 | env loader (paths, imports) | S |
| vendor method_tgr runtime/rules/feedback | 476 | guard host (keep as vendor) | — (kept) |
| vendor repro_runtime/mln.py | 114 | guard host (if mln kept) | — (kept) |
| vendor LLM clients (utility, policy_pipeline, repro_core/llm, method_tgr/llm, calls, exp_core/models, taubench_run) | ~900 | $0 guard target (PAID) | S (guard only) |

Totals for the slice: 12,357 lines. Files with a needed part: 6,748 lines. Only the core of message_view.py and offline_base.py is needed, so the real port is smaller. Files not needed at all: 5,609 lines, almost all v4 per-domain code and baselines.
