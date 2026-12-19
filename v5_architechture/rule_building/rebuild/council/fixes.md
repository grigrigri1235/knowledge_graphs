# Council fixes, merged (step 1d, 2026-12-19)

Fix rows live in three files, one per slice: `fixes_A1.md` (51), `fixes_A2.md` (58), `fixes_B.md` (49).
This file holds the lead rulings on cross-slice points. A lead ruling beats any row it names.
Editors: read this file whole, then every row in the three slice files whose `target contract` is one of your files.

## Lead rulings (L1-L15)

| id | rows | ruling | reason |
|---|---|---|---|
| L1 | A1-X44 vs A2-X1 | Internal error (`DraftCheckError`, `Stage2Error`, `TaggerError`, `Stage0Error`, any other exception) → exit 2, `failed: true`, reason `internal error: <ExceptionClass>`. Exit 1 stays for cross-file problems only. Apply A1-X44 and the A1 Errors-table rows. A2-X1 is replaced by: build B10 keeps exit 2 and adds "never a bare traceback after the run folder exists"; stage1, draft_checks, stage2 Errors tables say "exit 2, see build B10". | The spec leaves it open (G2.11, G7.2). An internal error stops the build before the gates run, like a backend stop. Exit 1 is a gate result (F7.77, F7.78). |
| L2 | A1-X51 vs A2-X34 | Take A2-X34: `OProblem.code` = the formula `Problem.kind`, or `helper_static`, or `derived_from`. `OProblem.field` (`expr`, `skip`, `test`, `python`, `derived_from`) tells skip from expr. Drop A1-X51. A1-X23's last sentence reads "codes from `content_check` are set by formula B45". | formula is owned by slice A2. `field` already separates skip from expr problems (reason of S11). |
| L3 | A2-X38, A2-X39 vs B-X40 | The helper failure kind is `type_error` everywhere (F6.18). Apply B-X40 (formula T62 and the kind table: `helper_error` → `type_error`). A2-X38: do not swap the helpers docstring; keep `type_error`, apply the rest of A2-X38. A2-X39: map to `helper_none_arg`, `type_error`, `non_plain_result`, `non_finite`. B-X6 row 8 = `type_error`. | F6.18 names `type_error`. |
| L4 | A1-X11 vs A2-X3 | Summary stub row = `{stage, chunk, kind, name, reason}`. Stage 1 rows copy `Stage1Result.stubs` (S34) and add `stage: 1`. Stage 2 rows: `stage: 2`, `chunk: null`, `kind` from the O record. Keep A1-X11's B18 numerator sentence. | `kind` is known for a Stage 2 stub, so null loses data. |
| L5 | A1-X18, A1-X27, A2-X56 | One call site set, no conflict: draft B37 and build B37 call `ontology.validate(o, content_check=formula.content_problems)`. stage2 does not validate O. Apply all three. | Rows agree once read together. |
| L6 | A2-X52, A2-X58, state B23 | state B23 stays as is: `events(tool=X)` matches the O action name on `tool`. Slice B makes no B23 change. Opus A2-O1 (match `real`) is rejected. | Fable wins (A2-F3). |
| L7 | A2-X53 → fact_eval, guard | New rows. fact_eval: "A fact name `<atom>__bv_true` evaluates the same expression as `<atom>`, with blocking value true. It is a normal fact in every fault-table row." guard: "A rule-table fact may be a `__bv_true` twin; guard treats it as any other fact." | A2-X53 adds the twins; slice B must accept them. |
| L8 | A1-X22, A1-X41 | Slice B accepts both. guard B1: `Guard.load` raises `GuardLoadError("build not passed")` when `compiled/build_ok.json` is missing. state: serves the record key as `<type>_id` when stage0 added that field. | No B row conflicts. |
| L9 | B-X6, B-X14, B-O25 | fact_eval editor copies kind names from formula's kind table (formula line "Blocking kinds") after L3, and the `bind_sources` signature from stage2's Interface. S49 `step` stays dropped. No Stage 1 contract line uses `e['step']` (lead grep of stage1, draft, formula). | Checks the B slice left to A2. |
| L10 | A1-X14 vs A2-X2 | Take A2-X2: build reads `uncited_sentences` from `Compiled.rule_set["dispositions"]` rows with `no_rule`, grouped by chunk, lost chunks left out. Replace the A1-X14 text in build B25. | stage2 B13 already computes "no kept rule cites it" (F7.84). One source, no second set-difference. |
| L11 | A2-X39, formula B49 | `HelperError.kind` `unknown`, `arg_count`, `not_runnable` map to `type_error` at run time. | F6.18: any helper exception gives `type_error`. |
| L12 | B-X1 | guard, replay and questions use the new `Step.pos`, `executed_before(step)`, `at(conv, step)` from conversation, not a bare index `i`. | Callers must match the B-X1 interface. |
| L13 | A2-X53, stage2 B29/B30 | formula adds `rename_negated(text, atom, new) -> str`: renames only the occurrences of `atom` under an odd number of `NOT`; other text unchanged. stage2 B29/B30 call it to make `<atom>__bv_true`. Add a B line with examples and a test row. | `polarity` is per atom; the twin needs per-occurrence parity. |
| L14 | A2-X31 rest, F4.101 | The DISCOURAGED example comes from v5-old `language_spec.py` (`DISCOURAGED`, read-only via `git show v5-old:<path>`). formula gets one B line stating it and what it gives at run time, plus a RUNTIME_CLAIMS row. stage1 P7 quotes it by that B line. | F4.101 fixes a stale prompt line; the example must be pinned. |
| L15 | L12, window | `window.windows(conv, step, ...)` takes a `Step`, not a bare index. It uses `executed_before(step)` and `step.index`. guard B31 passes `step`. | Finishes L12. |

## User items for 1e
Collected from the three files' `## User items`: A1 (2), A2 (3), B (5). They go in the 1e batch with `gaps_resolved.md` section A.
