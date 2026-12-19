# window: case reviewer notes

Case list: `RB/cases/window.md`, 158 cases in 5 slices (A 39, B 32, C 30, D 31, E 26). Was about 180 in 3 slices.

## AMENDMENT A1: floor from a call whose real name is not in O (blocks WN-109, WN-113)
B21, B27 and B28 say such a call "counts as a write for the read and reply floor". But B27 also needs "one of the match ids in an argument that refers to a type". O has no arg info for an unknown tool, so no arg refers to a type. Read literally, such a call can never match, and the B-X46 clause does nothing.
Proposed wording for B27: "For a call whose real name is not in O, every arg counts as type-referring: it matches when any arg value (list values expanded) equals a match id as text."
Why: F6.39 says every doubt about a tag counts as a write. A floor cuts an earlier "yes" out of the window, so the strict reading sets the floor.
This changes what the guard blocks or allows (a later floor can drop an earlier yes). So the main session may want to raise it to the user.
Known ids for a reply (WN-081) are not part of this. B15 settles them: an unknown tool has no type-referring arg, so it gives no known id. If A1 is accepted, the main session should say whether it also extends to known ids.

## AMENDMENT A2: `MAX_KEY_ARGS` (blocks nothing)
B65 lists `MAX_KEY_ARGS=2`. The Constants line, the skeleton and every other rule do not have it. No rule uses it. Proposed: drop it from B65. No case tests it.

## LEAD L1: `words=` with upper-case entries
B11 compares the lower-cased id against the list. B13 lower-cases only the system file. So `words=["ABCD"]` would not drop `ABCD` when read literally. No behavior effect in production (guard passes the system list or a test list). Suggested ruling: keep the literal reading; tests use lower-case entries only. WN-019 deleted.

## LEAD L2: order of reply match ids
`Windows.match_ids` is "in found order". For a reply it is not clear if that is text order or known-id order. The windows do not depend on the order (any id counts as a mention). Suggested ruling: builder's choice; WN-074 asserts a set.

## LEAD L3: list args
"Non-list" (B15 create, unknown) can be read from the O arg `value_type` or from the value's Python type. The fixture makes both agree, so tests do not pin it. Suggested ruling: the value's type (a list value is skipped), since B8 already works on raw values.

## LEAD L4: system word list
B13 (first existing file, read once, lower-cased) is not tested directly. A test would depend on the host's `/usr/share/dict`. WN-018 only checks that `words=None` runs and keeps an id with digits. The code reviewer should read B13 in the diff.

## Reviewer changes
- Deleted as duplicates or vague: WN-002, 005, 019, 035, 036, 042, 060, 068, 096, 115, 130, 138, 147, 153, 161, 163, 164, 170, 182, 183, 184, 185, 186, 188.
- Rewritten: WN-019 (deleted), WN-143 (adjacent mentions), WN-167 (floor call after all talk), WN-132/133/141/145/148 (named user Talks so the alternating filler does not break them), WN-136 (merged with 138), WN-160 (merged with 161), WN-051, WN-062 (fixture gets `thing_ids`), WN-081 (ruled `()`), WN-114, WN-180 (exact window), WN-192 replaces nothing.
- Added: WN-191 (agent Talk sharing the floor call's index is cut), WN-192 (talk at or after the step is not seen). WN-187 moved to slice A as a pure `has_id` case.
- Fixture: fake O class (skeleton `O` methods raise `NotImplementedError`), `floor=k` shorthand, list and arg-order rules.
