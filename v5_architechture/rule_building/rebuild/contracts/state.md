# state
Gives the guard the database as it stands at one check, plus the objects shown, the earlier executed calls, today and a label.
Online it reads the live env DB. Offline it replays executed calls on the start data. With no env package it holds an empty DB. Files under `predicate_correctness/v5/`: `state.py`.

## Interface
```python
DbLabel = Literal["live", "rebuilt", "empty_db"]

class StateError(Exception): ...            # replay raised, or bad live_env
class StateUnknown(Exception): ...          # a read that cannot be answered -> caller takes the blocking value

def source_for(inputs: DomainInputs, o: O, *, live_env: LiveEnv | None = None) -> StateSource:
    """Pick the DB source: live_env given -> live; inputs has env package -> rebuilt; else empty_db."""

class StateSource:
    label: DbLabel
    def at(self, conv: Conversation, i: int) -> DbView:
        """DB view for the check of step i of conv."""

class DbView:
    label: DbLabel
    today: datetime | None
    def db_get(self, kind: str, oid: str | int) -> dict | None:
        """Record of O type `kind` with that id, or None. Deep copy."""
    def db_all(self, kind: str) -> list[dict]:
        """All records of O type `kind`. Deep copies."""
    def shown_get(self, kind: str, oid: str | int) -> dict | None:
        """Latest version of the record shown in an earlier tool output, or None."""
    def shown_all(self, kind: str) -> list[dict]:
        """All latest shown records of `kind`, in first-shown order."""
    def events(self, tool: str | None = None, ok: bool | None = None) -> list[dict]:
        """Earlier executed calls, oldest first, filtered by O action name and success."""

class LiveEnv(Protocol):                    # shape only; bound by replay.bind_live
    data: dict                              # the env's own DB tables, read at each read
```

## Behavior
| id | rule |
|---|---|
| B1 | `source_for(inputs, o, live_env=env)` with `env` not None gives a source with label `live`. It never replays. (F6.93, F2.22, F9.6) |
| B2 | `source_for` with `live_env=None` and `inputs.has_env` true gives label `rebuilt`. (F6.94) |
| B3 | `source_for` with `live_env=None` and `inputs.has_env` false gives label `empty_db`. (F6.95) |
| B4 | Only a missing env folder gives `empty_db`. `state` never decides "missing". It trusts `inputs.has_env` from `envload`. Any other load error is an `EnvLoadError` raised by `envload` and is not caught here. (F6.96–F6.98, F7.44) |
| B5 | A `live` view reads `live_env.data` at each `db_get`/`db_all` call, not at `at()` time. So a read sees the DB at the moment of the check. (F6.5, F2.22, F9.6) |
| B6 | A `live` view returns deep copies. It never writes to `live_env.data`. (G6.18) |
| B7 | A `rebuilt` view holds the start tables from `inputs.fresh_db()` with every executed call before step `i` replayed. (F6.94, G6.17) |
| B8 | Replay order is conversation order. Only calls with `ok` true are replayed. A failed call did not change the DB when it ran. (F6.94, F6.31 spirit, G6.16) |
| B9 | Replay runs each call by its real tool name through `inputs.invoke(db, real_name, args)`: the env's own tool code. Blocked calls never ran and are not in `executed_before`. (F6.94, G6.16) |
| B10 | The replayed output is not compared with the saved output. A replayed call that returns error text is kept as is. (G6.17; v4 strict mode dropped) |
| B11 | If `invoke` raises, `at()` raises `StateError` naming the step and the call. The caller stops that conversation with an error row. Nothing is guessed. (G6.17, F6.98 spirit) |
| B12 | Replay is cached per conversation and extended in place. `at(conv, i)` with more executed calls than the cache replays only the new calls. (G6.17) |
| B13 | If `i` needs fewer calls than the cache holds, or the cached call prefix differs from `conv`'s, the cache is dropped and replay restarts from the start data. (G6.17) |
| B14 | A view is valid until the next `at()` on the same conversation. A read on an older view raises `StateError("stale view")`. This keeps a view equal to the DB at its own check. (F6.5) |
| B15 | An `empty_db` view: `db_get` and `db_all` always raise `StateUnknown`. This covers absence tests: `db(...) is None` and `exists(...)` also take the blocking value. (F6.99, X.4, G6.30) |
| B16 | On `empty_db`, `shown_get`, `shown_all`, `events` and `today` still work. The guard holds only the objects shown in the messages. (F6.95) |
| B17 | `db_get(kind, oid)` with `kind` not an O type name raises `StateUnknown`. A missing record in a known type returns None on `live` and `rebuilt`. (F6.17) |
| B18 | A top-level type reads its table `original or name` from the DB. A table that is a dict yields its values. A table that is a list yields its items. Id match is `str(record[id_field]) == str(oid)`. (F3.12, F3.17, F3.21) |
| B19 | A nested type (`nested_in` set) is read by walking each parent record along the field path, expanding `[]` over map values or list items, and collecting the dict entries. Same id match as B18. First match wins. (F3.14, F3.15) |
| B20 | `shown_*`: for every executed call before step `i` in order, parse its output text as JSON. Every dict found (any depth) whose top-level keys include the id field of exactly one O type, and are all fields of that type, is a shown record of that type. Later versions replace earlier ones by `(kind, id)`. Output that is not JSON or not text gives nothing. (F6.4, C6.5) `[pending: rule not in spec, see doubt]` |
| B21 | `shown_get` with unknown kind raises `StateUnknown`. `shown_get` of a record never shown returns None. (F4.72) |
| B22 | `events(tool, ok)` returns one dict per executed call before step `i`, oldest first, including failed calls. Keys: `tool` (O action name; the real name if no O tool has it), `real`, `args`, `ok`, `step`. (F4.73, F6.23) |
| B23 | `events(tool=X)`: X is an O action name. It matches the `tool` key. `ok=True/False` keeps matching `ok`; None keeps all. (G4.12, F4.153) |
| B24 | `events` returns copies. Editing a returned dict does not change the view. (F6.18 spirit) |
| B25 | `today` is `inputs.today` unchanged: a datetime, or None when the domain has none. It is the same at every check. (F4.68, F6.4) |
| B26 | `ok` of an event comes from `conversation` (the "done" test, F6.33). `state` does not re-test the output text. (F6.33) |
| B27 | `at()` on an index with no executed calls gives the start data (`rebuilt`), the live data (`live`), or the empty DB. (F6.94) |

## Files
`state` reads and writes no file itself.
| source | what it reads | via |
|---|---|---|
| env start data | `inputs.fresh_db()`: dict of tables, a deep copy of the env's start data, new at each call | `envload` |
| env tool code | `inputs.invoke(db, real_name, args) -> str` mutates `db` | `envload` |
| env flag | `inputs.has_env: bool`, `inputs.today: datetime \| None` | `envload` |
| live data | `live_env.data` | `replay.bind_live` |

Event dict example:
```json
{"tool": "update_reservation_flights", "real": "update_reservation_flights",
 "args": {"reservation_id": "FQ8APE", "cabin": "economy"}, "ok": true, "step": 7}
```
Log label: the view's `label` goes to `checks.jsonl` as `db` (G6.28, owned by `guard`).

## Errors and exit codes
| class | raised when | caller effect |
|---|---|---|
| `StateUnknown` | read on `empty_db`; unknown kind (B15, B17, B21) | `fact_eval` takes the blocking value (F6.17) |
| `StateError` | replayed call raised; stale view; live_env without `data` (B11, B14) | `replay`/`guard` stop that conversation with an error row |
| `EnvLoadError` | not raised here; comes from `envload` | stops the run (F6.98) |
No exit codes. The driver maps errors.

## Not in scope
- Finding the env folder, loading tables and tool code, no `tau_bench` import: `envload`.
- The "done" test and parsing messages into calls: `conversation`.
- Evaluating `db()`/`shown()`/`events()` calls in expressions, blocking values: `formula`, `fact_eval`.
- Binding the live env around an episode: `replay` (`bind_live`). The live path is not tested against a real env (F6.100).
- Helper deep copies (F6.18): `helpers`.
- Writing the log line: `guard`.

## Seam requests
1. `source_for` needs `o` (types, id fields, `original`, `nested_in`). Map row 16 shows `source_for(inputs, *, live_env=None)`. Request: `source_for(inputs, o, *, live_env=None)`. Owner: lead / `guard`, `replay` callers.
2. `envload.DomainInputs` must expose `has_env: bool`, `today: datetime | None`, `fresh_db() -> dict`, `invoke(db, real_name, args) -> str`. Owner: `envload`.
3. `conversation`: `executed_before(i)` items need `tool` (real name), `args`, `ok`, `output`, `pos` (index in the message list). Owner: `conversation`.
4. `formula`/`fact_eval`: any exception from a lookup, `StateUnknown` included, maps to the blocking value. Owner: `formula`.

Doubts: (a) B20 shown extraction is not defined by the spec; the rule is mine. (b) Nested-type walk (B19) is generic and unchecked against real tables.

covers: F6.5, F6.93, F6.94, F6.95, F6.99, F6.100 (B-line: F6.100 stated in Not in scope, context only: no test against a real env), F7.44, F9.6, F2.22
