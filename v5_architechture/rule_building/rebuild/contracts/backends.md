# backends

One seam for every LLM call: `Backend.complete(key, request) -> str`. Adapters: file (run-time and offline), fake (tests), canned-draft (e2e), refused-real.
Files under `predicate_correctness/v5/`: `backends.py`.

## Interface

```python
class BackendError(Exception): ...
class AnswerPending(BackendError):  key: str; request_path: Path   # no answer file yet
class StaleAnswer(BackendError):    key: str; answer_path: Path    # answer file does not match the request

class Backend(Protocol):
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...  # return the model text for this call

class FileBackend:
    def __init__(self, dir: Path, *, write_requests: bool = True): ...
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...
    def pending(self) -> list[str]: ...        # keys that raised AnswerPending in this object

class FakeBackend:
    def __init__(self, answers: Mapping[str, str | Sequence[str] | Callable[[Mapping[str, Any]], str]], *,
                 default: str | Callable[[Mapping[str, Any]], str] | None = None): ...   # [S3] a callable default gets the request; no `policy=` keyword
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...
    calls: list[tuple[str, Mapping[str, Any]]]

class CannedDraftBackend:
    def __init__(self, drafts: Mapping[str, str | Sequence[str]]): ...
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...

class RealBackend:
    def __init__(self, *args: Any, **kwargs: Any): ...   # always accepts and ignores arguments
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...   # always refuses

def request_hash(request: Mapping[str, Any]) -> str: ...  # sha256 hex of canonical JSON of the request
def make_backend(name: str, *, dir: Path | None = None, **kw: Any) -> Backend: ...  # "file" | "fake" | "canned" | "real"
```

## Behavior

| # | Rule |
|---|---|
| B1 | `Backend.complete(key, request)` returns the model's answer as `str`. `key` is a non-empty string of `[A-Za-z0-9_.-]`; `request` is a JSON-serialisable mapping. A bad key or a non-serialisable request raises `BackendError`. Callers always pass a dict: Stage 1 sends `{system, user, schema}`; questions send `{system, user}`; the tagger sends `{system: TAGGER_SYSTEM, user: <tool list JSON text>}`. `[S1]` (F2.26, G2.9) |
| B2 | The LLM is used in three places only: the tagger (`key` = `tag_<domain>`), Stage 1 (one key per chunk), run-time questions (one key per call). A backend never knows which; it sees only `key` and `request`. (F2.24, G3.12) |
| B3 | Every call goes through a `Backend`. No module outside `backends` constructs an LLM client. (F2.26, F2.24) |
| B4 | `FileBackend` is the run-time and offline file-answer backend. It never opens a network connection. (user decision, b P7) |
| B5 | `FileBackend.complete` reads `<dir>/<key>.answer.json`. If it exists and its `request_hash` equals `request_hash(request)`, it returns its `text`. (b 1.x `v5_standin`, G2.9) |
| B6 | If `<key>.answer.json` is missing, `FileBackend` writes `<dir>/<key>.request.json` (when `write_requests=True`) and raises `AnswerPending(key)`. It adds `key` to `pending()` once. (b P7, U7) |
| B7 | If `<key>.answer.json` exists but its `request_hash` differs from the request, `FileBackend` raises `StaleAnswer(key)`. It rewrites `<key>.request.json` with the new request when `write_requests=True`. It never returns the old text. Reason: a changed prompt must not silently reuse an old answer. (U7) |
| B8 | An answer file that is not valid JSON, lacks `request_hash` or `text`, or has a non-string `text` raises `BackendError` (not `StaleAnswer`). (lead) |
| B9 | `FileBackend` writes a request file only if it differs from the file on disk. The write is atomic (temp file in the same dir, then rename). Re-running with unchanged requests touches nothing. (lead, b P7) |
| B10 | `FileBackend` never writes `*.answer.json`. Only a human or the stand-in writes answers. (b P7) |
| B11 | `FileBackend(dir)` creates `dir` if missing. A `dir` that exists as a file raises `BackendError`. (lead) |
| B12 | `FakeBackend` returns the set answer for `key`. A `str` is returned every time. A sequence is returned in order, then raises `BackendError("exhausted")`. A callable is called with `request` and its `str` result returned. (F2.27) |
| B13 | `FakeBackend` for an unknown `key` returns `default` if not `None` (a callable `default` is called with `request` and its `str` result returned `[S3]`), else raises `BackendError("no fake answer for <key>")`. Reason: a missing set answer in a test must be loud. (F2.27) |
| B14 | `FakeBackend.calls` records `(key, request)` for every call, in order, including failing ones. (F2.27) |
| B15 | `FakeBackend` has no model and no file I/O. It is the backend for run-time questions in tests. (F2.27) |
| B16 | `CannedDraftBackend` returns drafts by `key` for e2e runs: `str` every time, a sequence in order. An unknown key or an exhausted sequence raises `BackendError`. It has no default. (G8.1) |
| B17 | `CannedDraftBackend` records no state beyond the position in each sequence. It does not read files. (G8.1) |
| B18 | `RealBackend(...)` construction accepts any arguments and does not fail. `RealBackend.complete` always calls `paid_gate.refuse("RealBackend")` and raises `PaidCallRefused`. It never builds a client and never touches the network. `[pending U9]` |
| B19 | There is no approval flag, budget, call cap or `check_real_mode` path. Every run in the rebuild plan is $0. `[pending U9]` |
| B20 | `make_backend("file", dir=…)` → `FileBackend`; `"fake"` → `FakeBackend(**kw)`; `"canned"` → `CannedDraftBackend(**kw)`; `"real"` → `RealBackend`. Any other name, or `"file"` with no `dir`, raises `BackendError`. `--backend` on the CLIs maps to this. (G2.9) |
| B21 | `request_hash` is sha256 of `json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` encoded utf-8, as lowercase hex. The same request in any key order gives one hash. (lead) |
| B22 | Callers treat `AnswerPending` and `StaleAnswer` as "no answer yet". `questions`/`replay` mark the check `pending` and exit 3; `build` stops that stage and exits 3. Any other `BackendError` is the caller's error path (blocking value at run time, lost chunk at build). The mapping is owned by those modules; this module only raises. (U7, G2.11) |
| B23 | `AnswerPending` and `StaleAnswer` are subclasses of `BackendError`, so `except BackendError` catches all three. A caller that wants pending behavior catches them first. (U7) |
| B24 | A backend adds no retries, no cache and no timeout. One `complete` call is one answer or one raise. (lead) |
| B25 | `backends` imports no vendor, `openai`, `anthropic`, `litellm` or `azure` module. `RealBackend` is the only name that could reach a paid path, and it refuses. (a §6.6, paid_gate) |
| B26 | The file adapter is the offline mode: a full run with `--backend file` makes zero paid calls and `paid_gate.Gate.count()` stays 0. (G2.9, a §6.6) |
| B27 | An answer file that exists but is empty or whitespace-only raises `AnswerPending(key)`, the same as no file (B6 applies: request file written, key added to `pending()`). `[S2]` |

## Files

`<dir>/<key>.request.json` (written by `FileBackend`, UTF-8, indent 2, keys in this order):

| key | type | meaning |
|---|---|---|
| `key` | str | the call key |
| `request_hash` | str | `request_hash(request)` |
| `request` | object | the request as passed |

`<dir>/<key>.answer.json` (written by a human or the stand-in, read by `FileBackend`):

| key | type | meaning |
|---|---|---|
| `request_hash` | str | must equal the hash in the matching request file |
| `text` | str | the model answer returned by `complete` |

Example:
```json
{"key": "tag_library", "request_hash": "9f2c…", "request": {"system": "…", "user": "…"}}
{"request_hash": "9f2c…", "text": "{\"tags\": {}}"}
```

Request shape: the caller defines it (`tagger`, `stage1`, `questions`). `backends` only requires a JSON-serialisable mapping. `[ref v4_formats]` not used; file names follow the v4 stand-in (`<key>.request.json` / `<key>.answer.json`, b P7).

## Errors and exit codes

| Class | Raised when |
|---|---|
| `BackendError` | bad key (B1), bad answer file (B8), exhausted or unknown fake/canned key (B12, B13, B16), bad `dir` (B11), bad `make_backend` name (B20) |
| `AnswerPending` | `FileBackend`, no answer file (B6) or blank answer file (B27 `[S2]`) |
| `StaleAnswer` | `FileBackend`, request hash differs (B7) |
| `PaidCallRefused` (from `paid_gate`) | `RealBackend.complete` (B18) |

Exit codes: none here. Mapping to 3 (pending) and 2 is done by `build` and `replay`. (G2.11, U7)

## Not in scope

- Tagger prompt and parse: `tagger`. Stage 1 prompt and answer parse: `stage1`. Run-time question prompt and the quote check: `questions`.
- What a pending or failed answer means for a check or a chunk: `questions`, `stage1`, `replay`, `build`.
- Socket, client, litellm and judge blocks: `paid_gate`.
- Approval, budget, price, ledger, real client (`make_client`, `Budget`, `check_real_mode`): dropped. `[pending U9]`
- `MemoryStore`/`JsonlStore` answer caches: not in this module; the cache seam belongs to `questions`. (b 2.3)
- `SavedBackend`, `AnswerNotSaved`: replaced by `FileBackend` and `AnswerPending`.

## Seam requests: settled by S1, S2, S3, S4

- Callers must pass `key` values with only `[A-Za-z0-9_.-]`; `tagger` uses `tag_<domain>`.
- `CannedDraftBackend` keeps its mapping constructor. `build` fills the mapping from `drafts_dir`: `<chunk id>.json` → key `stage1_<chunk id>`, `tags.json` → key `tag_<domain>`. `backends` knows nothing of that folder layout. `[S4]`
- Replay builds its `--policy yes|no|unclear` answer as a callable `default` of `FakeBackend`, because question keys are hashes it cannot know. `[S3]`
- Open: none.

covers: F2.24 (B2, B3), F2.26 (B1, B3), F2.27 (B12–B15). Context only: G2.9, U7, U9, G8.1, G3.12, G2.11 (cited in B lines); inventory b 2.2, 2.3, P7 (sources of B4–B10, B18–B19).
