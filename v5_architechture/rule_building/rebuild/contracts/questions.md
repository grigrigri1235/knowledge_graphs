# questions

Run-time yes/no question flow: render one prompt, make at most two backend calls, check the quote, apply `on_unclear`, return one `QResult`. It never decides a rule and never knows the fact's blocking value.
File: `predicate_correctness/v5/questions.py`. Stdlib only. Never calls a paid API itself: it only calls the `Backend` it is given.

## Interface

```python
Answer = Literal["yes", "no", "unclear"]
QOutcome = Literal["yes", "no", "unclear_allow", "unclear_block", "error"]  # AnswerPending/StaleAnswer propagate, never an outcome [S38] [B-X26]

@dataclass(frozen=True)
class CallLog:                     # one backend call (or cache hit)
    wording: Literal[1, 2]         # 1 = entry["question"], 2 = entry["second"]
    window: Literal["first", "retry"]
    key: str                       # sha256 hex, also the Backend.complete key
    cached: bool
    status: Literal["yes", "no", "unclear", "quote_failed", "invalid"]   # derived, never trusted from a file
    quote: str | None

@dataclass(frozen=True)
class QResult:
    qid: str                       # "K1"..
    outcome: QOutcome              # [S38]
    answer: Answer | None          # final answer before on_unclear; None on error
    branch: Literal["set_answer", "empty_window", "yes_first", "no_first", "retry", "second", "error"]
    calls: tuple[CallLog, ...]     # 0, 1 or 2 items
    quote: str | None              # quote of the deciding yes, else None
    window_kind: str               # Windows.kind: "mention" | "fallback" | "empty" [S44]
    detail: str                    # "" or the reason text for error / unclear_block

def ask(entry: Mapping, pending: Pending, windows: Windows, backend: Backend | None,
        *, set_answer: Answer | None = None, cache: MutableMapping[str, str] | None = None) -> QResult:
    """Answer one question item at one check: at most 2 calls, quote-checked, on_unclear applied."""

def render_request(entry: Mapping, pending: Pending, window: Window, wording: Literal[1, 2]) -> dict:
    """Build {"system": str, "user": str}; pure."""

def request_key(entry: Mapping, wording: Literal[1, 2], request: dict) -> str:
    """sha256 hex of JSON [qid, wording, system, user]; the cache key and the Backend key."""

def parse_answer(raw: str) -> tuple[Answer, str, str] | None:
    """Strict parse of the model reply to (answer, quote, missing); None = invalid."""

def quote_ok(quote: str, speaker: str, window: Window, pending: Pending) -> bool:
    """True when the quote passes the quote check for that speaker in that window."""

SYSTEM_PROMPT: str                 # text in "Files"
```

`Pending` is imported from `window` (guard builds it): `.action: str` (O action name, `respond` for a reply), `.args: Mapping[str, Any]` (O arg paths), `.reply_text: str | None` (set only for `respond`). [S43]
`Windows` (`.first`, `.retry`, `.kind`, `.floor`, `.match_ids`), `Window` (`.msgs`, `.start`) and `Msg` (`.speaker`, `.text`, `.pos`) are imported from `window`. Questions uses `.first`, `.retry`, `.kind`, `.msgs`, `.speaker`. [S44]
`entry` is one `questions.json` entry (stage2 owns the file). Fields read: see Files.

## Behavior

### Two-call flow

| # | Call 1 (wording 1, first window) | Retry window exists? | Call 2 | Final answer | Calls |
|---|---|---|---|---|---|
| T1 | yes, quote passes | any | none | yes | 1 |
| T2 | no | no | none | no | 1 |
| T3 | no | yes | wording 1, retry window | yes only if call 2 is yes with passing quote; else no (unclear, invalid and failed quote all give no) | 2 |
| T4 | unresolved | yes | wording 2 (`second`), retry window | call 2 yes (quote ok) → yes; no → no; unresolved → unclear | 2 |
| T5 | unresolved | no | wording 2 (`second`), first window | same rule as T4 | 2 |

"Unresolved" = answer `unclear`, or `yes` whose quote fails, or an invalid reply (F6.69).

B1. `ask` makes at most 2 backend calls per call of `ask`. A third call is never made. (F6.66)
B2. Call 1 sends the entry's `question` text on `windows.first`. (F6.67)
B3. Rows T1–T5 above are the whole call table. Row T1 makes no call 2 whether or not a retry window exists. (F6.70)
B4. T2: call 1 `no` with `windows.retry is None` → answer `no`, outcome `no`, 1 call, branch `no_first`. (F6.71)
B5. T3: call 1 `no` with a retry window → call 2 sends `question` (wording 1) on `windows.retry`. Result `yes` only if call 2 is `yes` with a passing quote. Every other call 2 result (no, unclear, invalid, failed quote) → `no`. Branch `retry`. (F6.72)
B6. T4: call 1 unresolved with a retry window → call 2 sends `second` on `windows.retry`. Branch `second`. (F6.73)
B7. T5: call 1 unresolved without a retry window → call 2 sends `second` on `windows.first`. Branch `second`. (F6.74)
B8. After T4/T5, call 2 `yes` (quote ok) → `yes`, `no` → `no`, any unresolved result → answer `unclear`. (F6.73, F6.74)
B9. Call 2 is sent as is even when `second` equals `question`. An empty `second` cannot reach run time (Stage 1 stubs that item); if one does, raise `QuestionEntryError` at the call. (G6.33, U10)

### Unclear answers (`on_unclear`)

B10. Answer `unclear` is turned into an outcome by `on_unclear` (rows below). `yes` → outcome `yes`, `no` → outcome `no`, no `on_unclear` involved. (F6.75)

| on_unclear | `allow` has a bool for every name in `entry["facts"]` [S37] | outcome | Logged |
|---|---|---|---|
| `"block"` | any | `unclear_block` | |
| `"allow"` | yes | `unclear_allow`; `questions` does not read the bool, `fact_eval` takes each fact's value from `entry["allow"][fact]` [S37] | `branch` + `outcome` appear in `checks.jsonl`; the guard logs every such allow |
| `"allow"` | no entry (conflicting or unknown polarity) | `unclear_block` | detail `no allow entry` |
| missing, other string, non-string | any | treated as `"block"` | detail `bad on_unclear` |

B11. `on_unclear` rows above apply to answer `unclear` from call table rows T4/T5 only. (F6.76, F6.77, F6.78, F6.79, F7.39, F7.40)
B12. No allow entry means no allow, so `unclear` blocks even when `on_unclear` is `allow`. This holds on the `on_unclear` path only, never on the empty window. (F6.78, F7.41)
B13. Allow polarity: `questions` does not read `allow` values and never computes polarity. It only checks the entry has an `allow` mapping with a bool for each name in `facts`; a malformed `allow` → `unclear_block`. [S37] (F6.80, F7.40, F7.42)

### Empty window

B14. [B-X28] [1e:20] Empty window: `windows.first` holds no message and the step is not a `respond` with non-empty reply text → no backend call, answer `no`, outcome `no`, branch `empty_window`, `calls == ()`. `on_unclear` does not apply. If a retry window exists it is ignored. A `respond` step with non-empty reply text is never `empty_window`: call 1 is sent with the `pending reply:` block and zero window lines, so the judge sees only the pending reply. [1e:20] (F6.88, F6.89)
B15. The empty-window `no` blocks only when "yes" allows. When "no" allows the step goes through. This is a documented limit, and `questions` must not add a belt. (F6.90, F7.43)
B16. For the empty-window rule (B14), only `Window.msgs` count as messages, except that a `respond` step with non-empty reply text is never `empty_window` (B14). [B-X28] [1e:20] [S44] (F6.88, G6.26)

### Set answers

B17. Set answers: `set_answer` is `block`, `allow` or None. A set answer gives no backend call, no quote check and no cache use. `block` → outcome `unclear_block`. `allow` → outcome `unclear_allow`, with no check of the entry's `allow` map. Both: `answer` None, detail `set answer`, branch `set_answer`, `calls` (), `quote` None. The set answer is checked first, so it beats no backend and the empty-window rule (B42). Any other `set_answer` value → `QuestionEntryError`. [G3-A1] `[1e:19]` (F6.91)
B18. A set answer is never inverted by `questions`. A `NOT` around the question in the rule is applied by the formula to the fact value, not to the set answer, so a saved block still blocks. [1e:19] (F6.92)
B18a. Set answers are stored per question as `block` or `allow`, never `yes` or `no`. `replay --policy` takes `allow`, `block` or `unclear` (replay owns how each maps). [1e:19]

### Quote check

B19. Quote check applies to every `yes` from a backend call (both calls) and to nothing else. A `no` or `unclear` carries no quote check. (F6.7, F6.82)
B20. `quote_ok` passes when the normalized quote is non-empty and is a substring of the normalized text of ONE message whose speaker matches `entry["quote_from"]` [S44], taken from the window that call read. A quote that spans two messages fails. The quote must also start and end on a word boundary, so `es` does not pass from `yes`. There is no v4 whole-span pre-check. [1e:15] (F6.82)
B21. Normalization (both quote and message): lower case; runs of whitespace → one space; strip ends; curly quotes `‘ ’ “ ”` → `' "`; remove `*` and backtick; nothing else. `_`, `#`, `-` stay. [1e:15] (F6.82)
B22. Speaker values: `user` matches speaker `user`; `agent` matches speaker `agent`; `either` matches both. Any other `quote_from` value → every quote fails, so a `yes` is unresolved. No widening to `either`. (F6.83, F6.84)
B23. For a `respond` step the pending reply text counts as one more agent message for the quote check, both for `agent` and `either`. It is not in `Window.msgs`. [S44] (F6.85)
B24. A quote that is only a speaker label fails. After normalization and stripping a trailing `:`, the quote equals `user` or `agent`. (F6.86)
B25. A `yes` with an empty quote string fails the quote check (unresolved). (F6.7, G6.8)
B26. Quote check uses the window that call read: call 1 → `first`; call 2 → `retry` (T3/T4) or `first` (T5). (F6.82)

### Reply parsing

B27. `parse_answer`: raw must be one JSON object. Keys allowed: `answer`, `quote`, `missing`. `answer` is required and one of `yes|no|unclear`. `quote` and `missing` are optional strings (default `""`). Bad JSON, a non-object, an extra key, a repeated key, a wrong type, or an answer outside the set → `None` → status `invalid`. Leading and trailing whitespace is tolerated. One surrounding ```` ``` ```` fence is tolerated too. Its opening may carry the info string `json` followed by whitespace. Nothing else is tolerated. [G3-A2] (bf5c5cf) (G6.8, G6.12)

### Request text

B28. Key arguments: the user text names the action and the entry's `key_args`, each as `name=value` from `pending.args`. `key_args` has 0 to 2 names. More than 2 names → `QuestionEntryError`. Each name is an arg path, a key of `pending.args`, and is shown as it is. `ask` does no mapping from O item names. `questions.json` holds O item names, and fact_eval maps them to arg paths before it calls `ask` (fact_eval B19b). A direct caller passes arg paths. A `str` value is written as is. Other values: `json.dumps(v, ensure_ascii=False, separators=(",", ":"))`. A name absent from `pending.args` renders `name=<missing>`. [B-X29] [AR-C4-R12] (F6.61, F6.64)
B29. A question with `key_args == []` names no key argument: its action line is only the action name (the confirmation question). (F6.63)
B30. Only the action name and `key_args` values are shown. The full call arguments are never shown. (F6.61)
B31. For `respond`, the action line is `respond` and the user text carries a separate block `pending reply:` with the reply text. Other actions have no such block. (F6.62, G6.26)
B32. Window messages render as lines `user: <text>` / `agent: <text>` in conversation order, text unchanged, no truncation. Tool calls and outputs never appear (the window already dropped them). (G6.10)

### Cache

B33. Cache: when `cache` is not None, `cache[key]` holds the raw backend text. A hit skips `backend.complete`, still counts as a call in `calls` (`cached=True`), and is parsed and quote-checked again. Only successful raw replies are stored. Errors, `AnswerPending`, `StaleAnswer` are never stored. (G6.11)
B34. `request_key` = sha256 hex of `json.dumps([qid, wording, system, user], ensure_ascii=False, separators=(",", ":"))`. The same string is passed as `key` to `backend.complete(key, request)`. (G6.11)

### No backend and backend errors

B35. No backend: `backend is None` and no `set_answer` → no call (checked after the set answer, before the empty window, see B42) [B-X27], outcome `error`, branch `error`, detail `no backend`. The caller turns that into the blocking value. (F7.38)
B36. `AnswerPending` and `StaleAnswer` from the backend are not caught. They pass up so the check can be marked pending (replay exits 3 with a count). [1e:17] (G6.9)
B37. `PaidCallRefused` from `backend.complete` is re-raised unchanged. Other exceptions → `error`. [B-X31] Any other `BackendError` (or any `Exception` from `backend.complete`) → outcome `error`, branch `error`, detail = exception text, `answer=None`. It is not retried and not cached. The caller turns it into the blocking value and logs it. [1e:17] (G6.9, F6.80)
B38. A backend error in call 2 after a valid call 1 still gives `error` (not the call 1 answer). (F6.80)

### Other rules

B39. Questions in one check run one after another; `ask` keeps no state between calls except `cache`. (G6.27)
B40. A condition about the conversation goes to the LLM as a yes/no question; the step is then allowed or blocked by the rule. `questions` only supplies the yes/no/unclear outcome. (F2.23)
B41. `QResult.window_kind` = `windows.kind`; [S44] for an empty-window or set-answer result it is still copied. `ask` first calls `window.widen(windows, entry["quote_from"])`. `QResult.window_type` = `"wide_chat"` if `windows.wide=="chat"`, `"wide_agent"` if `"agent"`, else `"generic_v5"`; the log entry carries it plus `window_kind`. [B-X32] (F6.15, G6.28)
B42. Order inside `ask`: set answer first, then no backend → `error`, then empty window. [B-X27]
B43. A question item is answered `yes`, `no` or `unclear` by the backend. The request holds the question, the pending action and the window. [B-X33] (F6.6)
B44. Call 2 uses a wider window, the `second` wording, or both, per the retry table. [B-X33] (F6.68)
B45. An answer is unresolved when it is `unclear`, fails the quote check, or is not a valid answer. [B-X33] (F6.69)
B46. Test: `backend.complete` raises `PaidCallRefused` → it propagates out of `ask`. [B-X31]

## Files

**Reads `questions.json` entry** (written by `stage2`; per-entry keys, `[ref v4_formats]` §4 minus v4-only):

| key | type | use |
|---|---|---|
| `id` | str `"K1"..` | `QResult.qid` |
| `facts` | list[str], twins included, sorted | names of the facts this question answers [S37] |
| `question` | str | wording 1 text (rendered by `draft.render_question`) |
| `second` | str | wording 2 text |
| `quote_from` | `"user"\|"agent"\|"either"` | speaker for the quote check |
| `key_args` | list[str], len 0–2 | names shown in the action line. In the file: O item names. In the entry given to `ask`: arg paths (fact_eval B19b) [AR-C4-R12] |
| `on_unclear` | `"block"\|"allow"` | see B10 table |
| `allow` | `{fact: bool}` | not read by `questions`; `fact_eval` uses it on `unclear_allow` [S37] |
| `skip`, `skip_value`, `item`, `text_sha256` | | not used here (`fact_eval` uses skip) |

Example entry:
```json
{"id": "K2", "item": "user_confirmed_change", "facts": ["user_confirmed_change"], "question": "Did the user say yes to this change? ...", "second": "Did the user agree?", "quote_from": "user", "key_args": [], "on_unclear": "block", "skip": null, "skip_value": null, "allow": {"user_confirmed_change": true}, "text_sha256": "…"}
```

**Backend request** [S1]: dict `{"system": SYSTEM_PROMPT, "user": <text>}`; reply is a raw string.

**User text layout** (exact, lines joined by `\n`):
```
Question: <entry["question"] or entry["second"]>
Quote from: user|agent|user or agent     [B-X30]
Action: <action> [<arg>=<value> [<arg>=<value>]]
[pending reply:
<reply_text>]
Conversation:
user: <text>
agent: <text>
```
(`Conversation:` is followed by the lines of the window. With zero lines it is sent only for a `respond` step with non-empty reply text, see B14. [B-X28] [1e:20])

**SYSTEM_PROMPT** (text, fixed):
```
You check one yes/no question about a conversation between a user and an agent.
Use only the conversation shown. Do not use outside knowledge.
Answer with one JSON object and nothing else: {"answer": "yes"|"no"|"unclear", "quote": "...", "missing": "..."}.
"yes" needs a quote: copy words exactly from ONE message, from the speaker the question names. No quote means no yes.
"no" means the conversation clearly says the opposite, or clearly lacks it.
"unclear" means the conversation does not settle it. Put what is missing in "missing".
The action line names the step that is about to happen. It is not part of the conversation. Do not treat its values as something the user said.
```

**Writes**: no file. The guard writes `QResult` as the `questions` entries of `checks.jsonl` (keys: `qid, branch, outcome, answer, calls[{wording,window,cached,status}], quote, window_kind, window_type`) [B-X32].

## Errors and exit codes

| Class | Raised when |
|---|---|
| `QuestionEntryError(ValueError)` | entry lacks a required key, `key_args` longer than 2, empty `second` at call 2, `set_answer` not block/allow [1e:19] |
| `AnswerPending`, `StaleAnswer` (from `backends`) | passed through unchanged (B36) |

No other exception leaves `ask`, except `PaidCallRefused` (B37). [B-X31] No exit codes here; `replay` owns exit 3.

## Not in scope

| Item | Owner |
|---|---|
| Choosing windows, floor, ids, word list | `window` |
| Question text wording, `render_question`, `second` rules | `draft` |
| Writing `questions.json`, `allow` polarity | `stage2` |
| Turning `QResult` into a fact value, skip, blocking value | `fact_eval` |
| Which questions run and in which order, `checks.jsonl` | `guard` |
| Backends, file answers, pending rounds | `backends`, `replay` |
| Whether a rule blocks | `guard` |

## Seam requests: settled by S1, S43, S44
None open.

## covers
covers: F6.6, F6.7, F6.61, F6.62, F6.63, F6.64, F6.66, F6.67, F6.68, F6.69, F6.70, F6.71, F6.72, F6.73, F6.74, F6.75, F6.76, F6.77, F6.78, F6.79, F6.80, F6.82, F6.83, F6.84, F6.85, F6.86, F6.88, F6.89, F6.90, F6.91, F6.92, F7.38, F7.39, F7.40, F7.41, F7.42, F7.43, F2.23. F6.68 is the T3–T5 `second`/wider-window use (B5–B7).
