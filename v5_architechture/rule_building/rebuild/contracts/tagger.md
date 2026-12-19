# tagger

Gets one tag per domain tool: from a caller table, else from one LLM call, else none. Builds the tagger prompt and parses the answer strictly. It never decides an effect. `tagger.py` under `predicate_correctness/v5/`.

## Interface

```python
Backend = "v5.backends.Backend"          # .complete(key: str, request: Mapping) -> str  [S1]

@dataclass(frozen=True)
class Tag:
    tag: str | None        # tagger path: exactly "read"|"update"|"create"|"unclear". Table path: the text as given, or None when no usable text
    target_arg: object     # as given (str or None normally; not checked here)
    target_type: object    # as given (str or None normally; not checked here)
    reason: object         # model's one-line reason, or None

@dataclass
class TagResult:
    source: str            # "table" | "tagger" | "none"
    tags: dict[str, Tag]   # key = REAL tool name. Complete (every schema tool) for "table" and "tagger"; empty for "none"
    log: list[str]         # plain-text lines, format below
    # no fallback_count: build counts `stage0.log` lines in `stage0.FALLBACK_EVENTS` [A1-X46]
    request: dict | None   # the request dict sent: {"system": TAGGER_SYSTEM, "user": <tool list JSON text>} (tagger path only), for the run folder [S1][S53]
    answer: str | None     # raw model answer (tagger path only), for the run folder; None when the backend returned a non-text value (B28)

TAGGER_SYSTEM: str         # fixed system text of the prompt (Behavior B12-B14 fix required sentences)

def get_tags(domain: str, tool_schemas: list[dict], *, table: dict | None = None,
             backend: Backend | None = None) -> TagResult: ...
    """Table if given, else one backend call with key 'tag_<domain>', else no tags."""

def tagger_request(tool_schemas: list[dict]) -> dict: ...
    """Build the request dict {"system": TAGGER_SYSTEM, "user": <tool list JSON text>}; deterministic. [S1]"""

def parse_answer(answer: str, tool_names: list[str]) -> tuple[dict[str, Tag], list[str]]: ...
    """Strict parse of one tagger answer into complete tags and log lines. Never raises on bad content."""

class TaggerError(ValueError): ...   # malformed tool_schemas only
```

`tool_schemas` item shape: `{"type": "function", "function": {"name", "description", "parameters"}}` (the tool's `get_info()` dict).

## Behavior

### Source choice
- B1. `table` not None → `source="table"`, `backend` is never called, no `request`/`answer`. (F3.47, F3.66)
- B2. `table` None and `backend` not None → `source="tagger"`: exactly one `backend.complete("tag_<domain>", request)` call, with `request = tagger_request(tool_schemas)`, a dict `{system, user}`. [S1] (F3.47, F3.63, F2.4, F9.3)
- B3. Both None → `source="none"`, `tags == {}`, log says every tool is a write with unknown effect. Code never infers an effect from schema or tool-name words. (F3.50, F3.52, F3.47)
- B4. The first log line is `stage0: tags_source: -: <table|tagger|none>`. For `none` the detail is `none (no tag table, no tagger): every tool is a write with unknown effect`. (F3.50, F3.76; G3.19)
- B5. The tagger makes one call per domain, not per tool. (F2.4, F3.63)
- B6. The tagger step is the only LLM step before Stage 0. `get_tags` does no other model call. (F3.11 context in stage0; F2.4)

### Table path
- B7. A table entry that is text → `Tag(tag=<text exactly as given>, None, None, None)`. No strip, no lower-casing: `" READ "` stays `" READ "` and later counts as not read. (F3.48, F3.53, F3.54)
- B8. A table entry that is an object → `Tag(tag=obj.get("tag"), target_arg=obj.get("target_arg"), target_type=obj.get("target_type"), None)`. `tag` that is not text → `Tag.tag=None`. Extra keys are ignored. (F3.48)
- B9. A table entry that is `True`/`False`, `None`, a number or a list → `Tag(None, None, None, None)`: no tag. (F3.49)
- B10. A tool the table leaves out → `Tag("unclear", None, None, "not in the table")` and a `tool_unclear` log line. A table key that names no domain tool is ignored with a `table_key_ignored` line. Every tool whose table `Tag.tag` is None also gets a `tool_unclear` line (`table entry has no tag`). (F3.51, F3.76)
- B11. `get_tags` never guesses: a `Tag.tag` outside read/update/create (for example `write`, `Read`) is passed through unchanged; Stage 0 turns it into unknown effect. (F3.53, F3.54, F3.52)

### Prompt
- B12. `tagger_request` shows the model only each tool's `name`, `description` and `parameters`, in schema order, as JSON (indent 2, `ensure_ascii=False`). It shows no type names, no DB data, no policy. Same input → same request dict; this is about `request["user"]`. [A1-X45] (F3.63, F3.59)
- B13. `TAGGER_SYSTEM` (`request["system"]`) contains these three sentences verbatim [A1-X45]: (a) ``Adding a record under a parent is `create`, even if the parent's id is an argument.`` (b) `Give target_type as the kind of row the call changes.` (c) `A call that sends, notifies or pays outside the system is a change, not a read.` (F3.80, F3.81, F3.82, C3.4)
- B14. `TAGGER_SYSTEM` (`request["system"]`) asks for one JSON object `{"tools": [...]}`, one row per tool, each row with exactly the five keys `tool`, `tag`, `target_arg`, `target_type`, `reason`, and says `tag` is one of `read`, `update`, `create`, `unclear`. (F3.64, F3.65)
- B15. A malformed `tool_schemas` item (no `function.name` text, or a name used twice) → `TaggerError`. Nothing is sent. (inputs)

### Answer parse (`parse_answer`)
- B16. Answer not JSON, or JSON with no list under `tools`, or any JSON object with a repeated key → whole answer unusable. Every tool gets `Tag("unclear", None, None, "answer unusable")`. One `answer_unusable` line plus one `tool_unclear` line per tool. (F3.68)
- B17. A row that is not an object, or whose `tool` is not text → ignored; `row_ignored` line. (F3.69, F3.76)
- B18. A row whose `tool` names no tool of the domain → ignored; `row_ignored` line. (F3.70, F3.76)
- B19. A row whose key set is not exactly {`tool`,`tag`,`target_arg`,`target_type`,`reason`} → that tool is unclear, even if another row for it is fine. `tool_unclear` line. (F3.71) [lead: a bad row is not rescued by a good row]
- B20. Two rows for one tool that agree on `tag`, `target_arg` and `target_type` (JSON equality) → one is used (the first). (F3.72)
- B21. Two rows for one tool that differ in any of those three → unclear; `tool_unclear` line with detail `conflicting rows`. (F3.73)
- B22. A tool that no row names → unclear; `tool_unclear` line `no row in answer`. (F3.74)
- B23. A tag not exactly one of `read`, `update`, `create`, `unclear` (`write`, `Read`, a number…) → unclear; `tool_unclear` line `tag '<x>' is not read, update, create or unclear`. (F3.75)
- B24. A row with `tag` exactly `unclear` → `Tag("unclear", …)`, `tool_unclear` line `model said unclear: <reason>`. (F3.76)
- B25. For a used row, `target_arg`, `target_type` and `reason` are copied unchanged, whatever their type. The tagger does not check them against the schema. A wrong answer whose target fields match each other is accepted here (known hole). (F3.83, F7.58)
- B26. Rows for `read` are kept with their fields as given. (F3.64)

### Backend errors
- B27. Any backend exception (`BackendError`, `AnswerPending`, `StaleAnswer`, network, a missing file answer, an answer written for an earlier version of the request) propagates out of `get_tags` unchanged. No error becomes a tag. The build stops or goes pending. (F3.67)
- B28. If `backend.complete` returns something that is not text, it counts as `answer unusable` (B16), and `TagResult.answer` is None. (lead, Session C seam)

### Log and counts
- B29. Every ignored row and every unclear tool has a log line. [A1-X46] Fallback lines are not counted here: `TagResult.fallback_count` is deleted, and build B27 counts `stage0.log` lines in `FALLBACK_EVENTS` only. [A1-X46] (F3.76, F3.78)
- B30. Model and cache: the tagger asks the backend for key `tag_<domain>`; which real model answers is the backend's business. (F2.5 context)

## Log lines

Format (G3.19): `stage0: <event>: <tool>: <detail>`. `<tool>` is the real tool name, or `-`.

| event | when | detail |
|---|---|---|
| `tags_source` | always, first | `table` / `tagger` / `none (...)` |
| `table_key_ignored` | table key is no tool | `not a tool of this domain` |
| `tool_unclear` | tool ends unclear or without tag | one of: `not in the table`, `table entry has no tag`, `no row in answer`, `row keys are not exactly …`, `conflicting rows`, `tag '<x>' is not read, update, create or unclear`, `model said unclear: <reason>`, `answer unusable` |
| `row_ignored` | row skipped | `row is not an object` / `tool is not text` / `unknown tool '<x>'` (then `<tool>` is `-`) |
| `answer_unusable` | whole answer bad | `not JSON` / `no list 'tools'` / `repeated key '<k>'` |

## Files

| file | who | content |
|---|---|---|
| tag table (`--tags FILE`) | `build` reads, passes a `dict` | `{"<real tool name>": "read"}` or `{"<real tool name>": {"tag": "update", "target_arg": "reservation_id", "target_type": "reservation"}}` |
| `<run>/tagger/request.json`, `answer.txt` | `build` writes from `TagResult.request` / `.answer` | request dict as JSON; answer raw text [S53] |
| FileBackend files | `backends` | not this module |

Answer example (tagger path):
```json
{"tools": [
  {"tool": "get_reservation_details", "tag": "read", "target_arg": null, "target_type": null, "reason": "only looks up"},
  {"tool": "update_reservation_baggages", "tag": "update", "target_arg": "reservation_id", "target_type": "reservation", "reason": "changes baggage counts"},
  {"tool": "book_reservation", "tag": "create", "target_arg": null, "target_type": "reservation", "reason": "adds a booking"}
]}
```

## Errors and exit codes

| error | raised when | exit |
|---|---|---|
| `TaggerError` | malformed `tool_schemas` (B15) | build: exit 2, reason `internal error: TaggerError` [A1-X47, L1] |
| backend errors | B27 | `AnswerPending`/`StaleAnswer` → exit 3 (pending); other → exit 2 (aborted), decided in `build` |

Bad answer content never raises; it makes tools unclear.

## Not in scope

- Checking tags against args or types, `target_id`, `owner`, unknown-effect fallback: `stage0`.
- Backend choice, file answers, stale detection: `backends`.
- Reading `--tags FILE`, writing the run folder, counting into `summary.json`: `build`.
- Real-model call: `backends` (refused at $0, `paid_gate`).

## Seam requests: settled by S1, S53

- `backends`: settled by S1. `request` is a dict `{system, user}`; the backends row is deleted. [S1]
- `build`: write `TagResult.request` to `<run>/tagger/request.json` and `TagResult.answer` to `<run>/tagger/answer.txt`. [S53] Build counts fallback lines itself from `stage0.log` (see B29). [A1-X46]

covers: F3.47, F3.48, F3.49, F3.50, F3.51, F3.52, F3.53, F3.54, F3.63, F3.64, F3.65, F3.66, F3.67, F3.68, F3.69, F3.70, F3.71, F3.72, F3.73, F3.74, F3.75, F3.76, F3.80, F3.81, F3.82, F3.83, F2.4, F9.3, F7.58. Context only: F2.5 (which real model answers is a backend/run choice; B30 notes it).
