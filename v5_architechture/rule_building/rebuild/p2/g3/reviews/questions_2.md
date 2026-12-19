# questions review 2 (fix diff bf5c5cf)

Verdict: **ACCEPT**. Tests: 193 passed, 0 refused paid calls.

| fix | done right? |
|---|---|
| 1 RecursionError | yes. `parse_answer` catches `(ValueError, RecursionError)` → None. |
| 2 entry types | yes. `id`/`question`/`quote_from` must be str. `key_args`/`facts` must be list/tuple of str. Checked in `_check_entry` before the length check, so `key_args: None` → `QuestionEntryError`. |
| 3 duplicate keys | yes. `object_pairs_hook=_no_dupes` raises ValueError → None. Nested dupes also rejected, fine. |
| 4 respond key args | yes. Key args skipped when `action == "respond"`. |

Note: no new tests for QS-new-1..3 in this diff. Not checked whether the lead added them elsewhere.
