# window review 1 (code at 8e7c726)

Verdict: **FIX** (1 small fix; everything else accepts).

Tests: `tests/v5/test_window_*.py` 161 passed (run in this review, conftest guard active, 0 refused paid calls).

## What was checked and holds
- Floor (B20–B29). Only `done` calls are candidates. Update/create/unknown use the same O tool only, so an unknown real name never sets those floors (B21). Update keeps an earlier call whose target is missing or unusable (B24), and compares as text (int 12345 = "12345"). Read/reply take the last `done` write (unknown real name counts as write, A1 reading: all top-level args, lists expanded) whose type-referring arg equals a match id exactly. No match ids gives no read/reply floor. Failed calls and read tools never floor. No path found where the floor lands too early or is dropped when a valid floor exists. So no path keeps an old "yes" in the window beyond what B30 accepts.
- Floor order depends on `executed_before` order. The real `Conversation.executed_before` returns calls in `(index, pos)` order, so `same[-1]` and `reversed(done)` are right.
- Span and window (B31–B48). Span = last 8 after the floor. Agent mentions count only with a user message later in the span. Extra message comes from the whole talk but never at or before the floor. Retry from the earliest counted mention, dropped when its start equals the first's.
- Fallback (B49–B54). Chosen from all talk after the floor, not only the span. Last agent + last 2 user, in order. Empty gives `kind="empty"`, `start=None`.
- Match ids (B8–B16). bool rejected, int to text, dedup keeps first. Create skips owner, lists and plain args. Unknown keeps owner. Read expands lists. Reply known ids come from type-referring args of all executed calls (failed too), O tools only (WN-081 ruling).
- B4 raises `WindowError` before any conv call. B6 drops other roles. B7: only state is the word-list cache, which B13 allows.
- $0 and coupling: stdlib only (`os`), O and conversation used only through public fields. No network, no vendor import.

## Fix list
1. `window.py:88-97` (`has_id`). The boundary check runs on `text.lower()`. `str.lower()` can make a string longer (`"İ".lower()` is `"i̇"`, 2 chars, the second U+0307, not `isalpha`). So `has_id("İBK7731", "BK7731")` returns True, but B17/B19 say a letter right before means no match. The window gets an extra mention. Fix: find matches on the original text with `re.finditer(re.escape(id_), text, re.IGNORECASE)` and test `text[m.start()-1]` and `text[m.end()]`. Contract B17, B19; fact F6.51. Add a case (see M1).

## Points for the lead (no fix asked)
- L-a. `key_ok` (`window.py:76`) uses `str.isalpha()`. So a value with a space or a dot and no digit stays an id: "John Smith", "New York", "mia.li@shop.com". F6.48 reads "letters only (no digit, `_`, `-`)", which would drop them. B10 is between the two. This changes mentions and read/reply floors. Suggested ruling: follow F6.48, i.e. ignore unless the id has a digit, `_` or `-`, or is all upper case. Needs a lead call. It may be a user question because it moves floors.
- L-b. `_load_system_words` (`window.py:61-68`) stops at the first existing file even if it cannot be read, and then uses no list. "Unreadable is treated as absent" could also mean "try the next file". Low effect. Suggested ruling: try the next file.
- L-c. Create match ids skip the tool's `target_arg` (`window.py:171`). F6.43 says "the other arguments", which supports it. No test pins it, since the fixture's create tool has no target arg.
- L-d. Update floor (`window.py:207-208`): an earlier same-tool call whose target value is a list or another unusable type counts as "no target value" (B24), so it can set the floor. This is the strict side (later floor), fine with B30.
- L-e. A1 is still provisional. The code follows the proposed wording (WN-109, WN-113 pass). If the main session rejects A1, `_call_values(c, None)` at `window.py:149-150` must return `[]` for the floor.

## Missing cases (ideas)
- M1. `has_id("İBK7731", "BK7731")` → False (fix 1).
- M2. Update floor: same-target call at 2, other-target same-tool call at 4 → `floor=2` (later non-matching call must not win).
- M3. Update floor: earlier same-tool call with a real name not in O → no floor (B21 for update).
- M4. Read floor: matching write `done=True` at 2, matching write `done=False` at 4 → `floor=2`.
- M5. Create tool with a `target_arg` that refers to a type: its value is not a match id (L-c).
- M6. Key filter on "John Smith" / "mia.li@shop.com" once L-a is ruled.
- M7. Pending update tool with `target_arg=None` in O: match ids `()`, floor = last same-tool call.
