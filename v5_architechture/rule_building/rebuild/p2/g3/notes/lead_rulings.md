# G3 lead rulings for case and test agents (2026-12-19)

## conversation (code review 1 case ideas)
Add to `cases/conversation.md` Slice D: CV-112 (two calls share id `c1`, each followed by its own `T(c1,..)`: first gets o1, second o2, both executed; FIFO per id), CV-113 (int call `id` → ConversationError), CV-114 (`arguments="["*100000` → no exception, args None, args_error set, call listed), CV-115 (tool message with no `tool_call_id`, no null-id call pending, an id'd call unmatched → ConversationError), CV-116 (dict `arguments`: editing `Call.args` does not change the input message; parse deep-copies).

## paid_gate
LEAD-1..6 accepted as suggested. The lead switches `tests/v5/conftest.py` to `v5.paid_gate.install(allow_subprocess=True)` after paid_gate is green (PG-085..087 wait for that).

## guard
LEAD-1..8 accepted as suggested. LEAD-4: `Pending.args` key is `Arg.path`; fact_eval reads the same key.

## replay
A1 (`v5.ontology.load(<compiled>/O.json)` in main) and A2 (`domain=` kwarg on `load_saved`) and A3 reading (a) (`set_answers` kwarg on `replay()`): adopted provisionally. Write the tests against them. They stay listed as amendment requests for the main session.

## window
A1 (unknown-tool call: every arg counts as type-referring) adopted provisionally, because F6.39 says every doubt counts as a write. Write WN-109 and WN-113 normally. A2 blocks nothing.

## window (code review 1)
- L-a: the key filter follows F6.48 as written: a value of letters only (no digit, `_` or `-`) is not a key, even with spaces or dots ("John Smith", "New York", "mia.li@shop.com" are dropped). Cite F6.48.
- L-b: an unreadable word-list file counts as absent; try the next file.
- L-c: create match ids skip the tool's `target_arg` (F6.43 "the other arguments").
- Add to `cases/window.md` a "## Slice F" with: WN-193 `has_id("İBK7731","BK7731")` is False. WN-194 update floor: same-target call at 2, other-target same-tool call at 4 → floor 2. WN-195 update floor: earlier same-tool call whose real name is not in O → no floor. WN-196 read floor: matching write done=True at 2, matching write done=False at 4 → floor 2. WN-197 create tool with a type-referring `target_arg`: its value is not a match id. WN-198 key filter drops "John Smith" and "mia.li@shop.com" (L-a). WN-199 pending update tool with `target_arg=None`: match ids `()`, floor = last same-tool call. WN-200 unreadable first word-list file, readable second: the second is used (L-b).
