# v5 rebuild: module map (step 1b part 1)

Design lead, 2026-12-19. Gap ids (G, C, X, U) are settled in `gaps_resolved.md`. Drafter briefs: `drafter_briefs.md`.
Spec audit, 2026-12-19: interface cells of rows 3, 8, 17, 20, 21 rechecked against code at HEAD; the other rows were not rechecked. Call edges are in section 2a. The truth for an interface is the "Interface" section of `contracts/<module>.md`.

## 1. Package layout
- Code: `predicate_correctness/v5/`. Tests: `predicate_correctness/tests/v5/`.
- Name `v5`: it matches `tests/v5/` and `output/v5_*`. `tracker` named v4, which is deleted.
- `pyproject.toml`: `name = "v5"`, `include = ["v5*"]`, add `[tool.pytest.ini_options] testpaths = ["tests/v5"]`. No dependencies (stdlib only).
- Build output: one run folder `predicate_correctness/output/<run>/`, guard input in `<run>/compiled/`. Nothing reads `data/v5/`.

## 2. Modules (21)

Opus-builder modules in phase 2 are marked **[Opus]**. The rest get a Sonnet or Opus-low builder by size.

| # | module | files under `v5/` | purpose | public interface (one line) | depends on |
|---|---|---|---|---|---|
| 1 | `paid_gate` **[Opus]** | `paid_gate.py` | $0 guard: socket/IMDS block, client and litellm refusal, TGR judge and user-sim stub, v4-data read tripwire, refusal counter | `install(*, forbid_reads=()) -> Gate`; `Gate.refused()`; `Gate.count()`; `refuse(what)`; `PaidCallRefused` | — |
| 2 | `envload` | `envload.py` | read DB tables, tool schemas, policy, today, env tool code; no `tau_bench` import; narrow "no package" rule | `load_domain(domain, *, env_root=None, policy_path=None) -> DomainInputs`; `EnvLoadError` | — |
| 3 | `ontology` | `ontology/__init__.py`, `ontology/names.py` | O model, load/save/validate, lookups, all naming rules | `ontology.load(path)`, `ontology.save(o, path)`, `ontology.validate(o, *, content_check)`, `ontology.from_dict(d)`; `o.tool/tool_by_real/item/kind`; `names.tool_names/type_name/item_name/is_name/RESERVED`; `OntologyFormatError` | — |
| 4 | `backends` | `backends.py` | one LLM seam; adapters file, fake, canned-draft, refused-real. `FileBackend` = the run-time file answer backend (user decision) | `Backend.complete(key, request) -> str`; `FileBackend`, `FakeBackend`, `CannedDraftBackend`, `RealBackend`; `AnswerPending`, `StaleAnswer`, `BackendError` | paid_gate |
| 5 | `tagger` | `tagger.py` | tag intake (table, tagger, none), tagger prompt, strict answer parse | `get_tags(domain, tool_schemas, *, table=None, backend=None) -> TagResult` | backends |
| 6 | `stage0` | `stage0.py` | types, id fields, FKs, tools, args, refers_to, owner, tag checks, layer-0 items, Stage 0 log | `build_o(inputs, tags) -> (O, log_lines)` | ontology, envload, tagger |
| 7 | `splitter` | `splitter.py` | chunks and global sentence ids | `split(policy_text) -> list[Chunk]`; `numbered(chunks) -> str` | — |
| 8 | `formula` **[Opus]** | `formula/check.py`, `evaluate.py`, `condition.py`, `language_spec.py` | expression checker, names used, evaluator with blocking-value rules, condition grammar, prompt language section | `check_expr(expr, scope)`; `names_used(expr, scope)`; `evaluate(expr, env, *, allow_value=False)`; `parse_condition/atoms/eval_condition/polarity`; `language_section()` | helpers, ontology |
| 9 | `helpers` | `helpers.py` | helper static check; run with deep copies; any error = blocking value | `check_helper(src, name, params)`; `HelperSet.from_o(o).call(name, args)` | — |
| 10 | `draft` | `draft.py` | lenient read, shape/field problems, apply to O, render question, logged fix-ups | `from_dict`; `validate_draft(d, o, chunk, rules)`; `apply_draft(draft, o, rules, chunk_id) -> Applied`; `render_question(item)`; `strip_runner_keys(d)`; `DraftError` | ontology, formula, helpers |
| 11 | `draft_checks` | `draft_checks/__init__.py`, `field_check.py` | check rounds: O merge, field check, args per rule, skips; stub/drop to fixpoint | `check_and_fix(draft, o, rules, chunk) -> Outcome` | draft, ontology, formula, helpers |
| 12 | `stage1` | `stage1/__init__.py`, `prompt.py` | per-chunk loop, Stage 1 prompt, status, lost chunks | `run_stage1(chunks, o, backend) -> Stage1Result` | splitter, draft, draft_checks, formula, backends, ontology |
| 13 | `stage2` | `stage2/rules.py`, `facts.py`, `questions_file.py`, `rule_table.py`, `files.py` | compile rules, facts, questions, rule table; owns `compiled/` formats; own cross-file check | `compile(o, rules, chunks) -> Compiled`; `write(c, dir)`; `load(dir)`; `check(c)` | ontology, formula, draft |
| 14 | `build` | `build.py` (`python -m v5.build`) | driver, run folder, clear old files, log, `warnings.jsonl`, `summary.json`, gates, exit codes, smoke mode | `run_build(cfg) -> BuildResult(exit_code, summary)` | envload, tagger, stage0, splitter, stage1, stage2, backends, paid_gate |
| 15 | `conversation` | `conversation.py` | parse tau-bench chat messages into talk, calls with outputs, steps; "done" test | `parse(messages) -> Conversation`; `.steps`, `.talk_before(i)`, `.executed_before(i)`; `is_done(output)` | — |
| 16 | `state` | `state.py` | DB at the check: live, rebuilt (replay), empty; shown, events, today, label | `source_for(inputs, o, *, live_env=None).at(conv, i) -> DbView` | envload, ontology, conversation |
| 17 | `window` | `window.py` | the six-step window rule | `windows(conv, step, pending, o, *, words=None) -> Windows`; `widen(ws, quote_from) -> Windows` | conversation, ontology |
| 18 | `questions` | `questions.py` | run-time question flow: 2-call table, quote check, on_unclear, empty window, set answers, cache, run-time prompt | `ask(entry, pending, windows, backend, *, set_answer=None, cache=None) -> QResult` | backends, conversation, window |
| 19 | `fact_eval` | `fact_eval.py` | evaluate compiled facts: code, question, skip, log_event, stub parts; fault = blocking value | `FactBook(compiled, o, helpers).evaluate(names, ctx) -> {name: FactResult}` | formula, helpers, questions, window, state, stage2 |
| 20 | `guard` **[Opus]** | `guard.py` | real name → O action, select rules, evaluate, allow/block, check log; episode protocol object | `Guard.load(dir, *, backend, state_source, words=None)`; `.check(conv, step, set_answers={}) -> CheckRecord`; `EpisodeGuard.new_episode()`, `.check(state, executed, msg, index, pos=0, replies=()) -> dict`, `.commit(state, rec)`; `online_guard(guard, *, make_conversation=None)`; `GuardLoadError` | stage2, ontology, fact_eval, state, window, questions, conversation, helpers |
| 21 | `replay` | `replay.py` (`python -m v5.replay`) | offline driver over saved conversations, pending rounds, e2e harness, live-DB bind seam | `replay(convs, guard, *, out_dir, expect=None, set_answers=None, backend_name="file", gate=None, gate_start=None) -> ReplayResult`; `load_saved(path, *, select=None, domain=None)`; `bind_live(inputs, o, env)` | guard, state, envload, conversation, backends, paid_gate |

Opus reasons, one line each:
- `paid_gate`: a missed path costs money; Managed Identity works with no key, and audit hooks are permanent and process-wide.
- `formula`: dozens of exact blocking-value rows (None, NaN, overflow, bool not a number) and build-vs-run agreement; small slips fail open.
- `guard` (with `fact_eval`, same builder): allow/block, blocking-value twins and the polarity of question answers decide every fail-open case.

## 2a. Call edges (code at HEAD)

One edge per line. `A -> B` means module A uses module B.
Plain edge: A imports B at run time. Edge marked `(passed in)`: A imports B only under `if TYPE_CHECKING:`, and gets the B object as an argument.
Source: the `import` lines of `predicate_correctness/v5/` at HEAD (2026-12-19), read with Python `ast`. These edges win over the "depends on" column of section 2.
No v5 import: `paid_gate`, `envload`, `ontology`, `helpers`, `splitter`, `conversation`.

Base:
backends -> paid_gate
tagger -> backends (passed in)
formula -> helpers
formula -> ontology

Build chain (stage0 -> stage1 -> stage2, driven by build):
stage0 -> ontology
stage0 -> envload (passed in)
stage0 -> tagger (passed in)
draft -> formula
draft -> helpers
draft -> ontology
draft -> splitter (passed in)
draft_checks -> draft
draft_checks -> formula
draft_checks -> ontology
draft_checks -> splitter (passed in)
stage1 -> backends
stage1 -> draft
stage1 -> draft_checks
stage1 -> formula
stage1 -> ontology
stage1 -> splitter
stage2 -> formula
stage2 -> ontology
stage2 -> splitter
stage2 -> draft (passed in)
build -> paid_gate
build -> envload
build -> backends
build -> tagger
build -> stage0
build -> splitter
build -> stage1
build -> stage2
build -> formula
build -> ontology

Run side (into guard):
state -> formula
state -> conversation (passed in)
state -> envload (passed in)
state -> ontology (passed in)
window -> conversation (passed in)
window -> ontology (passed in)
questions -> backends
questions -> paid_gate
questions -> window
fact_eval -> formula
fact_eval -> helpers
fact_eval -> questions
fact_eval -> stage2
fact_eval -> backends
fact_eval -> paid_gate
fact_eval -> ontology (passed in)
fact_eval -> state (passed in)
fact_eval -> window (passed in)
guard -> conversation
guard -> fact_eval
guard -> formula
guard -> helpers
guard -> stage2
guard -> window
guard -> paid_gate
guard -> backends (passed in)
guard -> questions (passed in)
guard -> state (passed in)

Top:
replay -> guard
replay -> state
replay -> conversation
replay -> envload
replay -> ontology
replay -> backends
replay -> paid_gate

## 3. Fact ownership

Each F id has exactly one owner.

| module | fact ids |
|---|---|
| paid_gate | F8.5 (plus user decisions and inventory a §5–6, b §0) |
| envload | F6.96–F6.98, F0.2, F1.1, F9.2 |
| ontology | F3.1, F3.2, F3.5, F3.7–F3.10, F3.20–F3.23, F3.26, F3.28–F3.30, F3.32–F3.36, F3.40, F3.46, F3.61, F3.62, F3.90, F3.91, F3.95–F3.97, F7.10, F7.11, F1.2, F2.9 |
| backends | F2.24, F2.26, F2.27 |
| tagger | F3.47–F3.54, F3.63–F3.76, F3.80–F3.83, F2.4, F2.5, F9.3, F7.58 |
| stage0 | F3.3, F3.4, F3.6, F3.11–F3.19, F3.24, F3.25, F3.27, F3.37–F3.39, F3.41–F3.45, F3.55–F3.60, F3.77, F3.84–F3.89, F3.92–F3.94, F7.48, F0.3, F2.6–F2.8, F2.10, F2.45, F9.1 |
| splitter | F4.1–F4.11, F2.11 |
| formula | F4.27, F4.28, F4.64, F4.67–F4.94, F4.98–F4.100, F7.34–F7.37, F1.6, F9.5, F9.9, F9.11 |
| helpers | F4.109–F4.123, F4.127–F4.129, F6.18–F6.20 |
| draft | F4.15, F4.17–F4.26, F4.29–F4.61, F4.102–F4.104, F7.1–F7.7, F6.87, F2.12, F2.15 |
| draft_checks | F4.62, F4.65, F4.66, F4.108, F4.130–F4.139, F4.142–F4.146, F4.148–F4.150, F4.152, F4.155, F7.8, F7.9, F7.15, F7.16, F7.19, F7.21–F7.26, F7.31, F7.32, F7.51, F7.52, F7.65, F6.65, F0.4, F0.5, F2.25 |
| stage1 | F4.12–F4.14, F4.63, F4.95–F4.97, F4.101, F4.124–F4.126, F4.140, F4.141, F4.147, F4.154, F4.156–F4.161, F7.27, F7.29, F7.54–F7.57, F7.59–F7.63, F7.66, F0.8, F2.13, F2.14 |
| stage2 | F4.105–F4.107, F4.151, F4.153, F5.1–F5.36, F5.38–F5.41, F7.12–F7.14, F7.17, F7.53, F2.16, F2.20, F9.7 |
| build | F3.78, F3.79, F4.162, F5.37, F7.18, F7.20, F7.28, F7.30, F7.49, F7.50, F7.64, F7.67–F7.88, F0.1, F0.6, F0.7, F0.9, F1.7, F1.8, F1.10, F2.1–F2.3, F2.19, F8.1–F8.3, F8.7, F8.8, F9.13 |
| conversation | F6.33 |
| state | F6.5, F6.93–F6.95, F6.99, F6.100, F7.44, F9.6, F2.22 |
| window | F6.8, F6.9, F6.24–F6.32, F6.34–F6.60, F7.46, F7.47, F9.4 |
| questions | F6.6, F6.7, F6.61–F6.64, F6.66–F6.80, F6.82–F6.86, F6.88–F6.92, F7.38–F7.43, F2.23 |
| fact_eval | F6.4, F6.16, F6.17, F6.21–F6.23, F6.81, F7.33, F7.45 |
| guard | F3.31, F6.1–F6.3, F6.10–F6.15, F1.3–F1.5, F1.9, F1.11–F1.13, F2.21, F2.41–F2.44, F2.46, F9.8 |
| replay | F8.4, F8.6, F8.9 |
| void (no owner, plan "void spec lines") | F2.40, F8.10, F8.11, F9.12. F4.128 sits in `helpers` with nothing to check. |

Note: F4.16 and F9.10 do not exist in the facts files.

## 4. v4 pieces the spec needs

S < 200 lines, M 200–600, L > 600. Builders may read `v5-old`; test agents may not.

| v4 piece (inventory) | new module | port |
|---|---|---|
| vendor LLM clients; `answer_backends.block_network`; `runner/sandbox`, `write_guard`; `rebuild_check._NoLLM`; `walk.install_judge_counters`; `CallCounter` (a §5.5–6; b §0, 1.6, 1.8, 3.2) | paid_gate | S |
| `env.py`, `state/tau_copy.py`, `arms._env_package_missing` (a 4.4, 3.3, 1.7) | envload | S |
| `facts/expr.py` (a 2.1) | formula | M |
| `facts/fact_eval.py` compile, errors, blocking-value table (a 2.2) | formula | L |
| `facts/fact_eval.py` combine, entry eval, `HelperScope` (a 2.2) | fact_eval, helpers | M |
| `facts/rule_table.py` (a 2.4), with own condition parser | stage2 | M |
| `facts/fact_file.py` (a 2.3), v5-own schema | stage2 | S |
| `questions/questions.py` core (b 2.1) | questions | M |
| `answer_stores`, `SavedBackend`, errors (b 2.2–2.3); v5 FileBackend (b P7) | backends | S |
| `view/message_view.py` core (a 4.1); `state.is_failure` (a 3.1) | conversation | S |
| `view/text_forms.py` (a 4.3), rewritten to the section 6 token rule | window, questions | S |
| `state/state.py` replay/events/shown/today; `live_db.py`; `message_check.OwnDB` (a 3.1–3.2; b 3.2) | state | M |
| `guard/tracker.py`, `fact_pass.py`, `record.py` (a 1.1, 1.3, 1.5), rewritten, no TGR subclass | guard, fact_eval | M |
| `guard/session.py`, `arms.v5_files`, `offline_v5_source`; `offline_eval` loop; `offline_base` core; `run.py build_arm` + `live_db.bind`; `answers.make_v5_answers` (a 1.2, 1.7, 1.10; b 1.2, 1.5, 3.1) | replay | M |
| `scripts/v5_smoke.py`, `v5_standin.py` / `v5_e2e.py` (b 4) | build / replay | S |
| vendor `repro_online.episode`, `taubench_steps.make_step` (a 5.4) | used as is | — |
| vendor TGR, `mln` (a 5.1–5.3) | not used (U1) | — |

Dropped: block memory, block message builder, direct/frozen arms, data manifest, tool_check, v4 domain helpers, listing, call_text, soft stop, gates, safety, meters, locks, all scoring online/analysis/dev check, v4 ops scripts.

## 5. Lane order for phase 2

| wave | lanes |
|---|---|
| 0 | `paid_gate` + `tests/v5/conftest.py` (paid gate first) |
| 1 | `ontology`, `envload`, `splitter`, `helpers`, `backends`, `conversation` |
| 2 | `formula`, `tagger` |
| 3 | `stage0`, `draft` |
| 4 | `draft_checks` |
| 5 | `stage1`, `stage2` |
| 6 | `build` (Stage 0 to Stage 2 done) |
| 7 | `state`, `window`, `questions` (may start in wave 2 in worktrees; merge after 6) |
| 8 | `fact_eval` |
| 9 | `guard` |
| 10 | `replay` |
| 11 | end-to-end lane |
