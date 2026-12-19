# state
Gives the guard the database as it stands at one check, plus the objects shown, the earlier executed calls, today and a label.
Online it reads the live env DB. Offline it replays executed calls on the start data. With no env package it holds an empty DB. Files under `predicate_correctness/v5/`: `state.py`.

## Interface
```python
DbLabel = Literal["live", "rebuilt", "empty_db"]

class StateError(Exception): ...            # replay raised, or bad live_env

def source_for(inputs: DomainInputs, o: O, *, live_env: LiveEnv | None = None) -> StateSource:
    """Pick the DB source: live_env given -> live; inputs has env package -> rebuilt; else empty_db."""

class StateSource:
    label: DbLabel
    def at(self, conv: Conversation, step: Step) -> DbView:   # [B-X1]
        """DB view for the check of `step` of conv. Replays calls before `step` by (index, pos)."""

class DbView:
    label: DbLabel
    today: datetime | None
    def db(self, kind: str, oid: str | int) -> dict | None:   # [S49]
        """Record of O type `kind` with that id, or None. Deep copy."""
    def db_all(self, kind: str) -> list[dict]:
        """All records of O type `kind`. Deep copies."""
    def shown(self, kind: str, oid: str | int) -> dict | None:
        """Latest version of the record shown in an earlier tool output, or None."""   # [S49]
    def shown_all(self, kind: str) -> list[dict]:
        """All latest shown records of `kind`, in first-shown order."""
    def events(self, tool: str | None = None, ok: bool | None = None) -> list[dict]:
        """Earlier executed calls, oldest first, filtered by O action name and success."""

# [S24, S49] DbView implements formula.Reader exactly: db, db_all, shown, shown_all, events (+ label, today).
# A read that cannot be answered raises formula.ReadUnknown. A missing row is not an error: None.

class LiveEnv(Protocol):                    # shape only; bound by replay.bind_live
    data: dict                              # the env's own DB tables, read at each read
```

## Behavior
| id | rule |
|---|---|
| B1 | `source_for(inputs, o, live_env=env)` with `env` not None gives a source with label `live`. It never replays. (F6.93, F2.22, F9.6) |
| B2 | `source_for` with `live_env=None` and `inputs.has_package` true gives label `rebuilt`. (F6.94) [S7] |
| B3 | `source_for` with `live_env=None` and `inputs.has_package` false gives label `empty_db`. (F6.95) [S7, S50] |
| B4 | Only a missing env folder gives `empty_db`. `state` never decides "missing". It trusts `inputs.has_package` from `envload`. [S7] Any other load error is an `EnvLoadError` raised by `envload` and is not caught here. (F6.96–F6.98, F7.44) |
| B5 | A `live` view reads `live_env.data` at each `db`/`db_all` call [S49], not at `at()` time. So a read sees the DB at the moment of the check. (F6.5, F2.22, F9.6) |
| B5a | Per-call check, live. [Q4 = C, AR-C2-R5] The guard checks each call right before that call runs. For call k of one agent message, that check runs after calls 1..k-1 of the same message have run, so B5 reads see their effect in `live_env.data`. `state` has no effect model: it never applies a pending or not-yet-run call to any data. Earlier calls of the same message that have an output count for `shown_*` and `events` like any executed call (B7 order: `(index, pos)`). A call after a blocked call or after `done` is not run (D1, D4), so it never reaches `state`; `executed` holds only calls that ran (D5, guard B24d). |
| B6 | A `live` view returns deep copies. It never writes to `live_env.data`. (G6.18) |
| B7 | A `rebuilt` view holds the start tables from `inputs.fresh_db()` with every executed call before `step` replayed, ordered by `(index, pos)`, including same-message calls with lower `pos` that have an output. `[B-X1]` (F6.94, G6.17) |
| B8 | Replay order is conversation order. Only calls with `done` true are replayed. `[B-X39]` A failed call did not change the DB when it ran. (F6.94, F6.31 spirit, G6.16) |
| B9 | Replay runs each call by its real tool name through `inputs.run_tool(db, real_name, args)`: the env's own tool code. [S7] Blocked calls never ran and are not in `executed_before`. (F6.94, G6.16) |
| B10 | The replayed output is not compared with the saved output. A replayed call that returns error text is kept as is. (G6.17; v4 strict mode dropped) |
| B11 | If `run_tool` raises, `at()` raises `StateError` [S7, S50] naming the step and the call. The caller stops that conversation with an error row. Nothing is guessed. (G6.17, F6.98 spirit) |
| B12 | One cache per `StateSource`. Reuse applies to the next `at()` on this source when the executed prefix matches by `(name, args)`. `[B-X42]` Replay is cached per conversation and extended in place. `at(conv, step)` with more executed calls than the cache replays only the new calls. (G6.17) |
| B13 | If `i` needs fewer calls than the cache holds, or the cached call prefix differs from `conv`'s, the cache is dropped and replay restarts from the start data. (G6.17) |
| B14 | A view is valid until the next `at()` on the same conversation. A read on an older view raises `StateError("stale view")`. This keeps a view equal to the DB at its own check. (F6.5) |
| B15 | An `empty_db` view: `db` and `db_all` always raise `formula.ReadUnknown`. This covers absence tests: `db(...) is None` and `exists(...)` also take the blocking value. (F6.99, X.4, G6.30) [S24, S49] |
| B16 | On `empty_db`, `shown`, `shown_all`, `events` and `today` still work. The guard holds only the objects shown in the messages. (F6.95) |
| B17 | `db(kind, oid)` with `kind` not an O type name raises `formula.ReadUnknown`. [S24, S49] A missing record in a known type returns None on `live` and `rebuilt`. (F6.17) |
| B18 | A top-level type reads its table `original or name` from the DB. A table that is a dict yields its values. A table that is a list yields its items. Id match is `str(record[id_field]) == str(oid)`. (F3.12, F3.17, F3.21) |
| B19 | A nested type (`nested_in` set) is read by walking each parent record along the field path, expanding `[]` over map values or list items, and collecting the dict entries. Same id match as B18. First match wins. (F3.14, F3.15) |
| B20 | `shown_*`: for every executed call before `step` in order, parse its output text as JSON. Every dict found (any depth) whose top-level keys include the id field of exactly one O type, and are all fields of that type, is a shown record of that type. Later versions replace earlier ones by `(kind, id)`. Output that is not JSON or not text gives nothing. (F6.4, C6.5) `[lead]` An output dict that matches 0 types or 2+ types is logged. `[B-X49]` Each row is served with the record key as `<type>_id` when stage0 added that field. `[L8]` |
| B20a | Shown records of a type whose id field stage0 added (stage0 B20; the tool output never holds that field). [AR-C2-R3] An output dict that already matches a type by B20 is not looked at here. Two forms count, and nothing else. (1) Keyed map, any depth: a dict whose values are dicts; each value whose top-level keys are all fields of exactly one O type T, with T's `id_field` not among them, is a shown record of T with `id_field` = the map key (as text). (2) Bare record, top level only: the whole output dict, when its keys are all fields of exactly one O type T without T's `id_field`, and the call has exactly one non-list arg whose `refers_to` is T, with a text or int value. It is a shown record of T with `id_field` = that arg value (as text). A bare record with 0 or 2+ such args, or a dict that fits 2+ types, is not a shown record and is logged (B-X49). The id field is added to the served copy only. Later versions replace earlier ones by `(kind, id)` as in B20. |
| B21 | `shown` with unknown kind raises `formula.ReadUnknown`. `shown` of a record never shown returns None. (F4.72) |
| B22 | `events(tool, ok)` returns one dict per executed call before `step`, oldest first, including failed calls. Event `args` maps O arg paths to values, built the same way as `Pending.args` (guard B31). `[B-X41]` Keys: `tool` (O action name; the real name if no O tool has it), `real`, `args`, `ok`, `output`. Built from conversation `Call.name` (real), `.args`, `.done` (ok), `.output`; `Call.index` orders them and is not a key. (F4.73, F6.23) [S45, S49] |
| B23 | `events(tool=X)`: X is an O action name. It matches the `tool` key. `ok=True/False` keeps matching `ok`; None keeps all. (G4.12, F4.153) |
| B24 | `events` returns copies. Editing a returned dict does not change the view. (F6.18 spirit) |
| B25 | `today` is parsed by `state` from `inputs.policy_text`: the first line matching `The current time is YYYY-MM-DD HH:MM:SS` gives a naive `datetime`; the time-zone word is ignored; no match gives None. It is the same at every check. (F4.68, F6.4) [S8] |
| B26 | `ok` of an event is `Call.done` from `conversation` (the "done" test, F6.33). `state` does not re-test the output text. (F6.33) |
| B27 | `at()` on an index with no executed calls gives the start data (`rebuilt`), the live data (`live`), or the empty DB. (F6.94) |

## Files
`state` reads and writes no file itself.
| source | what it reads | via |
|---|---|---|
| env start data | `inputs.fresh_db()`: dict of tables, a deep copy of the env's start data, new at each call | `envload` |
| env tool code | `inputs.run_tool(db, real_name, args) -> str` mutates `db` | `envload` | [S7]
| env flag, policy text | `inputs.has_package: bool`, `inputs.policy_text: str` (today is parsed from it, B25) | `envload` | [S7, S8]
| live data | `live_env.data` | `replay.bind_live` |

Event dict example:
```json
{"tool": "update_reservation_flights", "real": "update_reservation_flights",
 "args": {"reservation_id": "FQ8APE", "cabin": "economy"}, "ok": true, "output": "..."}
```
Log label: the view's `label` goes to `checks.jsonl` as `db` (G6.28, owned by `guard`).

## Errors and exit codes
| class | raised when | caller effect |
|---|---|---|
| `formula.ReadUnknown` | read on `empty_db`; unknown kind (B15, B17, B21) | `formula` takes the blocking value (F6.17) [S24] |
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

## Seam requests: settled by S7, S8, S24, S45, S48
None open.

Doubts: (a) B20 is a lead rule, not in the spec. (b) Nested-type walk (B19) is generic and unchecked against real tables.

covers: F6.5, F6.93, F6.94, F6.95, F6.99; context only: F6.100 (documented limit, live-DB path not tested against a real env) `[B-X43]`, F7.44, F9.6, F2.22
