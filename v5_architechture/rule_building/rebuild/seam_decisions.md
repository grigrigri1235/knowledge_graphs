# Seam decisions (step 1b merge, seam judge, 2026-12-19)

Inputs: `seam_log.md`, `interfaces_digest.md` (now a stub; old text at 3d0a670), `module_map.md`, single contract sections, data folders (files only).
Rule used: the module that defines a type owns its shape and names; callers adapt. The spec beats `specs/O_format.md` (plan "Sources" order).

## Decisions

### Backend
- S1. Backend request shape: every caller passes a dict. Stage 1: `{system, user, schema}`. Questions: `{system, user}`. Tagger: `{system: TAGGER_SYSTEM, user: <tool list JSON text>}`. Reason: backends already types `request: Mapping`, and `request_hash` hashes a mapping.
- S2. A blank answer file (empty or whitespace only) raises `AnswerPending`, the same as no file. Reason: stage1 B16 and the "no answer yet" meaning of the file backend.
- S3. `FakeBackend(answers, *, default=)`: `default` may be `str | Callable[[Mapping], str] | None`. No `policy=` keyword. Replay builds its `--policy yes|no|unclear` answer as a callable default. Reason: question keys are sha256 values that replay cannot know in advance.
- S4. `CannedDraftBackend` keeps its mapping constructor. `build` reads `drafts_dir` into the mapping: `<chunk id>.json` → key `stage1_<chunk id>`, `tags.json` → key `tag_<domain>`. Reason: backends stays free of build's folder layout.

### Env data and `DomainInputs`
- S5. DB layout is tau-bench v1 per-file: `<env_root>/<domain>/data/<stem>.json`, each `{key: record}`. Checked on disk: `/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs/{airline,retail}/data/` holds `flights.json`, `reservations.json`, `users.json` (airline). The tool code `state` replays (`envs/<domain>/tools/*.py`) exists only in v1. tau2 `db.json` (`third_party/tau2-bench/data/tau2/domains/airline/db.json`) has the same three top-level tables but a different tool code base, so it is not an input. Stage 0 needs no change of model: it reads `tables` stem → `{key: record}` either way.
- S6. Table order is envload's: stems sorted by name (envload B8). Stage 0 text "file order" for tables means `tables` key order. Reason: one order rule, owned by the loader.
- S7. `DomainInputs` members, final set: `domain: str`, `policy_text: str`, `has_package: bool`, `tables: dict[str, dict[str, Any]]`, `tool_schemas: list[dict]`, `fresh_db() -> dict`, `run_tool(db, real_name, args) -> str`. Renames: `tools` → `tool_schemas` (tagger and stage0 use it), `has_env` → `has_package` (owner's name, F6.96 "env package"), `invoke` → `run_tool` (owner's name; avoids a clash with the tool class's own `invoke`). No `today` member.
- S8. `today` is parsed by `state` from `inputs.policy_text`: the first line matching `The current time is YYYY-MM-DD HH:MM:SS` gives a naive `datetime`; the time-zone word is ignored; no match → None `[lead]`. Reason: envload's "Not in scope" already gives it to `state`; no fact assigns the parse elsewhere.

### Ontology
- S9. Unknown-effect write tool: a write tool may have `effect`, `target_type`, `target_arg`, `target_source` all null. Partly null is a problem. Reason: F3.58 (spec) beats O_format :59/:182. Lead follow-up: amend O_format in `amendments.md`.
- S10. Cleared skip: the kept value stays in `skip_value`; an item with `skip: null` and `skip_value` not null is valid and means "cleared skip". No `cleared_skip_value` key anywhere. Reason: F4.151 says the value stays on the item; stage2 B38 already reads exactly this form. Lead follow-up: amend O_format.
- S11. `validate` and `content_check` return `list[OProblem]`. `OProblem(record: str | None, field: str | None, code: str, text: str)`, frozen; `str(p)` = `"<record>.<field>: <text>"`. `OntologyFormatError.problems` stays `list[str]` (shape errors). `wording_warnings(o)` also returns `list[OProblem]` (`field="second"`). Reason: draft_checks must tell skip problems from expression problems (B25, B33); draft must diff "new problems"; stage2 must name the item in its warning.
- S12. `tool_by_real(real) -> Tool | None`: None on unknown. The `Tool` returned carries `name` (O name), `kind`, `effect`, `target_type`, `target_arg`, `args` (each with `path`, `refers_to`, `owner`). This already matches ontology B39 and the Files shape; guard, window, state use these names.
- S13. Add `O.unknown_effect_tools() -> list[str]`: real names (`original`, else `name`) of write tools with `effect` null, in `tools` order. Reason: build B26 needs it; ontology owns the lookup.
- S14. No `O.with_added`. `draft.merge` builds the grown O through `o.to_dict()` then `from_dict`. `from_dict` accepts any key order. Reason: one place for the O shape.
- S15. Naming rules live in `ontology.names` only. `stage0` drops its own `safe_name` and `singular` and calls `names.safe_name`, `names.singular`, `names.type_name`, `names.item_name`, and `names.tool_names` once with the whole list. Reason: map row 3 "all naming rules"; two copies would drift.

### Formula
- S16. One parse error class: `formula.FormulaSyntaxError(ValueError)`, raised by `parse_expr`, `parse_condition`, `names_used` and `rewrite_events_tools` on text that does not parse. `check_expr` never raises; it reports a parse failure as a `Problem`.
- S17. No `FormulaFault`. `evaluate(expr, env)` never raises and returns a result with `blocked`, `kind`, `detail` (formula B lines). fact_eval turns `blocked=True` into its own `Fault(kind, ...)`. Reason: formula's contract already settles "never raises"; one fault path.
- S18. Rename `formula.Outcome` → `formula.EvalResult`. Reason: `Outcome` belongs to draft_checks (S38).
- S19. `eval_condition(tree, values)`: `values: Mapping[str, bool | Callable[[], bool]]`. Evaluation goes left to right with short-circuit. A callable is called at most once and only when its atom is needed. A value that is not a bool → `TypeError`. Stage 2 passes plain bools (strict use). fact_eval and guard may pass callables (lazy use). Reason: one function serves both; the skip part `b` must short-circuit before the question (stage2 B17).
- S20. `atoms(tree) -> list[str]`, distinct, first-appearance order (takes a tree, not text). `polarity(tree) -> dict[str, Literal["pos","neg","both"]]`; an atom not in the tree is not a key. `names_used(expr, scope) -> list[str]`, sorted, distinct, O names only; names outside `scope` are ignored. `check_expr(expr, scope) -> list[Problem]`. Callers adapt (draft_checks wanted set/str forms; stage2 wanted +1/-1 sets). Stage 2 maps `pos/neg/both` to the file words `positive/negative/both`.
- S21. Superseded: `rewrite_events_tools` was deleted (A2-X36, formula B47; stage2 B20 deleted, A2-X52). `events(tool=)` keeps the O action name. Old text: add `formula.rewrite_events_tools(expr, rename: Mapping[str, str]) -> str`: rewrites only constant `tool=` arguments of `events(...)`. Owner formula (it owns the parser); user stage2 B20.
- S22. Add `formula.content_problems(o) -> list[OProblem]`: B56 `derived_from` = names used, expression, `skip`, subtype test and helper static checks (calls `helpers.check_helper`); skips broken records. `build`, `draft`, `draft_checks`, `stage2` pass it as `content_check`. Reason: formula already depends on helpers and ontology; ontology has no deps.
- S23. `Scope.from_o(o)` builds from `o.types`, non-helper items plus subtype names (`names`), helper items with param counts, `o.actions()`. Subtype names are bare names too: stage2 B16 writes a parent subtype's name as an expression.
- S24. `formula.ReadUnknown` is the one "cannot answer" read error. `state` raises it (drop `StateUnknown`). A missing row is not an error: `db()`/`shown()` return None and formula applies its own blocking row.

### Helpers
- S25. Helpers interface stands: `names()` is a method, `call` raises `HelperError(TypeError)`, no `.scope()` context manager. Reason: `HelperSet` is immutable and stateless; fact_eval needs no scope.

### Splitter, draft, draft_checks, stage1
- S26. `Chunk` adds `id: str` = `"C" + str(index + 1)` and `sentence_ids: tuple[str, ...]` (policy order). Both are derived properties. `numbered(chunks)` format stays splitter's (`# title` line, then `[S<n>] text` lines); stage1 uses it as is. Build's example ids `c7` become `C7`.
- S27. `Rule` is `draft.Rule` with field `chunk` (not `chunk_id`). Stage1, draft_checks, stage2 pass `Rule` objects, not dicts.
- S28. `Applied(o, rules, warnings: list[DraftWarning])`. No `.events`; stage1 turns warnings into event dicts with `DraftWarning.to_dict()`.
- S29. Call order per chunk. stage1: JSON parse (not JSON or not an object → lost chunk) → `draft_checks.check_and_fix(raw, o, rules, chunk)`. Inside `check_and_fix`: `draft.strip_runner_keys` → `draft.from_dict` (`DraftFormatError` → `Outcome.lost`, chunk lost) → `draft.normalize_draft` → rounds (each round calls `draft.validate_draft`; merge check through `draft.merge` + `ontology.validate(content_check=formula.content_problems)`; field check; skips; binding/action match) → `draft.apply_draft` → `Outcome.applied`. stage1 calls no other draft function except `schema()` for the request.
- S30. Owner split. `draft.validate_draft`: draft-format rules 1–6 and 8 only, returns `list[DraftProblem]`; `DraftProblem` gains `structural: bool`. `draft_checks`: rule 7 (merge) and rule 9 (action match, B37), rounds, stubs, drops. `draft.merge(draft, o, rules, chunk_id) -> Applied`: no checks; honors `broken`/`broken_reason` on parts by writing the O stub record. `draft.apply_draft`: normalize, `merge`, then `ontology.validate`; a new problem → `DraftError` (draft_checks maps it to `DraftCheckError`, stage1 B20 propagates).
- S31. `draft.from_dict` keeps `broken`/`broken_reason` keys on parts when present; only `strip_runner_keys` removes them. Reason: rounds re-read their own fixed draft.
- S32. The lost-chunk fault set is whatever `from_dict` raises `DraftFormatError` for (draft owns it, under pending U10). stage1 B9 cites `DraftFormatError`, not `DraftError`, and does not list the cases itself.
- S33. `draft.schema()` is the name (not `json_schema()`).
- S34. `Stage1Result` (owner stage1), frozen: `status: str` (build B33 strings; an interrupt's `.partial` carries `aborted at <chunk>` / `pending at <chunk>`), `o`, `rules: list[Rule]` (kept, global ids, exception rules included), `lost_chunks: list[str]`, `lost_sentences: dict[str, list[str]]` (chunk id → S ids, chunk order), `dropped_rules: list[dict]` (build B23 keys `{id, action, sentences, reason, problems}`, all chunks), `dropped_helpers: list[dict]` (`{chunk, name, reason}`), `stubs: list[dict]` (`{chunk, kind, name, reason}`), `added_parts: int` (items + subtypes the drafts added), `rules_reaching_stub: list[str]`, `unchecked_reads: int`, `events: list[dict]` (warnings.jsonl lines), `drafts: dict[str, dict]`, `calls: int`. Build reads these names; `kept_rules` = `rules`, `warnings` = `events`.

### Stage 2, fact_eval, questions, guard
- S35. `Compiled` (owner stage2) stays as in stage2: `o, policy_text, rule_set, facts, questions, rule_table, drops, stubs, warnings`; each file field holds the whole file dict (fact_eval reads `compiled.facts["facts"]`, `compiled.questions["questions"]`). No `rule_count`, `stub_parts_total`, `rules_with_stub`, `unchecked_reads` fields: build derives counts from `rule_set` and `stubs` and takes `unchecked_reads` from Stage 1 only (stage2 runs no field check).
- S36. `stage2.bind_sources` and `Bind` stay public in stage2. `fact_eval` calls it at run time to find the id for a bare `db_field`/subtype/`log_event` arg; 0 or 2+ binds at run time → fault (fail closed). The guard does not bind. Reason: one binding rule for compile (B35) and run.
- S37. Question entry key is `facts` (list, twins included, sorted), not `fact`. `allow` stays `{fact: bool}` in the entry. `questions` does not read `allow`: on `on_unclear=allow` it returns outcome `unclear_allow`; `fact_eval` sets each fact's value from `entry["allow"][fact_name]`. Drop `QResult.allow_value`. Reason: one item can have two facts (twins) with different allow values; G5.2 predates twins.
- S38. `Outcome` is draft_checks' dataclass. Rename questions' `Outcome` Literal → `QOutcome`; formula's → `EvalResult` (S18). stage1 derives what it wanted from `Outcome`: drops by `DropRecord.part.kind`, events from `Outcome.warnings` + `Outcome.applied.warnings`. `CheckWarning` gains `to_dict(chunk: str) -> {"stage":"stage1", chunk, part, kind, detail}`.
- S39. AnswerPending/StaleAnswer: `questions` lets them pass (questions B36 stands). `fact_eval.evaluate` catches them per fact: that fact gets `value=None`, `how="pending"`, `pending=(key,)`, and evaluation goes on with the other names. `evaluate` never raises them. Reason: the guard needs every missing key in one round.
- S40. `FactResult` (owner fact_eval): fields as in fact_eval plus `pending: tuple[str, ...]`; `value: bool | None` (None only when `how == "pending"`); `how` adds `"pending"`. The guard maps: record `facts[atom] = {"value", "how"}` (key `how` replaces `source`), `questions` from `.question`, `allows` from `.allowed_unclear`, `errors` from `.fault`, `pending` from `.pending`.
- S41. Context type name is `fact_eval.EvalContext(db: DbView, pending: Pending, windows: Callable[[], Windows] | None, backend, set_answers, cache)`. `windows` is lazy: called at most once per check, on the first question; the guard memoizes `window.windows(conv, step.index, pending, o)`.
- S42. facts.json part shape is stage2's (all keys required). Add part key `log_event` (`{tool, arg, ok}` or null); an event part has `expr: null`. `log_event.tool` is the O action name. fact_eval's Files part shape is replaced by a pointer to stage2 Files. fact_eval B24 matches on the O action name.

### Conversation, window, state
- S43. `Pending` is defined in `window`: `Pending(action: str, args: Mapping[str, Any], reply_text: str | None)`; `action` = O action name (`respond` for a reply). questions and fact_eval import it. Guard builds it.
- S44. `Windows(first, retry, kind, floor, match_ids)` (owner window; `main` → `first`). `kind` in `mention|fallback|empty`. `Window(msgs, start)`. `Msg(speaker, text, pos)`. questions uses `.msgs` and `.speaker` (not `.messages`, `.role`); its example kind `generic_v5` becomes a window kind.
- S45. Consumers use conversation's names. `Call.name` (real name), `Call.args`, `Call.done` (= success, "ok"), `Call.output`, `Call.index` (message index). `Talk.index` shares that index space. `executed_before(i)` holds every call with an output, failed ones too (`done` False); a blocked call has no output and is absent. window builds `Msg(speaker=talk.role, text=talk.text, pos=talk.index)` itself.
- S46. An assistant message with text and tool calls: its text is agent talk (`Talk`), its calls are call steps, and it makes no reply step. Likely right, because tau v1 treats a message with tool calls as a tool action.
- S47. Guard steps: `Guard.check(conv, i)` takes `i` = position in `conv.steps`. Reply steps are `kind == "reply"`, `name == "respond"`, text in `args["text"]`. State, window, `talk_before`, `executed_before` get `conv.steps[i].index` (message index). `EpisodeGuard.check` builds the message list (`executed` + `msg`) and calls `conversation.parse`; no new constructor.
- S48. `source_for(inputs, o, *, live_env=None)` (with `o`). Lead updates map row 16.
- S49. `DbView` (owner state) implements `formula.Reader` exactly: methods `db`, `db_all`, `shown`, `shown_all`, `events` (rename `db_get` → `db`, `shown_get` → `shown`), plus `label`, `today`. `events()` returns dicts `{tool: O action name, real: real name, args, ok: bool, output}`, oldest first. On `empty_db`, `db`/`db_all` raise `formula.ReadUnknown`.
- S50. `StateError` is the one replay/env fault class of state (exists). `has_package` False → `empty_db`.

### Paid gate, build
- S51. `paid_gate.install()` is idempotent per process and returns the one `Gate` (paid_gate already says so). `Gate.refused()` returns `list[Refusal]`; build prints `Gate.count()`.
- S52. `stage0` exports `FALLBACK_EVENTS: frozenset[str]`: tagger's `row_ignored`, `tool_unclear`, `answer_unusable` plus stage0's own fallback events (stage0 lists them). Build counts `stage0_fallback_lines` with it.
- S53. `TagResult.request: dict | None` (the S1 dict). Build writes `<run>/tagger/request.json` and `<run>/tagger/answer.txt` from `TagResult`.

### User items
- S54. user: Stage 1 prompt block P10 needs `lessons/question_style.md`, deleted in sweep 1722bfb (kept at `v5-old`). Recommend: restore it as an asset at `predicate_correctness/v5/stage1/assets/question_style.md`, because the spec names it as Stage 1 prompt input. Dropped: the asset folder was never made. The one source path is `v5_architechture/rule_building/specs/question_style.md`; the prompt holds a copy as a constant (stage1 P10).

## Edits per contract

### backends.md
1. Interface/B1: state the two request shapes callers send (`{system,user,schema}` stage1, `{system,user}` questions and tagger). S1
2. Behavior: add B-line "blank or whitespace-only answer file → `AnswerPending`". S2
3. Interface: `FakeBackend default: str | Callable[[Mapping], str] | None`; a callable gets the request. S3
4. Seam requests: note that build fills the `CannedDraftBackend` mapping from `drafts_dir` (`stage1_<chunk id>`, `tag_<domain>`). S4

### build.md
1. Seam requests, stage1 row: replace with the `Stage1Result` field names of S34 (`rules`, `events`, `lost_sentences` dict, `dropped_rules`, `dropped_helpers`, `stubs`, `added_parts`, `rules_reaching_stub`, `unchecked_reads`). Delete `LostChunk`. S34
2. Seam requests, stage2 row: delete `rule_count`, `stub_parts_total`, `rules_with_stub`, `unchecked_reads`; build derives counts from `Compiled.rule_set`/`stubs` (`counts_in_rate`). S35
3. B26: `unchecked_reads` comes from Stage 1 only. S35
4. Seam requests, ontology row: keep `O.unknown_effect_tools()` (granted). S13
5. Seam requests, backends row: build reads `drafts_dir` into the `CannedDraftBackend` mapping. S4
6. Seam requests, paid_gate row: print `Gate.count()`. S51
7. Seam requests, stage0 row: count fallback lines with `stage0.FALLBACK_EVENTS`. S52
8. Behavior/Files: tagger files are `<run>/tagger/request.json` (dict) and `answer.txt`. S53
9. Pass `formula.content_problems` as `content_check` wherever build calls `ontology.validate`. S22
10. Files example: chunk ids `C7`, not `c7`. S26
11. `envload` fields used: `tool_schemas`, `has_package`. S7

### conversation.md
1. Behavior: add B-line for S46 (text + tool calls → talk, call steps, no reply step).
2. Seam requests note: consumers use `Call.index` (message index) as the shared position; `Call.done` is success. S45

### draft.md
1. Interface: `Rule` field name `chunk` confirmed; note stage2/stage1/draft_checks pass `Rule`. S27
2. Interface: add `merge(draft, o, rules, chunk_id) -> Applied` (no checks, honors `broken`/`broken_reason`). S30
3. Interface/Behavior: `DraftProblem` gains `structural: bool`; `validate_draft` runs rules 1–6, 8 only. S30
4. Behavior: `apply_draft` = normalize + `merge` + `ontology.validate(content_check=formula.content_problems)`; new problem → `DraftError`. S22, S30
5. Behavior: `from_dict` keeps `broken`/`broken_reason` on parts. S31
6. Seam requests: replace the call-order row with S29 (owner draft_checks). Delete the ontology `with_added` and `validate returns problems` asks (now S14, S11); delete the formula asks answered by S16, S20, S23 (`atoms` takes a tree). S11, S14, S16, S20, S23, S29
7. Behavior: no `cleared_skip_value` runner key. S10

### draft_checks.md
1. B41: kept value stays in `skip_value` with `skip: null`; delete the runner key `cleared_skip_value` and seam request 1. S10
2. Seam requests 2–7: replace with the granted forms: `DraftProblem` + `structural` (S30), `draft.merge` (S30), `Applied(o, rules, warnings)`, `Rule` (S27, S28), `OProblem` (S11), formula shapes (S20), `check_helper -> list[str]` (as is).
3. Interface `check_and_fix(raw: dict, ...)`: it strips runner keys and calls `from_dict` itself; `DraftFormatError` → `Outcome.lost`. S29
4. Behavior B3/B25: merge check = `draft.merge` + `ontology.validate(content_check=formula.content_problems)`, diff by `OProblem`. S11, S22
5. Interface: `CheckWarning.to_dict(chunk)`. S38
6. All `polarity`/`names_used`/`check_expr` uses: switch to S20 shapes (dict, sorted list, `list[Problem]`). S20

### envload.md
1. Interface: rename `tools` → `tool_schemas`, `run_tool(db, name, args)` → `run_tool(db, real_name, args)`; keep `has_package`. Update B5, B9, B12, B14. S7
2. Files: name the found v1 root `/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs` as the B4 fallback candidate (lead confirms against inv a §4.4). Keep the tau2 note. S5
3. Seam requests: replace doubts with "state, stage0, tagger use these names" (S7) and "today is parsed by state" (S8).

### fact_eval.md
1. Interface `FactResult`: `value: bool | None`, `how` adds `"pending"`, add `pending: tuple[str, ...]`. S39, S40
2. Behavior: add B-line for S39 (catch per fact, continue). S39
3. Interface: `EvalContext.windows: Callable[[], Windows] | None`, lazy; `pending: window.Pending`. S41, S43
4. Behavior: formula `EvalResult.blocked` → `Fault`; delete `FormulaFault`. S17
5. Behavior: on `unclear_allow`, value = `entry["allow"][fact name]`. S37
6. Behavior: bind bare db names with `stage2.bind_sources`; 0 or 2+ → fault. S36
7. B24: match `log_event.tool` against the O action name in `ctx.db.events()`. S42, S49
8. Files: replace the part shape with "stage2 `facts.json` Part (all keys, plus `log_event`)". S42
9. Behavior: combine and rule logic use `formula.eval_condition` with callables for lazy parts. S19
10. Seam requests: delete all rows; each is settled (S17, S19, S24, S25, S36, S42, S44, S49).
11. Read `compiled.facts["facts"]`, `compiled.questions["questions"]`. S35

### formula.md
1. Interface: one `FormulaSyntaxError(ValueError)`; raised by `parse_expr`, `parse_condition`, `names_used`, `rewrite_events_tools`. S16
2. Interface: rename `Outcome` → `EvalResult`. S18
3. Interface/Behavior: `eval_condition` takes bools or callables, short-circuit left to right, each callable once; non-bool → `TypeError`. S19
4. Interface: `names_used` ignores names outside `scope`. S20
5. Interface: add `rewrite_events_tools(expr, rename) -> str`. S21. Superseded: deleted by A2-X36.
6. Interface: add `content_problems(o) -> list[OProblem]`, its checks and the broken-record skip. S22
7. `Scope.from_o`: `names` includes subtype names; built from `o.types`, `o.items`, `o.subtypes`, `o.actions()`. S23
8. Seam requests: delete (all settled: S20, S23, S24, S25).

### guard.md
1. Seam requests: delete all rows; replace with pointers to S12, S35, S40, S41, S43, S45, S47, S49, S50, S51.
2. Behavior B5/B24: `i` = step position; pass `step.index` to state/window/conversation; reply = `kind "reply"`; `EpisodeGuard` builds messages then `parse`. S47
3. Files `CheckRecord.facts[atom]`: key `how` replaces `source`; map the other record lists from `FactResult` per S40.
4. Behavior: build `window.Pending(action, args, reply_text)`; memoize the lazy windows call. S41, S43
5. Behavior: pending is decided from `FactResult.pending` (no exception to catch). S39

### ontology.md
1. B44/B45/B46: allow the all-null unknown-effect write tool; partly null → problem. S9
2. B54 / Files `non_code`: `skip` null with `skip_value` bool is valid (cleared skip). S10
3. Interface/B10/B57/B61: `validate`, `validate_dict`, `content_check`, `wording_warnings` return `list[OProblem]`; define `OProblem`. S11
4. Interface: add `unknown_effect_tools()`. S13
5. Behavior: `from_dict` accepts any key order. S14
6. Seam requests: `content_problems` home is `formula` (S22); stage0 uses `names` only (S15).

### paid_gate.md
No content edit. Optional: note that build prints `count()`. S51 (lead may skip.)

### questions.md
1. Interface: rename `Outcome` → `QOutcome`; drop `QResult.allow_value`. S18, S37
2. Files entry table: `fact` → `facts` (list); remove "key into `allow`"; questions does not read `allow`. Update the on_unclear table row and the example entry. S37
3. Interface: import `Pending` and `Windows`/`Window`/`Msg` from `window`; use `.first`, `.msgs`, `.speaker`, `pending.action`, `pending.reply_text`. Replace `generic_v5` with a window kind. S43, S44
4. Seam requests: delete (settled by S1, S43, S44).

### replay.md
1. Seam requests, backends row: `FakeBackend({}, default=<callable built from --policy>)`. S3
2. Seam requests, state row: `source_for(inputs, o)`. S48
3. Seam requests, envload row: read `inputs.has_package`. S7, S50
4. `bind_live`: takes `o` too, or builds the source with `source_for(inputs, o, live_env=env)`. S48

### stage0.md
1. Interface: delete `safe_name`, `singular`; Behavior B9 and naming lines point to `ontology.names`. S15
2. Interface and seam text: tables in `tables` key order (envload: sorted stems). B6, B15 wording. S6
3. Interface: add `FALLBACK_EVENTS: frozenset[str]` with its members. S52
4. Seam requests: mark ontology asks granted (S9, S14; `about` null already in ontology B4) and envload ask granted with `tool_schemas` (S7).

### stage1.md
1. Interface `Stage1Result`: replace with S34 fields. S34
2. B9/B10: lost chunk = not JSON, not an object, or `Outcome.lost` set (`DraftFormatError`); do not list cases. B12 status strings match build B33. S32, S34
3. Behavior: the per-chunk flow of S29 (stage1 calls only `check_and_fix`).
4. `build_request`: uses `draft.schema()`; user part uses `splitter.numbered([chunk])` format `[S<n>] text`. S26, S33
5. Seam requests: delete; settled by S1, S2, S26, S28, S29, S32, S33, S38.
6. `rules` is `list[Rule]`. S27

### stage2.md
1. Interface: `Rule` field `chunk` (not `chunk_id`). S27
2. `polarity`: consume `dict[str, "pos"|"neg"|"both"]`; files keep `positive/negative/both`. S20
3. Files Part keys: add `log_event` (object or null); event parts have `expr: null`; `tool` = O action name. S42
4. B25 wording warnings from `list[OProblem]`. S11
5. Pass `formula.content_problems` to `ontology.validate`. S22
6. Seam requests: delete; settled by S11, S20, S21, S27, S35, S36. Keep the build row (Drop → exit 6, unbound-name stubs to `problems`) as a note.

### state.md
1. Interface: `source_for(inputs, o, *, live_env=None)` (already). Rename `db_get` → `db`, `shown_get` → `shown`; drop `StateUnknown`, raise `formula.ReadUnknown`. S24, S49
2. Inputs table and B2–B4, B7, B9: `has_package`, `run_tool(db, real_name, args)`. S7
3. B25: today parsed from `inputs.policy_text` by the S8 rule. S8
4. `events()` dict keys per S49; uses conversation `Call.name/.args/.done/.output/.index`. S45, S49
5. Seam requests: delete; settled by S7, S8, S24, S45, S48.

### tagger.md
1. Interface: `tagger_request(...) -> dict` `{system, user}`; `TagResult.request: dict | None`; Backend comment `request: Mapping`. S1, S53
2. B2: the call sends that dict. S1
3. Seam requests: delete the backends row (S1); keep the build row with the file names of S53.

### window.md
1. Interface: `Windows.main` → `first`; `Pending(action, args, reply_text)` replaces `Pending(tool, args)`; update B lines that read `pending.tool` or `args["text"]`. S43, S44
2. Inputs: use conversation `Talk` (convert to `Msg`) and `Call.name/.args/.done/.index`. S45
3. Seam requests: delete; settled by S12, S45, S46.

### splitter.md
1. Interface `Chunk`: add properties `id` (`"C" + str(index + 1)`) and `sentence_ids` (tuple, policy order). S26

## Untouched
- `helpers.md` (S25: interface stands).
- `paid_gate.md` (no required edit; S51 already matches).
