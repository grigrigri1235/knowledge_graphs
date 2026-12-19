# Amendments log (contracts and formats)

Every change to contracts after freeze goes here with its reason and source. A builder adds the row for its own behavior change in the same commit as the code (session_c/brief_fix.md). Pre-freeze format deviations are logged here too.

## Pre-freeze (2026-12-19, session A)
- A1 (seam decision S9): `specs/O_format.md` :59/:182 forbid a write tool with null effect fields. The contracts allow the unknown-effect form: `effect`, `target_type`, `target_arg`, `target_source` all null; partly null is a problem. Reason: spec fact F3.58 wins over the format doc (plan "Sources, in order of precedence"). Closed: see row A1-closed.
- A2 (seam decision S10): `specs/O_format.md` forbids `skip_value` when `skip` is null. The contracts allow it and read it as "cleared skip". No `cleared_skip_value` key. Reason: F4.151 says the value stays on the item. Closed: see row A2-closed.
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
- AR-C2-R5 (2026-12-19): `state, guard` new state B5a, guard B24: per-call check on the live DB, no effect model; seam refuses a message with 2+ calls (`several_calls`). Superseded in part by row R5-loop: that refusal is removed. User answer Q4 = C. Source: ar_rulings_c2 R5.
- AR-C3-R6 (2026-12-19): `fact_eval, stage2` new fact_eval B19a, fact_eval B30, stage2 B19, B31: a code or subtype part with source `question` runs its own `expr`, the non_code item's name read lazily as its answer (skip first); unclear blocks (no `allow` entry for such facts); set `block` → blocking value, set `allow` → expr with `q` True then False. Source: ar_rulings_c3 R6; ar_rulings_c2 "Open, not ruled".
- AR-C3-R7 (2026-12-19): `formula` B45: a helper whose name is a FUNCTIONS name → `bad_record`, field `name`, no further helper checks. Source: ar_rulings_c3 R7; FX-FM 647e154.
- AR-C3-R8 (2026-12-19): `ontology` B14: RESERVED adds `min max abs round exists`; every FUNCTIONS name is reserved. Source: ar_rulings_c3 R8; FX-FM 647e154.
- SC-O5-6 (2026-12-19): `splitter` B5: a `\d+.`/`\d+)` line is also a list item after a plain line (or its continuation) whose stripped text ends with `:`. Source: lead, commit 9b5580f.
- SC-O2-1 (2026-12-19): `stage0` B17: a map inside list elements folds its `[]` into the list's `[]` (`l[]`, `l[].k`, never `l[].<key>` for a non-name key); wording fixed to the path rule in 03fb1e8. Source: lead, commits d9f3243, 03fb1e8.
- SC-O2-2 (2026-12-19): `stage0` B16: a record-level or list-element key holding `.` or `[]` raises `Stage0Error("field key with '.'")`. Source: lead, commit d9f3243.
- AR-C4-R10 (2026-12-19): `guard, conversation` guard B24, conversation B6: an assistant message with no tool calls and no text is one `respond` reply step and is checked like any reply (no rule → allow `no_rule`); zero steps (block, `guard_error`) only for a `msg` that is not an assistant message. Test E2E-016 wrong. Source: ar_rulings_c4 R10; session_c/disputes FX-E2E; council B-X2.
- AR-C4-R11 (2026-12-19): `paid_gate` B11: a public class of a pre-loaded listed module (also `grpc`, `pycurl`, `uvloop`) stays bound as a class and refuses on build and on public methods, so `isinstance` and `except` on it still work. Test PG-106 wrong (`except` on a non-exception class). Source: ar_rulings_c4 R11; session_c/disputes D-PG-106; review F5-6.
- AR-C4-R12 (2026-12-19): `fact_eval, questions, stage2` fact_eval B19, new B19b, questions B28, Files rows: fact_eval maps `questions.json` `key_args` (O item names) to arg paths (`call_arg` → `path`, `target_id` → tool `target_arg`) in the entry it gives `questions.ask`; `ask` does no mapping; the file keeps O item names. Source: ar_rulings_c4 R12; E2E-030; FX-E2E f5dea36.
- SC-F2-3 (2026-12-19): `formula` T47: formula `sum` uses Python `sum` (T47 names Python as reference). The row first cited T44, which is `round`. Source: lead, session_c/log.md part 2 start; FX-FM 647e154; id fixed per SC-CR-G1-5.
- SC-O8-4 (2026-12-19): `dc` (O8-4): keep the 9 kinds, no change. Source: lead, session_c/log.md; FX-DC 803fe03.
- SC-F1-4 (2026-12-19): `formula, check` add `check.ACCEPTED_FORMS` (fixes B37). Source: lead, session_c/log.md; FX-FM 647e154.
- SC-O13-2 (2026-12-19): `questions` B17: follow B17 as amended by G3-A1 (set_answer allow → unclear_allow); test added. The row first said `state` B17; the fix is in `questions.py`. Source: lead, session_c/log.md; FX-ST 5011603, 9006f30.
- SC-T-STG2-74 (2026-12-19): `stage2`: test stg2_74 was wrong, superseded by R2; updated to R2. Source: lead, session_c/log.md; b60264f.
- SC-T-GD-080 (2026-12-19): `guard` F4-4 / B31: test gd_080 (reply args `{}`) was wrong; updated to F4-4. Source: lead, session_c/log.md; a26a303.
- SC-T-FE-O14 (2026-12-19): `fact_eval` (D-FE-O14): after R6 a subtype never allows, so the O14 test was wrong; rewritten per R6 (inner holds nested code facts only). Source: lead, session_c/log.md; 3b82584, 545b962.
- R5-loop (2026-12-19): `guard, state` guard B24, B28a, state B5a: live loop checks every call of a message (`EpisodeGuard.check(pos=, replies=)`, `online_guard`); `several_calls` block removed; D1-D6 (D1 = skip calls after a blocked one). User ruling Q4 = C + D1 skip. Source: plan_multicall.md; 8c63c0d.

## Session C parts 4-6 (2026-12-19)
- P4-A (2026-12-19): `formula, ontology` formula B5, T58, new T58a, T58b; ontology B14: built-in `hours_since(x)`, one argument, gives the hours from the stored time `x` to `today` as a float. Forms `YYYY-MM-DD`, `YYYY-MM-DD HH:MM:SS`, `YYYY-MM-DDTHH:MM:SS`, naive. `today` None or `x` not in a form → `bad_operand`. T58 stays: no arithmetic on date-times. The name is reserved. Source: ar_rulings_part4 R1; commit fac7e42.
- P4-C (2026-12-19): `window, questions, guard` window Interface (`Windows.pool`, `Windows.wide`, new `widen(ws, quote_from)`), constant `WIDE_CHARS = 12000`, new B50w, B50x; questions B41; guard log example: W2 gives a record-free write every user/agent message after the floor, newest first, within the cap. W1 (`widen`) adds agent messages for an agent-quoted question. `window_type` is `generic_v5`, `wide_chat` or `wide_agent`. No tool output. Source: ar_rulings_part4 R4; commit 267c9c6. Later text: SC-CR-G2-5, SC-CR-G2-6.
- P4-D (2026-12-19): `stage1` P3, P7, P8, P10, and `RR/specs/question_style.md` section 2: prompt `s1-3` → `s1-4`. P3: a sentence that adds a case to an action an earlier rule limits is an exception of that rule; a record-free action sets `exception_subtype` null. P7: `date()` does not read the `T` form; `hours_since` does; a time window is code, `hours_since(x) <= N`. P8: a fact about a record the call does not name reads `shown_all('type')`. P10: the scope lesson ("no tool of O can carry out") and the free-text `key_args` lesson; the window text matches P4-C. Source: ar_rulings_part4 R1, R2, R3; commit 53cdbbf.
- P4-B (2026-12-19): `draft, draft_checks, stage2` draft B21; draft_checks closure words, B42; stage2 B9, B10: an exception may have `exception_subtype` null only when its action is record-free (no argument with `refers_to`; `respond` counts). `record_free(o, action)` is public. The fold is `(parent) OR (exc)`. Any other null subtype gives `exception_pair` (draft) or `broken exception` (stage2). Source: ar_rulings_part4 R2; commit e4d725e.
- P4-D2 (2026-12-19): `stage1` P3, P10, and `RR/specs/question_style.md` rule 1: prompt `s1-4` → `s1-5`. P3: `exception_subtype` is set unless the action names no record. The exception line becomes a three-case choice: no rule on the action, write a rule; the sentence adds an allowed case, write an exception; the sentence limits further, write a new rule. P10 rule 1 gets the `hours_since(x) <= N` line. Source: ar_rulings_part4 R7 (7a-7d); commit bb07690.
- P4-R8 (2026-12-19): `draft` new B43b, B35: a bare `key_args` name of a question item is resolved. If exactly one O `call_arg` item of a rule action that names the question has that path, the name is replaced and `key_arg_resolved` is logged. Any other count leaves it, and B29 gives `key_args_kind`. B43b runs before B42. Source: ar_rulings_part4 R8; commit 34cbbc2 (tag `[AR-P4-R8]`).
- P4-R9 (2026-12-19): `stage1` P3: prompt `s1-5` → `s1-6`. One sentence can speak about two actions. Then write a part for each action. The second part's condition is the stated case and the user asking for the first action. Source: ar_rulings_part4 R9 (9a, 9b); commit 22984c1. User decision M2 (a): s1-6 stays.

## Spec audit fix pass (2026-12-19)
Rows handed over by the concretizers in `session_c/spec_audit/edits_<pkg>.md`. Each row is one contract or format edit that changes or closes meaning.

### Formats (FMT)
- A1-closed (2026-12-19): `RR/specs/O_format.md` tool table, new "Unknown-effect form" paragraph, validation rule 3: the format doc now allows the all-null effect form; partly null stays a problem. Deviation A1 is closed. Source: seam S9; ontology B44-B46; commit 317604d.
- A2-closed (2026-12-19): `RR/specs/O_format.md` Item `non_code` keys and rule 5; `RR/specs/draft_format.md` `skip_value` row and rule 5: the format docs now allow a bool `skip_value` with null `skip` (cleared skip). Deviation A2 is closed. Source: seam S10; ontology B54; draft B29, B55; commit 317604d.
- FMT-1 (2026-12-19): `RR/specs/draft_format.md` `exception_subtype` row, "Exception link": a null subtype is allowed for a record-free action; fold `(parent) OR (exc)`. The format doc now matches draft B21, stage2 B9, B10. Source: ar_rulings_part4 R2, R7a; commit e4d725e; commit 317604d.
- FMT-2 (2026-12-19): `RR/specs/O_format.md`, `RR/specs/draft_format.md` key_args text, DF validation rule 5: key_args are item names; a bare arg path is fixed up first (draft B43b). Source: draft B43b [AR-P4-R8]; commit 34cbbc2; commit 317604d.

### Contracts, build side (CB)
- CB-1 (2026-12-19): `build` B1: the env root check runs after `paid_gate.install`, before old files are cleared. Source: 69e288d.
- CB-2 (2026-12-19): `build` new B11a: `TAU_BENCH_DIR` unset and no `--env-root` → exit 2 before the clear; nothing is written. Source: 69e288d.
- CB-3 (2026-12-19): `build` exit table row 2, reason table, errors table: env missing is listed under exit 2. Source: 69e288d.
- CB-4 (2026-12-19): `build` stdout line: on exit 2 each reason is also printed to stderr as `build: <reason>`. Source: 83b25f9 (P4-R2).
- CB-5 (2026-12-19): `envload` B4: in the build, the unset variable is caught first by build B11a. Source: 69e288d.
- CB-6 (2026-12-19): `stage1` P2, P3: O5 prompt lines: skip and `skip_value`, subtype test, parent ids, Stage 2 rewrite. Prompt `s1-2` → `s1-3`. Source: 4aaba14 (FX-S1).
- CB-7 (2026-12-19): `stage1` P10, Doubts: one source path for the lessons (`RR/specs/question_style.md`), copied as a constant; example ≤ 600 chars; Silence token kept. Source: ruling r5; 4aaba14; dadb8f8.
- CB-8 (2026-12-19): `stage1` B23: `PROMPT_VERSION` at HEAD is `s1-6`; bumps are logged in this file (CB-6, P4-D, P4-D2, P4-R9). Source: 22984c1.
- CB-9 (2026-12-19): `draft_checks` new B42a: `alive_conditions` and the closure skip a null subtype. Source: ar_rulings_part4 R2; e4d725e (P4-B).
- CB-10 (2026-12-19): `draft, draft_checks` B29: a bare `key_args` name is resolved first by draft B43b. Source: AR-P4-R8; 34cbbc2.
- CB-11 (2026-12-19): `draft_checks` B45: an `events()` name that is not an O action is caught by `formula`; a wrong O action is not caught. Source: ruling r9; F6; `PC/v5/formula/check.py`:326-334.
- S2-SA34a (2026-12-19): `stage2` Interface `Stub.reason`: adds the fixed kinds `reaches stub <n>` and `reaches several questions`. Source: a3d7f59; AR-C2-R2.
- S2-SA34b (2026-12-19): `stage2` new B33a: a stub spreads to every atom that reaches it (`reaches stub <n>`); each atom gets one reason, in a fixed order. Source: a3d7f59.
- S2-SA34c (2026-12-19): `stage2` new B53a, errors table `CompiledFormatError`: `load` also fails on an unreadable file, and on a `policy.txt` that cannot be read or is not UTF-8. Source: a3d7f59.
- S2-SA34d (2026-12-19): `stage2` new B54a: `check` tests (m)-(s): rule list fields, `actions == [action]`, table row matches rule, polarity agrees with blocking value, `sources` without repeats, skip combine matches `skip_value`. Source: a3d7f59 (O9-2, O9-3).
- S2-SA36 (2026-12-19): `stage2` B29: the `both_polarity` warning `detail` gets its exact text. Source: S2-1/S2-3; `PC/v5/stage2/__init__.py`:194.
- S2-F1 (2026-12-19): `stage2` B9: `respond` counts as a record-free action. Source: ar_rulings_part4 R2.

### Contracts, run side (CR)
- SC-CR-G1-1 (2026-12-19): `formula` Interface `evaluate`, `EvalResult.value`, public call rule, B17a, T38a: `evaluate(expr, env, *, allow_value=False)`. With True a final int, float or text value is returned. Only `fact_eval` passes it, for a code item read as a bare name. Source: 77c128e; ruling r2.
- SC-CR-G1-2 (2026-12-19): `formula` Interface, B37, B37a: `check.ACCEPTED_FORMS` (label → samples) is named; the section prints its labels; every sample passes `check_expr`. Source: SC-F1-4; 647e154.
- SC-CR-G1-3 (2026-12-19): `formula` T39a, T60a: a NaN or ±inf into a helper (helper not run), or into a `.get` key, `db`/`shown` id, `date`, `exists`, blocks as `non_finite`; the None check runs first. Source: 647e154.
- SC-CR-G1-4 (2026-12-19): `formula` B29a: condition depth cap 50 (each `(` and `NOT` is a level) → `syntax`; an expression at Python's recursion limit → `syntax` ("expression nests too deep"). Source: 647e154.
- SC-CR-G1-5 (2026-12-19): `formula` T47: `sum` is Python's built-in `sum`. SC-F2-3 cited T44 (`round`); the right row is T47. Source: SC-F2-3; 647e154.
- SC-CR-G1-6 (2026-12-19): `formula` Interface: the dead `# rewrite_events_tools: deleted [A2-X36]` line is removed. Source: A2-X36; SA-25.
- SC-CR-G1-7 (2026-12-19): `helpers` B20, B20a, error table: load uses the marker `__name__ = "<v5 helper>"` and serves `datetime`, `math`. After load the marker is `"<v5 helper loaded>"`, and only `_RUNTIME_STDLIB` (`datetime math time _strptime locale _locale calendar`) passes. Source: 52cabdf, 8319260, c64230c; ruling r2.
- SC-CR-G2-1 (2026-12-19): `fact_eval` B30, fault row 11: `call_arg` / `target_id` bare names bind to `pending.args` (pending tool only); another tool, or an absent or None arg → `unbound_name`. Source: f5dea36.
- SC-CR-G2-2 (2026-12-19): `fact_eval` B30: a code item with no own fact runs with `evaluate(allow_value=True)`: bool, int, float or str; None or self-reach → `internal`. Source: 77c128e.
- SC-CR-G2-3 (2026-12-19): `fact_eval` B30: `db_field` with the bound arg absent from `pending.args` → `unbound_source` (before: only 0 or 2+ binds). Source: 8c2e5c3 (code at HEAD).
- SC-CR-G2-4 (2026-12-19): `fact_eval` Question parts, B19, B19a: one merged question-part section; `ask` gets the `Windows` value; `FactResult.question` is None on the skip and set-answer paths. Source: F7; 3b82584 (code at HEAD).
- SC-CR-G2-5 (2026-12-19): `window` B50w, Window cases: W2 covers every record-free write (update, create, unknown; `writes` true; no `refers_to` arg), on the fallback path only. Source: 83b25f9 (P4-R2).
- SC-CR-G2-6 (2026-12-19): `window` B50x, Files: W1 final text: agent quote only, mention and fallback windows, own cap per window, never after W2; `window_type` values named. Source: 267c9c6.
- SC-CR-G2-7 (2026-12-19): `window` new B17a: `has_id` tries overlapping occurrences. Source: 3526fde.
- SC-CR-G2-8 (2026-12-19): `questions` B17, B18a: set answers merged into the final text; `allow` → `unclear_allow` with no `allow`-map check. Source: G3-A1; 1e:19.
- SC-CR-G2-9 (2026-12-19): `questions` B27: a repeated JSON key makes the reply invalid. Source: bf5c5cf.
- SC-CR-G3-1 (2026-12-19): `guard` Interface: the `EpisodeGuard.check` signature gets `pos=0, replies=()`, as built. Source: 837a927 (R5-loop).
- SC-CR-G3-2 (2026-12-19): `guard` new B2a: load checks every circuit key against `compiled.o.tools`; the old skip for an O without `tools` is removed. Source: f3fd904.
- SC-CR-G3-3 (2026-12-19): `guard` B24, new B24b, B24c, B24d: B24 split into check args (B24), return keys (B24b), reply step (B24c), loop rules (B24d). No rule changed. The episode table gets one Source column. Source: SA-49; R4.
- SC-CR-G3-4 (2026-12-19): `guard` B24 history: plan D3 said `cap`/`consecutive` count per call. Review A3 F2 superseded that: they count per message. The "D3 superseded" note is removed from B24. Source: plan_multicall D3; review A3 F2 (0a16c46).
- SC-CR-G3-5 (2026-12-19): `guard` B24 history: the `several_calls` block (AR-C2-R5, 080250e) was removed by R5-loop D6. B24b states only the live rule. Source: plan_multicall D6; 837a927.
- SC-CR-G3-6 (2026-12-19): `guard` B27: the cap counts per assistant message; a bad-args message with no guard block leaves the count; after an override the count restarts at 0; default cap 3. Source: plan_multicall D3; review A3 F2 (0a16c46).
- SC-CR-G3-7 (2026-12-19): `guard` new episode loop table (under B24d): loop cases with exact reply texts (`not run: call k was blocked`, `not run: episode ended`, `not run: step limit reached`, `invalid arguments: ...`, `unknown tool <name>`), a blocked reply step as a system note, and the log values. Source: plan_multicall D1, D4; review A3 F1, F2; vendor `episode.py` at HEAD (0a16c46).
- SC-CR-G3-8 (2026-12-19): `guard` B25: the pending `feedback_text` is given as the exact code text. Source: `PC/v5/guard.py` `_PENDING_TEXT`.
- SC-CR-G3-9 (2026-12-19): `guard` B24b: `record["step"]` is the `index` argument (episode message index). Source: `PC/v5/guard.py` `EpisodeGuard.check` (LEAD-7).
- SC-CR-G3-10 (2026-12-19): `guard` Not in scope: the online runner is built: `run_episode` in `vendor/tgr/repro_online/episode.py`, rules in B24d, B27. Source: 837a927; 0a16c46.
- SC-CR-G3-11 (2026-12-19): `paid_gate` B11, new B11a, B11b: B11 split; the class binding moves to B11a; the `TypeError` clause and the `F5-6` test tag are removed. Source: AR-C4-R11; SA-27.
- SC-CR-G3-12 (2026-12-19): `paid_gate` new Side routes (under B11b): what the F5/F6 hardening blocks, by class: trap bodies, module keys, source and pyc reads, linecache allowed, relative reads, forkserver stop, shell tokenizer, hook depth, fragment normpath. Source: efcf007.
- SC-CR-G3-13 (2026-12-19): `replay` new B7a: no domain and an arm folder as root → `ReplayError`. Source: 743ba54.
- SC-CR-G3-14 (2026-12-19): `replay` new B19a: the answers folder is `--answers` or `<out>/answers`; an existing path that is not a folder → `ReplayError`, exit 2. Source: 743ba54.
- SC-CR-G3-15 (2026-12-19): `replay` new B33a, Files `--compiled`: `main` passes the parent of `--compiled` (the build run folder) to `Guard.load`. Source: 743ba54.

### Environment (ENV)
- ENV-1 (2026-12-19): `RB/contracts.md`, `RB/interfaces_digest.md` whole file: each is replaced by a superseded stub. The old text is at 3d0a670. Truth is `contracts/<module>.md` plus this file. Source: ruling r1; SA-21, SA-22; commit c30f2b0.
- ENV-2 (2026-12-19): new `RB/contracts/README.md`: the truth rule and the tag legend in one place. Source: ruling r8; SA-53; commit c30f2b0.
- ENV-3 (2026-12-19): process: a behavior commit carries its contract edit and its row in this file. `PC/scripts/contract_drift.sh` lists commits that do not. No git hook (U1, pending the user). Source: SA-57; commit c30f2b0.
