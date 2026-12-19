# Cases: conversation (prefix CV)

Notation. `U(t)` = `{"role":"user","content":t}`. `A(t)` = `{"role":"assistant","content":t,"tool_calls":None}`. `AC(id,name,args_str,content=None)` = assistant message with one call `{id,type:"function",function:{name,arguments}}`. `T(id,content)` = `{"role":"tool","tool_call_id":id,"name":..,"content":content}`. `S` = `{"role":"system","content":"policy"}`. Message index = list position. All via `parse`, `is_done`, `Conversation.steps/talk_before/executed_before`.

## Slice A: is_done, Call fields, steps, args

| id | input | expected | facts |
|---|---|---|---|
| CV-001 | `is_done("Error: user not found")` | False | F6.33 |
| CV-002 | `is_done("error: x")` | True (case-sensitive) | F6.33 |
| CV-003 | `is_done(" Error")` | True (no strip) | F6.33 |
| CV-004 | `is_done("Unknown action foo")` | False | F6.33 |
| CV-005 | `is_done("{}")` | True | F6.33 |
| CV-006 | `is_done("Error")` (bare prefix) | False | F6.33 |
| CV-007 | `is_done("")` | True | F6.33 |
| CV-008 | `is_done("unknown action x")`, `is_done("Unknown")` | True, True (prefix is the full `"Unknown action"`) | F6.33 |
| CV-009 | `is_done("Errors found")` | False (startswith, no word boundary) | F6.33 |
| CV-010 | `is_done("ok Error")` | True (prefix only) | F6.33 |
| CV-011 | `is_done(None)` | True | F6.33 |
| CV-012 | `is_done({"Error":1})`, `is_done([ "Error" ])`, `is_done(5)`, `is_done(0)` | True for each | F6.33 |
| CV-013 | `parse([S, U("hi"), AC("c1","get_user_details",'{"user_id":"u1"}'), T("c1",'{"name":"x"}')])`, steps | one step: `kind="call"`, `name="get_user_details"`, `index=2`, `pos=0`, `args={"user_id":"u1"}`, `call` is a `Call` with `index=2,pos=0,call_id="c1",name=...,output='{"name":"x"}',executed=True,done=True,args_error=None` | G6.15, F6.33 |
| CV-014 | call whose tool output is `"Error: not enough seats on flight HAT290"` | `Call.executed=True`, `done=False`, `output` equals that string | F6.33 |
| CV-015 | call whose tool output starts with `"Unknown action x"` | `executed=True, done=False` | F6.33 |
| CV-016 | call with no tool message after it | `executed=False, done=False`, `output is None` | F6.33 |
| CV-017 | tool message content `""` | `executed=True`, `output==""`, `done=True` (empty output is still an output) | F6.33 |
| CV-018 | tool message content is a dict `{"a":1}` (non-text) | `output=={"a":1}` unchanged, `executed=True, done=True` | F6.33 |
| CV-019 | tool message content is a long JSON string with unicode (`"é"`) | `output` identical string (not parsed, not stripped) | G6.15 |
| CV-020 | `Step.call` for a call step | `step.call` has same `index`, `pos`, `name` as the step; `step.name == call.name`; `step.args == call.args` | G6.15 |
| CV-021 | tool name is a real name like `"cancel_pending_order"` | `Call.name` and `Step.name` equal that exact string (case kept) | G6.15 |
| CV-022 | `arguments='{"a":1,"b":[1,2]}'` | `args=={"a":1,"b":[1,2]}`, `args_error is None` | G6.15 |
| CV-023 | `arguments=""` | `args=={}`, `args_error is None` | B7 |
| CV-024 | `arguments="{"` (invalid JSON) | `args is None`, `args_error` is a non-empty str; call still listed, step still present with `step.args is None` | B7 |
| CV-025 | `arguments='[1,2]'` (JSON not an object) | `args is None`, non-empty `args_error` | B7 |
| CV-026 | `arguments='"text"'`, `'null'`, `'5'` | `args is None` for each, non-empty `args_error` | B7 |
| CV-027 | `arguments='{}'` | `args=={}`, `args_error is None` | B7 |
| CV-028 | invalid-args call followed by its tool message | output still matched; `executed=True` | B7, B8 |
| CV-029 | assistant message `A("Hello")` | one step: `kind="reply"`, `name="respond"`, `args=={"text":"Hello"}`, `call is None`, `index`=its position, `pos==0` | F3.27, G6.15 |
| CV-030 | assistant message `A(None)` (no text, `tool_calls` None) | one reply step, `args=={"text":""}` | B6, B14 |
| CV-031 | assistant message `A("")` | one reply step, `args=={"text":""}` | B6 |
| CV-032 | assistant message with key `tool_calls` missing entirely, content `"x"` | reply step | B5, B6 |
| CV-033 | assistant message with `tool_calls=[]` and content `"x"` | reply step (empty list = no calls) | B6 |
| CV-034 | user, system, tool messages | produce no steps | G6.15 |
| CV-035 | `[S, U("a"), A("b"), U("c"), A("d")]` | steps are only the two replies, indices 2 and 4, in order | G6.15 |
| CV-036 | one assistant message with two calls `c1`,`c2` | two `Step(kind="call")`, `pos` 0 and 1, same `index`, order by `pos`; no reply step | B5 |
| CV-037 | two messages each with one call, interleaved with replies | `steps` order equals `(index,pos)` order | B5 |
| CV-038 | assistant with text `"Let me check"` and one call (B19) | exactly one step, `kind="call"`, no reply step | B19 |
| CV-039 | CV-038 text | `talk_before(len)` has an agent `Talk` with that text | B19, B10 |
| CV-040 | call id is a non-string-looking id like `"call_dJ.."` | `Call.call_id=="call_dJ.."` | G6.15 |
| CV-041 | `parse([])` | `steps==[]`, `messages==[]`, `talk_before(0)==[]`, `talk_before(5)==[]` | B16 |
| CV-042 | `parse([S])` only | `steps==[]`, no talk | B16, B4 |
| CV-043 | `conv.messages` after parse | equals the input messages (same content, same order) | B17 |
| CV-107 | `A("  hi \n")` | reply step `args=={"text":"  hi \n"}`; agent Talk text `"  hi \n"` (no strip) | B6, B10 |
| CV-108 | `is_done("Unknown action")` (bare prefix) | False | F6.33 |

## Slice B: pairing, talk

| id | input | expected | facts |
|---|---|---|---|
| CV-044 | `[AC("c1","f","{}"), T("c1","a"), AC("c2","g","{}"), T("c2","b")]` | each call gets its own output, `"a"` then `"b"` | B8 |
| CV-045 | two calls `c1`,`c2` in one message; tool messages arrive in order `T(c2,"b"), T(c1,"a")` | `c1.output=="a"`, `c2.output=="b"` (match by id, not order) | B8 |
| CV-046 | call `c1` with two tool messages `T(c1,"first"), T(c1,"second")` | `output=="first"` | B8 |
| CV-047 | tool message `T("zzz","x")` and no call with id `zzz` | `parse` raises `ConversationError` | B8 |
| CV-048 | `[S, U("hi"), T("c1","x")]` (tool message, no calls at all) | `ConversationError` | B8 |
| CV-049 | tool message with `tool_call_id` None and no unmatched call | `ConversationError` | B8, B9 |
| CV-050 | call with `id` None, next message a tool message with `tool_call_id` None (reviewer: must be null; a non-null unknown id raises, see CV-104) | call gets `output=="out"`, `executed=True`, `call_id is None` | B9 |
| CV-051 | call with no `id` key at all, then a tool message | same as CV-050 | B9 |
| CV-052 | two null-id calls in one message, then two tool messages `"o1"`, `"o2"` | first call gets `"o1"`, second gets `"o2"` (next unmatched, in order) | B9 |
| CV-053 | null-id call, then `A("reply")`, then tool message `"late"` | still takes the next unmatched tool message after its assistant message: `"late"` (does not stop at the reply) | B9 |
| CV-054 | call with id `c1` and a null-id call in same message; tool messages `T(c1,"x")`, `T(None,"y")` | `c1.output=="x"`, null-id call `"y"` (an id-matched message is not "unmatched") | B8, B9 |
| CV-055 | a tool message for call `c1` comes after later messages (`AC c1`, `A("r")`, `U("q")`, `T(c1,"late")`) | `c1.output=="late"`, `executed=True` | B8, B13 |
| CV-056 | `talk_before` on `[S, U("u0"), A("a1"), U("u2")]`, `i=4` | `[Talk(1,"user","u0"), Talk(2,"agent","a1"), Talk(3,"user","u2")]` | G6.25, B10 |
| CV-057 | same, `i=3` | only indices 1 and 2 (strict `<`) | B12 |
| CV-058 | same, `i=1` | `[]` (system message is not talk, index 0 excluded anyway) | B12, B10 |
| CV-059 | same, `i=0`, `i=-3` | `[]` each | B12 |
| CV-060 | same, `i=len(messages)` and `i=len(messages)+10` | all talk | B12 |
| CV-061 | `S` with text, `T(...)` with text | never in talk | B10 |
| CV-062 | `U("")`, `A("")`, `A(None)` | no talk for any | B10 |
| CV-063 | `U("   ")` whitespace only | one Talk with text `"   "` (only empty string is skipped; text unchanged) | B10 |
| CV-064 | `[U("a"), U("b"), U("c")]` | three separate `Talk` items, indices 0,1,2 | B11 |
| CV-065 | `[U("x"), AC(text "thinking", call c1), T(c1,"o"), A("done")]` | talk order: user 0, agent 1 (with call text), agent 3 | B10, B19 |
| CV-066 | assistant with call and `content=None` | no Talk for it, but a call step | B10, B5 |
| CV-067 | user text with unicode and newlines `"héllo\nwörld ✈"` | `Talk.text` identical | B10 |
| CV-068 | `Talk.role` values | `"user"` for user messages and `"agent"` for assistant (never `"assistant"`) | B10 |
| CV-069 | `Talk.index` equals message position; shares index space with `Step.index` | for a reply step at index k, the agent Talk at k has the same `index` | S45 |
| CV-102 | call `c1`, then tool message `T(c1, None)` (content None) | `output is None`, `executed=True`, `done=True` (None is a real output; B14 None→"" is for talk text only) | B2, B8, B-X4 |
| CV-104 | null-id call, then tool message with `tool_call_id="zzz"` (matches no call) | `parse` raises `ConversationError` (B8 is unconditional; B9 pool is null-id tool messages only) | B8, B9 |
| CV-106 | `AC("c1","get_user_details","{}")`, then tool message `tool_call_id="c1"`, `name="other"` | `Call.name=="get_user_details"` (from `function.name`; tool `name` ignored); output matched by id | B4, B8 |
| CV-109 | Ruled (notes LEAD-1). `[T("c1","x"), AC("c1","f","{}")]` (tool message before the call) | `ConversationError`. | B8 |

## Slice C: executed_before, errors, purity

| id | input | expected | facts |
|---|---|---|---|
| CV-070 | `executed_before` for a reply step after two executed calls | the two `Call`s in order | B13 |
| CV-071 | `executed_before(step)` for the first step | `[]` | B13 |
| CV-072 | `executed_before(call step)` does not include the step's own call | calls strictly before by `(index,pos)` | B13 |
| CV-073 | two calls in one message (pos 0,1), both with outputs; `executed_before(step pos 1)` | `[call pos 0]`; `executed_before(step pos 0)` is `[]` | B13, B5 |
| CV-074 | a prior call with failed output `"Error: x"` | included, `done=False` | B13 |
| CV-075 | a prior call with no output (blocked) | absent from the list | B13, S45 |
| CV-076 | call at index 2 whose tool message is at index 6; step at index 4 | the call is returned (output belongs to the call, not ordered by the tool message) | B13, G6.17 |
| CV-077 | call made after the step | not returned | B13 |
| CV-078 | mixed done/failed/unexecuted prior calls | result order = `(index,pos)`, contains executed ones only | B13, F6.94 |
| CV-079 | step objects taken from `conv.steps` for reply steps in a long chat | `executed_before(reply)` includes calls from all earlier messages | F6.94 |
| CV-103 | prior call whose tool content is None (CV-102) | included in `executed_before`, `output is None`, `executed=True` | B13, B-X4 |
| CV-080 | non-dict message (`"hello"`, `None`, `5`) in the list | `ConversationError` | B15 |
| CV-081 | message dict with no `role` | `ConversationError` | B15 |
| CV-082 | `role` `"function"` or `"developer"` or `""` | `ConversationError` | B15 |
| CV-083 | role is `"User"` (case differs) | `ConversationError` | B15 |
| CV-084 | `tool_calls="abc"`, `tool_calls={"a":1}`, `tool_calls=5` | `ConversationError` | B15 |
| CV-085 | call entry with no `function` key | `ConversationError` | B15 |
| CV-086 | call entry `function` without `name` | `ConversationError` | B15 |
| CV-087 | call entry whose `function.name` is null | `ConversationError` | B15 |
| CV-105 | `tool_calls=["x"]`, `tool_calls=[None]`, call entry with `function="f"` (not a dict) | `ConversationError` each (no `function.name`) | B15 |
| CV-088 | user content is a list (`[{"type":"text",...}]`) | `ConversationError` | B14 |
| CV-089 | assistant content is a dict / int | `ConversationError` | B14 |
| CV-090 | tool content is a dict | NOT an error (B2 non-text output is done; see CV-018) | B14, B2 |
| CV-091 | user content `None` | no error, no talk | B14 |
| CV-092 | system content a non-str non-None | `ConversationError` | B14 |
| CV-093 | `ConversationError` is an `Exception` subclass | `issubclass(ConversationError, Exception)` | B8 |
| CV-094 | error is raised by `parse`, not later | `pytest.raises(ConversationError)` around `parse` call itself | B8 |
| CV-095 | `parse` leaves input unchanged | `copy.deepcopy` before; messages equal after, same list length | B17 |
| CV-096 | `parse` on frozen-ish input (messages with nested tool_calls) | input dicts not mutated (compare to deepcopy) | B17 |
| CV-097 | `parse(m)` twice on equal input | `steps` equal (dataclasses compare), and `talk_before(n)` equal | B17 |
| CV-098 | two conversations parsed in a row | second result does not see the first's calls (no kept state) | B17 |
| CV-099 | messages with extra keys (episode-like extras `"name"`, `"foo"`) | ignored, no error | B18, B4 |
| CV-100 | the sample from the contract (system, user, assistant reply, assistant call, tool) | steps: reply at 2, call at 3 with `args=={"user_id":"aarav_garcia_1177"}`, call executed and done; talk has user 1 and agent 2 | B4, B18 |
| CV-101 | `Step`, `Call`, `Talk` are frozen | assigning an attribute raises `dataclasses.FrozenInstanceError` | interface |
| CV-110 | `AC("c1","f",{"a":1})` (arguments already a dict, LEAD-3) | `args=={"a":1}`, `args_error is None`, call listed | B7, LEAD-3 |
| CV-111 | call with `function.arguments` null, and a call with no `arguments` key | `args is None`, `args_error=="arguments not a JSON string"`, call still listed | B7, LEAD-3 |

## Slice D: code review 1 additions

| case id | input | expected | fact |
|---|---|---|---|
| CV-112 | `AC("c1","f",{})`-style call with id `c1`, `T("c1","o1")`, a second call with id `c1`, `T("c1","o2")` | first call output `o1`, second `o2`, both executed (FIFO per id) | B8 |
| CV-113 | call whose `id` is an int (`7`) | `ConversationError` | B8, B15 |
| CV-114 | `arguments="["*100000` | no exception; `args is None`; `args_error` set; call listed | B7 |
| CV-115 | tool message with no `tool_call_id` key, no null-id call pending, an id'd call unmatched | `ConversationError` | B8, B9 |
| CV-116 | `arguments` is a dict; edit `Call.args` | input message dict unchanged (parse deep-copies) | B7, B17 |

## Trace rows

| fact | cases |
|---|---|
| F6.33 | CV-001..CV-018, CV-074, CV-108 |
| F6.94 | CV-078, CV-079 |
| G6.15 | CV-013, CV-019..CV-021, CV-029, CV-034, CV-035, CV-040, CV-044..CV-048 |
| G6.17 | CV-076 |
| G6.25 | CV-056, CV-057 |
| F3.27 | CV-029 |

## Open points (reviewer rulings)

1. Tool content None. SETTLED: `output is None`, `executed=True`, `done=True`. Source: Call.output note `[B-X4]` ("None can be a real output"), B2 (`is_done(None)` True), B8 ("content ... unchanged"). B14's None→"" applies to user/assistant/system text. Cases CV-102, CV-103.
2. Tool message before the assistant message holding its id. Contract silent on order for id matches. Routed: notes LEAD-1. Case CV-109 blocked.
3. Wrong non-null id while a null-id call waits. SETTLED: B8 raises; B9 pairs a null-id call only with tool messages whose `tool_call_id` is null or missing. Case CV-104; CV-050 fixed to a null tool id.
4. Whitespace-only text is talk. SETTLED literal per B10 ("Empty-string text is not talk"). CV-063 stands. Text is never stripped (CV-107).
5. B9 skips over replies. SETTLED literal per B9 ("next unmatched tool message after its assistant message"). CV-053 stands.
6. Non-dict call entry or non-dict `function`. SETTLED: B15 (no `function.name`) → `ConversationError`. Case CV-105.
7. `executed_before` with a step not from `conv.steps`. Routed: notes LEAD-2. Not tested.
8. `function.arguments` missing or not a str. RULED (LEAD-3): dict used as is; other non-str gives `args=None`, `args_error="arguments not a JSON string"`. Cases CV-110, CV-111.
