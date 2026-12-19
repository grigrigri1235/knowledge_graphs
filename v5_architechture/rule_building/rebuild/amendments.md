# Amendments log (contracts and formats)

Only the lead edits this file. Every change to contracts after freeze goes here with its reason. Pre-freeze format deviations are logged here too.

## Pre-freeze (2026-12-19, session A)
- A1 (seam decision S9): `specs/O_format.md` :59/:182 forbid a write tool with null effect fields. The contracts allow the unknown-effect form: `effect`, `target_type`, `target_arg`, `target_source` all null; partly null is a problem. Reason: spec fact F3.58 wins over the format doc (plan "Sources, in order of precedence").
- A2 (seam decision S10): `specs/O_format.md` forbids `skip_value` when `skip` is null. The contracts allow it and read it as "cleared skip". No `cleared_skip_value` key. Reason: F4.151 says the value stays on the item.
- A3 (A2-X58): F4.153 (rewrite O tool name to real name inside `events()`) is not done. Events carry `tool` (O name) and `real` (state B23). `events(tool=)` matches the O name. Same outcome, no rewrite. [1e:9]

## Post-freeze (contracts v1 frozen 2026-12-19, end of session A)

## Session C (2026-12-19)
- AR-splitter-1 (2026-12-19): `splitter` B5: list-item rule joins both options. Source: ar_rulings_g1 E1.
- AR-ontology-1 (2026-12-19): `ontology` B64, kind table: broken keys accepted on every kind. Source: ar_rulings_g1 E2.
- AR-ontology-2 (2026-12-19): `ontology` B22: real names reserved by B20 count as taken. Source: ar_rulings_g1 E3.
- AR-ontology-3 (2026-12-19): `ontology` B8: round trip scoped to O that validate passes. Source: ar_rulings_g1 E4.
- AR-ontology-4 (2026-12-19): `ontology` B59: edges() kind subtype_test named. Source: ar_rulings_g1 E5.
- AR-stage0-1 (2026-12-19): `ontology` B16: respond tool exempt from name = original check. Source: ar_rulings_g1 E6, UQ-G1-1.
- AR-stage0-2 (2026-12-19): `stage0` B6: multi-record field order depth-first. Source: ar_rulings_g1 E7.
- AR-stage1-1 (2026-12-19): `stage1` B6a: warning lists copied with no dedupe. Source: ar_rulings_g1 E8.
- AR-stage1-2 (2026-12-19): `stage1` Result: dropped_rules id = global rule id. Source: ar_rulings_g1 E9.
- AR-draft-1 (2026-12-19): `draft` B19: atom_case removed; upper-case atom gives condition_parse. Source: ar_rulings_g1 E10.
- AR-draft-2 (2026-12-19): `draft` Errors (merge): merge may raise OntologyFormatError. Source: ar_rulings_g1 E11.
- Seam envload (2026-12-19): `envload` Seam requests: DomainInputs duck typing, _tools private. Source: ar_rulings_g1 E12.
- Seam tagger (2026-12-19): `tagger, build` Result, B28, files row: non-text answer gives TagResult.answer None; build writes answer.txt only if set. Source: ar_rulings_g1 E13.
- AR-G2-1 (2026-12-19): `ontology` Interface (Item): Item exposes extra keys as attributes. Source: ar_rulings_g23 G2.
- AR-G2-B1 (2026-12-19): `build` exit table 2, B3: refused out dir writes nothing. Source: ar_rulings_g23 G2.
- AR-G2-B2 (2026-12-19): `build` B9: tagger PaidCallRefused cause adds reason. Source: ar_rulings_g23 G2.
- AR-G2-B3 (2026-12-19): `build` B20, exit table 1: gate 1 also fires on ontology.validate problems. Source: ar_rulings_g23 G2.
- AR-G2-2 (2026-12-19): `formula` B41b: both rows give not_bool. Source: ar_rulings_g23 G2.
- AR-G2-F1 (2026-12-19): `formula` B12: events(X) positional arg allowed. Source: ar_rulings_g23 G2.
- AR-G2-H1 (2026-12-19): `helpers` B10: every attribute store or delete is module_attr_write. Source: ar_rulings_g23 G2.
- S2-1/S2-3 (2026-12-19): `stage2` Fact table sources, B29: sources sorted; both_polarity warning line defined. Source: ar_rulings_g23 G2.
- S2-9 / D-G2-2 (2026-12-19): `stage2, build, stage0` B51, O.json notes, calls list: O.save becomes ontology.save(o, path). Source: ar_rulings_g23 G2; p2/g2/disputes D-G2-2.
- S2-10 (2026-12-19): `stage2` B16: test.item subtype source and question by B15/B19. Source: ar_rulings_g23 G2.
- D-G2-1 (2026-12-19): `build` CLI --tags: --tags passes raw dict to tagger.get_tags. Source: ar_rulings_g23 G2; p2/g2/disputes D-G2-1.
- formula bad_record (2026-12-19): `formula, ontology` B45, B46, docstring, ontology B70: bad_record code for non-text name or bad params. Source: ar_rulings_g23 G2.
- formula LOW (2026-12-19): `formula` B46: already says does not raise; code fix only, no text change. Source: ar_rulings_g23 G2.
- G3-A1 (2026-12-19): `questions, fact_eval` questions B17, fact_eval B19: set answers map to unclear_block/allow; fact_eval skips ask. Source: ar_rulings_g23 G3.
- G3-A2 (2026-12-19): `questions` B27: json fence info string tolerated. Source: ar_rulings_g23 G3.
- G3-A3 (2026-12-19): `replay` B33: main reads O with ontology.load. Source: ar_rulings_g23 G3.
- G3-A4 (2026-12-19): `replay` signature, B7: load_saved gets domain= arg. Source: ar_rulings_g23 G3.
- G3-A5 (2026-12-19): `replay` signature, B23: replay() takes set_answers; --policy builds them. Source: ar_rulings_g23 G3.
- G3-A6 (2026-12-19): `window` B27: call not in O: every arg type-referring. Source: ar_rulings_g23 G3.
- G3-A7 (2026-12-19): `window` B65: MAX_KEY_ARGS removed from window constants. Source: ar_rulings_g23 G3.
- replay B5 (2026-12-19): `replay` B5: gate_refused = count delta for this run. Source: ar_rulings_g23 G3.
- replay errors step (2026-12-19): `replay` errors.jsonl row: step = Step.index. Source: ar_rulings_g23 G3.
- Arg path key (2026-12-19): `guard, state, fact_eval, questions, stage2` guard B31, state B22, fact_eval B24, questions Pending, Bind.arg: args keyed by arg path, not name. Source: ar_rulings_g23 G3.
- module_map (2026-12-19): `module_map` rows 1, 16: source_for takes o; assert_tgr_safe dropped, Gate.count added. Source: ar_rulings_g23 G3.

## Session C part 2 (2026-12-19)
- AR-C2-R1 (2026-12-19): `ontology, guard` ontology B16, B39, guard decision table rows 3-4: B16 exemption only for the generic respond tool (kind respond, no `original`); real names unique (O4-3); a call step that resolves to the respond tool blocks `unknown_tool`. Source: ar_rulings_c2 R1; reviews F4-2, O4-1, O4-3.
- AR-C2-R2 (2026-12-19): `stage2` B16, B19, B54(i): part source and question per part's own expr; question-holding `p` → `combine = "a AND p"`; 2+ questions → Stage 2 stub `reaches several questions`; check requires a K id on every question part. Source: ar_rulings_c2 R2; review O10-1, O10-2.
- AR-C2-R3 (2026-12-19): `state` new B20a: shown records for added-id types from a keyed map (map key) or a top-level bare record (the one arg that refers to the type). Source: ar_rulings_c2 R3; review O13-1.
- AR-C2-R4 (2026-12-19): `fact_eval, guard` FactResult `inner`, new fact_eval B22a, guard B32: nested fact results carried in `inner`; guard logs their questions and allows. Source: ar_rulings_c2 R4; review O14-1.
- AR-C2-R5 (2026-12-19): `state, guard` new state B5a, guard B24: per-call check on the live DB, no effect model; seam refuses a message with 2+ calls (`several_calls`). User answer Q4 = C. Source: ar_rulings_c2 R5.
- AR-C3-R6 (2026-12-19): `fact_eval, stage2` new fact_eval B19a, fact_eval B30, stage2 B19, B31: a code or subtype part with source `question` runs its own `expr`, the non_code item's name read lazily as its answer (skip first); unclear blocks (no `allow` entry for such facts); set `block` → blocking value, set `allow` → expr with `q` True then False. Source: ar_rulings_c3 R6; ar_rulings_c2 "Open, not ruled".
- AR-C3-R7 (2026-12-19): `formula` B45: a helper whose name is a FUNCTIONS name → `bad_record`, field `name`, no further helper checks. Source: ar_rulings_c3 R7; FX-FM 647e154.
- AR-C3-R8 (2026-12-19): `ontology` B14: RESERVED adds `min max abs round exists`; every FUNCTIONS name is reserved. Source: ar_rulings_c3 R8; FX-FM 647e154.
- SC-O5-6 (2026-12-19): `splitter` B5: a `\d+.`/`\d+)` line is also a list item after a plain line (or its continuation) whose stripped text ends with `:`. Source: lead, commit 9b5580f.
- SC-O2-1 (2026-12-19): `stage0` B17: a map inside list elements folds its `[]` into the list's `[]` (`l[]`, `l[].k`, never `l[].<key>` for a non-name key); wording fixed to the path rule in 03fb1e8. Source: lead, commits d9f3243, 03fb1e8.
- SC-O2-2 (2026-12-19): `stage0` B16: a record-level or list-element key holding `.` or `[]` raises `Stage0Error("field key with '.'")`. Source: lead, commit d9f3243.
- AR-C4-R10 (2026-12-19): `guard, conversation` guard B24, conversation B6: an assistant message with no tool calls and no text is one `respond` reply step and is checked like any reply (no rule → allow `no_rule`); zero steps (block, `guard_error`) only for a `msg` that is not an assistant message. Test E2E-016 wrong. Source: ar_rulings_c4 R10; session_c/disputes FX-E2E; council B-X2.
- AR-C4-R11 (2026-12-19): `paid_gate` B11: a public class of a pre-loaded listed module (also `grpc`, `pycurl`, `uvloop`) stays bound as a class and refuses on build and on public methods, so `isinstance` and `except` on it still work. Test PG-106 wrong (`except` on a non-exception class). Source: ar_rulings_c4 R11; session_c/disputes D-PG-106; review F5-6.
- AR-C4-R12 (2026-12-19): `fact_eval, questions, stage2` fact_eval B19, new B19b, questions B28, Files rows: fact_eval maps `questions.json` `key_args` (O item names) to arg paths (`call_arg` → `path`, `target_id` → tool `target_arg`) in the entry it gives `questions.ask`; `ask` does no mapping; the file keeps O item names. Source: ar_rulings_c4 R12; E2E-030; FX-E2E f5dea36.
- SC-F2-3 (2026-12-19): `formula` T44: formula `sum` uses Python `sum` (T44 names Python as reference). Source: lead, session_c/log.md part 2 start; FX-FM 647e154.
- SC-O8-4 (2026-12-19): `dc` (O8-4): keep the 9 kinds, no change. Source: lead, session_c/log.md; FX-DC 803fe03.
- SC-F1-4 (2026-12-19): `formula, check` add `check.ACCEPTED_FORMS` (fixes B37). Source: lead, session_c/log.md; FX-FM 647e154.
- SC-O13-2 (2026-12-19): `state` B17: follow B17 as amended by G3-A1 (set_answer allow → unclear_allow); test added. Source: lead, session_c/log.md; FX-ST 5011603, 9006f30.
- SC-T-STG2-74 (2026-12-19): `stage2`: test stg2_74 was wrong, superseded by R2; updated to R2. Source: lead, session_c/log.md; b60264f.
- SC-T-GD-080 (2026-12-19): `guard` F4-4 / B31: test gd_080 (reply args `{}`) was wrong; updated to F4-4. Source: lead, session_c/log.md; a26a303.
- SC-T-FE-O14 (2026-12-19): `fact_eval` (D-FE-O14): after R6 a subtype never allows, so the O14 test was wrong; rewritten per R6 (inner holds nested code facts only). Source: lead, session_c/log.md; 3b82584, 545b962.
- R5-loop (2026-12-19): `guard, state` guard B24, B28a, state B5a: live loop checks every call of a message (`EpisodeGuard.check(pos=, replies=)`, `online_guard`); `several_calls` block removed; D1-D6 (D1 = skip calls after a blocked one). User ruling Q4 = C + D1 skip. Source: plan_multicall.md; 8c63c0d.
