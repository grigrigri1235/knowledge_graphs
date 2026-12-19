# stage1

Stage 1 runs the policy chunks in order. Each chunk gets one model call. The draft it returns is checked, applied to O, and the next chunk sees the grown O.
The module also owns the Stage 1 prompt. Files under `predicate_correctness/v5/`: `stage1/__init__.py` (loop, status, lost chunks), `stage1/prompt.py` (prompt text and request).

## Interface

```python
# stage1/__init__.py
@dataclass(frozen=True)
class Stage1Result:
    status: str                  # build B33 strings: "complete" | "incomplete" | "aborted at <chunk>" | "pending at <chunk>" [S34]
    o: O                         # final O (input O is never changed)
    rules: list[Rule]            # kept rules (draft.Rule, field `chunk`), global ids, apply order, exception rules included [S27, S34]
    lost_chunks: list[str]       # chunk ids, chunk order [S34]
    lost_sentences: dict[str, list[str]]  # chunk id -> S ids, chunk order [S34]
    dropped_rules: list[dict]    # {id, action, sentences, reason, problems}, `id` = global rule id; all chunks incl. lost ones (build B23) [S34, AR-stage1-2]
    dropped_helpers: list[dict]  # {chunk, name, reason} [S34]
    stubs: list[dict]            # {chunk, kind, name, reason} [S34]
    added_parts: int             # code items + question items + subtypes written to O, stubs included; helpers and dropped parts excluded (stub-rate denominator) [S34] [A2-X45]
    rules_reaching_stub: list[str]  # [S34]
    unchecked_reads: int         # [S34]
    events: list[dict]           # warnings.jsonl lines {stage, chunk, part, kind, detail} [S34]
    drafts: dict[str, dict]      # chunk id -> draft as applied (after checks), for the log
    calls: int                   # backend calls made
    # An interrupt's .partial carries status "aborted at <chunk>" / "pending at <chunk>" [S34]

class Stage1Interrupted(Exception):   # base: .status, .chunk_id, .partial (Stage1Result so far)
class Stage1Aborted(Stage1Interrupted):   # status "aborted at <chunk>"; __cause__ = the backend error
class Stage1Pending(Stage1Interrupted):   # status "pending at <chunk>"; __cause__ = AnswerPending

def run_stage1(chunks: list[Chunk], o: O, backend: Backend) -> Stage1Result:
    """Run every chunk in order: one call, parse, check, apply."""

# stage1/prompt.py
PROMPT_VERSION: str                       # bumped on every prompt edit (one batch per edit, F7.66)
def system_prompt(o: O) -> str:           # static blocks + generated language section + reserved names
def user_prompt(o: O, chunk: Chunk, rules: list[Rule]) -> str:   # chunk, O so far, earlier rules  # [S27]
def build_request(o: O, chunk: Chunk, rules: list[Rule]) -> dict:
    """{"system": str, "user": str, "schema": dict} handed to Backend.complete."""
```

Backend key for chunk `C2`: `stage1_C2`.

## Behavior

### Loop
| # | Rule |
|---|---|
| B1 | `run_stage1` visits `chunks` in the given order. Each chunk sees the O and rule list as grown by all earlier chunks. (F4.12, F4.13, F2.13) |
| B2 | A chunk with no sentences gets no model call. It is not lost. It adds nothing. (G4.1) |
| B3 | Every other chunk gets exactly one `backend.complete("stage1_<chunk id>", build_request(o, chunk, rules))` call. No retry. A part that fails a check is never sent back. No fix loop. (F4.156, F2.13) |
| B4 | Per chunk, in this order: build request → `complete` → `json.loads` (not JSON, or not an object → lost chunk) → `draft_checks.check_and_fix(raw, o, rules, chunk)` → `Outcome`. `Outcome.lost` set → lost chunk; else `Outcome.applied` holds the new `o` and `rules`, which feed the next chunk. Stage 1 calls no other `draft` function except `draft.schema()` for the request. Inside `check_and_fix` (not stage1): `strip_runner_keys`, `from_dict`, `normalize_draft`, check rounds, `apply_draft`. [S29] (F4.13, F2.14) |
| B5 | A "no rule" draft (`rules` empty, non-empty `no_rule_reason`) may still add items, subtypes and helpers. It is applied like any other draft. It is never a lost chunk. (F7.29, F2.14) |
| B6 | `chunk_id` is set by `run_stage1`. A `chunk_id` the model wrote is ignored. (F4.13) |
| B6a | Stage 1 turns events into dicts: `Outcome.warnings` and `Outcome.applied.warnings` through `.to_dict(chunk)`; drops are read from `DropRecord.part.kind`. Both lists are copied in that order with no dedupe, so the same warning may appear twice in `events` (B35 makes this rare). [S28, S38, AR-stage1-1] |
| B7 | The input `o` and `rules` are not changed. `Stage1Result.o` is the O after the last chunk. (F4.13) |
| B8 | Stage 1 never repairs model-written content with a code default. It does not fill a missing field, change a name, or add an item. The only code that touches the draft is `draft` and `draft_checks`. A hole that comes from what the model wrote is closed in the prompt (section "Prompt"). (F7.56, F0.8) |

### Lost chunks and status
| # | Rule |
|---|---|
| B9 | A chunk is lost when its answer is not JSON, is not a JSON object, or `Outcome.lost` is set (draft_checks B2). [A2-X41] The fault set is whatever draft_checks B2 names (`from_dict` raising `DraftFormatError`, or a raw draft with empty `rules` and empty `no_rule_reason`); `draft` and `draft_checks` own it and stage1 does not list the cases. [1e:4] [S32] (F7.27, F7.29) |
| B10 | A lost chunk is dropped whole: no checks, no apply, O and rules unchanged. Its id goes to `lost_chunks`. Its sentence ids go to `lost_sentences[chunk id]`. [S34] One `events` entry `kind: "lost_chunk"` is added. The loop goes on to the next chunk. (F7.27) |
| B11 | `rules` with a non-empty `no_rule_reason` is not a lost-chunk fault. `draft` logs it as a warning. [1e:4] (F7.29) |
| B12 | `status` is `"complete"` with no lost chunk, `"incomplete"` with at least one. The strings match build B33; an interrupt sets `"aborted at <chunk>"` or `"pending at <chunk>"` on `.partial`. [S34] (F4.157, G4.5, G7.12) |
| B13 | A fault tied to one part (a bad rule, item, helper, subtype) is not a lost chunk. `check_and_fix` stubs or drops it. Its events are copied into `Stage1Result.events` with `stage: "stage1"` (via `to_dict`, B6a). [S38] The `no_rule_reason` rule is tested once, on the raw draft, before round 1 (draft_checks B2, B3). [A2-X5] (F7.27, F4.156) |
| B14 | `lost_sentences` does not contain sentences of chunks that were called and applied, even when all their rules were dropped. Rule drops are counted by `draft_checks`, not here. (F7.27)

B14a. A chunk whose draft had rules, all dropped, is applied with `rules: []`. It is not lost. [A2-X42] |

### Backend errors
| # | Rule |
|---|---|
| B15 | A `BackendError` that is not `AnswerPending` or `StaleAnswer` from `complete` stops the loop. [A2-X43] `run_stage1` raises `Stage1Aborted` (status `"aborted at <chunk id>"`, `.partial` = result so far, `__cause__` = the error). It is not a dropped part. (F4.158) |
| B16 | `AnswerPending` or `StaleAnswer` from `complete` (file backend: no answer yet, or an answer for an older request) stops the loop. `run_stage1` raises `Stage1Pending` (status `"pending at <chunk id>"`). [A2-X44] (F4.159) |
| B17 | An answer that is `""` or only whitespace is treated as a backend error: `Stage1Aborted`. The file backend raises `AnswerPending` for a blank file before it returns, so this branch catches only real or fake backends. (F4.159, F4.160) |
| B18 | A reply the real backend cannot call "completed" (refusal, cut off, empty) is raised as `BackendError` by the backend adapter. Stage 1 does not look inside the transport. (F4.160) |
| B19 | `Stage1Interrupted` is what lets `build` write the summary (`aborted` / `pending`) and re-raise or exit. `run_stage1` itself writes no file. (F4.161) |
| B20 | Any other exception (a bug, `DraftCheckError` mapped from `DraftError` in `apply_draft`, an error inside `check_and_fix`) propagates unchanged. It is not a lost chunk and not an abort. [S30] |

### Request
| # | Rule |
|---|---|
| B21 | `build_request` returns `{"system", "user", "schema"}`. `schema` is the draft structured-output schema (`draft.schema()`). [S33] |
| B22 | The request is a pure function of `(o, chunk, rules, PROMPT_VERSION)`. Same inputs give the same bytes. Dict key order is O file order, never sorted. So a saved answer goes stale only when an input or the prompt changes. (F7.66) |
| B23 | `PROMPT_VERSION` appears in the system prompt on its first line. Every edit to prompt text changes it. All edits for one release go in one batch. At HEAD the version is `s1-6` [22984c1]. Bumps are logged in `RB/amendments.md`. (F7.66) |
| B24 | The prompt has no example draft and no few-shot draft. It has one made-up question item (one object, not inside a `rules` list) as its only example. (F4.14) |
| B25 | A test pins each prompt block (section "Prompt") by its marker tokens (column "Test tokens"). A missing token fails the test. Static text and the generated section are both checked in the assembled system prompt. (F4.99, F4.98) |

## Prompt

The spec gives no layout (G4.4). This is the layout. The wording is the builder's. The intent and test tokens are fixed here. [lead, G4.4]

### Parts and serialization
| Part | Content | Serialization |
|---|---|---|
| system | blocks P1–P11, in this order | plain text, blocks joined by a blank line, each starting with `## <block title>` |
| user | blocks U1–U4, in this order | plain text, blocks joined by a blank line |

| Block | Part | Source facts | Intent (what the block must say) | Test tokens |
|---|---|---|---|---|
| P1 Task | system | F4.12, F2.13, F2.14 | Line 1 is `PROMPT_VERSION`. You get one policy chunk, O so far, and the rules of earlier chunks. Write rules over O items. Reuse items of O before you add one. Add an item or subtype only when O has none that fits. | `PROMPT_VERSION`, `O so far` |
| P2 Output | system | F4.14 (no few-shot), draft format | Reply with one JSON object and nothing else. List each top key, each part's keys and value types, from the draft format. Optional values are `null` or `[]`. Do not write `chunk_id`. `no_rule_reason` only when `rules` is empty. [4aaba14] When `skip` is true, the question is not asked and the item takes `skip_value`. `skip_value: true` lets the action through without asking. Use it only where the policy waives the question. A subtype's `parent` is a type or subtype of O. Exactly one of `test_expr` and `test_item` is set. The other is null. No complete example draft. | `no_rule_reason`, `code_items`, `question_items`, `subtypes`, `helper_items` |
| P3 Rules | system | F4.63, draft format | One policy constraint per rule (r1, r2, ...), so an exception waives only the constraint it names. Condition = `NOT`/`AND`/`OR`, parentheses, `TRUE`/`FALSE`, lower-case boolean O names. Action = a tool of O or `respond`. Every part cites sentence ids of this chunk. Exception link: `exception_of` set; `exception_subtype` set too, unless the action names no record (then null); a non-exception rule has both null; parent has the same action; no chains. [4aaba14] A parent in this chunk is named by its local id (`r1`). A parent from an earlier chunk is named by its global id from "Rules from earlier chunks" (`C1.r2`). A bare id always means this chunk. Stage 2 rewrites the parent to `(parent) OR (exception_subtype AND exception condition)`. An exception only allows more. An extra restriction is its own rule, never an exception. [P4-D] For a sentence on when an action is allowed or needed, look for a rule on the same action (earlier chunks or this chunk): none → write a rule, never drop it; one exists and the sentence adds an allowed case → exception of it (id); one exists and the sentence limits further → new rule. For an action that names no record, `exception_subtype` is null; Stage 2 writes `(parent) OR (exception condition)`. | `one policy constraint`, `exception_of`, `respond`, `names no record` One sentence on two actions: write a part for each, run the three cases once per action; citing it on the first action's rule does not cover the second. The second action's condition = the stated case AND the user asks for the first action; a fact about a record the second call does not name reads the records shown so far. |
| P4 Names | system | G4.10, F3.23 (read via `names.RESERVED`) | Added names are lower case, new to O, not a tool name, not in the reserved list. The reserved list is generated from `names.RESERVED`, not typed. | the first and last entry of `RESERVED` |
| P5 Language | system | F4.98, F4.101 | The generated `formula.language_section()` between its BEGIN and END marker lines, unchanged. Nothing hand-written inside the markers. | the BEGIN and END marker lines |
| P6 Reading values | system | F4.95, F7.59, F4.140, F4.141, F0.8 | Read a field with `x['k']`. Use `.get`, `exists` or `is None` only when the policy sentence speaks about absence. The same applies to elements of an argument (`args['lines']` elements). Field names are checked only in the shapes the check covers; a wrong key in an argument element is not caught. | `x['k']`, `.get`, `is None`, `argument element` |
| P7 Known limits | system | F4.96, F4.97, F7.62, F7.63, F4.101 | `<` on two texts compares letters (`'1000' <= '90'` is True). A bool counts 1 or 0 in `sum`. `date()` gives a date-time at midnight and `today` has a clock time, so `date(x) == today` is always False. Also: `derived_from` is computed by code; list the names you use, but a wrong list is only a warning. [A2-X31] The language section's discouraged list no longer holds `args and args['k'] > 5`, which blocks (formula B41b). [P4-D] `date()` does not read a stored form with a `T`; `hours_since` does. A time window is code: `hours_since(x) <= N`, not a question. [L14] Stale lines ("lists exactly", a "bool is not a number" line) are absent. | `compares letters`, `counts 1`, `date(x) == today`, `midnight`, `hours_since(x) <= N`; absent: `lists exactly`, `A bool is not a number` |
| P8 Events and arguments | system | F4.154, F7.60, F4.147 | Use the O `log_event` item for "the tool was called". A raw tool name inside `events()` must be an O action name; a wrong name gives an always-empty list. [1e:8] Build checks the name; a name that is not an O action makes the item a stub. An item that reads `args['k']` serves only actions that have argument `k`. A question about one tool's argument cannot gate another tool. [P4-D] A fact about a record the call does not name reads `shown_all('type')`. | `log_event`, `events(`, `args['k']`, `shown_all('type')` |
| P9 Helpers | system | F4.124, F4.125, F4.126, F7.61 | Add a helper only when the language lacks the function. Usually `helper_items` is `[]`. Do not change a helper's arguments. Every path of a helper used as a test returns True or False. Do not catch errors in a helper: a raised error already blocks, and a caught error hides the fault. | `helper`, `do not change`, `True or False`, `do not catch` |
| P10 Questions | system | F4.14, F7.54, F7.55, F7.57 | The question lessons, held as a static text constant in `PC/v5/stage1/prompt.py` [1e:10]. Their one source text is `v5_architechture/rule_building/specs/question_style.md` (ruling r5). Its part "For builders (not in the prompt)" stays out. No code reads that file. So a lesson edit is copied into the constant by hand and bumps `PROMPT_VERSION` (B23). One made-up question item is the only example. Its rendered question is at most 600 characters [4aaba14] (test `test_O5_4_example_question_within_600_chars`). Its `default` ends with `Silence is not agreement.` [dadb8f8] Word every question so "yes" allows the action. Never write `NOT <question item>` in a rule. Never write `not q` inside a code item. A `skip` may not name a question item, directly or through a code item. `second` is required, different from `ask`, and shorter than the rendered question. [P4-D] Added lessons (also in `question_style.md`): scope questions (a request no tool of O can carry out is outside scope; a tool can do it but policy forbids is inside; name the tools); an action whose only arguments are free text lists that argument in `key_args`; a time window is code (`hours_since(x) <= N`). The window text matches window R4: a record-free pending call gets recent user and agent messages up to a cap; an agent-quoted question also gets agent messages after the previous change. | `no tool of O can carry out`, `only arguments are free text` | longer phrases from the copied text, e.g. `"yes" allows` and ``Never write `NOT` `` (not `NOT`, `skip`, `second` alone) [A2-X49] |
| P11 Hole summary | system | F0.8, F7.57, F7.59–F7.63 | One short list of the seven model-written faults code cannot catch, each with its rule above: NOT on a question item; (tagger hole, not Stage 1); `.get` with a wrong key; a wrong name that is still an O action [A2-X47, 1e:8]; helper that catches its error; `<` on texts or `sum` over bools; `date(x) == today`. | `NOT on a question`, `wrong key`, `events()` |
| U1 Chunk | user | F4.12 | Heading, then one line per sentence `[S<n>] <text>`, global ids, in order. Rendered by `splitter.numbered([chunk])` as is: a `# <title>` line, then `[S<n>] <text>` lines. [S26] | `[S<first id>]` |
| U2 O so far | user | F4.12, G4.4 | `## O so far` then `json.dumps(o.to_dict(), indent=1, ensure_ascii=False)` in O file order. | `"items"` |
| U3 Earlier rules | user | F4.12, G4.4 | `## Rules from earlier chunks` then `json.dumps([r.to_dict() for r in rules], indent=1, ensure_ascii=False)`. The key list is that of `Rule.to_dict()`, `chunk` included. [A2-X46] Each rule: `id` (global, `C2.r1`), `action`, `condition`, `sentences`, `description`, `exception_of` (global or null), `exception_subtype`. Exception rules stay in the list. `[]` for the first chunk. | `[]` or `"id"` |
| U4 Close | user | F4.12 | `Write the draft for chunk <id> now. Reply with the JSON object only.` | `chunk <id>` |

Notes:
- P5 is the only generated block besides P4. A test (F8.4, by `formula`) checks it against the checker tables. Stage 1 only embeds it.
- P7 repeats the facts F7.62 and F7.63 that the language section may also state. A duplicate is allowed. A gap is not.
- P11 is a summary and adds no rule the other blocks lack. The tagger hole (F7.58) belongs to the tagger prompt.
- The model-caused holes this prompt closes, and nothing else closes: F7.54, F7.55/F7.57, F7.59, F7.60, F7.61, F7.62, F7.63.

## Files

`run_stage1` reads and writes no file. The backend and `build` own all files.

| File | Owner | Content from Stage 1 |
|---|---|---|
| `<run>/stage1/stage1_<chunk>.request.json` | `FileBackend` | the request: `{"system": str, "user": str, "schema": dict}` |
| `<run>/stage1/stage1_<chunk>.answer.json` | stand-in or model | the draft text (JSON object) |
| `<run>/warnings.jsonl` | `build` | one line per `Stage1Result.events` entry |
| `<run>/summary.json` | `build` | `stage1_status`, `lost_sentences`, from `Stage1Result` |

Event entry (G7.6), example:
```json
{"stage": "stage1", "chunk": "C4", "part": null, "kind": "lost_chunk", "detail": "answer is not JSON"}
```
`kind: "lost_chunk"` details: `answer is not JSON`, `answer is not an object`, `part list is not a list: <key>`, `unknown top key: <key>`, `no rules and no no_rule_reason`.

Request example (shortened):
```json
{"system": "PROMPT_VERSION: s1-1\n\n## Task\n...", "user": "# Renewals\n[S5] A loan may be renewed at most twice.\n\n## O so far\n{...}\n\n## Rules from earlier chunks\n[]\n\nWrite the draft for chunk C2 now. Reply with the JSON object only.", "schema": {"type": "object"}}
```

## Errors and exit codes

| Error | Raised when | `build` exit |
|---|---|---|
| `Stage1Aborted` | `BackendError`, or a blank answer, on a chunk | 2 (aborted) |
| `Stage1Pending` | `AnswerPending` or `StaleAnswer` on a chunk [A2-X44] | 3 (pending) |
| any other exception | bug in a seam | 2, reason `internal error: <ExceptionClass>`, see build B10 [A1-X44, L1] |
| lost chunk (no exception) | B9 | 6 (set by `build`, F7.28) |

`run_stage1` returns normally with `status == "incomplete"` when chunks are lost. It never sets an exit code itself.

## Not in scope

| Behavior | Module |
|---|---|
| Cutting chunks, sentence ids, `numbered` | `splitter` |
| Lenient parse, shape problems, `apply_draft`, fix-ups, `render_question` | `draft` |
| Check rounds, stub and drop, stub rate inputs, rule-drop count | `draft_checks` |
| Language section text and its tests against the checker | `formula` |
| Reserved names list | `ontology` |
| Backend transport, file layout of request/answer, real-backend refusal rules, cache | `backends` |
| Run folder, summary keys, exit codes, `warnings.jsonl` writing, the lost-chunk and stub gates | `build` |
| Exception rewrite, rule ids, compile | `stage2` |
| Tagger prompt and F7.58 | `tagger` |

## Seam requests: settled by S1, S2, S26, S28, S29, S32, S33, S38

Nothing open. `Chunk.id` = `"C" + str(index + 1)` and `Chunk.sentence_ids` are derived by `splitter` [S26]. `Backend.complete` takes a dict `{system, user, schema}` [S1]; a blank answer raises `AnswerPending` [S2]. `build` catches `Stage1Interrupted`, writes the summary from `.partial`, then exits 2 or 3. [S34]

## Doubts
- Resolved (ruling r5): the question lessons have one source path, `v5_architechture/rule_building/specs/question_style.md`. The built prompt holds a copy as a constant (P10). The S54 asset folder `PC/v5/stage1/assets/` was never made and is not used.
- B9 depends on user item U10. [A2-X44]

covers: F4.12, F4.13, F4.14, F4.63, F4.95, F4.96, F4.97, F4.101, F4.124, F4.125, F4.126, F4.140, F4.141, F4.147, F4.154, F4.156, F4.157, F4.158, F4.159, F4.160, F4.161, F7.27, F7.29, F7.54, F7.55, F7.56, F7.57, F7.59, F7.60, F7.61, F7.62, F7.63, F7.66, F0.8, F2.13, F2.14
