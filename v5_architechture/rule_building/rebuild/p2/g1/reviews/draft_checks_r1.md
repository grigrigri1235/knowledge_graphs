VERDICT: FIX

Review r1 of `draft_checks` (`predicate_correctness/v5/draft_checks/__init__.py`, `field_check.py`).
Tests: 190 passed, 0 failed (`tests/v5/test_draft_checks_*.py`, $0 guard: 0 refused). FT-42 and CK-7 pass too, but they are under dispute, so they are not counted here.
No paid path: only `v5.draft`, `v5.formula`, `v5.ontology`, stdlib. No test edits in scope.

## Backstop note (why most fail-open paths are closed)
`draft.apply_draft` (draft.py:681-694) re-runs `validate_draft` and the O-merge diff. So a field-rule problem that `_locate` cannot place (`__init__.py:248`), or an added `OProblem` with `record is None` (`__init__.py:332`), does not pass as clean. It raises `DraftCheckError` (exit 2). That is loud, not silent.
The catch is that `apply_draft` does not redo the checks this module owns: the field check, placeholders, args per rule (B36), item of another action (B37), respond-names-stub (B22), and skip polarity (B40/B42). Swallowed errors on those paths are real fail-open risks. Musts 2 and 3 cover them.

## Fixes

1. **must**. `field_check.py:237-241` (`_parse`) and `__init__.py:136-138` (`_args_reads`). Rows: formula.md:40-41 (`parse_expr`: "For field checks in draft_checks") and formula.md:272 ("`draft_checks` (uses `parse_expr`)").
   What is wrong: both call stdlib `ast.parse` directly. So the field check and `check_expr` can disagree on what parses: different stripping, and `MemoryError`/`OverflowError` are not caught. In `_args_reads`, `RecursionError` is not caught either.
   What right looks like:
   ```python
   from v5 import formula
   def _parse(expr):
       try:
           return formula.parse_expr(expr)
       except formula.FormulaSyntaxError:
           return None
   ```
   Drop the `.strip()` so the text parsed equals the text `check_expr` parsed. Keep `src = expr` for `get_source_segment`. In `_args_reads`, use the same `formula.parse_expr`/`FormulaSyntaxError` pair instead of `ast.parse` + `(SyntaxError, ValueError)`.

2. **must**. `__init__.py:485-488` (`closure`). Rows: B36, B37, B22 (fail-open).
   What is wrong: `except Exception: pass` around `formula.atoms(formula.parse_condition(...))`. Any error (a bug, `TypeError`, a non-text condition) leaves the closure empty. Then the args-per-rule check, the item-of-another-action check and the respond-stub check all pass silently for that rule. `apply_draft` does not redo these checks, so the rule is kept.
   What right looks like: catch only `formula.FormulaSyntaxError`. A rule whose condition does not parse is already a `broken rule` from `validate_draft`, and phase B skips it at line 541 before it calls `closure`. Any other exception must propagate.

3. **must**. `__init__.py:279-282` (`item_record_type` in `try/except Exception`). Row: B31 (fail-open).
   What is wrong: a bug in typing turns into "no type". Every later expression that reads that item then skips its field check, with no problem and no log. `item_record_type` already returns None on a parse failure and catches `RecursionError` itself, so this wrapper only hides real faults.
   What right looks like: remove the `try/except`. Call `rt = item_record_type(...)` directly.

4. **should**. `__init__.py:441-444` (`blocking_values`). Row: B42. `except Exception: continue` skips a rule's condition. A draft rule that is alive at round start but has an unparsable condition then gives no polarity. That can turn "not known" (the skip should be stubbed) into "known" (the skip gets cleared). Catch only `formula.FormulaSyntaxError`.

5. **should**. `field_check.py:251-254`. Rows: B30, B35. A `RecursionError` mid-walk returns the problems found so far as a clean result. Right: append one problem, e.g. `"expression too deep to field-check"`, so the part becomes a stub rather than passing unchecked. `item_record_type` returning None at line 266-267 is fine as is.

6. **should**. `__init__.py:374`. Row: B40 ("`derived_from` recomputed"). A cleared skip sets `derived_from = []`. That wipes any names that do not come from the skip, for example `key_args`, if `draft` puts those in `derived_from`. Right: recompute from what is left. If draft's rule is "question `derived_from` = names in skip only", then `[]` is correct: add a one-line comment that cites that draft row.

7. **should**. `__init__.py:209-211`. Row: B14. Only a stub whose reason is `unknown sentence id` has its sentences filtered to the chunk's ids. A part stubbed for an earlier field rule (a shape problem comes before the sentence checks in `validate_draft`, draft.py:268 vs 336) keeps its out-of-chunk ids. Later rounds ignore `sentence_unknown` on a stub (line 258-260). `apply_draft` runs validate with `chunk=None`, so it does not catch it either. Right: always filter `sentences` to `chunk.sentence_ids` in `apply_stub`. If nothing is left, the next round drops the stub via `sentences_empty`.

8. **should**. `__init__.py:372-375`. Rows: B40, interface `ClearedSkip.skip_value: bool`. A skip is cleared whenever `skip_value != val`, and that includes `skip_value is None`. So `ClearedSkip(skip_value=None)` is possible. Right: treat `skip_value` that is not a bool like the equal case (stub `bad skip`), or assert that `validate_draft` already rejects it.

9. **should**. `__init__.py:640-641`. Row: B2. A draft whose `chunk_id` is present but names another chunk is silently overwritten with `chunk.id`. Right: emit a `CheckWarning` (or document the choice) so a wrong chunk id is not hidden.

10. **should**. `__init__.py:596`. `merged = self.tmp_merge(d)` is dead (unused). Remove it. It also runs one more merge that can raise `DraftCheckError` for no use.

11. **should**. `__init__.py:189-192`. Contract "check_and_fix never raises on a bad draft". `tmp_merge` maps `OntologyFormatError`/`DraftError` from `draft.merge` to `DraftCheckError` (exit 2) in the middle of the rounds. If `draft.merge` can raise on a draft that is shape-valid but bad in content, that is a raise on a bad draft. Not checked whether it can. Right: leave as is if `draft.merge` is truly unchecked (S30), and add a comment that says so.

## Checked and fine
- **Round logic (B3).** Phase A collects every fate first (`fates`, `skipbad`), then applies them: stubs, then cleared skips, then drops of items, subtypes and helpers. Phase B runs on the post-A state (`tmp_merge(d)` fresh, `validate()` on `self.d`) and only drops rules. `put` lets a drop override a stub, never the reverse.
- **Stub vs drop fates.** Unusable names and helper faults are drops (B12, B16). Content faults on a stub are ignored (B13). Structure faults on a stub are a drop with `stub still broken in structure` (B14). A stubbed part that is later dropped is removed from `stubs` (B9, line 218). `derived_from` is set to `[]` on a stub (B14, B47). Dropped names are scrubbed from the others' `derived_from`.
- **Fixpoint and cap (B4, B5).** The loop stops when neither phase changes anything. Stubs are skipped by every content check, so no part is re-stubbed. `cap = 3 × parts + 1` is counted after `normalize_draft`, and `rnd > cap` raises `DraftCheckError`. That is correct.
- **B22** uses merged O, so stubs already in O count. **B37** follows `key_args` and subtype parents through the closure. **B42** handles the exception rewrite, subtype test items and "used elsewhere → not known".
- **B6** maps `DraftError` to `DraftCheckError`.

## Test doubts
None found in the time given. FT-42 and CK-7 were not judged (disputed).
