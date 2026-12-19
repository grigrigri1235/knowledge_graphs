# fact_eval cases (prefix FE)

Contract: `RB/contracts/fact_eval.md`. Public interface only: `FactBook(compiled, o, helpers)`, `.evaluate(names, ctx)`, `.blocking_value(name)`, `Fault`, `FactResult`, `EvalContext`, `FactBookError`, `UnknownFact`.

## Fakes (shared by every slice; each test file builds its own copy)
Other groups' modules are skeletons, so every slice uses these fakes. Reviewer rulings are marked **[R]**.
- **fake compiled**: `types.SimpleNamespace(facts={"facts": {...}}, questions={"questions": {...}})`. Fact entries use the contract's keys (`blocking_value, combine, parts, rules, policy`); part keys `source, expr, question, if_nonexistent, about, log_event`. Question entries use the questions contract keys (`id, item, facts, question, second, quote_from, key_args, on_unclear, skip, skip_value, allow, text_sha256`).
- **[R] every `expr` must be valid Python** (the builder may scan it with stdlib `ast` for helper calls, see notes LEAD-2). Use forms like `args['x'] == 0`, `h(args['x'])`, `reservation__status == 'paid'`, `v5_broken('x')`.
- **fake o** **[R]**: a `SimpleNamespace` carrying both data and lookups, so the builder may use either: lists `types`, `subtypes`, `items`, `tools` built from the skeleton dataclasses in `v5.ontology` (`Type`, `Field`, `Subtype`, `Item`, `Tool`, `Arg`; constructing them is fine, only `O`'s methods are stubs), plus methods `item(name)`, `kind(name)`, `type(name)`, `subtype(name)`, `tool(name)`, `tool_by_real(real)`, `actions()` that read those lists. A `db_field` item has `kind="db_field"`, `extra={"type": t, "path": f}`; a `log_event` item `extra={"tool", "arg", "ok"}`; a code item `kind="code"`, `extra={"expr": ...}`.
- **scope** **[R]** (`seam: monkeypatch v5.formula.Scope.from_o`): `formula.Env` needs a `Scope`, and `Scope.from_o` is a G2 stub. Patch the classmethod on `v5.formula.check.Scope` (same class as `v5.formula.Scope`) to return a fixed `Scope(types=..., names=..., helpers=..., actions=...)`.
- **fake helpers**: object with `.names()`, `.has(name)` (True for every name except a per-test `missing` set), `.params(name)`, `.call(name, args)` (raises `v5.helpers.HelperError(msg, kind=...)` for scripted failures; records calls). `seam: fake object`.
- **fake formula** (`seam: monkeypatch v5.formula.evaluate, parse_condition, eval_condition`). Patch on the package `v5.formula`, on the submodules **[R] via `sys.modules["v5.formula.evaluate"]` and `sys.modules["v5.formula.condition"]`** (the string path `"v5.formula.evaluate.evaluate"` does not resolve, because `v5.formula.evaluate` is the function), and on `v5.fact_eval` with `raising=False`.
  - `evaluate(expr, env)` is table-driven: expr string -> a script. It records `(expr, env)`. A script may (a) return an `EvalResult(value, blocked, kind, detail)`, (b) read `env.names[n]`, `env.helpers[h](*a)` or `env.reader.db/db_all/shown/events(...)` and compute a value.
  - **[R] The fake mimics the real formula's "never raises"** (formula B23, B24, B49): `KeyError` from `env.names` → blocked `unbound_name`; `ReadUnknown` → blocked `read_unknown`; `HelperError` → blocked kind by formula B49 (`none_arg` → `helper_none_arg`, `non_plain` → `non_plain_result`, `non_finite` → `non_finite`, else `type_error`); any other `Exception` → blocked `internal`. `PaidCallRefused` is re-raised. Cases that test a raise from `evaluate` itself (FE-046, FE-047, FE-114) patch a raising fake instead.
  - `parse_condition`/`eval_condition`: a tiny real parser (OR, AND, NOT, parens, atoms; values may be callables, called lazily, left to right, short-circuit; NOT binds tighter than AND, AND tighter than OR). A bad text raises `v5.formula.FormulaSyntaxError` (a `ValueError`). The tree may be any object the fake `eval_condition` understands.
- **fake questions.ask** (`seam: monkeypatch v5.questions.ask`; also on `v5.fact_eval` with `raising=False`): records `(entry, pending, windows, backend, set_answer, cache)`; returns a `QResult` from a script (outcome yes/no/unclear_allow/unclear_block/error) or raises `AnswerPending` / `StaleAnswer` (from `v5.backends`) or `PaidCallRefused` (from `v5.paid_gate`). **[R]** When called with `set_answer` in `{"block", "allow"}` it returns `QResult(outcome=<set_answer>, branch="set_answer", answer=None, calls=(), quote=None, ...)` without touching the backend (questions B17); any other non-None `set_answer` raises `v5.questions.QuestionEntryError`.
- **[R] AnswerPending / StaleAnswer**: build as `e = AnswerPending("abc"); e.key = "abc"` (backends contract: `AnswerPending(key)`, attribute `.key`; the skeleton class has no `__init__`). fact_eval reads `.key`.
- **fake stage2.bind_sources** (`seam: monkeypatch v5.stage2.bind_sources`, also on `v5.fact_eval` with `raising=False`): returns a scripted list of `v5.stage2.Bind(via, arg, field)`; records `(o, action, type_name)`.
- **fake db** (`DbView` stand-in): `.db(kind, id)`, `.db_all`, `.shown`, `.shown_all`, `.events(tool=None, ok=None)`, `.label`, `.today`. **[R]** `label` is `"live"` (the `state.DbLabel` values are `live`, `rebuilt`, `empty_db`; there is no `"normal"`) or `"empty_db"`. An `empty_db` fake raises `v5.formula.ReadUnknown` from `db`/`db_all` (state B15), except in FE-112.
- **fake backend**: object with `.complete(key, request)` that records calls and fails the test if called.
- **ctx**: `EvalContext(db, pending=v5.window.Pending(action, args, reply_text), windows=callable|None, backend=fake|None, set_answers={}, cache=None)`.
- A "plain fact" fixture: `{"blocking_value": bv, "combine": "a", "parts": {"a": {"source": "database", "expr": E, "question": None, "if_nonexistent": bv, "about": None, "log_event": None}}, "rules": [], "policy": []}`.

## Slice A: construction, blocking_value, errors, plain facts

| id | input | expected | facts |
|---|---|---|---|
| FE-001 | Valid book of 3 plain facts (bv False, True, False); call `blocking_value` for each | returns `False`, `True`, `False` (bool type) | F5.21, B28 |
| FE-002 | `blocking_value("nope")` | raises `UnknownFact` | B28, F5.21 |
| FE-003 | `evaluate(["nope"], ctx)` | raises `UnknownFact` | B23, F1.5 |
| FE-004 | `evaluate(["good", "nope"], ctx)` | raises `UnknownFact` (a later unknown name is not swallowed) | B23 |
| FE-005 | `UnknownFact` is a `KeyError`; `FactBookError` is a `ValueError` | issubclass checks hold | Errors |
| FE-006 | Combine text `"a AND"` (does not parse; fake parser raises) | `FactBook(...)` raises `FactBookError` | B21 |
| FE-007 | Combine `"a OR zz"` where `zz` is not a part id | `FactBookError` | B21 |
| FE-008 | Parts `a`, `b`; combine `"a"` (b unused) | `FactBookError` | B21 |
| FE-009 | Question part with `question: "K9"`, not in `compiled.questions` | `FactBookError` | B21 |
| FE-010 | Question entry with `skip` set; fact has only part `a` (no `b`) | `FactBookError` | B21 |
| FE-011 | Skip question fact, `skip_value` true, combine `"a OR b"` (wrong; must be `b OR a`) | `FactBookError` | B21, B17 |
| FE-012 | Skip question fact, `skip_value` false, combine `"b AND a"` (wrong; must be `NOT b AND a`) | `FactBookError` | B21, B17 |
| FE-013 | Part `a` has `if_nonexistent: True`, fact `blocking_value: False` | `FactBookError` | B21, F5.26 |
| FE-014 | Same mismatch on skip part `b` only (a matches) | no error: `b` is exempt | B21 |
| FE-015 | Part expr `h(args['x'])`; fake `helpers.has("h")` False (every other name True) | `FactBookError` **[R]** | B21 |
| FE-016 | Question part is not the last atom: combine `"a AND b"` where `a` is question | `FactBookError` | B21, B-X13 |
| FE-017 | A valid book with question skip fact `NOT b AND a` | builds without error | B21, B17 |
| FE-018 | Plain fact, expr returns True (fake) | `FactResult(name, value=True, how="combine", fault=None, parts={"a": True}, question=None, allowed_unclear=False, pending=())` | B15, F5.24, G5.12 |
| FE-019 | Same, expr returns False | value False, how "combine", parts `{"a": False}` | B15 |
| FE-020 | Fact bv True, expr returns False | value False (the part value, not the bv), how "combine" | B15 |
| FE-021 | Value of every result is `bool` (type is exactly bool) for plain facts | `type(r.value) is bool` | B29, F6.17 |
| FE-022 | Part returns `1` | fault `not_bool`, part `"a"`, value = bv, how "blocking_value" | B12, F6.17 |
| FE-023 | Part returns `0` | fault `not_bool` | B12 |
| FE-024 | Part returns `None` (not blocked) | fault `not_bool` | B12 |
| FE-025 | Part returns the string `"True"` | fault `not_bool` | B12 |
| FE-026 | not_bool with bv True | value True, how "blocking_value" | B12, B1 |
| FE-027 | `evaluate` order: names `["c","a","b"]` | returned dict keys in order `c, a, b` | B22 |
| FE-028 | Names `["a","a"]` | one dict entry; formula called once for `a` | B22 |
| FE-029 | `evaluate([])` | `{}` | B22 |
| FE-030 | Two `evaluate` calls on the same book with different ctx | second result uses the second ctx (no cross-call cache) | B22 |
## Slice B: laziness, faults, twins, environment, helpers, empty_db

| id | input | expected | facts |
|---|---|---|---|
| FE-031 | Combine `"a OR b"`, `a` True | `b` never evaluated (fake log), `parts == {"a": True, "b": None}`, value True | B14, G6.3 |
| FE-032 | Combine `"a OR b"`, `a` False, `b` True | both evaluated in order a, b; value True | B14 |
| FE-033 | Combine `"a AND b"`, `a` False | `b` not evaluated, `parts["b"] is None`, value False | B14 |
| FE-034 | Combine `"a AND b"`, both True | value True; order a then b | B14 |
| FE-035 | Combine `"NOT a"`, `a` False | value True, part a False | B13, B14 |
| FE-036 | Combine `"(a OR b) AND NOT c"`, a False, b True, c False | value True; evaluation order a, b, c | B13, B14 |
| FE-037 | Precedence: `"a OR b AND c"` with a True | value True, b and c not evaluated (AND binds tighter, OR short-circuits) | B13 |
| FE-038 | A part in `parts` is never in the combine's reach (`a OR b` with a True) and `b` carries a fault expr | no fault, `b` stays None | B14, F6.21 |
| FE-039 | Fault in part `a` of `"a OR b"` | value = bv, how "blocking_value", `b` not evaluated | B3 |
| FE-040 | Fault in `a` of `"a AND b"` where a False would have decided | fault wins; blocking value, how "blocking_value" | B3 |
| FE-041 | Fault in `b` after `a` False in `"a OR b"` | fault `Fault(kind, part="b", ...)`, `parts["a"] is False`, value = bv | B3, B1 |
| FE-042 | `FactResult` with fault: fields | `fault.kind`, `fault.part`, `fault.detail` equal fake EvalResult kind, part id, detail | B1, F6.17 |
| FE-043 | Fact `x` faults, fact `y` fine, same call | `y` evaluated normally; `x` blocking value; no raise | B1 |
| FE-044 | Formula returns `blocked=True, kind="missing_record"` | `Fault(kind="missing_record", part="a", detail=<detail>)`, value = bv | B1, row 1, F7.33 |
| FE-045 | Parametrized kinds: every formula blocking kind (`none_compare, none_in, bad_operand, zero_division, overflow, non_finite, complex_result, not_bool, missing_record, missing_field, bad_index, bad_argument, empty_sequence, helper_none_arg, type_error, non_plain_result, unbound_name, read_unknown, refused, unsupported, internal`) returned as blocked **[R] list widened** | each gives `Fault(kind=<same>)`, blocking value, bv False and True both | rows 2-6, 11, B1, F6.17 |
| FE-046 | `formula.evaluate` raises `RuntimeError("x")` | `Fault(kind="internal")`, blocking value, no raise | row 19, B-X7 |
| FE-047 | Formula raises `PaidCallRefused` | `evaluate` raises `PaidCallRefused` unchanged (same object) | B1, B-X7 |
| FE-048 | Faulting fact with bv True | `value is True`, `how == "blocking_value"` | B1, B2 |
| FE-049 | `FactResult.fault is None` on combine, skip, allow, pending results | fault None | FactResult doc |
| FE-050 | Twin `x__bv_true` (bv True) and `x` (bv False), same expr, expr blocked | `x.value False`, `x__bv_true.value True`; both how "blocking_value" | B2, B32, G5.7 |
| FE-051 | Twin, expr returns True | both True via combine | B32 |
| FE-052 | Twin, expr returns False | both False | B32 |

| FE-060 | Source `database` part; fake evaluate records env | **[R]** `env.reader.db/db_all/shown/shown_all/events` calls reach `ctx.db` (a wrapper is allowed; identity is not required); `env.today == ctx.db.today`; `env` is a `v5.formula.Env` | B11, S49, F6.4 |
| FE-061 | `ctx.pending.args = {"x": 5}` | `env.args == {"x": 5}` | B11, F6.5 |
| FE-062 | Parts with sources `arguments`, `structure`, `database` | each reaches `formula.evaluate` with its own `expr` | B11, G6.4 |
| FE-063 | Part uses helper `h`; `env.helpers["h"](1, 2)` called by fake evaluate | helpers fake `.call("h", [1, 2])` received; result returned to formula | B7, B11, F6.19 |
| FE-064 | Helper fake raises `HelperError("boom")` when called through env | `Fault(kind="type_error")`, blocking value | row 8, B6, F6.18 |
| FE-065 | Helper raises `HelperError(kind="none_arg")` | fault `helper_none_arg` (B-X6 row 9) | row 9 |
| FE-066 | Helper fake `.call` raises a plain `ValueError` through env (fake formula turns it into `internal`) | `Fault(kind in {"type_error", "internal"})`, blocking value, no raise | B6, row 8, row 19 |
| FE-067 | No helper scope: same helper twice in one fact | each call goes straight to `helpers.call` (call count 2, no state) | B7, F6.19 |
| FE-068 | `ctx.db.label == "empty_db"` (fake db raises `ReadUnknown` on `db`), fake evaluate calls `env.reader.db('t','1')` | `Fault(kind="read_unknown")`, blocking value | row 12, B10, F6.99 |
| FE-069 | empty_db, expr calls `db_all` | `read_unknown` | row 12, B10 |
| FE-070 | empty_db, expr is `db(...) is None` (absence test) | `read_unknown`, not True/False | B10, F7.44 |
| FE-071 | empty_db, expr is `exists(db(...))` | `read_unknown` | B10 |
| FE-072 | empty_db, expr reads `shown(...)` only | normal value, no fault | B10 |
| FE-073 | empty_db, expr reads `events()` only | normal value | B10 |
| FE-074 | empty_db, one DB fact and one shown fact in one call | DB fact blocking value; shown fact normal | B10, B1 |
| FE-075 | `label == "live"`, same db read | no fault | B10 |
| FE-076 | Unknown-effect tool: formula returns `blocked, kind="unbound_name"` for `reservation__status` | `Fault(kind="unbound_name")`, blocking value | row 11, B9, B26, F7.45 |
| FE-077 | Same, bv True | value True, how "blocking_value" | B26 |
## Slice C: bare names, log_event, stubs

| id | input | expected | facts |
|---|---|---|---|
| FE-078 | Bare name `reservation__status` (O item kind `db_field`, type `reservation`, path `status`); pending action `cancel`; bind_sources returns one `Bind(via="arg", arg="reservation_id", field=None)`; pending args `{"reservation_id": "R1"}`; db has row `{"status": "paid"}`; expr `reservation__status == 'paid'`, fake evaluate reads `env.names["reservation__status"]` | name resolves to `"paid"`; bind_sources got `(o, "cancel", "reservation")`; fake db read `("reservation", "R1")`; value True | B30, S36 |
| FE-079 | Same, db returns None | **[R]** fault kind exactly `missing_record` (not the `unbound_name`/`internal` the fake formula reports for the failed lookup), blocking value | B30, row 1 |
| FE-080 | Same, row lacks `status` | fault `missing_field`, blocking value | B30, row 2 |
| FE-081 | Bind via fk: `Bind(via="fk", arg="reservation_id", field="user_id")`; target row `{"user_id": "U1"}`; `user__tier` | resolves `db("user","U1")["tier"]` after reading target row first | B30 |
| FE-082 | fk bind, target row missing | `missing_record` | B30 |
| FE-083 | fk bind, fk field absent from target row | `missing_field` | B30 |
| FE-084 | bind_sources returns `[]` | `Fault(kind="unbound_source")`, blocking value | row 20, B30, B-X14 |
| FE-085 | bind_sources returns two binds | `unbound_source` | row 20, B30 |
| FE-086 | Subtype name `is_basic_economy`: its compiled fact (another fact in the book, value True) | name resolves to True | B30 |
| FE-087 | Subtype name whose fact is itself faulting | the referring fact takes its blocking value with a fault (not None); no raise | B30, B1 |
| FE-088 | Code item name `refund_total`: expr run in same env, returns a value | name resolves to that value | B30 |
| FE-089 | Name never resolves to None: db_field with None record | fault; if the fake formula reads `env.names[...]`, it never gets `None` | B30 |
| FE-090 | Names resolve lazily: fact never reads `reservation__status` | bind_sources / db not called | B30 |
| FE-091 | `log_event` part `{tool:"cancel", arg:None, ok:True}`; events `[{tool:"cancel", real:"x", args:{}, ok:True, output:""}]` | part True, fact value True, how "combine" | B24, F6.23 |
| FE-092 | Same, events empty | False | B24 |
| FE-093 | Event `tool` differs from `log_event.tool` but `real` equals it | False (match on `tool`, not `real`) | B24, S42 |
| FE-094 | `ok: True` and event ok False | False | B24 |
| FE-095 | `ok: False` and event ok False | True | B24 |
| FE-096 | `ok: False` and event ok True | False | B24 |
| FE-097 | `ok: None`, events with ok True; then with ok False | True in both | B24 |
| FE-098 | Several events, only the third matches | True; oldest-first scan makes no difference to the value | B24 |
| FE-099 | `arg` set: refers_to bound by one Bind to pending arg `reservation_id`; pending `{"reservation_id":"R1"}`; event args `{"reservation_id":"R1"}` | True | B24, G6.16 |
| FE-100 | Same, event args `{"reservation_id":"R2"}` | False | B24 |
| FE-101 | Event `args` is None | False (no match, no fault) | B24 |
| FE-102 | Event args lacks the arg | False | B24 |
| FE-103 | arg set, 0 binds | `Fault(kind="event_context")`, blocking value | row 18, B25 |
| FE-104 | arg set, 2 binds | `event_context` | B25 |
| FE-105 | arg set, bound pending arg absent from `pending.args` | `event_context` | B25, G6.34 |
| FE-106 | `arg` is None and no binds needed | no bind_sources call, no fault | B24 |
| FE-107 | Event part never calls `formula.evaluate` | formula fake call log empty for this part | B24 |
| FE-108 | Stub fact: part `a` expr `v5_broken('x')`; fake formula returns blocked `broken_item` | `Fault(kind="broken_item")`, blocking value, how "blocking_value" | row 10, B8, F6.22, F5.32 |
| FE-109 | Stub fact: `questions.ask` never called and backend never touched | ask call log empty | B8, row 10 |
| FE-110 | **[R] rewritten** Stub fact, fake formula mimics the real one: if `env.helpers` has `v5_broken` it calls it (exception → blocked `internal`), else returns blocked `refused` (the real checker does not know `v5_broken`) | fault kind exactly `broken_item`, part `a`, blocking value, whichever path the builder takes | B8, row 10 |
| FE-111 | Part with source `event` has `expr: None`; fake formula must not get `None` | no `evaluate(None, ...)` | B24 |
| FE-112 | **[R] added** `label == "empty_db"` but the fake db does **not** raise (returns a row); fake evaluate reads `env.reader.db('t','1')` | `read_unknown` fault, blocking value (row 12 keys on the label; fact_eval supplies a Reader that raises, formula contract "Still true") | row 12, B10 |
| FE-113 | **[R] added** Stub fact with bv True | value True, how "blocking_value", fault `broken_item` | B8, B2 |
| FE-114 | **[R] added** `formula.evaluate` itself raises `HelperError("x")` (not wrapped) | `Fault(kind="type_error")`, blocking value, no raise | B6, row 8 |

## Slice D: question parts, set answers, allow, pending, no_backend

| id | input | expected | facts |
|---|---|---|---|
| FE-120 | Question fact (combine `a`, source question, `K1`); ask returns outcome yes | value True, how "combine", `parts == {"a": True}`, `question is` that QResult | B16, G6.12 |
| FE-121 | ask returns outcome no | value False, how "combine", part False | B16 |
| FE-122 | ask returns `no` with branch `empty_window` | value False (empty window counts as no) | B20 |
| FE-123 | `ask` receives the entry `compiled.questions["questions"]["K1"]`, `ctx.pending`, the `Windows` returned by `ctx.windows()`, `ctx.backend`, `cache=ctx.cache` | recorded args match | B19 |
| FE-124 | `ctx.windows` callable is not called for a plain fact | call count 0 | B19, S41 |
| FE-125 | Two question facts in one evaluate call; windows callable counts | `ctx.windows` is called at most once per `evaluate` call (the memo is the guard's, but fact_eval must not call it twice) | B19, S41 |
| FE-126 | `ctx.windows` is None, question part reached | `Fault(kind="no_window")`, blocking value, ask not called | row 17 |
| FE-127 | `ctx.windows()` returns None | `no_window` fault | row 17 |
| FE-128 | `ctx.windows is None` but a `set_answers` entry for the question id | set answer used; no no_window fault (windows are not needed) | B19, 1e:19 |
| FE-129 | **[R] rewritten** `set_answers={"K1":"allow"}`, question fact bv False, combine `a`; backend fake fails if called | value True (= not bv), fault None, `allowed_unclear False`, `pending == ()`, how `"combine"`; backend never called. ask may be called (only with `set_answer="allow"`) or not | B19, B-X10, questions B17/B18a |
| FE-130 | **[R] rewritten** `set_answers={"K1":"block"}`, parametrize bv False and True | value = bv, fault None, `allowed_unclear False`, how in `{"combine", "blocking_value"}`; backend never called; ask, if called, got `set_answer="block"` | B19, B-X10, questions B18, guard B33 |
| FE-131 | `set_answers` has an entry for a different id | ignored; normal ask | B19 |
| FE-132 | `ctx.backend is None`, no set answer | `Fault(kind="no_backend")`, blocking value, `ask` not called | row 13, B27, F6.16 |
| FE-133 | `backend None`, fact bv True | value True, how "blocking_value" | B27 |
| FE-134 | `backend None` with a plain fact and a question fact in one call | plain fact normal, question fact blocking value | B27, F7.38 |
| FE-135 | `backend None` with a set answer | no `no_backend` fault | B27, B19 |
| FE-136 | ask returns outcome `error` | `Fault(kind="backend_error")`, blocking value, `question` is the QResult | row 14, B20 |
| FE-137 | ask returns `unclear_block` | `Fault(kind="unclear")`, blocking value | row 15, B20 |
| FE-138 | ask returns `unclear_allow`; question entry `allow = {"f": True}`, fact `f` bv False | `value True`, `how == "allow"`, `allowed_unclear True`, fault None, `question` set | B20, F6.76 |
| FE-139 | Same with `allow = {"f": False}` | value False, how "allow", allowed_unclear True | B20, F6.77 |
| FE-140 | Twin pair `f` and `f__bv_true` share K1; entry `allow = {"f": False, "f__bv_true": True}`; ask returns unclear_allow | each reads its own entry: f False, twin True | B20, F6.78 |
| FE-141 | `unclear_allow` but `allow[fact name]` is not a bool (string `"yes"`) | `Fault(kind="unclear")`, blocking value | B20, S37 |
| FE-142 | `unclear_allow` and `allow` lacks the fact name | `unclear` fault | B20, S37 |
| FE-143 | Twin pair share K1, same evaluate call | `ask` called once; both facts see the same QResult | B19, F6.91, G6.27 |
| FE-144 | Two facts, different question ids | ask called twice, in name order | B19, B22 |
| FE-145 | Same fact name twice in one call | ask once | B22, B19 |
| FE-146 | ask raises `AnswerPending` carrying key `"abc"` (as the backend raises through ask) | that fact: `value None`, `how "pending"`, `pending == ("abc",)`, fault None | B5, S39, B-X11 |
| FE-147 | ask raises `StaleAnswer` for key `"abc"` | `pending == ("abc:stale",)`, value None, how "pending" | B5, B-X11 |
| FE-148 | Facts `p` (pending) then `q` (plain, True) | `q` evaluated normally; `evaluate` returns both; nothing raised | B5, S39, 1e:17 |
| FE-149 | Pending fact then another question fact answered yes | second gets its answer; first stays pending | B5, B22 |
## Slice E: pending invariants, skip, misc

| id | input | expected | facts |
|---|---|---|---|
| FE-150 | A pending result keeps `parts` with `a: None` | `parts == {"a": None}` | B5, B29 |
| FE-151 | `value is None` only when how is "pending": over a mixed run (combine, skip, allow, blocking, pending) | exactly the pending one has None | B29, S40 |
| FE-152 | `how == "pending"` has non-empty `pending`; every other how has `pending == ()`; `allowed_unclear` True only on `how == "allow"` | holds on the mixed run | FactResult doc |
| FE-153 | ask raises `PaidCallRefused` | `evaluate` raises it; later names not evaluated; same exception object | B31, B-X7 |
| FE-154 | ask raises a generic `RuntimeError` | `Fault(kind="internal")`, blocking value | row 19 |
| FE-155 | Skip fact (`b OR a`, skip_value True); `b` evaluates True | `value True`, `how == "skip"`, `question is None`, `parts == {"b": True, "a": None}` | B17, B18, F6.21 |
| FE-156 | Same; assert ask, set_answers lookup, backend, cache, windows untouched | ask call log empty; windows callable not called; set_answers read zero times (use a Mapping that records `get`/`__getitem__`/`in`) | B18 |
| FE-157 | Skip fact (`NOT b AND a`, skip_value False); `b` True | `value False`, how "skip", no ask | B17, B18, C6.9 |
| FE-158 | Skip fact `b OR a`; `b` False, ask yes | value True, how "combine", `parts == {"b": False, "a": True}` | B17 |
| FE-159 | Skip fact `b OR a`; `b` False, ask no | value False, how "combine" | B17 |
| FE-160 | Skip fact `NOT b AND a`; `b` False, ask yes / no | True / False | B17 |
| FE-161 | `b` blocked (fault `missing_record`) | `Fault(kind="missing_record", part="b")`, blocking value, ask not called | B4, row 16, F6.81 |
| FE-162 | `b` returns non-bool `1` | `not_bool` fault on part `b`, ask not called | B4, B18 |
| FE-163 | Skip `b` True but a `set_answers` entry exists for the question | skip wins; value = skip_value; set_answers not consulted | B18 |
| FE-164 | Skip fact `b False`, `ctx.backend None` | `no_backend` fault, blocking value | row 13, B27 |
| FE-165 | Skip fact `b False`, `unclear_allow` | `how "allow"`, `allowed_unclear True`, `parts["b"] is False` (allow replaces the combine; b already ran) | B20 |
| FE-166 | Skip fact `b False`, windows None | `no_window` | row 17 |
| FE-167 | Skip fact `b False`, ask raises AnswerPending | pending result, `parts["b"] False` | B5 |
| FE-168 | `FactResult` is frozen | assigning `r.value = False` raises `FrozenInstanceError` | Interface |
| FE-169 | `Fault` is frozen and hashable-equal by fields | `Fault("k","a","d") == Fault("k","a","d")` | Interface |
| FE-170 | Question part value from `yes` is the exact bool `True`, from `no` is exact `False` | `type(parts["a"]) is bool` | B16, B29 |
| FE-171 | Unicode: fact names `faktúra_ok`, expr and pending args with non-ASCII, event args non-ASCII match | evaluated and matched correctly | B24 |
| FE-172 | Cache passthrough: `ctx.cache = {}` same object seen by ask in both calls of two facts | `cache is ctx.cache` | B19 |
| FE-173 | **[R] added** Twins `f` (bv False) and `f__bv_true` (bv True) share K1; `set_answers={"K1":"block"}` | `f` False, `f__bv_true` True (a saved block blocks both; NOT never flips it) | B32, questions B18, guard B33 |
| FE-174 | **[R] added** Same twins, `set_answers={"K1":"allow"}` | `f` True, `f__bv_true` False | B32, questions B18a |
| FE-175 | **[R] added** Skip fact `NOT b AND a` (bv False), `b` False, `set_answers={"K1":"block"}` | value False, no backend call; `parts["b"] is False` | B17, B19 |
| FE-176 | **[R] added** Question part reached with `set_answers` entry "block" and `ctx.backend is None` and `ctx.windows is None` | value = bv, fault None (neither `no_backend` nor `no_window`) | B19, B27, row 13, row 17 |

## Trace rows
- F6.4 -> FE-060, FE-062
- F6.16 -> FE-132, FE-133, FE-134
- F6.17 -> FE-021, FE-022, FE-023, FE-024, FE-025, FE-026, FE-042, FE-045, FE-048
- F6.21 -> FE-031, FE-038, FE-155, FE-156
- F6.22 -> FE-108, FE-109, FE-110
- F6.23 -> FE-091, FE-092
- F6.81 -> FE-161, FE-162
- F7.33 -> FE-044, FE-045
- F7.45 -> FE-076, FE-077
- F5.21 -> FE-001, FE-002
- F5.26 -> FE-013
- F5.24, G5.12 -> FE-018
- F6.5 -> FE-061
- F6.18, F6.19 -> FE-063, FE-064, FE-067
- F6.99, F7.44 -> FE-068, FE-070
- F6.76, F6.77, F6.78 -> FE-138, FE-139, FE-140
- F6.91, G6.27 -> FE-143
- F7.38 -> FE-134
- F1.5 -> FE-003
- G6.3 -> FE-031, FE-033
- G6.16, G6.34 -> FE-099, FE-105
- C6.9 -> FE-157
- G5.7 -> FE-050
- F6.22 (more) -> FE-113
- F6.18 (more) -> FE-114
- F6.99 (more) -> FE-112
- F6.91, F6.92 (set answers) -> FE-129, FE-130, FE-173, FE-174, FE-175, FE-176

## Open points
Reviewer rulings (**[R]**). Notes with no behavior effect are in `RB/p2/g3/notes/fact_eval.md`.
1. **Bare-name fault mechanism (B30).** **[R] Settled by B30 + formula B23 ("never raises").** The fact's fault kind is the one the name resolver finds (`missing_record`, `missing_field`, `unbound_source`), whatever kind `formula.evaluate` reports for the failed lookup. The builder may pre-resolve the names a part reads, or use a lazy `env.names` mapping that records the fault before it raises; both pass. The fake formula mimics the real one (KeyError → `unbound_name`), so a pass-through of the formula kind fails FE-079/080/082/083. Mechanism: notes LEAD-1.
2. **Set answer mapping.** **[R] Settled by questions B17/B18/B18a and guard B33.** `"block"` → the question part takes the value that gives the fact its blocking value; `"allow"` → the opposite. With the B17 combines (`a`, `b OR a`, `NOT b AND a`, question last) this means part `a` = bv on block, `not bv` on allow. No backend call, no window needed, no fault. Whether fact_eval calls `ask(set_answer=...)` (which returns outcome `block`/`allow`, branch `set_answer`) or skips `ask` is the builder's choice. The skeleton `ask` type hint `Answer` (yes/no/unclear) is stale against questions B18a; notes LEAD-3. Cases FE-129, FE-130, FE-173..FE-176.
3. **Helper-name check (B21) and `v5_broken`.** **[R] LEAD**, no seam needed: fact_eval scans the part expr with stdlib `ast` for calls of bare names and asks `helpers.has` for each name that is not a formula FUNCTION and not `v5_broken`. Tests keep `has` True for all but the tested name. `v5_broken`: the result must be kind `broken_item` (row 10). The real formula does not know `v5_broken` (its kind list has no `broken_item`), so fact_eval must detect the stub part itself or record the fault from a bound callable. FE-110 accepts either. Notes LEAD-2.
4. **AnswerPending key.** **[R] Settled by `contracts/backends.md` interface**: the attribute is `.key` (`AnswerPending(key)`). Tests set both the first arg and `.key`.
5. **Skip `allow` on skip facts (FE-165).** **[R] Kept as written.** `b` already ran, so `parts["b"] is False`; the fact value is `entry["allow"][name]`.
6. **[R] Env scope.** The contract does not say how fact_eval builds the `formula.Env.scope`. Tests patch `Scope.from_o`. Notes LEAD-4.
