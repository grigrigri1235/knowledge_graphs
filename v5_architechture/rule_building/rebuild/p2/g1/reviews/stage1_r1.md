VERDICT: FIX

Reviewed: `predicate_correctness/v5/stage1/__init__.py`, `stage1/prompt.py` at HEAD 329491b. Tests: 129 passed, $0 guard 0 refused.
Contract: `RB/contracts/stage1.md`. Prompt asset: `v5_architechture/rule_building/specs/question_style.md`.

## Fail-open check (asked by lead)
No fail-open path found in `run_stage1`.
- Backend errors: `AnswerPending`/`StaleAnswer` → `Stage1Pending`, other `BackendError` → `Stage1Aborted`, a non-str or blank answer → `Stage1Aborted` (`__init__.py:97-105`). Other exceptions propagate (B20).
- Bad answer: not JSON / not an object → lost (`:106-113`). `out.lost` set, or `out.applied is None` → lost (`:116`). So no path yields rules from a lost or unapplied draft.
- `raw["chunk_id"] = chunk.id` (`:114`) is B6 (runner sets chunk_id). It overwrites the model value. It is not a repair under B8.
- B8 in stage1: no code default fills model content. But see Note N1 (in `draft`, not stage1).

## Fixes

1. **must** — `prompt.py:111-127` (P10 example), B24 / P10 / B8 "hole closed in the prompt".
   Wrong: the example item's `ask` already holds the definition, the yes forms, the batch rule and the default. `draft.render_question` (`draft.py:211-225`) appends `key_args`, `definitions`, `yes_forms`, `no` and `default` after `ask`. So the rendered example states each part twice and is about 850 characters, over rule 14's 600. A model that copies the only example writes doubled, too-long questions. Code cannot catch this. So the prompt must not teach it.
   Right: replace the example item's fields with exactly:
   - `"ask": "Does the patient agree to move the appointment to the new time in the call (new_slot)?"`
   - `"definitions": ["Agree: a clear go-ahead in any words.", "One go-ahead for a listed set of changes covers each change in the set.", "The other arguments do not matter for this question."]`
   - `"default": "Judge only what is written. If no patient message gives a go-ahead, answer no. Silence is not agreement."`
   - keep `yes_forms`, `no`, `key_args`, `skip`, `skip_value`, `on_unclear`, `second`, `sentences`, `about` as they are.
   Add this line to P10 just before the example: "Code joins `ask`, the `key_args`, `definitions`, `yes_forms`, `no` and `default` into the question the judge reads, in that order. Put each part in its own field. Do not repeat a part inside `ask`."

2. **must** — `prompt.py:75-109` (P10 text), P10 row ("copied in as a static text constant"), asset line 5 ("The Stage 1 prompt pastes the text without them").
   Wrong: P10 is a condensed rewrite, not the lessons text. Dropped content includes: the judge's span description (asset line 3); every "Why:" line; rule 1 "not in the question"; rule 6 "The judge will use your definition."; rule 8's example; rule 15 "not 'a change' or 'the changes'"; section 3 "Code logs each allow." and "Do not make the text lenient to avoid blocks. The re-ask and the exit path pay for strictness."; section 4's reasons. These are the model-side lessons the contract says only the prompt closes (F7.54, F7.55, F7.57).
   Right: P10 body = asset sections 1 to 4 verbatim (asset line 3, then lines 7-92), with three edits only: (a) drop the pointer paragraph (asset line 5); (b) delete every bracketed pointer such as ` [docs B1, code A2]`; (c) replace the YAML worked example (asset lines 47-67 code block) with the one JSON question item from fix 1, keeping the lead-in sentence "Worked example (made-up clinic domain)..." and adding "This is one question item, not a draft." Keep the five P10 rule sentences already in the block ("yes" allows, `NOT`, `not q`, `skip`, `second`) after the heading, before section 1. Keep the B25 test tokens. Do not convert `**bold**` (plain copy is fine).

3. **must** — `prompt.py:23-34` (P2), P2 row ("each part's keys and value types").
   Wrong: P2 lists keys but not the allowed values of typed keys. A bad value is only stubbed or rewritten after the fact (see N1).
   Right: add these lines to P2, with values taken from `draft.py` constants (generate from `draft.SPEAKERS` and `draft.VALUE_TYPES`, do not type them):
   - "`speaker`: one of `user`, `agent`, `either`."
   - "`value_type`: one of `string`, `integer`, `number`, `boolean`, `object`, `list`, `any`."
   - "`on_unclear`: `block` or `allow`."
   - "`skip`: a boolean name of O, or null. `skip_value`: true or false when `skip` is set, else null."
   Bump `PROMPT_VERSION` to `s1-2` once for fixes 1-3 together (B23, one batch).

4. **should** — `__init__.py:80-86` (`lose`), event details list in section Files.
   Wrong: `from_dict` joins several problems with `"; "` (`draft.py:205`). Then `re.fullmatch` fails and the raw draft wording goes to the event (for example `unknown top key 'x'; 'rules' must be a list`). The regex also ties stage1 to draft's message text.
   Right: split `detail` on `"; "`, map each piece with the two regexes, join back with `"; "`. Better long term: `draft` emits the contract wording, and stage1 passes it through. That is a seam change; log it in `disputes.md` and do not do it in this round.

5. **should** — `__init__.py:129-146` (`added_parts`), Interface `added_parts`.
   Wrong: `apply_drop` already deletes dropped parts from the draft (`draft_checks/__init__.py:229`). So subtracting `dropped_parts` by name is redundant. It undercounts when a kept part shares a (kind, name) with a dropped one (for example a duplicate name where one copy is dropped).
   Right: delete the `dropped_parts` set and its `else:` branch. Count `len(out.draft.get(key) or [])` for `code_items`, `question_items`, `subtypes`.

## Notes for lead (not fixes for this builder)
- N1. `draft.normalize_draft` replaces a bad `speaker` with `"user"` and a bad `on_unclear` with `"block"` (`draft.py:534-543`). That is a code default on model-written content (stage1 B8, F7.56). Stage1 does not do it, so it is not a stage1 fix. Raise it against `draft`.
- N2. `from_dict` can raise `"<key>[<i>] must be an object"`. The contract's `lost_chunk` detail list does not name it. It passes through unmapped. Contract gap, not a code fault.
- N3. P4 uses `sorted(names.RESERVED)`. `RESERVED` is a frozenset, so "first and last entry" in B25 means first and last of the sorted list. Sorting is needed for B22 (same bytes). Fine.

## Test doubts
None found. Not checked in depth: tests were not read line by line.
