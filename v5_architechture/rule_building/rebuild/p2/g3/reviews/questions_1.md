# questions review 1 (Opus code reviewer)

Code: `predicate_correctness/v5/questions.py` at `4db4772` (unchanged at HEAD `d094925`).
Tests: `~/.venvs/v5/bin/python -m pytest tests/v5/test_questions_*.py -q` → 193 passed, $0 guard: 0 refused calls.

## Verdict: FIX (small)

No fail-open path found. The fixes are robustness and strictness items. None of them can turn a block into an allow today. Fix 1 and 2 break the contract's own error rules, so they are not optional.

## Polarity walk (the main check)

Every path that ends in outcome `yes` or `unclear_allow`:

| path | how it can reach yes / allow | holds? |
|---|---|---|
| T1 `yes_first` | `status == "yes"` needs `parse_answer` ok AND `quote_ok` (l.221-225) | yes |
| T3 `retry` yes | `s2 == "yes"`, same status rule; every other call-2 status → `no` (l.246) | yes |
| T4/T5 `second` yes | same status rule (l.251) | yes |
| failed quote | status `quote_failed` → never `yes`; T1 → goes to call 2; T3 → `no`; T4/T5 → `unclear` | yes |
| invalid reply | status `invalid`, same as failed quote | yes |
| non-str reply | `parse_answer` → None → `invalid`; not cached (l.215) | yes |
| cache hit | parsed and quote-checked again (l.217-225) | yes |
| backend error, call 1 or 2 | `except Exception` → `error`, answer None, quote None (l.258); call-1 answer is not kept (B38) | yes |
| `PaidCallRefused`, `AnswerPending`, `StaleAnswer` | re-raised before the broad `except` (l.256); never stored in cache, because `complete` raises before the store | yes |
| no backend | `error` (l.201), after set answer, before empty window (B42) | yes |
| `unclear` + `on_unclear: allow` | `unclear_allow` only if `allow` is a Mapping with a real `bool` for every fact (l.82-84); `1`/`0` rejected | yes |
| bad/missing `on_unclear` | `unclear_block`, detail `bad on_unclear` | yes |
| set answer `block` | `unclear_block` (G3-A1 reading) | yes |
| set answer `allow` | `unclear_allow` only via the same allow-entry check; no entry → `unclear_block` | yes |
| set answer `yes`/`no`/other | `QuestionEntryError` before any work (l.186) | yes |
| empty window | `no` (B14/B15, documented limit, no belt added) | as contracted |

`fact_eval` turns `unclear_block` and `error` into the blocking value. That is its contract, not checked here.

## Fix list

1. `questions.py:130-133` — `parse_answer` catches only `ValueError`. A deeply nested reply (`"[" * 100000`) makes `json.loads` raise `RecursionError`. B27 says bad JSON → `None`. Inside `ask` it ends as `error` (blocks, so not fail-open), but it should be `invalid` → call 2. Direct callers of `parse_answer` get a raw exception. Catch `RecursionError` too. Same bug was fixed in `conversation` review 1.
2. `questions.py:67-72` and `81-83` — malformed entry types leak raw exceptions. `key_args: None` → `TypeError` from `len` (l.71). `facts` not a list on the set-answer `allow` path runs `_on_unclear` outside the `try` → raw `TypeError`. Contract "Errors": "No other exception leaves `ask`" and `QuestionEntryError` covers "entry lacks a required key". Check types in `_check_entry`: `id`, `question`, `quote_from` str; `key_args`, `facts` list/tuple of str → else `QuestionEntryError`.
3. `questions.py:134` — duplicate keys pass. `{"answer":"no","answer":"yes","quote":"x"}` parses as `yes` (last wins). B27 calls it a strict parse. The quote check still runs, so this is not fail-open. Use `object_pairs_hook` to reject duplicate keys → `None`.
4. `questions.py:100-107` — B31: for `respond` "the action line is `respond`". The code still appends `key_args` for a `respond` step. Likely no `respond` entry has key args, so low. Either skip key args when `pending.action == "respond"` or the lead rules B28 wins; then note it.

## Notes (no fix)

- `l.174` `rstrip(":")` strips all trailing colons, B24 says one. `user::` is a label either way. No change needed.
- `l.196-200` set-answer outcomes follow the G3-A1 suggested reading. If the main session picks the alternative (`set_block`/`set_allow` outcomes), this block changes. Keep the code comment until ruled.
- G3-A2 (```` ```json ```` fence) is not applied: such a reply is `invalid` (l.128-129). Correct per current B27. If accepted, the fix is to drop an opening `json` info string after the fence.
- Cross-module: `fact_eval` B19 reads `ctx.set_answers` itself (G3-A1 note). If `fact_eval` maps set answers alone, `ask(..., set_answer=)` is dead code. The two contracts must agree before `fact_eval` is built.
- `windows.first is None` would raise `AttributeError` out of `ask` (l.203). The `Windows` type says `first: Window`, so not a fix.
- Invalid but successful raw replies are cached (l.215-216). B33 allows it ("only successful raw replies", meaning no exception). Fine.

## Missing cases (ideas for the lead)

- QS-new-1: `parse_answer("[" * 100000)` → None; and in `ask` call 1 → status `invalid`, call 2 sent.
- QS-new-2: duplicate `answer` key → None (after fix 3).
- QS-new-3: `key_args: None` and `facts: "x"` with `set_answer="allow"` → `QuestionEntryError`.
- QS-new-4: `allow` with value `1` (int, not bool) and `on_unclear: allow` → `unclear_block`, detail `no allow entry`. Check it is covered; the bool-vs-int case is the polarity edge.
- QS-new-5: T3 call 2 `yes` with a quote found only in `windows.first`, not in `retry` → `no` (B26 window of that call).
- QS-new-6: `quote_from: "user"` with the quote only in the pending reply → quote fails (B23 is agent/either only).
- QS-new-7: cache holds a non-str value under the key → `invalid`, no backend call.
- After G3-A1 ruling: assert outcome/answer of QS-045, QS-046, QS-051; and set `allow` with no allow entry → `unclear_block`.
