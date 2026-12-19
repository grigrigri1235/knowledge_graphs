# Cases: backends

Contract: `RB/contracts/backends.md`. Facts: F2.24, F2.26, F2.27.
Public names: `Backend, BackendError, AnswerPending, StaleAnswer, FileBackend, FakeBackend, CannedDraftBackend, RealBackend, request_hash` (module `v5.backends`); `v5.paid_gate`: `PaidCallRefused, install, Gate (count, refused, reset_counter)`.

## Fixtures
- `REQ_A = {"system": "S", "user": "U"}`
- `REQ_B = {"system": "S", "user": "U2"}`
- `REQ_STAGE1 = {"system": "S", "user": "U", "schema": {"type": "object"}}`
- `REQ_UNI = {"system": "säg «hej» 你好", "user": "naïve ✓"}`
- `H_A = request_hash(REQ_A)`, `H_B = request_hash(REQ_B)` (a test may call `request_hash`; it is public).
- `tmp` = pytest `tmp_path`; `D = tmp / "bk"` (not yet created unless a case says so).
- `write_answer(D, key, request_hash, text)` helper: writes `D/<key>.answer.json` as `{"request_hash": ..., "text": ...}` UTF-8 JSON. Helper `write_raw_answer(D, key, raw_text)` writes raw bytes/text.
- Valid keys: `"tag_library"`, `"stage1_c0.1-a_b"`, `"A9"`. Bad keys: `""`, `"a/b"`, `"a b"`, `"../x"`, `"é"`, `"a:b"`, `"a\n"`, `None`, `5`.
- `paid_gate` = the session `Gate` fixture from the repo-root conftest (paid_gate B23). Call `paid_gate.reset_counter()` before any case that checks `count()`. In cases below, `GATE` means this fixture.

## Cases

### request_hash
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-1 | B21 | `request_hash({"a": 1})` | equals `hashlib.sha256(b'{"a":1}').hexdigest()` (64 lowercase hex chars) | F2.26 |
| BAK-2 | B21 | `request_hash({"b": 2, "a": 1})` vs `request_hash({"a": 1, "b": 2})` | equal strings | F2.26 |
| BAK-3 | B21 | `request_hash({"user": "你好é"})` | equals sha256 of utf-8 bytes of `{"user":"你好é"}` (ensure_ascii False, not `\uXXXX` escapes) | F2.26 |
| BAK-4 | B21 | nested `{"x": {"b": [1, 2], "a": None}}` | equals sha256 of `{"x":{"a":null,"b":[1,2]}}` (sorted keys at depth, no spaces) | F2.26 |
| BAK-5 | B21 | `request_hash(REQ_A)` vs `request_hash(REQ_B)` | different | F2.26 |
| BAK-6 | B21 | list order: `{"k": [1, 2]}` vs `{"k": [2, 1]}` | different (only dict key order is normalised) | F2.26 |
| BAK-7 | B1 | `request_hash({"x": object()})` | raises an exception (`TypeError`, `ValueError` or `BackendError`); contract only fixes the `complete` path (BAK-63) | F2.26 |
| BAK-8 | B21 | `request_hash({})` | equals sha256 of `b"{}"` | F2.26 |

### FileBackend: construction (B4, B11)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-9 | B11 | `FileBackend(D)` where D missing | no error; `D.is_dir()` is True afterwards | F2.26 |
| BAK-10 | B11 | `FileBackend(D)` where D is an existing dir | no error; existing files in D untouched | F2.26 |
| BAK-11 | B11 | D is an existing regular file; `FileBackend(D)` | raises `BackendError` | F2.26 |
| BAK-12 | B11 | D = `tmp/"a"/"b"/"c"` (parents missing) | no error; directory exists | F2.26 |
| BAK-13 | B6 | new `FileBackend(D).pending()` | `[]` | F2.26 |
| BAK-14 | B4 | `paid_gate.reset_counter()`; one FileBackend pending call (`complete("tag_library", REQ_A)`, no answer) | `paid_gate.count() == 0` afterwards (no network) | F2.26 |

### FileBackend: answer hit (B5)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-15 | B5 | answer file `tag_library` with `H_A`, text `"{\"tags\": {}}"`; `complete("tag_library", REQ_A)` | returns exactly `'{"tags": {}}'` | F2.26 |
| BAK-16 | B5 | same, with `REQ_STAGE1` and its hash | returns the text (schema key allowed) | F2.26 |
| BAK-17 | B5 | answer text is unicode `"héllo 你好\n"` ; request `REQ_UNI` with its hash | returns exactly that string | F2.26 |
| BAK-18 | B5 | answer file exists and matches; `complete` called twice | same text both times; `pending() == []` | F2.26 |
| BAK-19 | B5 | request dict given with keys in other order than hashed one | still a hit (hash is order independent) | F2.26 |
| BAK-20 | B5 | answer text `"  padded text  "` (non-blank) | returned unchanged (no strip) | F2.26 |
| BAK-21 | B5 | two keys `k1`, `k2` with different answers and hashes | each call returns its own text | F2.26 |
| BAK-22 | B5 | answer hit with `write_requests=True` and no request file on disk | returns the text (no claim on whether a request file is written on a hit) | F2.26 |
| BAK-23 | B5 | answer hit with extra field `"note": "x"` in answer JSON | returns text (extra fields ignored) | F2.26 |

### FileBackend: pending (B6, B9, B27)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-24 | B6 | no answer file; `complete("tag_library", REQ_A)` | raises `AnswerPending`; `e.key == "tag_library"`; `e.request_path == D/"tag_library.request.json"` | F2.26 |
| BAK-25 | B6 | same call | `D/tag_library.request.json` exists; parsed JSON == `{"key": "tag_library", "request_hash": H_A, "request": REQ_A}` | F2.26 |
| BAK-26 | B6 | same call; read the file text | first-level key order is `key, request_hash, request`; indent is 2 (text starts `{\n  "key": "tag_library",`); UTF-8 | F2.26 |
| BAK-27 | B6 | pending call with `REQ_UNI` | request file read as UTF-8 and parsed: `request == REQ_UNI`, `request_hash == request_hash(REQ_UNI)` (no claim on `\uXXXX` escaping) | F2.26 |
| BAK-28 | B6 | pending twice for same key, same request | `pending() == ["tag_library"]` (once) | F2.26 |
| BAK-29 | B6 | pending for keys `a` then `b` | `pending() == ["a", "b"]` | F2.26 |
| BAK-30 | B6 | pending for `a`, then answer file for `a` written, `complete("a", ...)` returns text | returns text; `pending()` still lists `"a"` (it records keys that raised in this object) | F2.26 |
| BAK-31 | B6 | `write_requests=False`, no answer file | raises `AnswerPending`; no `*.request.json` in D; `pending() == [key]` | F2.26 |
| BAK-32 | B6 | REMOVED: contract does not say whether `pending()` returns a copy | none | none |
| BAK-33 | B9 | pending call, record `st_mtime_ns` of request file, same call again | file mtime unchanged (no rewrite) | F2.26 |
| BAK-34 | B9 | pending call; then pending call with different request for same key | request file now holds the new request and hash `H_B`; error is still `AnswerPending` | F2.26 |
| BAK-35 | B9 | after a pending call, list D | only `tag_library.request.json`; no `.tmp` or other leftovers | F2.26 |
| BAK-36 | B9 | request file for `tag_library` on disk holds `{"key": "tag_library", "request_hash": H_A, "request": REQ_A}` written with no indent; pending call `complete("tag_library", REQ_A)` | `AnswerPending`; file parses to the same content (no claim whether bytes were rewritten: "differs" is not defined as bytes or parsed value) | F2.26 |
| BAK-37 | B10 | on one FileBackend: pending call `a`, stale call `b` (test wrote `b.answer.json` with `H_A`, call with `REQ_B`), blank-file call `c` (test wrote empty `c.answer.json`) | the set of `*.answer.json` in D is exactly `{b, c}`; their bytes are unchanged | F2.26 |
| BAK-38 | B27 | answer file is empty (0 bytes) | raises `AnswerPending` (not BackendError); request file written; key in `pending()` | F2.26 |
| BAK-39 | B27 | answer file is `"   \n\t "` | raises `AnswerPending`; request file written | F2.26 |
| BAK-40 | B27 | empty answer file with `write_requests=False` | raises `AnswerPending`; no request file | F2.26 |
| BAK-41 | B27 | empty answer file; then `pending()` | contains key once | F2.26 |

### FileBackend: stale (B7)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-42 | B7 | answer with `H_A`; `complete(key, REQ_B)` | raises `StaleAnswer`; `e.key == key`; `e.answer_path == D/<key>.answer.json` | F2.26 |
| BAK-43 | B7 | same | request file rewritten: parsed `request == REQ_B`, `request_hash == H_B` | F2.26 |
| BAK-44 | B7 | same, `write_requests=False` | `StaleAnswer`; no request file created | F2.26 |
| BAK-45 | B7 | same | the old text is never returned (call raises; no return value) | F2.26 |
| BAK-46 | B7 | stale where an old request file exists with `REQ_A`; call with `REQ_B` | file replaced with `REQ_B` content | F2.26 |
| BAK-47 | B7 | stale call twice, same request | second call also raises `StaleAnswer`; request file mtime unchanged on the second call | F2.26 |
| BAK-48 | B7 | stale; answer file bytes after call | identical to before (never modified, B10) | F2.26 |
| BAK-49 | B7 | answer hash is uppercase `H_A.upper()`, request `REQ_A` | raises `StaleAnswer` (exact string compare) | F2.26 |
| BAK-50 | B7 | stale call; `pending()` | does not list the key (only AnswerPending adds) | F2.26 |

### FileBackend: bad answer (B8)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-51 | B8 | answer file text `not json` | raises `BackendError`; `isinstance(e, (AnswerPending, StaleAnswer))` is False | F2.26 |
| BAK-52 | B8 | answer JSON `{"text": "x"}` (no hash) | `BackendError`; not `AnswerPending`/`StaleAnswer` (isinstance) | F2.26 |
| BAK-53 | B8 | answer JSON `{"request_hash": H_A}` (no text), request `REQ_A` | `BackendError`; not `AnswerPending`/`StaleAnswer` | F2.26 |
| BAK-54 | B8 | answer JSON `{"request_hash": H_A, "text": 5}`, request `REQ_A` | `BackendError`; not `AnswerPending`/`StaleAnswer` | F2.26 |
| BAK-55 | B8 | answer JSON `{"request_hash": H_A, "text": null}`, request `REQ_A` | `BackendError`; not `AnswerPending`/`StaleAnswer` | F2.26 |
| BAK-56 | B8 | answer JSON `["a"]` (not an object) | `BackendError`; not `AnswerPending`/`StaleAnswer` | F2.26 |
| BAK-57 | B7/B8 | answer JSON `{"request_hash": 7, "text": "x"}`, request `REQ_A` | raises `BackendError` (plain or `StaleAnswer`: contract does not say which for a non-str hash); never returns `"x"` | F2.26 |
| BAK-58 | B8 | answer JSON `{"request_hash": H_A, "text": ""}` (valid JSON, empty text) | returns `""` (file is not blank; contract only rejects non-str text) | F2.26 |
| BAK-59 | B8 | answer file raw text `{"request_hash": "zz", ` (truncated JSON) | `BackendError`; not `AnswerPending`/`StaleAnswer` | F2.26 |

### Key and request validation (B1)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-60 | B1 | `FileBackend.complete(k, REQ_A)` for each bad key in fixtures | raises `BackendError` (not AnswerPending); no file created in D | F2.26 |
| BAK-61 | B1 | `FakeBackend({"a": "x"}).complete(k, REQ_A)` for each bad key | raises `BackendError` | F2.26 |
| BAK-62 | B1 | `CannedDraftBackend({"a": "x"}).complete("", REQ_A)` | raises `BackendError` | F2.26 |
| BAK-63 | B1 | `FileBackend.complete("k", {"x": object()})` | raises `BackendError`; no request file | F2.26 |
| BAK-64 | B1 | valid keys `"tag_library"`, `"stage1_c0.1-a_b"`, `"A9"` on FileBackend with matching answer | each returns its text | F2.26 |
| BAK-65 | B1 | `FileBackend.complete("../escape", REQ_A)` | `BackendError`; nothing written outside D | F2.26 |
| BAK-66 | B1 | `FakeBackend({"k": "x"}).complete("k", {"x": object()})` | raises `BackendError` | F2.26 |
| BAK-67 | B1 | `FileBackend.complete("k", REQ_STAGE1)` with matching answer | return type is `str` | F2.26 |
| BAK-68 | B2 | `FileBackend.complete("tag_library", REQ_A)`, `complete("stage1_c1", REQ_A)`, `complete("q_ab12", REQ_A)` with answers | all work the same; backend takes any valid key (it does not know the caller) | F2.24 |

### FakeBackend (B12-B15)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-69 | B12 | `FakeBackend({"k": "yes"})`; call `k` three times | `"yes"` each time | F2.27 |
| BAK-70 | B12 | `FakeBackend({"k": ["a", "b"]})`; call 2 times | `"a"` then `"b"` | F2.27 |
| BAK-71 | B12 | same; third call | raises `BackendError` with `"exhausted"` in `str(e)` | F2.27 |
| BAK-72 | B12 | same; fourth call | still raises `BackendError` exhausted | F2.27 |
| BAK-73 | B12 | `FakeBackend({"k": lambda r: r["user"] + "!"})`; call with `REQ_A` | `"U!"` | F2.27 |
| BAK-74 | B12 | callable answer called twice with different requests | each result uses its own request | F2.27 |
| BAK-75 | B12 | two keys with sequences `["a1","a2"]`, `["b1"]`; interleave `a,b,a` | `a1, b1, a2` (position per key) | F2.27 |
| BAK-76 | B12 | sequence given as a tuple `("x", "y")` | `"x"` then `"y"` | F2.27 |
| BAK-77 | B12 | empty sequence `[]` for key; call | raises `BackendError` exhausted | F2.27 |
| BAK-78 | B12 | answer `""` (empty str) | returns `""` (a str is a str, not a sequence of chars) | F2.27 |
| BAK-79 | B12 | answer a `str` of length 3 `"abc"` | returns `"abc"` each call (str not iterated) | F2.27 |
| BAK-80 | B13 | `FakeBackend({})`; call `"zz"` | raises `BackendError`; message contains `no fake answer for zz` | F2.27 |
| BAK-81 | B13 | `FakeBackend({}, default="D")`; call `"zz"` twice | `"D"` both times | F2.27 |
| BAK-82 | B13 | `FakeBackend({}, default=lambda r: "got " + r["user"])`; call with `REQ_A` | `"got U"` (callable default gets the request) | F2.27 |
| BAK-83 | B13 | `FakeBackend({"k": "set"}, default="D")`; call `k` | `"set"` (set answer wins over default) | F2.27 |
| BAK-84 | B13 | `FakeBackend({"k": ["a"]}, default="D")`; second call to `k` | raises `BackendError` exhausted (default does not rescue an exhausted sequence) | F2.27 |
| BAK-85 | B13 | `FakeBackend({}, policy="allow")` | raises `TypeError` (no `policy=` keyword) | F2.27 |
| BAK-86 | B13 | `FakeBackend({}, default="")` ; call unknown key | returns `""` (default `""` is not None) | F2.27 |
| BAK-87 | B14 | `FakeBackend({"a": "x"})`; call `a` with `REQ_A` | `calls == [("a", REQ_A)]` | F2.27 |
| BAK-88 | B14 | calls `a`, `b` (default set), `a` | `calls` has 3 entries in call order, with their requests | F2.27 |
| BAK-89 | B14 | `FakeBackend({})`; `complete("zz", REQ_A)` raises | `calls == [("zz", REQ_A)]` | F2.27 |
| BAK-90 | B14 | exhausted sequence call that raises | the failing call is also recorded | F2.27 |
| BAK-91 | B14 | `FakeBackend({"a": "x"})`; `complete("", REQ_A)` raises `BackendError` | `calls == [("", REQ_A)]` (B14: every call, including failing ones) | F2.27 |
| BAK-92 | B14 | fresh `FakeBackend(...)` | `calls == []` | F2.27 |
| BAK-93 | B15 | FakeBackend run with `GATE.reset_counter()`; cwd is an empty `tmp` | `GATE.count() == 0`; `tmp` has no new files | F2.27 |
| BAK-94 | B12 | callable answer raises `ValueError("boom")`; call `k` with `REQ_A` | the call raises (`ValueError` or `BackendError`: wrapping is not fixed); `calls == [("k", REQ_A)]` | F2.27 |
| BAK-95 | B12 | REMOVED: contract does not say whether `answers` is copied at construction | none | none |

### CannedDraftBackend (B16, B17)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-96 | B16 | `CannedDraftBackend({"stage1_c1": "DRAFT"})`; call 3 times | `"DRAFT"` each time | G8.1 |
| BAK-97 | B16 | `{"k": ["a", "b"]}`; two calls then a third | `"a"`, `"b"`, then `BackendError` | G8.1 |
| BAK-98 | B16 | unknown key `"nope"` | raises `BackendError` | G8.1 |
| BAK-99 | B16 | `CannedDraftBackend({})` has no default: call any key | `BackendError`; `CannedDraftBackend({}, default="x")` raises `TypeError` | G8.1 |
| BAK-100 | B16 | two keys with sequences, interleaved | independent positions | G8.1 |
| BAK-101 | B16 | request content ignored: same key, different requests | same answer sequence | G8.1 |
| BAK-102 | B16 | empty sequence | `BackendError` on first call | G8.1 |
| BAK-103 | B17 | construct and call with `cwd` = empty tmp dir; with `GATE.reset_counter()` | no files created or read (cwd stays empty); `GATE.count() == 0` | G8.1 |
| BAK-104 | B16 | REMOVED: callable drafts are not in the contract | none | none |
| BAK-105 | B17 | object has no public attribute `calls` | `hasattr(b, "calls")` is False | G8.1 |

### RealBackend (B18, B19, B25)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-106 | B18 | `RealBackend()` | constructs without error | F2.26 |
| BAK-107 | B18 | `RealBackend("a", 1, model="m", api_key="k", budget=5, approved=True)` | constructs without error | F2.26 |
| BAK-108 | B18 | `GATE.reset_counter()`; `RealBackend().complete("k", REQ_A)` | raises `PaidCallRefused` | F2.26 |
| BAK-109 | B18 | same | `GATE.count() == 1` and `GATE.refused()[-1].path == "other"` and detail/message `"RealBackend"` (`str(e) == "RealBackend"`) | F2.26 |
| BAK-110 | B18 | two `complete` calls | both raise; `GATE.count() == 2` | F2.26 |
| BAK-111 | B18 | RealBackend with any constructor args, `complete` | still `PaidCallRefused` (args ignored, no approval path) | F2.26 |
| BAK-112 | B18 | REMOVED: order of bad-key check vs refusal in `RealBackend.complete` is not fixed; both raise | none | none |
| BAK-113 | B18 | `PaidCallRefused` is not a `BackendError` | `issubclass(PaidCallRefused, BackendError)` is False; `except BackendError` does not catch it | F2.26 |
| BAK-114 | B19 | `RealBackend` public attributes | no name among `approve`, `budget`, `check_real_mode`, `make_client`, `make_backend` on module `v5.backends` (`hasattr` False for each) | F2.26 |
| BAK-115 | B18 | RealBackend complete with network audit hook active (gate installed) | the only refusal recorded is `"other"` (no `socket` path); no socket opened | F2.26 |

### Class shape (B22, B23, B3, B25)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| BAK-116 | B23 | `issubclass(AnswerPending, BackendError)` and `issubclass(StaleAnswer, BackendError)` | both True | F2.26 |
| BAK-117 | B23 | FileBackend pending call inside `try/except BackendError` | catches the `AnswerPending` | F2.26 |
| BAK-118 | B23 | `except AnswerPending` placed first, stale call | stale not caught by it; `StaleAnswer` goes to the `except BackendError` branch | F2.26 |
| BAK-119 | B22 | `AnswerPending` and `StaleAnswer` are distinct and neither subclasses the other | both checks False | F2.26 |
| BAK-120 | B3 | each adapter has a `complete(key, request)` method returning `str` (FileBackend with answer, FakeBackend, CannedDraftBackend) | `isinstance(result, str)` for each | F2.26 |
| BAK-121 | B3 | a `FakeBackend` instance used where `Backend` is expected: call via `complete` positional `(key, request)` and keyword `(key=..., request=...)` | both work | F2.26 |
| BAK-122 | B25 | parse `predicate_correctness/v5/backends.py` with `ast`; collect every `Import`/`ImportFrom` module name | none equals or starts with `openai`, `anthropic`, `litellm`, `azure`, `vendor` (first dotted part). Not a subprocess: the gate refuses `subprocess.Popen` | F2.26 |
| BAK-123 | B24 | FakeBackend with a callable answer that counts its calls; one `complete` | callable called exactly once (no retry) | F2.26 |
| BAK-124 | B24 | FileBackend call to a missing answer, measure time | returns (raises) at once, under 1 s (no wait or poll) | F2.26 |
| BAK-125 | B26 | full small flow: FileBackend with 3 keys (hit, pending, stale) after `GATE.reset_counter()` | `GATE.count() == 0` | F2.26 |
| BAK-126 | B5/B7 | answer `k` with `H_A`; `complete("k", REQ_B)` raises `StaleAnswer`; test rewrites the answer with `H_B`, text `"new"`; `complete("k", REQ_B)` | returns `"new"` | F2.26 |
| BAK-127 | B27/B5 | empty `k.answer.json`; call raises `AnswerPending`; test writes a valid answer with `H_A`, text `"t"`; `complete("k", REQ_A)` | returns `"t"`; `pending() == ["k"]` (it lists keys that raised, B6) | F2.26 |

## Trace
- F2.24 -> BAK-68 (B2: backend sees only key and request, any valid key works)
- F2.26 -> BAK-1..67, BAK-106..127 (removed: 32, 112) (B1, B3-B11, B18-B27 behaviors)
- F2.27 -> BAK-69..94 (removed: 95) (B12-B15)
- G8.1 (context, B16/B17) -> BAK-96..105 (removed: 104)
- F2.24 (B2 "three places only"; B3 "no module outside backends builds a client") -> none for the second half: a cross-module rule, tested in paid_gate/build, not here

## Questions
Designer questions 1-9 are settled in the review below. Open:
- Q: For `FakeBackend` and `CannedDraftBackend`, is a non-Mapping but JSON-serialisable request (a list) a bad request under B1? Not tested. Changes nothing the guard blocks or allows, no cost, no run shape. (blocks: none)

## Review (Opus)
Counts: fixed 20 (plus the gate fixture line), added 2 (BAK-126, 127), removed 4 (BAK-32, 95, 104, 112). 123 live cases.
Designer doubts settled:
- BAK-109 kept. backends B18 fixes `paid_gate.refuse("RealBackend")`; paid_gate B17 fixes `Refusal(path="other", detail=what)` and `PaidCallRefused(what)`. So `count()==1`, `path=="other"`, `detail=="RealBackend"`, `str(e)=="RealBackend"` are all fixed.
- BAK-112 removed. B1 (bad key raises `BackendError`) and B18 ("always" refuses) do not fix an order. No case may pin it.
- BAK-30 kept. Interface says `pending()` lists "keys that raised AnswerPending in this object". A later hit does not undo that.
- BAK-58 kept. B27 is about a blank file, not blank `text`. B8 rejects only a non-str `text`. So `""` is returned.
- BAK-32 removed: copy of `pending()` not fixed. BAK-95 removed: copy of `answers` not fixed.
- BAK-91 fixed: B14 says every call is recorded, including failing ones. So a bad-key call is recorded.
- BAK-36 loosened: "differs" is not defined as bytes or parsed value. BAK-79 kept: B12 says a str is returned every time.
Other changes:
- Fixture: use the conftest session fixture `paid_gate` (paid_gate B23), not a fresh `install()`.
- BAK-7: `request_hash` on bad input may raise any of TypeError/ValueError/BackendError (B1 covers only `complete`).
- BAK-14: made one exact call (was "any call").
- BAK-22: dropped "no request file on a hit" (not fixed by B5/B9).
- BAK-27: dropped the "no `\uXXXX` in raw text" claim (contract says UTF-8, not `ensure_ascii=False` for the file).
- BAK-37: made the call sequence exact.
- BAK-51..56, 59: isinstance checks, not `type(e) is BackendError` (a subclass of BackendError is allowed).
- BAK-57: non-str hash may be `StaleAnswer` or plain `BackendError` (B8 lists only non-str `text`).
- BAK-59: exact input; dropped the "no request file" claim (not fixed for B8).
- BAK-73: `upper()` of "U" was not discriminating; now `+ "!"`.
- BAK-89: exact request.
- BAK-94: wrapping of a callable's exception is not fixed; either `ValueError` or `BackendError`.
- BAK-104: marked REMOVED (was a non-case).
- BAK-122: subprocess replaced by an `ast` import scan. The gate refuses `subprocess.Popen` (paid_gate B22), so the old case could not pass.
- BAK-123: dropped the vague FileBackend half.
- BAK-126 added: stale then fixed answer gives a hit (B5/B7). BAK-127 added: blank file then real answer gives a hit, key stays in `pending()`.
Open contract gaps (no amendment needed): order of checks in `RealBackend.complete`; copy semantics of `pending()` and `answers`; byte vs parsed meaning of "differs" in B9.
