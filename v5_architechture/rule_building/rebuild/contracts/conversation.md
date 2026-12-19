# conversation

Parses a saved or live tau-bench chat (OpenAI-style messages) into talk, executed calls with outputs, and steps. Owns the one "done" test.
Files: `predicate_correctness/v5/conversation.py`. Stdlib only.

## Interface

```python
class ConversationError(Exception): ...

@dataclass(frozen=True)
class Talk:                    # one text message of the user or the agent
    index: int                 # position in the messages list
    role: str                  # "user" | "agent"
    text: str

@dataclass(frozen=True)
class Call:                    # one tool call and its output
    index: int                 # index of the assistant message that made it
    pos: int                   # position inside that message's tool_calls
    call_id: str | None
    name: str                  # real tool name, as written
    args: dict | None          # None when arguments are not a JSON object
    args_error: str | None     # None, or why args is None
    output: object | None      # None can be a real output. Use `executed` to test whether the call has an output. [B-X4]
    executed: bool             # an output exists
    done: bool                 # executed and is_done(output)

@dataclass(frozen=True)
class Step:                    # one thing the agent did
    index: int
    pos: int                   # 0 for a reply [B-X1]
    kind: str                  # "call" | "reply"
    name: str                  # tool name, or "respond" for a reply
    args: dict | None          # reply: {"text": content}
    call: Call | None          # set when kind == "call"

class Conversation:
    messages: list[dict]
    steps: list[Step]                          # in message order
    def talk_before(self, i: int) -> list[Talk]: ...
    def executed_before(self, step: Step) -> list[Call]: ...   # [B-X1]

def parse(messages: list[dict]) -> Conversation: ...
def is_done(output: object) -> bool: ...
```

- `parse`: build the view once; no state kept between calls.
- `talk_before(i)`: user and agent text of messages with index `< i`, in order.
- `executed_before(step)`: calls ordered before `step` by `(index, pos)` that have an output, in order. [B-X1]
- `is_done`: the single "call succeeded" test.

## Behavior

| # | Rule | Source |
|---|---|---|
| B1 | `is_done(output)`: a text output is done unless it starts with `"Error"` or `"Unknown action"`. Test is `str.startswith`, case-sensitive, no strip. `is_done("Error: user not found")` False; `is_done("error: x")` True; `is_done(" Error")` True; `is_done("Unknown action foo")` False; `is_done("{}")` True. | F6.33 |
| B2 | A non-text output (dict, list, number, None as a present content) is done. `is_done(None)` True. | F6.33 |
| B3 | `Call.done` = `executed and is_done(output)`. A call with no output is `executed=False, done=False`. | F6.33 |
| B4 | Messages are OpenAI chat dicts: `role` in `system`, `user`, `assistant`, `tool`; assistant `tool_calls` is a list or `null`; each call `{id, type:"function", function:{name, arguments}}`; tool message `{role, tool_call_id, name, content}`. The first message may be `system` (the policy). | G6.15, tau data |
| B5 | An assistant message with `tool_calls` gives one `Call` per entry, in order, `pos` 0.. . It gives one `Step(kind="call")` per call. Real data has one call per message; several are handled the same way. Steps are ordered by `(index, pos)`, `pos` = position in `msg.tool_calls` (0 for a reply). `[B-X1]` | G6.15 |
| B6 | An assistant message with no tool calls is always one reply step. When it has no text, `args={"text": ""}`. `Step(kind="reply", name="respond", args={"text": content}, call=None)`. `[B-X2]` So an assistant message never parses to zero steps, also with `content` None and no `tool_calls` key. The guard checks that step as `respond` (guard B24c). `[AR-C4-R10]` | F3.27, G6.15 |
| B7 | `function.arguments` is a JSON string. Parsed to a dict → `args`. Invalid JSON, or JSON that is not an object → `args=None`, `args_error` = short reason. The call is still listed. Empty string `""` → `args={}`. | lead (spec silent) |
| B8 | A tool message is matched to the call whose `id` equals its `tool_call_id`. The message `content` is that call's `output`, unchanged. A tool message whose `tool_call_id` matches no call → `ConversationError`. replay writes an error row. `[B-X3]` A call whose id has two tool messages takes the first. | G6.15 |
| B9 | If a call has `id` null or missing, the next unmatched tool message after its assistant message is its output. | lead |
| B10 | Talk: each `user` message with text → `Talk(role="user")`. Each `assistant` message with text (also when it has `tool_calls`) → `Talk(role="agent")`. `system` and `tool` messages are never talk. Empty-string text is not talk. | G6.25, G6.15 |
| B11 | A user turn is one user message. Consecutive user messages stay separate `Talk` items. | G6.15 |
| B12 | `talk_before(i)` returns items with `index < i`; `i` may be `len(messages)` (online: check on the full history) and returns all. `i <= 0` returns `[]`. Order = message order. | G6.25 |
| B13 | `executed_before(step)` returns calls ordered before `step` by `(index, pos)` (so calls of the same message with lower `pos` and an output are included) with `executed=True`, in order, `[B-X1]` including failed ones (`done=False`). The caller picks `done` or not. A call whose output message sits after `i` but whose assistant message is before `i`: still returned (the output is part of that call). | F6.94, G6.17 |
| B14 | Content that is not `str` and not None → `ConversationError`. `None` → `""`. `[B-X2]` | lead (spec silent) |
| B15 | A message that is not a dict, has no `role`, or has a `role` outside the four → `ConversationError`. `tool_calls` that is neither list nor null → `ConversationError`. A call entry without `function.name` → `ConversationError`. | lead |
| B16 | `parse([])` gives an empty `Conversation`. | lead |
| B17 | `parse` does not change the input list or its dicts. Two `parse` calls on equal input give equal results. | lead |
| B18 | The run's `executed` list in saved episodes is a copy of the messages of the executed part. `parse` takes the `messages` list (or `executed`) the caller hands it; it never reads other episode keys. | tau data |
| B19 | An assistant message with both text and `tool_calls`: its text is agent `Talk` (B10), each call is a `Step(kind="call")` (B5), and it makes no `Step(kind="reply")`. Likely right, because tau v1 treats a message with tool calls as a tool action. `[S46]` |

## Files

None read or written. Input shape (from `data/partner_runs/*/*/*/episodes.jsonl`, key `messages`):

```json
[{"role":"system","content":"# Airline Agent Policy\n..."},
 {"role":"user","content":"I need to change my upcoming flight."},
 {"role":"assistant","content":"Please give your user ID.","tool_calls":null},
 {"role":"assistant","content":null,"tool_calls":[{"id":"call_dJ..","type":"function","function":{"name":"get_user_details","arguments":"{\"user_id\":\"aarav_garcia_1177\"}"}}]},
 {"role":"tool","tool_call_id":"call_dJ..","name":"get_user_details","content":"{\"name\": {...}}"}]
```
Seen in 9 sampled files: roles `system`/`user`/`assistant`/`tool`; 1 call per message; tool outputs are all text; 49 start with `Error`, e.g. `Error: not enough seats on flight HAT290`. Message keys: `content, name, role, tool_call_id, tool_calls`.

## Errors and exit codes

| Error | Raised when | Exit |
|---|---|---|
| `ConversationError` | B8, B14, B15 `[B-X2, B-X3]` | none here; `replay` records an error row, `Guard.check` fails the check. |

## Not in scope

| Item | Module |
|---|---|
| The window rule (last agent + last 2 user messages, floor, token match) | `window` |
| Replaying calls, rebuilt DB, events, shown objects, label | `state` |
| Mapping the real name to the O action | `guard` |
| Loading saved episode files, `select` | `replay` |
| Text normalization | `window`, `questions` |

## Seam requests: settled by S45, S46, S47

- Consumers (`window`, `state`, `guard`) use these names: `Call.name` (real name), `Call.args`, `Call.done` (= success), `Call.output`, `Call.index` (message index). `Talk.index` shares that index space. `Step.index` is also the message index. `executed_before(i)` holds every call with an output, failed ones too (`done` False); a blocked call has no output and is absent. `window` builds `Msg(speaker=talk.role, text=talk.text, pos=talk.index)` itself. `[S45]`
- `Guard.check(conv, step)` takes a `Step` from `conv.steps`. The guard passes `step` to `executed_before`, `state.at` and `window.windows`, and `step.index` (message index) to `talk_before`. `[L12, L15]` Reply steps have `kind == "reply"`, `name == "respond"`, text in `args["text"]`. `EpisodeGuard.check` builds the message list and calls `parse`; no new constructor. `[S47]`
- Note for `state`/`window`: `Step.index` of the pending step is the `i` they pass; online history excludes the pending message, so `i = len(messages)`.

covers: F6.33
