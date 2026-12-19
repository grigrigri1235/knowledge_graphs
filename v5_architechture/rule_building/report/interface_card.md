# v5 interface card (for test writers only, not for the report body)

Code state: commit 179957e. Paths are under `predicate_correctness/` unless they start with `v5_architechture/`.
Design facts and their tags live in `v5_architechture/rule_building/report/design_sheet.md`. This card says where to call things and what files look like.
Tags as there: `[built]`, `[decided, not built: X]`.

## 1. Before any test: the $0 rule

- WARNING. Until W0-A lands, the vendor `TGR._step` on an action that has rules makes a real paid judge call with no gate. One such call already happened in review (gpt-5-nano, 938 in, 1828 out tokens). So every guard test must stub the judge and block the network. Source: `v5_architechture/rule_building/decisions.md:513`, `review/p12_review.md` §5 (AGENTS.md line), ticket W0-A. [built]
- W0-A design: `tracker/guard/paid_gate.py` wraps three call sites (`method_tgr.llm.structured`, `RT.aux_structured`, `repro_runtime.calls.structured`). Each refuses with `PaidCallRefused` before any socket unless `paid_gate.approve(...)` ran in the process. Importing `tracker.guard` installs it. Sandbox and dry runs never approve. Source: `review/p12_review.md` §3 W0-A. [decided, not built: W0-A, in a separate worktree]
- Never recompile the saved stand-in run folders in place (`output/v5_standin*`). Copy to a scratch folder first. Source: `council_p12/agreed.md` Q5. [built]
- Do not run `stage1 --backend real`. It needs `--i-approve-paid-run` and the user's own approval words. Source: `tracker/extract/stage1.py` docstring, `v5_architechture/wiki/pref-approval-paid-runs.md`. [built]

## 2. Backends at $0

| backend | path | what it does |
|---|---|---|
| `FakeBackend(canned)` | `tracker/extract/stage1.py:182` | Canned Stage 1 drafts: a dir of `<chunk_id>.json` / `.txt` files, or a dict chunk_id -> raw text or JSON object. A chunk with no canned answer gets a "no rule here" draft. Records every prompt in `.prompts`. `name = "fake"`. [built] |
| `FileBackend(directory, schema)` | `tracker/extract/backends.py:33` | Stand-in. Writes `<key>.request.json`; returns `<key>.answer.json` text; raises `AnswerPending` when the answer is missing. Stores the sha256 of the request (`request_sha`: system, user, json_schema). A changed earlier answer raises `StaleAnswer`. `name = "standin"`. [built] |
| empty answer in `FileBackend` | same | An empty or whitespace-only answer raises `AnswerPending` (today the chunk is dropped). [decided, not built: P12-2, W1-G] |
| answer tied to its request | same | An answer made for request v1 is refused for v2. [decided, not built: P12-14, W2-H] |
| `RealBackend` | `tracker/extract/stage1.py:206` | Paid. Gated: `approve_paid_run`, `approved` words, `max_usd`, `max_calls`, prices, `effort`, `model` (default gpt-5.3-codex). Refusal raises `RealRunRefused`. Build for a test with `object.__new__` and a fake client, so no paid flag is set. [built] |
| `RealBackend` empty output | same | Empty `output_text`, any refusal content, or a status other than "completed" raises `BackendError`. [decided, not built: P12-2, W2-C item 2] |
| `FakeBackend` path check | `tracker/extract/stage1.py:182` | Raises when `canned` is a path that is not a folder. [decided, not built: P12-28, W2-C item 3] |
| tagger backend | `tracker/extract/tagger.py` | Any object with `complete(key, messages, schema=None) -> str`. Use `FileBackend(dir/"tagger", tagger.SCHEMA)` or a test double. Key `tag_<domain>`. [built] |
| run-time question fake | `scripts/v5_e2e.py` (V5Fake), `tracker/scoring/offline/offline_eval.py` (`fake_backend`, `safety`) | `--policy yes` answers yes with a quote copied from the latest message of the required speaker in the window, and "no" when the window has none. Other policies: `no`, `unclear`, `bad_quote`. Network and every LLM call refused by `offline_eval.safety`. [built] |

Fixtures: `tests/fixtures/v5_smoke/<domain>/C*.json` (canned drafts) and `tags.json` (tagger answers); `tests/fixtures/v5_nodeps/tagger_answer.json` (made-up library domain). [built]

## 3. Entry points, by stage

### Stage 0 and the tagger
- CLI: `python -m tracker.extract.stage0 --domain D [--env-root P] [--package tau_bench.envs] [--out PATH]`. Writes `data/v5/<domain>/O0.json` by default. The CLI passes no tagger, so every tool is a write with unknown effect. Source: `tracker/extract/stage0.py:576-596`. [built]
- `stage0.build_domain(domain, env_root=None, package="tau_bench.envs", tagger=None) -> (O, log)`. Reads `<env>/data` and `<env>/tools`. Source: `tracker/extract/stage0.py:567`. [built]
- `stage0.build(domain, tables, tool_infos, ...)`: from DB tables and tool schemas directly. Source: `tracker/extract/stage0.py:486`. [built]
- `stage0.build_tool(info, name, writes, types, idx, tag, ...)`: the tag acceptance rules. Source: `tracker/extract/stage0.py:361-403`. [built]
- `stage0.resolve_tags_full(domain, tool_infos, tagger, tags, log)`: a `tags` dict wins over a `tagger`; neither gives every tool write. Source: `tracker/extract/stage0.py:462`. [built]
- `tagger.make_tagger(backend)` -> callable `(domain, tool_infos) -> {tool: {"tag", "target_arg", "target_type"}}`. Also `tag_effects`, `tag_tools`, `SCHEMA`. Prompt: `tracker/extract/prompts/tagger.md`. Source: `tracker/extract/tagger.py`. [built]

### Splitter
- `splitter.split_policy(text) -> (chunks, sentences)`. A chunk has `.id` (C1, C2 ...) and `.sentence_ids`. Source: `tracker/extract/splitter.py`, used in `scripts/v5_standin.py`. [built]

### Stage 1 and the draft
- CLI: `python -m tracker.extract.stage1 --domain D --backend fake [--canned DIR] [--out DIR] [--policy PATH] [--o0 PATH]`; `--backend standin --standin-dir DIR`; `--backend real ...` (do not run). Default out: `data/v5/<domain>/stage1/`. Source: `tracker/extract/stage1.py` docstring, `main`. [built]
- `stage1.run(domain, backend, *, policy_text=None, o0=None, out_dir=None, log=...) -> summary dict`. Source: `tracker/extract/stage1.py:512`. [built]
- `stage1.prune(obj, o, chunk, rules, ...)`: the failed-part policy (stubs and drops). Source: `tracker/extract/stage1.py:387`. [built]
- `stage1.build_prompt`, `render_o`, `render_rules`, `render_chunk`, `load_template`, `parse_response`, `draft_schema()`. Source: `tracker/extract/stage1.py`. [built]
- `draft.from_dict(obj)` (raises `DraftFormatError`), `draft.validate_draft(obj, o, chunk, rules=None) -> problems` (never raises), `draft.apply_draft(o, rules, d) -> (o2, rules2)` (raises `DraftError`). Each problem has `.cls` (wording, field, structural) and `.fix`. Source: `tracker/extract/draft.py` docstring, `decisions.md:234`. [built]
- Prompt: `tracker/extract/prompts/stage1.md`. Its language section is generated: `python -m tracker.extract.language_spec` prints it. Never edit it by hand. Source: `tracker/extract/language_spec.py`. [built]
- Field check: `ontology.field_problems(expr, o) -> (problems, skipped)`. Source: `tracker/extract/ontology.py:784`. [built]
- O: `ontology.load` (:585), `save` (:590), `validate_dict` (:596), `validate` (:840). [built]
- `ontology.computed_derived_from(expr, o)` (:309), `ontology.args_keys(expr)` (:299), `ontology.tool_has_arg(tool, key)` (:304). [built]
- Helpers: `helpers.check(name, params, python) -> problems` (:112), with `ALLOWED_MODULES = ("datetime", "math")` (:43), `MAX_CHARS = 4000`, `MAX_LINES = 80`, `MAX_NODES = 600` (:44-46), `SAFE_BUILTINS` (:49), `BAD_NODES` (:68). Source: `tracker/extract/helpers.py`. [built]

### Stage 2
- Order of calls (copy it): `SR.compile_rules(o, rules, sentences, domain)` -> per-fact blocking values from `RT.build_table` -> `SF.compile_facts(o, used, blocking, domain=)` -> `SF.finalize(rule_set, facts)` -> `SR.write_rule_files(rule_set, out, domain)` -> `SF.fill_from_rule_table(facts, rule_table)` -> `SF.refresh_questions(facts, questions)` -> `SF.check(facts, questions, domain, o, rule_set, rule_table)` -> `SF.write_files(facts, questions, out)`. Source: `scripts/v5_standin.py` `compile_stage2`. [built]
- `stage2_rules.apply_exceptions(rules)`, `int_rule_ids(rule_set)` (applied inside `write_rule_files`), `rename_atoms`. Source: `tracker/extract/stage2_rules.py`. [built]
- `stage2_facts.scope_for(o)`, `bound(o)`, `set_if_nonexistent(facts_doc)`. Source: `tracker/extract/stage2_facts.py`. [built]

### Run time
- `window.pick_window(messages, events, pending_call, o) -> result` with `.primary`, `.retry`, `.fallback_used`, `.keys`, `.floor_index`. `events=None` reads executed calls from the tool entries; or a list of `{tool, args, ok, ref}`. `pending_call = {"tool", "args"}`. `window.usable_key(token)`. Constants `SPAN = 8`, `MIN_KEY_LEN = 4`, `FALLBACK_USER_TURNS = 2`. Source: `tracker/extract/window.py`. [built]
- `runtime_v5.bind_v5(o, questions_doc, facts_doc=None)` context manager; then `fact_eval.evaluate(entry, state, args, view=view, answers=hook)`. `rt.events`: one dict per question run with `branch` in yes, no, no_wide_retry, unresolved_retry, standin, empty_window. Also `render_call`, `make_window`. Source: `tracker/extract/runtime_v5.py` docstring. [built]
- Guard arm: `arms.build("tracker_v5", domain, mode="offline" | "live", answers=hook, data_dir=DIR/<domain>, ...)`. `data_dir` points the arm at any compiled folder (as `scripts/v5_e2e.py:138-151` does, with `A.make_v5_answers(hook, domain, data_dir=dd)`). Folder `data/v5/<domain>/`: `O.json` (or `O0.json`), `rule_set.json`, `rule_table_<d>.json`, `facts.json`, `questions.json`. Offline DB label `rebuilt` or `empty_db`. Source: `tracker/guard/arms.py:3-27, 101-149`. [built]
- Guard name mapping: `Tracker._step` must map a camelCase call name to its rule atom (test: tool `shipCrate`, rule `ship_crate IMPLIES crate_is_sealed`, crate open, is blocked). Source: `review/p12_review.md` W1-A. [decided, not built: P12-20, W1-A]

### Scripts
- `python scripts/v5_smoke.py [--domain airline|retail|both] [--out DIR]`: Stage 0 -> Stage 1 (fake, canned drafts) -> Stage 2 -> v4 validators. No LLM, no guard, no network. Writes to a temp folder by default. Source: `scripts/v5_smoke.py`. [built]
- `python scripts/v5_standin.py --domain D --dir DIR [--policy PATH] [--env-root PATH --package NAME] [--max-stub-rate 10]`: tagger -> Stage 0 -> Stage 1 -> Stage 2 through `FileBackend`. Reruns replay saved answers. Source: `scripts/v5_standin.py`. [built]
- `python scripts/v5_e2e.py --compile smoke [--domain ...] [--out DIR] [--per-domain 3]` or `--folder DIR [--conv 'dataset|domain/task/trial' ...] [--policy yes|no|unclear|bad_quote] [--no-safety]`: the tracker_v5 arm on saved v4 dev conversations, offline. Five pass criteria: arm loads the files, every action checked, a rule fires, a question asked (window rule), zero paid calls. Source: `scripts/v5_e2e.py:1-25, 47`. [built]
- Proof gates: `scripts/proof_gates.sh light`. Test runner: `scripts/run_tests_parallel.sh`. Source: `scripts/` listing, `decisions.md` D-check. [built]

## 4. Exit codes

| program | code | meaning | tag |
|---|---|---|---|
| `scripts/v5_standin.py` | 0 | every answer present, compiled, no validator problem, stub rate within limit | [built] |
| | 1 | a v4 validator reported a problem | [built] |
| | 3 | an answer is missing; one line `PENDING <absolute request file>` | [built] |
| | 4 | a stale answer; `STALE ...` on stderr | [built] |
| | 5 | stub rate above `--max-stub-rate`; line `STUB RATE x% above limit y%`; files written; `failed: true` | [built] |
| | 5 over 1 | today: `5 if stub_fail else 1 if problems else 0` | [built] |
| | 6 | any dropped rule, any lost sentence, rule-drop count above 0, status not "complete", or 0 rules; files still written | [decided, not built: CR Q13, W2-D] |
| | order | 6 wins over 5, 5 over 1; `failed` matches the exit code; summary.json has `exit_code` and every reason | [decided, not built: CR Q13d, W2-D] |
| | today's gap | status "incomplete", dropped rules, lost sentences, or 0 rules all exit 0 | [built] (P12-2, P12-37) |
| | traceback | a Stage 1 status other than complete, incomplete or "pending at" (such as "aborted at ...") raises `RuntimeError`, so the script dies with a traceback (exit code of an uncaught Python error) | [built] (`scripts/v5_standin.py` `run`) |
| `scripts/v5_smoke.py` | 0 / 1 | 1 on any problem or unexpected drop | [built] |
| | 6 | whether the smoke runner gets the same exit 6: W2-D lists `scripts/v5_smoke.py` for items 2-3 (warnings, respond-stub drops), not for the gate itself | [TODO: source?] |
| `scripts/v5_e2e.py` | 0 / 1 | 1 when a pass criterion fails | [built] |
| | refuse | whether e2e refuses a failed folder is not decided: CR "Actions: code" only asks to check it (not checked) | [TODO: source?] |
| `python -m tracker.extract.stage1` | 0 / 2 | 2 on `REFUSED` (standin without `--standin-dir`, or a refused real run) | [built] |
| `python -m tracker.extract.stage0` | 0 / 1 | 1 when `O.validate` finds problems | [built] |

## 5. File formats

### O (`O0.json`, `O.json`)
- Spec: `v5_architechture/rule_building/specs/O_format.md` (sections: Top level, Type, Tool, Actions, Safe names, Subtype, Item, Broken records, Binding, Expressions, Helper items, Validation rules, Example). `schema_version` 1. [built]
- Code: `tracker/extract/ontology.py` (`O.load`, `O.save`, `O.validate`, `edges()`). [built]
- A tool has `kind` (read, write, respond), `writes`, `effect` (update, create or None), `target_type`, `target_arg`, `target_source` ("tagged"), `original` (real name). Source: `tracker/extract/stage0.py:387-403`, `window.py` docstring. [built]
- An item has `kind` (layer-0 kinds, code, non_code, helper), `provenance` ("added" for Stage 1 items), `broken`, `broken_reason`. Source: `scripts/v5_standin.py`, `decisions.md:230`. [built]

### Draft (Stage 1 answer, one chunk)
- Spec: `v5_architechture/rule_building/specs/draft_format.md` (Top level, Rule, Condition, Exception link, CodeItem, QuestionItem, HelperItem, Subtype, Validation rules, two examples). JSON Schema: `tracker/extract/draft_schema.json`. [built]

### Stage 1 output folder (`stage1/`)
- `<chunk>.prompt.json`, `<chunk>.raw.txt`, `<chunk>.draft.json` (as applied, after drops), `drops.jsonl` (kind "stub" = kept as stub), `warnings.jsonl`, `O.json`, `rules.json`, `summary.json`. With `FileBackend`: `<key>.request.json`, `<key>.answer.json`. Source: `tracker/extract/stage1.py` docstring, lines 523-526. [built]
- Stage 1 `summary.json` keys: `domain`, `backend`, `chunks`, `sentences`, `status` ("running", then "complete", "incomplete", "pending at <key>", or "aborted at ..."), `per_chunk`, `warnings` {wording, field}, `drops` {chunk, rule, code_item, question_item, subtype, helper_item, no_rule_reason}, `lost_sentences`, `dropped_rules` [{id, action, sentences, reason, problems}], `stubbed_items`. Source: `tracker/extract/stage1.py:528-545`. [built]

### Compiled folder (`compiled/`)
- `rule_set.json`: `rules[]` with digit-string ids, `rule_id` and `model_id` (readable), `logic` ("A IMPLIES (C)"), `actions`; top-level `rule_ids` {"1": "C1.r2"}; `predicates`; circuits and dispositions use digit ids. Source: `decisions.md:291`, `report/example_c3r5.md` §3. [built]
- `facts.json`: per fact, parts (name, `source`, `expr`), `combine`, `blocking_value`, `if_nonexistent`, `policy`, `rules`, `who`, `update`, `missing`. Broken fact: one part `v5_broken('<name>')`. Source: `report/example_c3r5.md` §3, `decisions.md:231`. [built]
- `questions.json`: per question, `window` ("generic_v5"), `quote_from`, `quote_speaker`, `allow` {fact: value}, a `second` question. Base settings from `tracker/extract/questions_base.json`. Source: `report/example_c3r5.md` §4, `decisions.md:282-285`. [built]
- `rule_table_<domain>.json`: `blocking_values` {fact: [value]}, `cited_sentences`. Source: `report/example_c3r5.md` §1, §3. [built]
- Also `O.json` (with helpers) and `policy.txt`. Source: `scripts/v5_standin.py` `compile_stage2`. [built]
- v4 file formats: `v5_architechture/rule_building/specs/v4_formats.md`. [built]

### Stand-in `summary.json` (`DIR/summary.json`, from `scripts/v5_standin.py`)
- Keys at 179957e: `domain`, `status`, `rules`, `facts`, `questions`, `helpers`, `drops`, `unexpected_drops`, `dropped_rules`, `stubs`, `stub_rate`, `rules_reaching_stub`, `max_stub_rate`, `failed`, `warnings`, `lost_sentences`, `uncited_sentences` {chunk: [sentence ids]}, `unknown_effect_tools`, `problems`, `compiled_dir`. Source: `scripts/v5_standin.py` `run`. [built]
- Decided keys: `exit_code` and the list of failure reasons. Source: `council_report/agreed.md` "Actions: code". [decided, not built: CR Q13d, W2-D]
- Decided: Stage 2 stubs are added to `stubs` and the stub rate. Source: P12-75. [decided, not built: P12-75, W2-D item 2]
- Decided: a `field_skips` count and a Stage 0 fallback-line count; the Stage 0 log in `stage0_log.txt`. Source: P12-55, P12-90. [decided, not built: W3-B]
- Decided: old `summary.json` and `compiled/` are deleted at run start. Source: CR (F2). [decided, not built: CR Q13d, W2-D]

## 6. Test files that exist at 179957e (old suite; the new suite is built beside them, DEC:518)
`tests/test_extract_{backends,draft,helpers,ontology,runtime_v5,splitter,stage0,stage1,stage2_facts,stage2_rules,tagger,window}.py`, `tests/test_v5_{answers,block_deps,e2e,no_v4_deps,smoke,standin}.py`, `tests/test_arm_v5.py`, `tests/test_cases_window.py`, `tests/test_formula_b1.py`, `tests/test_language_spec.py`, `tests/test_no_gold_import.py`, `tests/test_no_gold_scan.py`. Source: `tests/` listing. [built]
