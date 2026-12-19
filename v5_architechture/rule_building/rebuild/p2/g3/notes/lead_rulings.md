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

## state (code review 1)
- Fixes 1-3 taken. Fix 4 (event args keyed by Arg.path only) deferred to Session C with the Arg.name gap; keep current tests.
- Add to cases/state.md a "## Slice D" with:
- ST-119: conv A and conv B share prefix `[c1]`. `vA = at(A, s)`, then `at(B, s')` with `[c1, c2]` replays only `c2`. `vA` still shows the DB without `c2` and is not stale. (Covers the detach path, untested today.)
- ST-120: same as ST-119 but B extends twice. `vA` stays equal to its own check.
- ST-121: top-level table value is `None` or a string → `db`/`db_all` raise `ReadUnknown` (after fix 3).
- ST-122: a replayed tool mutates its `args` dict → the next `at()` still reuses the cache (key unchanged) and the conversation's `Call.args` is unchanged.
- ST-123: `run_tool` raises on the second of two new calls → `StateError`; the next `at()` restarts from `fresh_db()` and a still-latest view of another conversation keeps its own data.
- ST-124 (perf, optional): count deep copies or use a DB object that records `__deepcopy__` calls. Extending the same conversation step by step makes no copy of the shared DB (after fix 1).

## questions (user Q3 yes)
- Add to cases/questions.md "## Slice F": QS-192 reply wrapped in a ```json fence (opening fence with the `json` info string) is parsed like a bare ``` fence. QS-193 a ```python fence stays invalid.

## fact_eval FE-049 (arbiter)
- Fix only test_fe_049 as the ruling under FE-049 in the g3 worktree `RB/p2/g3/disputes.md` says (path: /home/azureuser/wt/v5-p2-g3/v5_architechture/rule_building/rebuild/p2/g3/disputes.md, FE-049 section only).
