# Cases: guard (prefix GD)

Contract: `RB/contracts/guard.md`. Public interface only: `Guard.load`, `Guard.check`, `Guard.compiled`, `CheckRecord.to_json`, `EpisodeGuard`.

## Common fakes (all slices)
- **FS**: tmp dir `D` with `compiled/build_ok.json` present (`{}`), unless the case says otherwise.
- **seam: monkeypatch `v5.stage2.load`** returns a skeleton `v5.stage2.Compiled` (fields `o, policy_text, rule_set, facts, questions, rule_table, drops=[], stubs=[], warnings=[]`) whose `o` is a test-owned fake (the G1 `O` methods are skeletons). `o.tool_by_real(name)` returns a fake Tool (with `.name`, `.args` path map) or None. **monkeypatch `v5.stage2.check`** returns `[]` or a problem list.
- **seam: monkeypatch `v5.fact_eval.FactBook.__init__` and `.evaluate`** (methods on the real class) so that `.evaluate(names, ctx)` returns scripted `FactResult` per name and records `names` and `ctx`. **monkeypatch `v5.helpers.HelperSet.from_o`** returns a dummy. Fake FactBook built as `FactBook(compiled, o, helpers)`; the fake records its constructor args.
- **seam: monkeypatch `v5.window.windows`** returns a fake `Windows` and counts calls.
- **seam: monkeypatch `v5.formula.parse_condition`, `v5.formula.atoms`, `v5.formula.eval_condition` (ALWAYS, every case that loads or checks).** G2's formula is a skeleton here; no test may run it. Patch the name on both `v5.formula` and `v5.formula.condition`. The test-owned fake parser takes the text after `IMPLIES` (with or without outer parens), knows `AND`, `OR`, `NOT`, parens and atom names, returns any tree object; `atoms(tree)` lists atoms in text order, no repeats; `eval_condition(tree, values)` evaluates with Python bools (accept callables too). On bad text it raises `v5.formula.FormulaSyntaxError`. [reviewer fix]
- Patch style (so tests do not depend on how the builder imports): patch `FactBook.__init__` and `FactBook.evaluate` on the real class `v5.fact_eval.FactBook` (not by replacing the module name); patch `HelperSet.from_o` on the real class. Module functions (`stage2.load`, `stage2.check`, `window.windows`, `conversation.parse`, `formula.*`) are patched as module attributes; the builder must call them through the module at call time (see notes/guard.md LEAD-1). [reviewer fix]
- Backend: a test-owned object with `.complete(key, request)`. Never `v5.backends.FakeBackend` (G1 skeleton). [reviewer fix]
- **StateSource fake**: `.label` in {live, rebuilt, empty_db}; `.at(conv, step)` records args and returns a fake DbView.
- **Conversation (seam: fake Conversation, all `Guard.check` cases)**: a test-owned object with `.messages`, `.steps` (skeleton `Step`/`Call` dataclasses), `.talk_before(i)` and `.executed_before(step)` that record their args. Guard tests do not depend on the `conversation` lane. [reviewer fix]
- `FactResult` fields: name, value, how, fault, parts, question, allowed_unclear, pending. Build with the skeleton dataclass.
- Default rule set R: action `book` has rules "2" (atoms a, b; `book IMPLIES (a AND b)`) and "10" (atom c; `book IMPLIES (c)`); `circuits = {"book": ["2","10"], "respond": ["3"]}`; `sentences` rule2 `["S5","S3"]`, rule10 `["S9"]`, rule3 `["S1"]`. O tools: real name `Book_Flight` -> O action `book`; `lookup_x` -> `lookup` (no circuit); real name `zzz` is not an O tool.

## Slice A: load, selection, combine

| id | input | expected | facts |
|---|---|---|---|
| GD-001 | `Guard.load(D, backend=fb, state_source=ss)` with valid fake compiled, check `[]` | returns a `Guard`; `guard.compiled` is the fake `Compiled` object | B1 |
| GD-002 | `compiled/build_ok.json` missing | `GuardLoadError`, message contains "build not passed" | B1, G6.14 |
| GD-003 | `stage2.load` raises (missing compiled file) | `GuardLoadError` (not the raw error) | B1, G2.7 |
| GD-004 | `stage2.check` returns 3 problems | `GuardLoadError`; `.problems` has all 3, in order | B1, G2.10 |
| GD-005 | rule 4 `logic` does not parse (`parse_condition` raises) | `GuardLoadError`; `.problems` names rule 4 | B2, G6.2 |
| GD-006 | rule 4 logic `cancel IMPLIES (a)` but circuit key `book` lists "4" | `GuardLoadError` (action mismatch) | B2, F5.3 |
| GD-007 | two bad rules (one parse error, one mismatch) | one `GuardLoadError` listing both problems | B1, B2 |
| GD-008 | load with env keys unset, paid_gate active (conftest) | no key read, no client built, no paid call: load returns | B3, F2.21 |
| GD-009 | load | fake FactBook was built once with `(compiled, compiled.o, <HelperSet.from_o result>)` | B3 |
| GD-010 | load with `backend=None` | allowed: `Guard` returned; on check the fake FactBook sees `ctx.backend is None`. RULED: `EvalContext.backend: Backend \| None` and polarity row "no backend" settle it | B3, F6.16 |
| GD-011 | rule ids "2","10","9" in circuit given as `["10","2","9"]`; all fail; one step | `rules == ["2","9","10"]` (integer order, text values) | B4, F5.5 |
| GD-012 | failing rules "10" and "2" | `failing_rules == ["2","10"]`; message `... rule 2, 10 (...)` | B4, B10 |
| GD-013 | `check(conv, s)` where `s` is a `Step` with an index/pos pair that no step in `conv.steps` has (not equal by value to any) | `ValueError`; FactBook not called | Decision table stage 1 |
| GD-014 | reply step, circuits has `respond: ["3"]` | `action == "respond"`, `tool == "respond"`, `rules == ["3"]` | F1.2, F6.2 |
| GD-015 | reply step, no circuit for `respond` | allow, reason `no_rule`, action `respond`, rules `[]`, facts `{}` | F6.2, F1.3, G6.31 |
| GD-016 | call `Book_Flight` | `tool == "Book_Flight"` (real), `action == "book"`; fake FactBook asked about atoms of rules for `book` only | F3.31 |
| GD-017 | call `Book_Flight` | `o.tool_by_real` called exactly once for the check | F3.31 |
| GD-018 | call `zzz` (not an O tool) | block, reason `unknown_tool`, action `None`, rules `[]`, facts `{}`; FactBook.evaluate never called; state `.at` never called | F1.9, G6.29, 1e:14 |
| GD-019 | unknown tool `zzz` | `decision == "block"`, `message` is a non-empty `str` (never None on a block), `failing_rules == []`. Exact text not asserted (notes LEAD-2) | F1.9, 1e:14 |
| GD-020 | call `lookup_x` (O tool, no circuit entry for `lookup`) | allow, reason `no_rule`, action `lookup`, rules `[]` | F1.5, G6.31 |
| GD-021 | no_rule allow | `state_source.at` is NOT called; `db == state_source.label` ("rebuilt") | B12, B-X19 |
| GD-022 | no_rule with label `empty_db` | `db == "empty_db"` | B12, B13 |
| GD-023 | call with rules: selected `["2","10"]` | atoms passed to ONE `evaluate` call: `["a","b","c"]` (rule order, atom order) | G6.3, G6.27 |
| GD-024 | rules 2 (atoms a,b) and 10 (atoms b,c) | one evaluate call; names `["a","b","c"]` (no repeat) | G6.27, B11 |
| GD-025 | rules for action with an atom list in rule 10 listed first in the circuit order `["10","2"]` | circuit order is normalized to integer: atoms follow rule 2 first | F6.1, F6.3 |
| GD-026 | all selected rule conditions true (a,b,c true) | allow, reason `None`, `failing_rules == []`, `message is None` | F1.5 |
| GD-027 | rule 2 false (a False, b True), rule 10 true | block, reason `rule_failed`, `failing_rules == ["2"]`, `rules == ["2","10"]` | F6.10, B8 |
| GD-028 | rule 2 true, rule 10 false | block; `failing_rules == ["10"]` (a true rule never hides a false one) | B8, F1.5 |
| GD-029 | both rules false | block, `failing_rules == ["2","10"]` (all of them) | 1e:11 |
| GD-030 | rule logic `book IMPLIES (a OR b)` with a False, b True | allow (condition from `eval_condition`, not AND by default) | B7, G6.2 |
| GD-031 | rule logic `book IMPLIES (NOT p)` with p False | allow | B7 |
| GD-032 | rule logic `book IMPLIES (NOT p)` with p True | block | B7 |
| GD-033 | rule `book IMPLIES (NOT p__bv_true)`; evaluate returns `p__bv_true` True | block (NOT True is false) | G6.2, blocking-value twins |
| GD-034 | same rule; `p__bv_true` False | allow | blocking-value twins |
| GD-035 | guard never builds or inverts a twin: rule uses `p`; fake FactBook sees only name `p`, never `p__bv_true` | evaluate names == `["p"]` | twins table |
| GD-036 | rule uses `p__bv_true` as a plain fact (B36) | name asked as-is; value used as-is, no inversion | B36 |
| GD-037 | fault on twin: result value True (its blocking value) with `how="blocking_value"` and rule `NOT p__bv_true` | block; `facts["p__bv_true"] == {"value": True, "how": "blocking_value"}` | twins table, B15 |
| GD-038 | fault on base: value False, `how="blocking_value"`, rule `A IMPLIES (p)` | block | twins table |
| GD-039 | Rule fails only by code fact but a question fact is also in selected rule (code-fact rule false, question asked) | block AND the question result still in `record.questions`, and fake `evaluate` got the question atom | B21, G6.5, 1e:13 |
| GD-040 | the same, but the fact for the question is pending | decision `pending` (not block): pending wins over a found block | G6.9, 1e:17 |
| GD-134 | circuit `book: ["2","7"]`, no rule "7" in `rules` | `GuardLoadError` naming "7" at load; if load returns, check of `book` blocks with `guard_error`. Never allow, never silently drop rule 7 | B2, B19, F1.9 |
| GD-135 | `o.tool_by_real` raises `RuntimeError` | block, reason `guard_error`; no allow | B14, F1.9 |
| GD-136 | rule 2 `book IMPLIES (p)`, rule 10 `book IMPLIES (NOT p__bv_true)`; fault: p False, p__bv_true True | evaluate names `["p","p__bv_true"]` (both, exact); block; `failing_rules == ["2","10"]` | twins table, B36 |
| GD-150 | reply step, circuit `respond: ["3"]`, rule 3 `respond IMPLIES (r)`, r False | block, reason `rule_failed`, action `respond` (replies are blockable) | B6, F6.2 |

## Slice B: message, fact mapping, pending, errors, state

| id | input | expected | facts |
|---|---|---|---|
| GD-041 | decision/reason pairing | allow -> reason None; block -> `rule_failed`; unknown tool -> `unknown_tool`; no rule -> `no_rule`; pending -> `pending` | decision table |
| GD-042 | block message, one failing rule 2 with sentences `["S5","S3"]` | `"BLOCKED by policy guardrail: rule 2 (S3, S5)."` (sorted by number) | B10, G6.1, 1e:12 |
| GD-043 | failing rules 2 and 10, sentences `["S5","S3"]` and `["S9","S3"]` | message `"BLOCKED by policy guardrail: rule 2, 10 (S3, S5, S9)."` (union, no repeat) | B10 |
| GD-044 | sentence ids `S10` and `S9` | sorted by number, not text: `S9, S10` | B10 |
| GD-045 | allow and pending | `message is None` | B10 |
| GD-046 | evaluate returns `FactResult` how=combine value True for a | `record.facts["a"] == {"value": True, "how": "combine"}` | B32, S40 |
| GD-047 | how values `combine, skip, blocking_value, allow` | each copied verbatim into `facts[atom]["how"]` | B32 |
| GD-048 | fact how=pending | `facts[atom] == {"value": None, "how": "pending"}` | B32 |
| GD-049 | fact pending with `pending=("k1","k2")`; another pending fact `("k2","k3")` | `record.pending == ["k1","k2","k3"]` (order kept, no repeat) | B32, G6.9 |
| GD-050 | one fact pending, other facts false (rule would fail) | decision `pending`, reason `pending`, `failing_rules == []`, message None | G6.9, 1e:17 |
| GD-051 | one fact pending, all others true | `pending`, not allow | G6.9 |
| GD-052 | fact `a` pending (value None, how pending, pending=("k1",)) in rule `book IMPLIES (NOT a)` | decision `pending`, no exception; `None` never reaches a rule as a value (NOT None would allow) | B32, B14, B19 |
| GD-053 | after answers arrive (second check with `set_answers`; fake returns values) | decision allow/block as the values dictate | B-X21 |
| GD-054 | `set_answers={"q1":"block"}` | `ctx.set_answers` seen by fake FactBook equals it | B-X21, B33 |
| GD-055 | `set_answers` default | `ctx.set_answers` empty mapping | Interface |
| GD-056 | rule `NOT q__bv_true`, set answer `q__bv_true` -> `block`; fake returns True for it | block (NOT never flips a saved answer) | B33, 1e:19 |
| GD-057 | fact with `question` = skeleton `QResult` (qid, outcome, answer, branch, calls=(CallLog,...), quote, window_kind, detail) | one dict in `record.questions` with exactly the keys `qid, branch, outcome, answer, calls, quote, window_kind, window_type`; qid/branch/outcome/answer/quote/window_kind copied; each `calls` item a dict with keys `wording, window, cached, status` copied from the CallLog; `window_type` is a `str` (value not asserted, notes LEAD-3) | B32, B-X20 |
| GD-058 | two facts with questions q1 then q2 | `questions` order q1, q2 | B11 |
| GD-059 | fact with `allowed_unclear=True`, value True | `allows == [{"fact": name, "qid": <qid>, "value": True}]` | B32, F6.77 |
| GD-060 | a fact with `allowed_unclear=False` | `allows == []` | B32 |
| GD-061 | fact fault `Fault(kind="type_error", ...)`, value = blocking | `errors == ["<fact>: type_error"]`; fact value still used; rule fails -> block | B32, B-X20 |
| GD-062 | fault on `a` (value False, how blocking_value) in rule `book IMPLIES (a OR b)`, b True | decision allow; `errors == ["a: <kind>"]`. RULED: B32 maps `errors` from every `.fault` | B-X20, B32 |
| GD-063 | the guard never rewrites a fact value: fake returns False; record `facts[...]["value"]` False, no flip | B15 |
| GD-064 | a block never turns into allow: fake returns fault + value False for a fact in `a AND b`; decision block | B15, B19 |
| GD-065 | `FactBook.evaluate` raises `KeyError`/`UnknownFact` (name not in facts.json) | block, reason `guard_error`, `errors` has the error text | B14 |
| GD-066 | `FactBook.evaluate` raises `FactBookError` (question id not in questions.json) | block, `guard_error` | B14, B35 |
| GD-067 | `eval_condition` raises | block, `guard_error` | B14 |
| GD-068 | evaluate raises `RuntimeError("boom")` | block, `guard_error`, `"boom"` in `errors[0]`, `failing_rules == []`, `message` a non-empty str | B14 |
| GD-069 | evaluate raises `PaidCallRefused` | propagates unchanged | B14 |
| GD-070 | evaluate raises `KeyboardInterrupt` | propagates | B14 |
| GD-071 | `state_source.at` raises `StateError` | propagates (not caught, not block) | B12, G6.17 |
| GD-072 | `state_source.at` called with the same `(conv, step)` objects, once, when rules selected | one call, args identical | B5, B12 |
| GD-073 | DB view `label="empty_db"` | passed to the fake as `ctx.db` unchanged; `record.db == "empty_db"` | B13 |
| GD-074 | `record.db` for label `live` / `rebuilt` | equals `state_source.label` | B-X19 |
| GD-138 | evaluate returns a dict missing a requested atom `b` | block, `guard_error`; never allow | B14, B19 |
| GD-139 | `p` value None with how `combine` (FactBook bug) in rule `book IMPLIES (NOT p)` | block, `guard_error`; never allow | B32, B14, B19 |
| GD-140 | `p` how `pending`, value None, `pending=()` (no keys) in rule `book IMPLIES (NOT p)` | decision is `pending` or `block`; never `allow` | B32, B19 |
| GD-141 | `p` value `"no"` (str, not bool) in rule `book IMPLIES (p)` | block, `guard_error`; a truthy non-bool never allows | B14, B19 |
| GD-148 | fake evaluate calls `ctx.windows()`; patched `window.windows` raises `PaidCallRefused` | propagates unchanged (not turned into a record) | B14 |
## Slice C: context, window, record shape, misc

| id | input | expected | facts |
|---|---|---|---|
| GD-075 | `ctx.backend` is the backend given to `load` | same object | B3 |
| GD-076 | `ctx.cache` is a dict, same object on two checks of one Guard | identity equal | B16, G6.11 |
| GD-077 | cache shared across checks: a value put in by the first check's evaluate (fake writes) is visible in the second | B16 |
| GD-078 | two Guards loaded separately | caches are different dicts | B16 |
| GD-079 | Tool `book` args `[Arg(path="reservation_id"), Arg(path="payment.id")]`, `Call.args={"reservation_id":"X","payment":{"id":"g1"}}` | `ctx.pending` is a `window.Pending`, `action == "book"`, `args["reservation_id"] == "X"`; nested: `args["payment.id"] == "g1"` (key = `Arg.path`, notes LEAD-4) | B31, S43 |
| GD-080 | reply step | `Pending(action="respond", args={}, reply_text=<args["text"]>)` | B31, B5 |
| GD-081 | call step: `Pending.reply_text` is None | B31 |
| GD-082 | call with `Call.args` None (args_error) | block, `guard_error`, `errors == ["args_error"]`; evaluate not called | B31, B-X22 |
| GD-083 | `ctx.windows` is a callable; `window.windows` not called until the callable is invoked | zero calls after check if fake never calls it | B31 |
| GD-084 | fake evaluate calls `ctx.windows()` twice | `window.windows` called once (memoized); args `(conv, step, pending, o)`, `words` kw | B31, L15 |
| GD-085 | `words={"foo"}` given at load | `window.windows` receives `words` equal to that set | B17 |
| GD-086 | `words=None` | passed as None | B17 |
| GD-087 | next check: windows callable fresh (memo per check, not across) | `window.windows` called again on second check | B31, B17 |
| GD-088 | check does not mutate conv: `conv.messages` and `steps` deep-equal before and after | B18, F6.5 |
| GD-089 | same conv, step, answers twice | equal `CheckRecord`s (`==`, `to_json()` equal) | B18 |
| GD-090 | a later step in conv exists | `state_source.at` and `executed_before` get the checked step; fake never sees later messages through guard (no `talk_before` call with index > `step.index`) | B5, F1.4 |
| GD-091 | every step kind checked: reads (O tool without rule), writes, replies | each yields a `CheckRecord` with `step == step.index` | B6, F6.2 |
| GD-092 | `record.step` is `Step.index` (message index) not position | step with index 7, pos 2 -> `step == 7` | L12, Interface |
| GD-093 | worked example B21: baggage rule (code fact `free_bags` False) + confirmation rule (question yes) | block, `failing_rules == ["<baggage id>"]`, question entry present in `questions`, both rule ids in `rules` | B21, B9, F6.12-F6.15, F2.42 |
| GD-094 | B22: guard passes DB view through with cabin `basic_economy`; fake reads `ctx.db` | `ctx.db` is the object `state_source.at` returned (identity) | B22, F2.44 |
| GD-095 | `CheckRecord.to_json()` key order | exactly `step, tool, action, decision, reason, rules, failing_rules, facts, questions, db, allows, errors, pending, message` | Files |
| GD-096 | `to_json` of the contract example | equals the example dict, lists in same order | Files |
| GD-097 | `to_json` has no sets/tuples (JSON round-trip equal) | `json.loads(json.dumps(d)) == d` | Files |
| GD-098 | `CheckRecord` is frozen | assigning a field raises `FrozenInstanceError` | Interface |
| GD-099 | no TGR/mln/transfer: block on step N does not change later check on step M (no block memory) | second check of a passing step allows even after a block | B29, G6.22 |
| GD-100 | guard writes no files in `D` | dir listing unchanged after load and checks | G6.28 |
| GD-101 | `Guard.compiled` property | returns the `Compiled` from `stage2.load` | Interface |
| GD-102 | check with a tool name differing in case (`book_flight` vs `Book_Flight`) | uses `o.tool_by_real` result only (None -> `unknown_tool`) | F1.9 |
| GD-103 | unicode tool name / arg values | no crash; record `tool` kept verbatim | edge |

## Slice D: EpisodeGuard

Fakes: a real `Guard` built as in slice A, or a fake `Guard` with `.check(conv, step, set_answers)` returning a scripted `CheckRecord`. `seam: monkeypatch v5.conversation.parse` records its input and returns a fake Conversation.

| id | input | expected | facts |
|---|---|---|---|
| GD-110 | `new_episode()` | `{"records": []}` | B23, B-X18 |
| GD-111 | two `new_episode()` calls | different dict objects; the `records` lists are different objects | B23 |
| GD-112 | commit on one state | other state's records unchanged | B23 |
| GD-113 | `check(state, executed, msg, index)` | `conversation.parse` called with `executed + [msg]` (list in order) | B24 |
| GD-114 | `make_conversation` given | used instead of `parse`; called with same list | Interface, B24 |
| GD-115 | allow | rec has keys `blocked False`, `feedback_text ""`, `decision "allow"`, `record` = `CheckRecord.to_json()` | B24 |
| GD-116 | block | `blocked True`, `feedback_text == CheckRecord.message`, `decision "block"` | B24, B10 |
| GD-117 | msg with 2 tool calls, first allows, second blocks | both checked in order; `blocked True`; `decision == "block"`; `record["decision"] == "block"` (record = first non-allow step, notes LEAD-5) | B24 |
| GD-118 | msg with 2 calls, both allow | `blocked False`; every step checked (fake `Guard.check` called twice, with the two steps in order) | B24 |
| GD-119 | msg with 2 calls, first blocks | still every step checked in order (`check` called for both); `blocked True` | B24 |
| GD-120 | `make_conversation` returns a conv whose msg step is a reply (`kind "reply"`, name `respond`) | fake Guard.check is called with that reply step (the seam checks replies too) | B24, B6, S47 |
| GD-121 | msg with zero steps (make_conversation returns conv with no step at the msg index) | `blocked True`, `decision "block"`, `record["reason"] == "guard_error"`, `feedback_text` a str. RULED: reason lives in `rec["record"]` (a `to_json` shaped dict); `errors` non-empty | B24 |
| GD-122 | decision `pending` from Guard | `blocked True`; `feedback_text` mentions pending (non-empty, contains "pending") | B25, 1e:17 |
| GD-123 | `Guard.check` raises `ValueError` / `RuntimeError` | rec `blocked True`, decision `block`, reason `guard_error`, error text in `errors` | B24a, B-X17 |
| GD-124 | `Guard.check` raises `PaidCallRefused` | propagates | B24a |
| GD-125 | `parse` raises `ConversationError` | caught: `blocked True`, `guard_error` | B24a |
| GD-126 | `KeyboardInterrupt` | propagates | B14, B24a |
| GD-127 | `commit(state, rec)` | `state["records"] == [rec["record"]]` | B26, B-X18 |
| GD-128 | two commits | records in order; only `rec["record"]` stored (not the whole rec) | B26 |
| GD-129 | `check` alone does not touch `state["records"]` | still `[]` after check | B26, G6.16 |
| GD-130 | blocked call, no commit | records empty: blocked call never enters history | B26, G6.16 |
| GD-131 | `check` does not read a cap; 5 consecutive blocks all `blocked True` | no cap override in the guard | B27 |
| GD-132 | `len(executed) == index`, msg one call; conv steps carry `index` = message index | fake Guard.check called with the step whose `index == index`; rec `record["step"] == index` (when the real Guard is used) | B24 |
| GD-133 | `executed` list not mutated by `check` | equal to copy afterwards | B24, B18 |
| GD-143 | `executed` holds 2 earlier assistant calls (with tool results); msg has 1 call | fake Guard.check called once, only with the msg step (executed steps are not re-checked) | B24 |
| GD-144 | fake Guard returns block records with reasons `rule_failed`, `unknown_tool`, `guard_error` (param) | `blocked True` each time; `feedback_text == record.message` | B24, F1.9 |
| GD-145 | fake Guard returns a record with decision `"weird"` | `blocked True` (anything not `allow` blocks) | B24, B19 |

## Trace rows
F3.31 -> GD-016, GD-017; F6.1 -> GD-025; F6.2 -> GD-014, GD-015, GD-091; F6.3 -> GD-023, GD-025; F6.10 -> GD-027; F6.11 -> GD-024, GD-093; F6.12-F6.15 -> GD-093; F1.3 -> GD-015, GD-091; F1.4 -> GD-090; F1.5 -> GD-020, GD-026, GD-028; F1.9 -> GD-018, GD-064, GD-102; F1.11 -> GD-063, GD-065; F1.12 -> GD-064; F1.13 -> (see open points: no case); F2.21 -> GD-008; F2.41, F2.43, F2.46 -> context only (no case); F2.42 -> GD-093; F2.44 -> GD-094; F9.8 -> GD-099; F1.9 also -> GD-134, GD-135, GD-144; F1.11/F1.12 (B19) also -> GD-052, GD-138, GD-139, GD-140, GD-141, GD-145.

## Open points
1. Pending is all-or-nothing (GD-049). RULED by B32 and decision-table stage 3: any pending key → `pending`; `pending` = union of keys in evaluation order.
2. Unknown-tool message (GD-019). RULED for tests: a block always has a non-empty `message`; exact text → notes/guard.md LEAD-2.
3. `backend=None` at load (GD-010). RULED: `EvalContext.backend: Backend | None` and the polarity row "no backend" allow it.
4. Fault while the rule holds (GD-062). RULED: B32 maps `errors` from every `.fault`; listed, decision allow.
5. Empty-steps record (GD-121). RULED: reason in `rec["record"]["reason"]`; record shape → notes LEAD-6.
6. F1.13 is a limit, not a behavior: no case. (kept)
7. Reviewer: formula, stage2, ontology, helpers, backends are G1/G2 skeletons. Every case fakes them (common fakes). No case runs their real code.
