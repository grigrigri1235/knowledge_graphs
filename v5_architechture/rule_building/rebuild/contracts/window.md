# window
Picks the messages one question sees, by the six-step rule: floor, last 8, match ids, start, retry window, fallback.
Code picks the window. The LLM never does. One rule serves every question. Files under `predicate_correctness/v5/`: `window.py`.

## Interface
```python
@dataclass(frozen=True)
class Pending:                # [S43] defined here; questions and fact_eval import it; guard builds it
    action: str               # O action name (`respond` for a reply)
    args: Mapping[str, Any]
    reply_text: str | None    # reply text, None when not a reply or no text

@dataclass(frozen=True)
class Msg:
    speaker: Literal["user", "agent"]
    text: str
    pos: int                  # index in the conversation's message list

@dataclass(frozen=True)
class Window:
    msgs: tuple[Msg, ...]     # conversation order; may be empty
    start: int | None         # pos of its first message, None when empty

@dataclass(frozen=True)
class Windows:
    first: Window             # [S44] was `main`
    retry: Window | None      # only when its start differs from first's  # [B-X47]
    kind: Literal["mention", "fallback", "empty"]
    floor: int | None         # pos of the floor call, None = no floor
    match_ids: tuple[str, ...]   # after the key filter, in found order
    pool: tuple[Msg, ...] = ()   # all user/agent msgs after the floor; () for a respond pending (never widened)
    wide: str | None = None      # "chat" (W2) | "agent" (W1) | None

class WindowError(Exception): ...

def windows(conv: Conversation, step: Step, pending: Pending, o: O, *,
            words: Collection[str] | None = None) -> Windows:
    """Window(s) for the pending `step` (a conversation `Step`). [L15] `words` replaces the system word list (tests)."""

def widen(ws: Windows, quote_from: str) -> Windows:
    """W1: for `agent` add agent msgs after the floor to first and retry (newest first, within WIDE_CHARS). Others, empty pool, or already wide: unchanged. A None retry stays None."""

def has_id(text: str, id_: str) -> bool:
    """True when `id_` is a whole token in `text`, case ignored."""

def key_ok(id_: str, words: Collection[str] | None) -> bool:
    """True when `id_` survives the key filter (length, letters-only, word list)."""
```
Constants: `SPAN = 8`, `MIN_KEY_LEN = 4`, `FALLBACK_USER_TURNS = 2`, `WIDE_CHARS = 12000`. (F6.25) `[B-X48]`

Inputs from `conversation` [S45, S47]: `conv.talk_before(step.index)` gives `Talk` items (`role`, `text`, `index`) before the step; `window` converts each to `Msg(speaker=talk.role, text=talk.text, pos=talk.index)`. `conv.executed_before(step)` gives `Call` items with `name` (real name), `args`, `done` (success), `output`, `index`. `windows` takes the `Step`, not an index. It calls `conv.talk_before(step.index)` (the message index) and `conv.executed_before(step)`. [L15] `Talk.index` and `Call.index` share one index space. Executed calls include failed ones (`done` False); blocked calls are absent. An assistant message with text and calls: its text is a `Talk`, it makes no reply step [S46]. From `ontology`: `o.tool_by_real(name)` gives `kind` (read/write/respond), `effect` (create/update/None), `target_arg`, `target_type`, and args with `path`, `refers_to`, `owner`.

## Behavior

### Whole rule
| id | rule |
|---|---|
| B1 | `windows()` runs the six steps in the order below for every question at every check. It takes no item, so the window is never stored on an item. (F6.24, F6.9, F6.8, F9.4) |
| B2 | The window ends at the last message before the pending step, i.e. the end of `talk_before(step.index)`. The pending reply text is not in it. (C6.11, G6.26) |
| B3 | A window holds only user and agent text. No tool calls, tool outputs, or earlier writes on the same row. (F6.40, F6.58) |
| B4 | `pending.action` not an O tool name: `WindowError`. [S43] The guard blocks `unknown_tool` before it gets here. (U4, F1.9) |
| B5 | Pending kind comes from O: `effect=update` → update; `effect=create` → create; write with no effect → unknown; `kind=read` → read; `kind=respond` → reply. (F6.1 list of kinds, F3.28, F3.61) |
| B6 | Messages in `talk_before(step.index)` with a speaker other than user/agent are dropped. (C6.10 spirit) |
| B7 | No state is kept between calls. Same input gives same output. (F6.24) |

### Match ids (used by steps 1, 3, 4, 6)
| id | rule |
|---|---|
| B8 | A raw value is usable when it is a non-empty string or an int (not bool). It is turned into text. Other types give no id. (G6.19) |
| B9 | Key filter: an id shorter than `MIN_KEY_LEN`=4 is ignored. (F6.47) |
| B10 | Key filter: an id of letters only and not all upper case is ignored. Digits, `_` or `-` make it an id. (F6.48) |
| B11 | Key filter: with a word list, an id whose lower-cased form is in the list is ignored. This applies to all ids that passed B9, B10. (F6.49, G6.22) |
| B12 | With no word list (`words=None` and no system file) only B9 and B10 decide. (F6.49) |
| B13 | The system word list is the first existing of `/usr/share/dict/words`, `/usr/share/dict/american-english`, `/usr/share/dict/british-english`. It is read once, lower-cased. `words=` replaces it. An empty collection is a list that ignores nothing. (G6.22) |
| B14 | Examples: "refund" and "Premium" are ignored (B10). "ABCDEF", "BK7731", "mia_li_3468" stay. (F6.50) |
| B15 | Match ids per kind (type-referring arg = an arg with `refers_to`): see the next table. Duplicates are kept once, first occurrence first. (F6.42–F6.46) |

| kind | match ids before the key filter |
|---|---|
| update | the value of the target arg. (F6.42) |
| create | values of the other type-referring args. The `owner` arg is left out. Non-list values only `[lead]` (not in F6.43). `[B-X44]` (F6.43) |
| unknown | value of every non-list type-referring arg, `owner` included. (F6.44) |
| read | value of every type-referring arg. A list value is expanded element by element. (F6.45, G6.20) |
| reply | the known ids found in `pending.reply_text`. [S43] Known id: a value, passed in a type-referring arg of an earlier executed call (done or not, list values expanded; failed executed calls count) `[B-X45]`, that passes the key filter. Found: `has_id(text, id)`. Output text of calls is not a source. (F6.46, G6.21, C6.1) |

| id | rule |
|---|---|
| B16 | Update with no usable target value (missing, empty, non-string non-int): match ids are empty. (F6.34, G6.19) |
| B17 | `has_id(text, id)`: true when `id` occurs in `text` with no letter, digit or `_` directly before or after, comparing case-insensitively. `#`, `-`, spaces, other punctuation next to it are fine. (F6.51) |
| B17a | `has_id` tries every start position, overlapping ones included. The id counts when any one occurrence has a clean edge on both sides. Example: `has_id("xa-a-a", "a-a")` is true; the occurrence that starts at the second `a` has `-` before it and the text end after it. `has_id("xa-a", "a-a")` is false. (3526fde) |
| B18 | `has_id` is exact on the id text. No fuzzy match, no partial token, no other value (dates, names, amounts). "BK7731x" does not hold "BK7731". "bk7731_" does not either. (F6.52) |
| B19 | A letter is anything `str.isalpha()`, a digit anything `str.isdigit()`. The id itself may contain `-` or `_`. `xmia_li_3468` does not match `mia_li_3468`. (F6.51) |

### Step 1: floor
| id | rule |
|---|---|
| B20 | The floor is the `index` of one earlier executed call [S45], or none. Calls are ordered by step `(index, pos)`; a call of the same message with a lower `pos` and an output counts as earlier. `[B-X1]` Only a call with `done` true and a write tool [S45] can be the floor. A failed call never sets it. A read-tool call never sets it. (F6.31, F6.32) |
| B21 | "Write tool" is read from O by the call's real name. A call whose real name is not in O does not set a floor. A call whose real name is not in O counts as a write for the read and reply floor (F6.39). `[B-X46]` (F6.32, F6.39) |
| B22 | Update: the last successful earlier call of the same tool whose target arg (same path) equals the pending target id. Compared as text. (F6.26) |
| B23 | Update with no usable pending target value: the last successful earlier call of the same tool, any args. (F6.34) |
| B24 | Update, an earlier same-tool call with no target value counts as a match. (F6.35) |
| B25 | Create: the last successful earlier call of the same tool, any args. (F6.27) |
| B26 | Unknown effect: the last successful earlier call of the same tool, any args. This is never earlier than the update floor, since every update-floor candidate is a same-tool call. It is not "the strictest window". (F6.28, F6.60, F7.46, X.8) |
| B27 | Read: the last successful earlier write call of any tool with one of the match ids in an argument that refers to a type. Match = the arg value equals the id as text, exactly; list values expanded. For a call not in O every arg counts as type-referring: it matches when any arg value (list values expanded) equals a match id as text. [G3-A6] Match ids are found before the floor, so the floor can use them. A call whose real name is not in O counts as a write for the read and reply floor. `[B-X46]` (F6.29, F6.37, C6.2) |
| B28 | Reply: same as read, with the reply's match ids (B15). A call whose real name is not in O counts as a write for the read and reply floor. `[B-X46]` (F6.30, F6.37) |
| B29 | When no call fits, there is no floor: `floor=None`. (F6.36) |
| B30 | Known limit: with "no" allowing, a later floor can cut a refusal out of the window and the step goes through. With "yes" allowing it only over-blocks. Keep it as is. (F6.59, F7.47, X.10) |

### Step 2: last 8
| id | rule |
|---|---|
| B31 | The span is the last `SPAN`=8 messages of `talk_before(step.index)` with `pos` greater than the floor. (F6.40) |
| B32 | With no floor, the span is the last 8 messages of the whole `talk_before(step.index)`. (F6.41) |
| B33 | Fewer than 8 messages after the floor: the span is all of them. Zero: the span is empty. (F6.40) |

### Step 3: match ids
| id | rule |
|---|---|
| B34 | A message mentions a match id when `has_id(msg.text, id)` is true for some id in `match_ids`. (F6.51) |
| B35 | Mentions are searched only in the span, so only after the floor. (F6.60, F6.40) |
| B36 | Empty `match_ids`: no message mentions anything; go to step 6. (F6.42–F6.46) |

### Step 4: start
| id | rule |
|---|---|
| B37 | A user message in the span that mentions a match id is a counted mention by itself. (F6.53) |
| B38 | An agent message in the span that mentions a match id is counted only when some user message in the span comes after it. (F6.53) |
| B39 | Agent messages after the last user message never set a start. (F6.54) |
| B40 | Start message = the latest counted mention in the span. (F6.53) |
| B41 | The first window starts one message (user or agent) before the start message and runs to the end (B2). The extra message is taken from `talk_before(step.index)` and may lie outside the 8-message span. (F6.55, G6.23) `[B-X47]` |
| B42 | The extra message never comes from before the floor: if the message before the start has `pos` ≤ floor, the window starts at the start message. (F6.55, G6.23) |
| B43 | If the start message is the first message of `talk_before(step.index)`, there is no extra message. (F6.55) |
| B44 | `kind="mention"` when a start exists. |

### Step 5: retry window
| id | rule |
|---|---|
| B45 | The retry window is built like B41–B43 from the earliest counted mention in the span. (F6.56) |
| B46 | The retry window exists only when its start index differs from the first window's start index. Otherwise `retry=None`. `[B-X47]` (F6.56, G6.24) |
| B47 | A single counted mention gives `retry=None`. (F6.56) |
| B48 | With `kind="fallback"` or `"empty"` there is no retry window. (F6.57) |

### Step 6: fallback
| id | rule |
|---|---|
| B49 | Fallback runs when no counted mention exists: no match ids, no message mentions one, or only agent messages with no user message after them mention one. `kind="fallback"`. (F6.57) |
| B50 | The fallback window is the last agent message plus the last `FALLBACK_USER_TURNS`=2 user messages, in conversation order. One user turn = one user message. (F6.57, G6.25) |
| B50w | W2, wide chat. A record-free write gets a wider fallback window. Record-free write: pending kind update, create or unknown (B5), O `writes` true, and no arg with `refers_to`. Transfer is one case, not the only one. Its fallback window adds every user and agent message after the floor, newest first, while the added text stays within `WIDE_CHARS`=12,000 chars. It stops at the first message that does not fit. Base B50 messages are kept and not counted. The result is in conversation order. `kind="fallback"`, `retry=None`, `wide="chat"`. W2 runs only on the fallback path. A record-free update whose target value is mentioned gets a mention window and no W2. [P4-R2] (83b25f9) |
| B50x | W1, widen. `widen(ws, quote_from)` runs in `questions.ask` for every question (questions B41). It acts only when `quote_from` is `agent`, `pool` is not empty, and `wide` is None. It adds agent messages after the floor, newest first, to `first` and to `retry` (when present). Each window has its own `WIDE_CHARS` cap. Base messages are kept and not counted. It applies to mention and fallback windows. It sets `wide="agent"`. A W2 window is never widened again. A `respond` pending has an empty pool, so it is never widened. No tool output. (267c9c6) |
| B51 | Fallback messages are chosen from `talk_before(step.index)` after the floor, not only from the 8-message span. Messages at or before the floor never enter any window. (U6, F6.38) `[1e:16]` |
| B52 | Fewer than that exist: take what exists. No agent message: only the user messages. (G6.25) |
| B53 | No messages at all (empty `talk_before`, or nothing after the floor): `first.msgs=()`, `kind="empty"`. `questions` then makes no LLM call. (F6.88, F6.89) |
| B54 | `kind="empty"` only when `first` is empty. [S44] A non-empty first window with `kind="mention"` or `"fallback"` is never reported empty. `[B-X47]` (F6.88) |

### Window cases (base, W2, W1)
The fallback window has three cases: base, W2 and W1. W1 also widens mention windows. No window holds tool output (M1, B3).

| case | when | messages | `kind` | `wide` | `window_type` logged |
|---|---|---|---|---|---|
| Base (B50) | no counted mention; pending is not a record-free write | last agent message + last 2 user turns after the floor | `fallback` | None | `generic_v5` |
| W2, wide chat (B50w) | no counted mention; pending is a record-free write (update, create or unknown; no arg with `refers_to`) | base messages + every user and agent message after the floor, newest first, added text within 12,000 chars | `fallback` | `chat` | `wide_chat` |
| W1, widen (B50x) | question with `quote_from: agent`; `pool` not empty; not already wide | the window (first, and retry when present) + every agent message after the floor, newest first, added text within 12,000 chars per window | `mention` or `fallback` | `agent` | `wide_agent` |

`questions` sets `window_type` from `wide` (questions B41). The base value is `generic_v5`.

### Edge cases
| id | case | result |
|---|---|---|
| B55 | empty `talk_before(step.index)` | `Windows(first=empty, retry=None, kind="empty", floor=…)` (F6.88) |
| B56 | floor is the last message position (nothing after it) | span empty → fallback → empty (B53) (F6.36, F6.38) |
| B57 | `match_ids` after filter is empty | fallback (B36, B49) (F6.47–F6.49) |
| B58 | id appears as `#BK7731` or `(BK7731)` | counts (B17) (F6.51) |
| B59 | id appears as `BK7731a` or `a_BK7731` | does not count (B17, B19) (F6.51) |
| B60 | same id in two messages | start = later one, retry = from the earlier one when its start differs (B40, B46) (F6.53, F6.56) |
| B61 | agent mentions id in the last message, no user after | not counted; if no other, fallback (B39, B49) (F6.54) |
| B62 | pending is a reply with no known ids in the text | `match_ids=()`, fallback (B15, B36) (F6.46) |
| B63 | `pending.reply_text` None or not text on a reply [S43] | `match_ids=()`, fallback. No error. (F3.27) |
| B64 | user turns fewer than 2 in fallback | take the user messages that exist (B52) (G6.25) |
| B65 | The module constants are `SPAN`=8, `MIN_KEY_LEN`=4, `FALLBACK_USER_TURNS`=2. (F6.25; its `MAX_KEY_ARGS`=2 is enforced by questions B28 and draft B29, not by `window`) `[trace]` |

## Files
`window` reads and writes no file, except the optional system word list (read-only).
| path | use |
|---|---|
| `/usr/share/dict/words`, `/usr/share/dict/american-english`, `/usr/share/dict/british-english` | one word per line; first that exists wins (B13) |
`questions` logs the window kind (`mention`, `fallback`, `empty`) and, per G6.28, the window type (`generic_v5`, `wide_chat` or `wide_agent`; see Window cases). Both log keys are owned by `questions`/`guard`.

## Errors and exit codes
| class | raised when |
|---|---|
| `WindowError` | pending tool not in O (B4) |
No exit codes. Unreadable word-list file is treated as absent (B12).

## Not in scope
- Which messages are talk, and the "done" test: `conversation` (F6.33).
- Quote check, rendering, `on_unclear`, empty-window answer and logging: `questions` (F6.88–F6.92).
- Tag doubts counting as write (F6.39): `tagger`/`stage0`. This module only reads `kind`/`effect` from O.
- Reading DB state: `state`.
- Mapping real tool name to O action name for the pending step: `guard`.

## Seam requests: settled by S12, S45, S46
None open.

Doubts: (a) read/reply floor match is exact text equality; the spec says "holds the id", not whether case is ignored (C6.2). (b) "known ids" count failed executed calls too (G6.21 says "executed"). (c) B26: "never earlier than the update floor" has no extra work to do for tools with no target arg. (d) B51 is decided (1e:16).

covers: F6.8, F6.9, F6.24, F6.25, F6.26, F6.27, F6.28, F6.29, F6.30, F6.31, F6.32, F6.34, F6.35, F6.36, F6.37, F6.40, F6.41, F6.42, F6.43, F6.44, F6.45, F6.46, F6.47, F6.48, F6.49, F6.50, F6.51, F6.52, F6.53, F6.54, F6.55, F6.56, F6.57, F6.58, F6.59, F6.60, F7.46, F7.47, F9.4; context only: F6.38 (reason for the floor, used in B51/B56), F6.39 (tag doubts: owned by tagger/stage0, noted in B21 and Not in scope), F6.33 (owned by conversation, listed only for B26 of state)
