# Fixes, slice A2 (formula, helpers, draft, draft_checks, stage1, stage2)

Files read: `briefs/merge.md`, `briefs/common.md`, `briefs/council.md` (slice table), `council/A2_fable.md`, `council/A2_opus.md`, `editor_open.md`, `trace.md` (rows of the trace list).
Opened in part: `facts/sec_4.md` (F4.38-F4.41, F4.153, F4.155, F4.159), `facts/sec_5.md` (F5.8, F5.24, F5.38), `facts/sec_7.md` (F7.43, F7.57, F7.61, F7.65), `facts/sec_misc.md` (F1.6, F2.16), `amendments.md` (A2), `gaps_resolved.md` (U7), the `covers:` lines of draft, formula, stage2, draft B23-B37, helpers Interface + B13, stage1 B14-B16, build B10 + B25, state B23.
Not checked: the full text of the other B lines each fix names. Editors must open them. The O5 scope claim (draft B42 with base O) was not checked against the B text; kept by rule 3.

Trace owners in this slice: formula (F1.6), draft (F4.38-F4.41), stage2 (F2.16, F5.8, F5.24). The other 17 trace facts belong to build, guard, questions, window, state, replay.

| fix | from | target contract | B line | edit (exact new text or exact change) | severity |
|---|---|---|---|---|---|
| A2-X1 | A2-F18, A2-O9 | build | B10 | Replace with: "An unexpected exception inside a stage (`DraftCheckError`, `Stage2Error`, any other) ends the build with exit 1, `failed: true`, reason `internal error: <ExceptionClass>`. Exit 2 stays for backend, network, envload and paid-gate stops only. The build never exits with a bare traceback after the run folder exists." Then stage1, draft_checks and stage2 Errors tables say "exit 1, see build B10". | major |
| A2-X2 | A2-F32, A2-O19, editor_open | build | B25 | Add: "build derives `uncited_sentences` from `Compiled.rule_set[\"dispositions\"]`: rows with `no_rule`, grouped by chunk, lost chunks left out. Absent when Stage 2 did not run." | minor |
| A2-X3 | A2-F22, A2-O18 (merged), editor_open | build | summary `stubs` | Summary entry = `{stage, chunk, kind, name, reason}`. Stage 1 entries copy `Stage1Result.stubs` (S34 shape) and add `stage: 1`. Stage 2 entries: `stage: 2`, `chunk: null`, `kind` from the O record. `Stage1Result.stubs` stays as S34. | minor |
| A2-X4 | A2-F7, A2-O7 | draft | Interface `Rule` | Make the fields real, in this order: `id; chunk; action; condition: str; sentences: list[str]; description; exception_of; exception_subtype`. Put the S27 note on its own comment line. | major |
| A2-X5 | A2-F2 | draft | B10, B37 step (3) | B10: "The `no_rule_reason` rule is tested once, on the raw draft, before round 1." B37 step (3): add "ignoring part `top` kind `no_rule_reason`". A draft emptied by drops applies with `rules: []` and is not lost. Same change in draft_checks B2, B3, B6 and stage1 B13 (see A2-X15, A2-X27). | blocker |
| A2-X6 | A2-F16 | draft | `DraftProblem.structural` | Add a B line: "`structural` is True for `name_bad`, `name_tool`, `name_reserved`, `parent_unknown`, `sentences_empty`, `sentence_format`, `id_bad`, `id_duplicate`, `global_id_taken`. It is False for every other kind, `sentence_unknown` included." | major |
| A2-X7 | A2-F28 (part), A2-O22 | draft | `apply_draft` docstring | Docstring reads: "normalize, validate, merge, ontology.validate". | minor |
| A2-X8 | A2-F6, A2-O3 | draft | B29 `skip_pair` | Replace the `skip_pair` clause with: "`skip_pair` (`skip` is set and `skip_value` is not a bool, or `skip_value` is neither a bool nor null). `skip` null with a bool `skip_value` is valid: it is a cleared skip (A2)." | major |
| A2-X9 | trace | draft | B29 source column, `covers:` | Source column: replace `F4.37-F4.43` with `F4.37, F4.38, F4.39, F4.40, F4.41, F4.42, F4.43` (trace.py does not expand ranges). F4.41 is read through amendment A2: add `A2` to the column. | minor |
| A2-X10 | trace | draft | B28 (or new B line) | If B28/B29 already state the rule, only A2-X9 is needed. Check: F4.38 = `ask_no_question_mark`; F4.39 = `list_empty`, `default_empty`, "`definitions` may be empty"; F4.40 = `key_args_*`; F4.41 = `skip_pair`. Each is in B28/B29, so no new B line. | minor |
| A2-X11 | A2-F35 (part) | draft | B35 | Add B11 to the normalize list. | minor |
| A2-X12 | A2-F11, A2-O14 | draft | B42, B48 | Replace "first-use order" with: "`derived_from` is the list `formula.names_used(...)` returns (sorted)." | major |
| A2-X13 | A2-O5 | draft | B42, B48 (normalize scope) | Add: "Every `check_expr`, `names_used` and field check inside `normalize_draft` and the rounds uses `Scope.from_o(merge(...).o)`: base O plus this draft's parts." Same sentence in draft_checks B24, B26, B33. | major |
| A2-X14 | A2-F15 | draft | B46 | Add: "When a stub is written, a content key whose value has the wrong JSON type is written as null." | major |
| A2-X15 | A2-F2 | draft_checks | B2, B3, B6 | B2: lost only when `from_dict` raises `DraftFormatError`, or the raw draft (before round 1) has empty `rules` and empty `no_rule_reason`. B3: rounds 1+ skip part `top` kind `no_rule_reason`. B6 gets A2-X17. | blocker |
| A2-X16 | A2-F33 | draft_checks | B4 | Replace with: "Phase A collects every fault before any is applied." Test: one draft with two faults gives both in one round. | minor |
| A2-X17 | A2-F28, A2-O22 | draft_checks | B6 | `apply_draft(draft.from_dict(outcome.draft), o, rules, chunk.id)`. | minor |
| A2-X18 | A2-F4, A2-O2 (merged, Fable fix taken) | draft_checks | B5 | Cap = `3 × parts + 1` rounds. Replace "a part changes state at most once" with "a part changes state at most three times (skip cleared, stub, dropped)". | major |
| A2-X19 | A2-F29 | draft_checks | B9 | Add: "A part that was stubbed and then dropped leaves `Outcome.stubs`." | minor |
| A2-X20 | A2-F27, A2-O8 | draft_checks | B12 | Unusable name = bad pattern, tool name, reserved word only. Delete "already in O" and "duplicate in the draft". Add: "Names already in O and duplicates are removed by `draft.normalize_draft` before the rounds (draft B38, B39). Rules that use them keep working." | major |
| A2-X21 | A2-F5 | draft_checks | B14 | Remove "sentence id outside the chunk" from the structure list. Add: "A stub with reason `unknown sentence id` keeps its in-chunk ids and stays. It is dropped only when no in-chunk id is left." | major |
| A2-X22 | A2-F28 (part) | draft_checks | B26 | Replace the repeated text with: "done by `draft.normalize_draft` (draft B42)." | minor |
| A2-X23 | A2-F33 | draft_checks | B31 | Delete the tag `[must give no new problem on run 2c O files]`. | minor |
| A2-X24 | A2-F8 | draft_checks | Outcome, B46 | `Outcome.warnings` also carries the warnings of the pre-round `normalize_draft` call (same kind, part, detail). Add `name_in_o`, `name_duplicate`, `bad_speaker`, `bad_on_unclear`, `derived_from_replaced` to `CheckWarning.kind`. stage1 B6a: drop repeats by (part, kind). | major |
| A2-X25 | A2-F9 | draft_checks | `DropRecord` | Add fields `action: str \| None`, `sentences: list[str]`, `problems: list[str]`. Filled for rules. Empty for other parts. | major |
| A2-X26 | A2-F10 | draft_checks | B44, B45 | Held for user item 1. If the check is kept: reword the hole to "a wrong name that is still an O action". If dropped: no change. | major |
| A2-X27 | A2-F10, user item 1 | formula | B12 | Tag `[pending U11]` until user item 1 is answered. If not kept: B12 accepts any text constant for `tool=`. | major |
| A2-X28 | A2-F31 | formula | Interface, Errors, Seam section | `Problem.kind` comment points to the "Check kinds" list. Replace "pure stdlib" with "stdlib plus `helpers` and `ontology` types". Add an Errors row for the `KeyError` of B31. Add: "an expression parse error has `.kind == \"syntax\"`". Delete the S25 line ("S25 text was not in my edit list"). | minor |
| A2-X29 | A2-O24 | formula | B31 | Delete "Stage 2 passes plain bools". Keep `KeyError` on a missing needed atom. | minor |
| A2-X30 | A2-F35, A2-O rulings | formula | B48 | Remove the `[lead]` tag. The raise comes from S16. | minor |
| A2-X31 | A2-F30 | formula | B10, B42 | B42: add "A loop variable may not reuse an O name, a function name, `args` or `today`." Add a `PROMPT_CLAIMS` row for it. Add one B line that defines the DISCOURAGED example P7 cites, with a `RUNTIME_CLAIMS` row. stage1 P7: delete "no loop-variable rule". | minor |
| A2-X32 | A2-F13, A2-O10 | formula | B41, B42 | Add `RUNTIME_CLAIMS: tuple[(claim, expression, env fixture, expected value or blocking kind)]`. Each row runs through `evaluate` on a small fixed `Env`. Every B42 sentence about run-time results (missing record, NaN, non-bool, `'1000' <= '90'`, `sum` of bools, `date(x) == today`, division by zero, None into a helper) has a row. A test fails on any mismatch. Closes trap P12-74. | major |
| A2-X33 | A2-F14, A2-O4 | formula | B42 bullet 3 | Replace with: "`min` `max` `abs` `round` and arithmetic refuse True and False." Add a test that `language_section()` does not contain `A bool is not a number`. stage1 P7 keeps its absent-token check. | major |
| A2-X34 | A2-F12 | formula | B45 | Add: "`OProblem.record` = item or subtype name. `field` is one of `expr`, `skip`, `test`, `python`, `derived_from`. `code` = the formula `Problem.kind`, or `helper_static`, or `derived_from`." | major |
| A2-X35 | A2-F11 | formula | B45 | The `derived_from` test compares as sets. | major |
| A2-X36 | A2-F3, A2-O1 (merged, Fable fix taken) | formula | B47 | Delete `formula.rewrite_events_tools` (and its S21 note). | blocker |
| A2-X37 | trace | formula | `covers:` | Move F1.6 out of the main list into the `context only:` segment, in the parseable form `; context only: F1.6 (the three Reader/args sources live here; the source choice is stage2's)`. Do the same for F9.11. | minor |
| A2-X38 | A2-F19 | helpers | B23, Interface docstring, Seam requests | B23: add "formula T61 owns the list rule". Replace `type_error` by `helper_error` in the docstring. Delete the seam request about `names()`/`params()` (replaced by S23). | minor |
| A2-X39 | A2-O15 | helpers | `HelperError` | `HelperError.kind` is one of `none_arg, raised, non_plain, non_finite, unknown, arg_count, not_runnable`. formula T63/T64 map it to `helper_none_arg`, `helper_error`, `non_plain_result`, `non_finite`. | minor |
| A2-X40 | A2-O16 | helpers | Interface `ALLOWED_BUILTINS` comment | "31 names" → "25 names" (B13 lists 25). | minor |
| A2-X41 | A2-O20 | stage1 | B9 | Replace the `DraftFormatError`-only parenthesis with: "`Outcome.lost` is set (draft_checks B2)". | minor |
| A2-X42 | A2-F2 | stage1 | B13, B14 | Add to B14: "A chunk whose draft had rules, all dropped, is applied with `rules: []`. It is not lost." | blocker |
| A2-X43 | A2-F20 | stage1 | B15 | "A `BackendError` that is not `AnswerPending` or `StaleAnswer` from `complete` stops the loop." | minor |
| A2-X44 | A2-O21 | stage1 | B16, Errors | Remove `[pending U7]` from B16 and the Errors table. U7 is about run-time question backends. B16 rests on F4.159. | minor |
| A2-X45 | A2-F29 | stage1 | `added_parts` | `added_parts` = code items + question items + subtypes written to O, stubs included. Helpers and dropped parts are excluded. | minor |
| A2-X46 | A2-F21, A2-O17 | stage1 | U3 | `json.dumps([r.to_dict() for r in rules], indent=1, ensure_ascii=False)`. The key list is that of `Rule.to_dict()`, `chunk` included. | minor |
| A2-X47 | A2-F10 | stage1 | P8, P11 hole 4 | Held for user item 1. If the check is kept: hole 4 reads "a wrong name that is still an O action". | major |
| A2-X48 | A2-F17 | stage1 | P10, Doubts | Held for user item 2. After the answer the lead puts the text under `RB/specs/` and P10 names that path. | major |
| A2-X49 | A2-O23 (token part) | stage1 | P10 test tokens | Test tokens are longer phrases from the copied text, for example `"yes" allows` and `Never write \`NOT\``. Not `NOT`, `skip`, `second` alone. | minor |
| A2-X50 | A2-F26, A2-O11 | stage2 | Order of work | Move "(3) number rules" after step (6), the respond-drop fixpoint. | minor |
| A2-X51 | A2-F24 | stage2 | B16 | A subtype with `test.item` gets "source by B15", not `question`. | minor |
| A2-X52 | A2-F3, A2-O1 | stage2 | B20, B45, B54(l) | Delete the `events(tool=)` rewrite. `events(tool=)` keeps the O action name in every part `expr` and question `skip`. state B23 already matches the O name on `tool`. | blocker |
| A2-X53 | A2-F1, A2-O6 | stage2 | B26, B29, B30 | B29/B30: in a rule where an atom is used both plain and under NOT, rename only the occurrences under an odd number of NOT to `<atom>__bv_true` (blocking value true). The base keeps blocking value false. Neither fact gets an `allow` entry. Keep the `both_polarity` warning. No `both` and no `[false,true]` reach the rule table. | blocker |
| A2-X54 | A2-F25 | stage2 | B37 | Fact of an unknown atom name: `item` = the name, `kind: "code"`, `policy` as for a layer-0 item (B22). | minor |
| A2-X55 | A2-O12 | stage2 | B45 | `skip_value` = O's value when `skip` is set, else null. | minor |
| A2-X56 | A2-F23, A2-O13 (merged), editor_open | stage2 | B55, Files examples | Replace B55 by: "`compile` and `check` do not validate O; draft B37 and build B37 do." Add `"log_event": null` to every example part. | minor |
| A2-X57 | trace | stage2 | `covers:` | Move F2.16, F5.8, F5.24 into the `; context only:` segment with their current reasons (statement that Stage 2 is code; example shown in Files; example covered by B15/B22/B23/B27). | minor |
| A2-X58 | A2-F3 | amendments | new A3 | "A3: F4.153 (rewrite O tool name to real name inside `events()`) is not done. Events carry `tool` (O name) and `real` (state B23). `events(tool=)` matches the O name. Same outcome, no rewrite." Pending user item 3. | blocker |

## Rejected
- A2-F34 (P12-1 part): optional Stage 2 warning `no_allows`. F5.38 says Stage 2 does not act on "no allows" sites. F7.57 marks hole 1 prompt only. Rule 4 and rule 5: documented limit, model-caused. The P12-9 and P12-16 parts ask for no edit (F7.65, F7.61). No row.
- A2-F35: rulings with no change. Nothing to edit beyond X28, X30.
- A2-F36: shallow-module note, "no change now". No edit.
- A2-O2 fix part "a live part with a structure fault is dropped at once, cap 3 × parts + 2": Fable's fix (X18, X21) wins by rule 1.
- A2-O1 fix (`Scope.for_run`, state matches `real`): Fable's fix (X36, X52) wins by rule 1.
- A2-O18 shape `part = <kind>:<name>`: Fable's shape (X3) wins by rule 1.
- A2-O13 "delete B55": Fable's replacement sentence (X56) wins by rule 1.
- A2-O23 fix part "pin source at `v5-old` with sha256": Fable's user item 2 path (X48) wins by rule 1.

## User items
1. `events(tool=...)` name check at build (formula B12). The spec holds it for the user (F4.155, F7.65). Recommend: keep it. A name that is not an O action makes the item a stub. It fails closed and costs nothing. The open hole shrinks to "a wrong name that is still an O action".
2. Source of the question-writing lessons for stage1 P10 (F4.14). `lessons/question_style.md` is gone from RB. Recommend: allow one copy of its section 2 from tag `v5-old` into `RB/specs/` as a named spec input.
3. F4.153 says code rewrites the O tool name inside `events()`. Recommend: no rewrite (X52, X58). Events carry the O name, so the match works. The outcome is the same. It needs amendment A3.

## Cross-slice
- X1 edits build B10 (slice A1). A1 must agree that internal errors give exit 1, not exit 2.
- X2, X3 edit build B25 and the build summary (slice A1).
- X52, X58 rely on state B23 (slice B) staying "X is an O action name, matches `tool`". Opus O1 proposed the opposite (match `real`). Slice B must not change state B23 to `real`.
- X53 adds `<atom>__bv_true` twins in the rule table. fact_eval and guard (slice B) must accept a twin fact name with blocking value true.
