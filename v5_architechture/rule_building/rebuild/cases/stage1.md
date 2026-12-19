# Cases: stage1

Contract: `RB/contracts/stage1.md` (also read: backends, splitter, draft, draft_checks, ontology contracts for seams).
Facts: F4.12 F4.13 F4.14 F4.63 F4.95 F4.96 F4.97 F4.101 F4.124-F4.126 F4.140 F4.141 F4.147 F4.154 F4.156-F4.161 F7.27 F7.29 F7.54-F7.57 F7.59-F7.63 F7.66 F0.8 F2.13 F2.14.
Public names: `stage1.run_stage1`, `Stage1Result`, `Stage1Interrupted`, `Stage1Aborted`, `Stage1Pending`; `stage1.prompt.{PROMPT_VERSION, system_prompt, user_prompt, build_request}`; `backends.{FakeBackend, BackendError, AnswerPending, StaleAnswer}`; `splitter.{Chunk, Sentence, numbered}`; `ontology.from_dict`, `ontology.names.RESERVED`; `draft.{Rule, schema}`; `formula.language_section`.

Conventions: `C(i, [(sid, text), ...], title="")` = `Chunk(index=i-1, title=title, sentences=tuple(Sentence(sid, text)...))`. So `C(2, ...)` has id `"C2"`. `J(d)` = `json.dumps(d)`. Backend keys are `stage1_<chunk id>`. Cases that count calls read `FakeBackend.calls`.

## Fixtures

**O_BASE** (valid, passes `ontology.from_dict`; the builder of tests may add keys the ontology contract requires, but must keep these names):
```python
O_BASE = {"schema_version": 1, "domain": "library", "about": None,
 "types": [{"name": "loan", "id_field": "loan_id",
            "fields": [{"path": "loan_id", "value_type": "string"},
                       {"path": "renewals", "value_type": "number"}],
            "foreign_keys": {}}],
 "subtypes": [],
 "tools": [
   {"name": "respond", "writes": False, "kind": "respond",
    "args": [{"path": "text", "value_type": "string", "owner": False}]},
   {"name": "renew_loan", "writes": True, "kind": "write",
    "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": False}],
    "effect": "update", "target_type": "loan", "target_arg": "loan_id", "target_source": "foreign_key"}],
 "items": [{"name": "loan__renewals", "kind": "db_field", "provenance": "layer0",
            "sentences": [], "derived_from": [], "type": "loan", "path": "renewals"}]}
```
(Reviewed against `contracts/ontology.md` Files and B36, B45 and `specs/O_format.md` rule 3: tool `kind` is `write` (was `tool`, which would also make draft B17 refuse every `renew_loan` rule); an update `target_arg` must `refers_to` the `target_type`; `target_source` is `foreign_key` or `tagged`. The fixture must also give `ontology.validate(o, content_check=formula.content_problems) == []`; a test writer checks this once in a fixture test. Do not add keys.)

**Chunks**
- `CH1 = C(1, [("S1", "A loan may be renewed at most twice.")], title="Renewals")`
- `CH2 = C(2, [("S2", "Staff may renew any time."), ("S3", "Fees are waived for staff.")], title="Staff")`
- `CH3 = C(3, [("S4", "Overdue loans cannot be renewed.")])` (no title)
- `CH_EMPTY = C(4, [])` (no sentences)

**Drafts** (strings through `J`):
- `D_RULE(rid, sid)` = `{"no_rule_reason": null, "rules": [{"id": rid, "action": "renew_loan", "condition": "TRUE", "sentences": [sid], "description": "d", "exception_of": null, "exception_subtype": null}], "code_items": [], "question_items": [], "subtypes": [], "helper_items": []}`
- `D_NORULE` = `{"no_rule_reason": "Background only.", "rules": [], "code_items": [], "question_items": [], "subtypes": [], "helper_items": []}`
- `RULE(rid, sid, cond)` = `{"id": rid, "action": "renew_loan", "condition": cond, "sentences": [sid], "description": "d", "exception_of": null, "exception_subtype": null}`. `D_RULE(rid, sid)` has `rules: [RULE(rid, sid, "TRUE")]`.
- `IS_BIG(sid)` = `{"name": "is_big", "expr": "loan__renewals > 1", "value_type": "boolean", "derived_from": ["loan__renewals"], "sentences": [sid], "about": null}` (valid code item).
- `D_NORULE_ITEM(sid)` = `D_NORULE` with `code_items: [IS_BIG(sid)]`. Cases that say `D_NORULE_ITEM` with no argument mean the sentence of the chunk the answer is for.
- `D_LOST_EMPTY` = `D_NORULE` with `no_rule_reason: null` (empty rules, no reason).
- `D_BADRULE(sid)` = `D_RULE` shape with `rules: [RULE("r1", sid, "no_such_item")]`. The atom names nothing (draft B19 `atom_unknown`), so `draft_checks` drops the rule with `broken rule` (B18, B23).
- `D_WITH_CHUNK_ID` = `D_RULE("r1","S1")` plus `"chunk_id": "C99"`.
- `D_RUNNER_KEYS` = `D_RULE("r1","S1")` with `code_items: [IS_BIG("S1") + {"broken": true, "broken_reason": "model wrote this"}]`.

Part fixtures for stubs, drops and counts (all cite `S1`, so they go with `CH1`):
- `STUB_CODE` = `{"name": "odd_check", "expr": "no_such_fn(1)", "value_type": "boolean", "derived_from": [], "sentences": ["S1"], "about": null}`. An unknown function (formula `unknown_function`), so the item becomes a stub (draft_checks B24). It names no O item, so `derived_from: []` is right and no `derived_from_replaced` warning comes up.
- `Q_ITEM` = `{"name": "staff_ok", "speaker": "user", "ask": "Does the member agree to the renewal?", "definitions": [], "yes_forms": ["yes", "ok"], "no": ["maybe"], "default": "If no message agrees, answer no.", "key_args": [], "skip": null, "skip_value": null, "on_unclear": "block", "second": "Did the member say yes?", "sentences": ["S1"], "about": null}` (valid).
- `Q_STUB` = `Q_ITEM` with `"second": ""` (draft B29 `second_empty`: that one item is a stub).
- `SUBTYPE` = `{"name": "heavy_loan", "parent": "loan", "test_expr": "loan__renewals > 2", "test_item": null, "sentences": ["S1"], "about": null}` (valid).
- `HELPER_OK` = `{"name": "twice", "params": ["x"], "docstring": "Two times x.", "python": "def twice(x):\n    return x * 2\n", "sentences": ["S1"], "about": null}` (valid).
- `HELPER_BAD` = `{"name": "bad_helper", "params": ["x"], "docstring": "Opens a file.", "python": "def bad_helper(x):\n    return open(x)\n", "sentences": ["S1"], "about": null}` (`open` fails `helpers.check_helper`: dropped, `broken helper`, draft_checks B16).
- `HELPER_REC` = `{"name": "has_rec", "params": ["r"], "docstring": "True when r is set.", "python": "def has_rec(r):\n    return r is not None\n", "sentences": ["S1"], "about": null}`.

Drafts built from them (every unnamed top key is `[]`, `no_rule_reason` null):
- `D_STUB` = `rules: [RULE("r1","S1","odd_check")]`, `code_items: [STUB_CODE]`. A stub counts as a boolean atom (draft_checks B18), so `C1.r1` is kept and reaches the stub (B21).
- `D_TWO_FAULTS` = `rules: [RULE("r1","S1","odd_check"), RULE("r2","S1","no_such_item")]`, `code_items: [STUB_CODE]`.
- `D_ALL_PARTS` = `rules: [RULE("r1","S1","TRUE")]`, `code_items: [IS_BIG("S1")]`, `question_items: [Q_ITEM]`, `subtypes: [SUBTYPE]`, `helper_items: [HELPER_OK]`.
- `D_UNCHECKED_C1` = `rules: [RULE("r1","S1","loan_known")]`, `helper_items: [HELPER_REC]`, `code_items: [{"name": "loan_known", "expr": "has_rec(db('loan', 'L1'))", "value_type": "boolean", "derived_from": [], "sentences": ["S1"], "about": null}]`.
- `D_UNCHECKED_C2` = `rules: [RULE("r1","S2","loan_known_two")]`, `code_items: [{"name": "loan_known_two", "expr": "has_rec(db('loan', 'L2'))", "value_type": "boolean", "derived_from": [], "sentences": ["S2"], "about": null}]` (reuses the C1 helper from O).

**Backend errors**: `BackendError("boom")`, `AnswerPending` / `StaleAnswer` are built the way the backends contract fixes (test writer uses `FakeBackend` with a callable answer that raises them).

**RULES_C1** = `[draft.Rule(id="C1.r1", chunk="C1", action="renew_loan", condition="TRUE", sentences=["S1"], description="d", exception_of=None, exception_subtype=None)]`

## Cases: loop and result

| id | behavior (B) | input | expected | fact |
|---|---|---|---|---|
| S1-1 | B1, B3 | `chunks=[CH1]`, `FakeBackend({"stage1_C1": J(D_RULE("r1","S1"))})` | `status == "complete"`; `len(backend.calls) == 1`; `calls[0][0] == "stage1_C1"`; `result.calls == 1` | F4.13, F2.13 |
| S1-2 | B1, B7 | `[CH1, CH2]`, answers `D_RULE("r1","S1")` for C1 and `D_RULE("r1","S2")` for C2 | `[r.id for r in result.rules] == ["C1.r1", "C2.r1"]` (apply order, global ids); `status == "complete"`; `calls == 2` | F4.13, F4.12 |
| S1-3 | B1 | `[CH1, CH2]`, FakeBackend answers as callables that record the request | request for `stage1_C2` has `"C1.r1"` in its `user` text; request for `stage1_C1` user text has no `"C1.r1"` | F4.12 |
| S1-4 | B1 | `[CH1, CH2]`, C1 draft adds code item `is_big` (D_NORULE_ITEM with sentence S1) | request for `stage1_C2` user text contains `"is_big"` (O grows between chunks) | F4.12 |
| S1-5 | B1 | `[CH2, CH1]` (given order, not id order) | calls keys in order `["stage1_C2", "stage1_C1"]` | F4.13 |
| S1-6 | B2 | `[CH_EMPTY]`, `FakeBackend({})` (no answers, no default) | no raise; `backend.calls == []`; `status == "complete"`; `lost_chunks == []`; `calls == 0`; `rules == []` | G4.1 |
| S1-7 | B2 | `[CH1, CH_EMPTY, CH3]` | keys called: `["stage1_C1", "stage1_C3"]`; `lost_chunks == []` | G4.1, F2.13 |
| S1-8 | B2 | `chunks=[]` | `status == "complete"`, `rules == []`, `calls == 0`, `result.o == o` by `to_dict()` equality | G4.1 |
| S1-9 | B3 | `[CH1]`, answer is a bad rule `D_BADRULE("S1")` | exactly 1 call (no retry, no fix loop); `calls == 1` | F4.156, F2.13 |
| S1-10 | B3 | `[CH1]`, answer is not JSON `"hello"` | exactly 1 call | F4.156 |
| S1-11 | B3 | `[CH1]`, FakeBackend with a sequence `[bad, good]` for `stage1_C1` | only the first answer is used: `len(calls)==1`; chunk lost | F4.156 |
| S1-12 | B4 | `[CH1]`, answer `D_RULE("r1","S1")` | `result.o.tool("renew_loan")` still present; `result.drafts["C1"]` is a dict whose `"rules"` list has length 1 | F4.13, F2.14 |
| S1-13 | B4 | `[CH1]`, answer `D_RUNNER_KEYS` (model wrote `broken`/`broken_reason` on `is_big`) | no raise; `lost_chunks == []`; `stubs == []`; the `is_big` record in `result.o.to_dict()["items"]` has `broken` false (or absent) and `broken_reason` null (or absent); `added_parts == 1`. (Stage 1 hands the raw dict to `check_and_fix`, which strips runner keys first.) | F4.13 |
| S1-14 | B5 | `[CH2]`, answer `D_NORULE` | `status == "complete"`; `lost_chunks == []`; `rules == []`; `lost_sentences == {}` | F7.29, F2.14 |
| S1-15 | B5 | `[CH2]`, answer `D_NORULE_ITEM("S2")` | `result.o.item("is_big") is not None`; `rules == []`; `lost_chunks == []`; `added_parts == 1` | F7.29, F2.14 |
| S1-16 | B6 | `[CH1]`, answer `D_WITH_CHUNK_ID` (model wrote `chunk_id: "C99"`) | rule id is `"C1.r1"`, not `"C99.r1"`; `rules[0].chunk == "C1"`; `status == "complete"` | F4.13 |
| S1-17 | B6 | `[CH1]`, draft with `"chunk_id": null` | rule id `"C1.r1"` | F4.13 |
| S1-18 | B6a, B13 | `[CH1]`, D_RULE("r1","S1") with `"no_rule_reason": "x"` | `status == "complete"`; chunk not lost; `events` has at least one dict with `kind == "reason_with_rules"`, `stage == "stage1"`, `chunk == "C1"`; every event has keys exactly `{stage, chunk, part, kind, detail}`. (Count not pinned: see Q10.) | F7.29 |
| S1-19 | B6a | `[CH1]`, `D_BADRULE("S1")` | `events` has an entry with `kind == "part_dropped"`, `stage == "stage1"`, `chunk == "C1"`, `part == "C1.r1"` (draft_checks: `CheckWarning.part` is the global rule id); `dropped_rules == [{"id": "C1.r1", "action": "renew_loan", "sentences": ["S1"], "reason": "broken rule", "problems": <non-empty list of str>}]` | F4.156, G7.8 |
| S1-20 | B7 | `o = ontology.from_dict(O_BASE)`, snapshot `before = o.to_dict()`; run `[CH1, CH2]` with C1 = `D_NORULE_ITEM("S1")`, C2 = `D_RULE("r1","S2")` | `o.to_dict() == before` after the run; `result.o is not o`; `result.o.to_dict() != before` | F4.13 |
| S1-21 | B8 | `[CH1]`, D_RULE("r1","S1") with `"description": null`, plus `code_items: [IS_BIG("S1")]` | `rules[0].description is None`; the added item names in `result.o` (items not in O_BASE) are exactly `["is_big"]` | F7.56, F0.8 |
| S1-22 | B14a | `[CH1]`, `D_BADRULE("S1")` only | chunk not lost: `lost_chunks == []`; `status == "complete"`; `rules == []`; `lost_sentences == {}`; `dropped_rules` has 1 entry | F7.27 |
| S1-23 | B14 | `[CH1, CH2]`; C1 = `D_BADRULE("S1")`, C2 = `D_RULE("r1","S2")` | `lost_sentences == {}`; `rules` ids `["C2.r1"]`; `dropped_rules[0]["id"] == "C1.r1"` (global id; see Review) | F7.27 |
| S1-24 | B7 | run `[CH1, CH2]` (answers as S1-2) twice, fresh FakeBackend each time | equal across the runs: `status`, `[r.to_dict() for r in rules]`, `o.to_dict()`, `events`, `drafts` | F7.66 |
| S1-25 | REMOVED: placeholder; `run_stage1` has no `rules` parameter. Empty-chunk start is S1-6/S1-8. | | | |

## Cases: lost chunks and status

| id | behavior (B) | input | expected | fact |
|---|---|---|---|---|
| S1-30 | B9, B10, B12 | `[CH1]`, answer `"not json"` | no raise; `status == "incomplete"`; `lost_chunks == ["C1"]`; `lost_sentences == {"C1": ["S1"]}`; `rules == []`; `result.o.to_dict() == o.to_dict()` | F7.27, F4.157 |
| S1-31 | B9 | `[CH1]`, answer `"[1, 2]"` (JSON array) | lost; event `kind == "lost_chunk"`, detail `"answer is not an object"` | F7.27 |
| S1-32 | B9 | `[CH1]`, answer `"null"` | lost (not an object) | F7.27 |
| S1-33 | B9 | `[CH1]`, answer `"\"text\""` (JSON string) | lost, detail `"answer is not an object"` | F7.27 |
| S1-34 | B9, B10 | `[CH1]`, answer `"not json"` | event: `{"stage": "stage1", "chunk": "C1", "part": None, "kind": "lost_chunk", "detail": "answer is not JSON"}` exactly | F7.27, G7.6 |
| S1-35 | B9 | `[CH1]`, answer `D_LOST_EMPTY` | lost; `lost_chunks == ["C1"]`; event kind `"lost_chunk"`, detail contains `"no rules and no no_rule_reason"` | F7.27, F7.29 |
| S1-36 | B9 | `[CH1]`, answer `{"rules": "x"}` (part list not a list) | lost; detail contains `"part list is not a list: rules"` | F7.27 |
| S1-37 | B9 | `[CH1]`, answer `D_RULE` plus top key `"extra": 1` | lost; detail contains `"unknown top key: extra"` | F7.27 |
| S1-38 | B9 | `[CH1]`, `D_NORULE` with `no_rule_reason: ""` | lost; event `kind == "lost_chunk"`, detail contains `"no rules and no no_rule_reason"` (empty reason counts as no reason) | F7.29 |
| S1-39 | B10 | `[CH1, CH2, CH3]`; C2 answer not JSON; C1 and C3 good | loop goes on: keys called `["stage1_C1","stage1_C2","stage1_C3"]`; `lost_chunks == ["C2"]`; `lost_sentences == {"C2": ["S2","S3"]}`; rule ids `["C1.r1","C3.r1"]`; `status == "incomplete"` | F7.27 |
| S1-40 | B10 | `[CH1, CH2]`; C1 lost, C2 good | C2's request user text does not contain `"C1.r1"` (lost chunk adds nothing); `rules` ids `["C2.r1"]` | F7.27 |
| S1-41 | B10 | `[CH1, CH2, CH3]`; C1 and C3 lost | `lost_chunks == ["C1","C3"]` (chunk order); `list(lost_sentences) == ["C1","C3"]`; `lost_sentences["C3"] == ["S4"]` | F7.27, S34 |
| S1-42 | B10 | `[CH1]`, answer `"not json"` | `[e for e in events if e["kind"] == "lost_chunk"]` has length 1 and its `chunk == "C1"` | F7.27 |
| S1-43 | B12 | `[CH1, CH2]`, answers `D_RULE("r1","S1")`, `D_RULE("r1","S2")` | `status == "complete"`; `lost_chunks == []`; `lost_sentences == {}` | F4.157 |
| S1-44 | B12 | `[CH1, CH_EMPTY, CH3]`, answers `D_RULE("r1","S1")`, `D_RULE("r1","S4")` | `status == "complete"` | F4.157, G4.5 |
| S1-45 | B11 | `[CH1]`, `D_NORULE` | not lost (reason is non-empty, rules empty) | F7.29 |
| S1-46 | B13 | `[CH1]`, answer `D_STUB` | `lost_chunks == []`; `rules` ids `["C1.r1"]`; `stubs` has one entry, keys exactly `{chunk, kind, name, reason}`, `chunk == "C1"`, `kind == "code"`, `name == "odd_check"`, `reason` a non-empty str (the code is draft_checks' to pin); `added_parts == 1`; `result.o.item("odd_check") is not None` | F7.27, F4.156 |
| S1-47 | B13 | `[CH1]`, answer `D_TWO_FAULTS` | `lost_chunks == []`; `events` has an entry `kind == "part_stubbed"`, `part == "odd_check"` and an entry `kind == "part_dropped"`, `part == "C1.r2"`, both `stage == "stage1"`, `chunk == "C1"`; `rules` ids `["C1.r1"]` | F4.156 |
| S1-48 | result fields | `[CH1]`, answer `D_ALL_PARTS` | `added_parts == 3` (code + question + subtype; helper excluded); `stubs == []`; `dropped_helpers == []`; `result.o.item("twice") is not None` | A2-X45 |
| S1-49 | result fields | `[CH1]`, `D_ALL_PARTS` with `question_items: [Q_STUB]` | `added_parts == 3` (stub included); `stubs == [{"chunk": "C1", "kind": "question", "name": "staff_ok", "reason": <non-empty str>}]` (compare `reason` by type only) | A2-X45 |
| S1-50 | result fields | `[CH1]`, D_RULE("r1","S1") with `code_items: [IS_BIG("S1") with name "Is_Big"]` (bad pattern: dropped, no stub) | `added_parts == 0`; `stubs == []`; `dropped_rules == []`; `dropped_helpers == []`; `result.o.item("Is_Big") is None`; `rules` ids `["C1.r1"]` | A2-X45, F7.24 |
| S1-51 | result fields | `[CH1]`, D_RULE("r1","S1") with `helper_items: [HELPER_BAD]` (`open` fails the static check) | `dropped_helpers == [{"chunk": "C1", "name": "bad_helper", "reason": "broken helper"}]`; `stubs == []`; `added_parts == 0`; `result.o.item("bad_helper") is None`; `rules` ids `["C1.r1"]` | G7.8, F7.21 |
| S1-52 | result fields | `[CH1]`, answer `D_STUB` | `rules_reaching_stub == ["C1.r1"]` (global ids) | F7.31 |
| S1-53 | result fields | `[CH1]`, answer `D_RULE("r1","S1")` | `stubs == []`, `dropped_rules == []`, `dropped_helpers == []`, `rules_reaching_stub == []`, `unchecked_reads == 0`, `events == []`, `added_parts == 0` | F4.156 |
| S1-54 | result fields | `[CH1, CH2]`, C1 = `D_UNCHECKED_C1`, C2 = `D_UNCHECKED_C2` (each has one record passed into a helper, draft_checks B34(a)) | `unchecked_reads == 2` (sum over chunks); `lost_chunks == []` | F4.156 |
| S1-55 | result fields | `[CH1, CH2]`, answers as S1-2 | `list(result.drafts) == ["C1", "C2"]`; each value is a dict holding at least the six top keys | F4.13 |
| S1-56 | result fields | `[CH1]`, answer `"not json"` | `"C1" not in result.drafts` | F7.27 |
| S1-57 | B10 | `[CH1]`, answer `{"rules": "x"}` (lost) | `dropped_rules == []`: a lost chunk runs no checks (B10, draft_checks B2), so it adds no drop. Settled. | F7.27 |

## Cases: backend errors

| id | behavior (B) | input | expected | fact |
|---|---|---|---|---|
| S1-60 | B15 | `[CH1, CH2]`; `stage1_C1` ok; `stage1_C2` raises `BackendError("boom")` | raises `Stage1Aborted`; `exc.status == "aborted at C2"`; `exc.chunk_id == "C2"`; `exc.__cause__` is the `BackendError`; `exc.partial.rules` ids `["C1.r1"]`; `exc.partial.status == "aborted at C2"` | F4.158 |
| S1-61 | B15 | `[CH1]`, `stage1_C1` raises `BackendError("boom")` | `Stage1Aborted`; `.partial.rules == []`; `.partial.status == "aborted at C1"`; `len(backend.calls) == 1`. `.partial.calls` not pinned (Q4) | F4.158 |
| S1-62 | B15 | `isinstance(Stage1Aborted(...), Stage1Interrupted)` is true; `Stage1Interrupted` is an `Exception` | `issubclass(Stage1Aborted, Stage1Interrupted)` and `issubclass(Stage1Pending, Stage1Interrupted)` | F4.161 |
| S1-63 | B15 | `[CH1]`, `FakeBackend({})` (no key, no default) | `Stage1Aborted`, status `"aborted at C1"` | F4.158 |
| S1-64 | B15 | `[CH1, CH2]`, `FakeBackend({"stage1_C1": J(D_RULE("r1","S1")), "stage1_C2": []})` (empty sequence: exhausted) | `Stage1Aborted`, status `"aborted at C2"` | F4.158 |
| S1-65 | B15 | `[CH1, CH2]`; C1 answer `"not json"`; C2 raises `BackendError("boom")` | `.partial.lost_chunks == ["C1"]`; `.partial.lost_sentences == {"C1": ["S1"]}` | F4.158, F7.27 |
| S1-66 | B15 | `[CH1, CH2]`; C1 = `D_NORULE_ITEM("S1")`; C2 raises `BackendError("boom")` | `.partial.o.item("is_big") is not None`; input `o.to_dict()` unchanged | F4.158, F4.13 |
| S1-67 | B16 | `[CH1, CH2]`; `stage1_C2` raises `AnswerPending` | raises `Stage1Pending`; `exc.status == "pending at C2"`; `exc.chunk_id == "C2"`; `isinstance(exc.__cause__, AnswerPending)`; `exc.partial.status == "pending at C2"` | F4.159 |
| S1-68 | B16 | `stage1_C1` raises `StaleAnswer` | `Stage1Pending` with status `"pending at C1"`; not `Stage1Aborted` | F4.159 |
| S1-69 | B16 | `Stage1Pending` is not a `Stage1Aborted` | `not issubclass(Stage1Pending, Stage1Aborted)` and the reverse | F4.159 |
| S1-70 | B16 | `[CH1, CH2, CH3]`; C1 `D_RULE("r1","S1")`; C2 raises `AnswerPending`; C3 has an answer | `.partial.rules` ids `["C1.r1"]`; keys called `["stage1_C1", "stage1_C2"]` | F4.159 |
| S1-71 | B17 | answer `""` | `Stage1Aborted`, status `"aborted at C1"` | F4.159, F4.160 |
| S1-72 | B17 | answer `"   \n\t "` (whitespace) | `Stage1Aborted` | F4.160 |
| S1-73 | B17 | answer `"{}"` (not blank) | not an abort: chunk lost (no rules, no reason) | F4.160, F7.27 |
| S1-74 | B20 | FakeBackend callable raises `RuntimeError("bug")` | `RuntimeError` propagates unchanged: not `Stage1Aborted`, not `Stage1Interrupted` | F4.161 |
| S1-75 | B20 | callable raises `KeyError("k")` | `KeyError` propagates | F4.161 |
| S1-76 | B19 | any abort / pending | `run_stage1` wrote no file: run in a `tmp_path` cwd; the dir is empty afterwards | F4.161 |
| S1-77 | B18 | no stage-1 test: refusal / cut-off is the backend adapter's job | none: not testable at the stage 1 interface | F4.160 |

## Cases: request and prompt (public functions)

`O = ontology.from_dict(O_BASE)`. `REQ = build_request(O, CH1, [])`. `SYS = REQ["system"]`, `USR = REQ["user"]`.

| id | behavior (B/P) | input | expected | fact |
|---|---|---|---|---|
| S1-80 | B21 | `build_request(O, CH1, [])` | dict with exactly the keys `system`, `user`, `schema`; `system` and `user` are `str` | F4.12 |
| S1-81 | B21 | same | `REQ["schema"] == draft.schema()` | F4.20 |
| S1-82 | B22 | call twice with equal inputs | the two dicts are equal (`==`), same JSON bytes (`json.dumps(.., sort_keys=False)`) | F7.66 |
| S1-83 | B22 | `O` and a second O built from the same dict | equal requests (pure function) | F7.66 |
| S1-84 | B22 | O_BASE vs O_BASE with a second db_field item `loan__loan_id` (`type: loan`, `path: loan_id`) placed after `loan__renewals` in one O and before it in the other | `user` texts differ; in each, the two names appear in that O's list order | F7.66 |
| S1-85 | B22 | change `PROMPT_VERSION` (monkeypatch to `"zz"`) | `system` differs from before and starts with the new value | F7.66 |
| S1-86 | B22 | change the chunk (other sentence text) | `user` differs; `system` is equal | F7.66 |
| S1-87 | B22 | add a rule to the rules list | `user` differs; `system` is equal | F7.66 |
| S1-88 | B22 | `system_prompt(O)` vs `system_prompt(O2)` with an extra reserved-free item | `system_prompt` equal for both Os except where the contract says it depends on O (language section may); at least: `system_prompt(O) == system_prompt(O)` | F7.66 |
| S1-89 | B23 | `SYS.splitlines()[0]` | contains `PROMPT_VERSION` text value: `PROMPT_VERSION in SYS.splitlines()[0]`; `isinstance(PROMPT_VERSION, str)` and non-empty | F7.66 |
| S1-90 | B23 | the first line | the line contains the token `PROMPT_VERSION` (marker) too, as the P1 test token says | F7.66 |
| S1-91 | B24 | `SYS` | no complete example draft: no JSON object found in `SYS` (scan with `json.JSONDecoder().raw_decode` at each `{`) has a key `"rules"` with a non-empty list | F4.14 |
| S1-92 | B24 | `SYS` | `'"rules": [{'` does not occur | F4.14 |

### P rows: system blocks (each is a token check in `SYS`)

Block titles are `## <title>`; the test checks the tokens and the block order by `SYS.index(token)` of each block's first token being increasing. Titles below are the contract names; the test checks the *tokens*, not titles, except the order.

| id | behavior (P) | input | expected | fact |
|---|---|---|---|---|
| S1-100 | P1 | `SYS` | contains `"O so far"` | F4.12, F2.13 |
| S1-101 | P1 | `SYS` | contains `PROMPT_VERSION` (string const) | F7.66 |
| S1-102 | P2 | `SYS` | contains each of `no_rule_reason`, `code_items`, `question_items`, `subtypes`, `helper_items` | F4.14 |
| S1-103 | P2 | `SYS` | tells the model not to write `chunk_id`: `"chunk_id"` appears in `SYS` | F4.19 |
| S1-104 | P2 | `SYS` | the word `rules` and `null` appear (optional values) | F4.20 |
| S1-105 | P3 | `SYS` | contains `"one policy constraint"` | F4.63 |
| S1-106 | P3 | `SYS` | contains `exception_of` and `exception_subtype` | F4.63 |
| S1-107 | P3 | `SYS` | contains `respond` and `TRUE`, `FALSE`, `NOT`, `AND`, `OR` | F4.63 |
| S1-108 | P4 | `SYS` | every member `w` of `names.RESERVED` occurs in `SYS` as a whole word (`(?<![A-Za-z0-9_])w(?![A-Za-z0-9_])`). (`RESERVED` is a frozenset, so "first and last entry" has no fixed meaning; all members is the test.) | G4.10, F3.23 |
| S1-109 | REMOVED: merged into S1-108 (a frozenset has no first or last entry). | | | |
| S1-110 | REMOVED: when `RESERVED` is read (call time or import) is not specified; a monkeypatch test would pin one build. See Q5. | | | |
| S1-111 | P5 | `SYS` | contains `formula.language_section()` as a whole substring (BEGIN line, body and END line unchanged) | F4.98, F4.101 |
| S1-112 | P5 | `SYS` | `SYS.count(formula.BEGIN_MARK) == 1`, `SYS.count(formula.END_MARK) == 1`, BEGIN before END | F4.98 |
| S1-113 | P5 | `SYS` | text between the markers equals the section body: `SYS[b:e]` has no hand-written extra line (no line inside the markers that is absent from `language_section()`) | F4.98 |
| S1-114 | P6 | `SYS` | contains `x['k']`, `.get`, `is None` and `argument element` | F4.95, F7.59, F4.140, F4.141 |
| S1-115 | REMOVED: `args['lines']` is intent wording, not a P6 test token. | | | |
| S1-116 | P7 | `SYS` | contains `compares letters`, `counts 1`, `date(x) == today`, `midnight` | F4.96, F4.97, F7.62, F7.63 |
| S1-117 | P7 | `SYS` | does not contain `lists exactly` | F4.101 |
| S1-118 | P7 | `SYS` | does not contain `A bool is not a number` | F4.101 |
| S1-119 | P7 | `SYS` | contains `derived_from` (computed by code; wrong list is a warning) | A2-X31 |
| S1-120 | P7 | `SYS` | does not tell the model that `args and args['k'] > 5` is merely discouraged: the string `args and args['k'] > 5` does not appear in a "discouraged" line. Pin: `"args and args['k'] > 5"` either absent or on a line with `blocks` | L14, F4.101 |
| S1-121 | P8 | `SYS` | contains `log_event`, `events(`, `args['k']` | F4.154, F7.60, F4.147 |
| S1-122 | P9 | `SYS` | contains `helper`, `do not change`, `True or False`, `do not catch` | F4.124, F4.125, F4.126, F7.61 |
| S1-123 | P10 | `SYS` | contains `"yes" allows` and ``Never write `NOT` `` | F7.54, F7.55, F7.57 |
| S1-124 | P10 | `SYS` | contains `second` and `skip` and `ask` (rules for `second`, `skip`) | F7.57 |
| S1-125 | P10 | `SYS` | the copied section 2 of `v5_architechture/rule_building/specs/question_style.md` is in `SYS`: contains `in any words`, `Silence is not agreement`, `Second wording` | F4.14 |
| S1-126 | P10 | `SYS` | no bracket pointers copied from the lessons file: `[docs ` and `[code ` do not appear (the file says the prompt pastes without them) | F4.14 |
| S1-127 | B24, P10 | `SYS` | the one made-up question item is the worked example of that section 2: `SYS.count("patient_agreed_new_time") == 1` | F4.14 |
| S1-128 | P11 | `SYS` | contains `NOT on a question`, `wrong key`, `events()` | F0.8, F7.57, F7.59 |
| S1-129 | P11 | `SYS` | the hole summary mentions `.get` and `sum` and `today` (the seven faults) | F7.59-F7.63 |
| S1-130 | order | `SYS` | tokens in order, each searched from the index of the previous one: `O so far` (P1) < `no_rule_reason` (P2) < `one policy constraint` (P3) < `formula.BEGIN_MARK` (P5) < `argument element` (P6) < `compares letters` (P7) < `events(` (P8) < `do not catch` (P9) < `"yes" allows` (P10) < `NOT on a question` (P11). P4 is left out: it has no fixed token. | F4.12 |
| S1-131 | serialization | `SYS` | blocks are joined by a blank line and each starts with `## `: `SYS.count("\n## ") >= 10`; every `## ` title line has a blank line before it | F4.12 |
| S1-132 | P4 | `SYS` | says new names are lower case, `new to O`, and not a tool name: contains `lower case` and `tool name` | G4.10 |

### U rows: user part

| id | behavior (U) | input | expected | fact |
|---|---|---|---|---|
| S1-140 | U1 | `build_request(O, CH2, [])["user"]` | starts with `splitter.numbered([CH2])`; contains `[S2] Staff may renew any time.` | F4.12, S26 |
| S1-141 | U1 | `user` for `CH2` | contains `[S2]` before `[S3]`; first sentence id `[S2]` (global ids, not renumbered from 1) | F4.12 |
| S1-142 | U1 | `CH3` (no title) | `user` starts with `splitter.numbered([CH3])` (how an empty title renders is the splitter's) | F4.12 |
| S1-143 | U2 | `USR` | contains `## O so far` and `"items"`; the JSON after the heading parses: `json.loads` of the text between `## O so far\n` and the next `\n\n## ` equals `o.to_dict()` | F4.12, G4.4 |
| S1-144 | U2 | same | the JSON text equals `json.dumps(o.to_dict(), indent=1, ensure_ascii=False)` exactly | G4.4 |
| S1-145 | U2 | O_BASE with `about: "Bücher — 本"` | the user text contains `Bücher — 本` as is (no `\u00fc`) | G4.4 |
| S1-146 | U3 | `build_request(O, CH1, [])["user"]` | contains `## Rules from earlier chunks\n[]` | G4.4 |
| S1-147 | U3 | `build_request(O, CH2, RULES_C1)["user"]` | contains `"C1.r1"`, and keys `"id"`, `"action"`, `"condition"`, `"sentences"`, `"description"`, `"exception_of"`, `"exception_subtype"`, `"chunk"` | A2-X46 |
| S1-148 | U3 | rules list `RULES_C1 + [exception rule C1.r2 with exception_of "C1.r1", subtype "staff"]` | JSON after the heading equals `json.dumps([r.to_dict() for r in rules], indent=1, ensure_ascii=False)`; the exception rule is present with `"exception_of": "C1.r1"` | A2-X46 |
| S1-149 | U3 | rule with `description=None`, `exception_of=None` | JSON has `null` for both | A2-X46 |
| S1-150 | U4 | `USR` for `CH2` | ends with `Write the draft for chunk C2 now. Reply with the JSON object only.` | F4.12 |
| S1-151 | U order | `USR` | positions: chunk text < `## O so far` < `## Rules from earlier chunks` < `Write the draft for chunk` | F4.12 |
| S1-152 | U | `USR` | blocks joined by one blank line (`"\n\n## O so far"` occurs exactly once) | F4.12 |
| S1-153 | `user_prompt` direct | `user_prompt(O, CH1, [])` | equals `build_request(O, CH1, [])["user"]` | F4.12 |
| S1-154 | `system_prompt` direct | `system_prompt(O)` | equals `build_request(O, CH1, [])["system"]` | F4.12 |
| S1-155 | B3 + request | `run_stage1([CH2], O, backend)` with a callable answer capturing `request` | the captured request equals `build_request(O, CH2, [])` | F4.12, F2.13 |
| S1-156 | B3 + request | `run_stage1([CH1, CH2], O, backend)`, C1 `D_NORULE_ITEM("S1")`, C2 callable capturing the request; separately `r1 = run_stage1([CH1], O, FakeBackend(<same C1 answer>))` | captured C2 request `== build_request(r1.o, CH2, r1.rules)` | F4.12, F4.13 |
| S1-157 | B6a | `[CH1]`, D_RULE("r1","S1") with `code_items: [IS_BIG("S1") with "derived_from": []]` (wrong list: draft B42 replaces it and logs) | `events` has an entry with `kind == "derived_from_replaced"`, `stage == "stage1"`, `chunk == "C1"`; `part` is a str containing `is_big` (the part format differs between `DraftWarning` and `CheckWarning`, so only containment is pinned) | F4.152, F4.13 |

## Trace

F4.12 -> S1-3, S1-4, S1-80, S1-100, S1-130, S1-140, S1-141, S1-142, S1-143, S1-150, S1-151, S1-153, S1-154, S1-155, S1-156
F4.13 -> S1-1, S1-2, S1-5, S1-12, S1-13, S1-16, S1-17, S1-20, S1-55, S1-66, S1-156, S1-157
F4.14 -> S1-91, S1-92, S1-102, S1-125, S1-126, S1-127
F4.19 -> S1-103
F4.20 -> S1-81, S1-104
F4.63 -> S1-105, S1-106, S1-107
F4.95 -> S1-114
F4.96 -> S1-116
F4.97 -> S1-116
F4.101 -> S1-111, S1-112, S1-117, S1-118, S1-120
F4.124 -> S1-122
F4.125 -> S1-122
F4.126 -> S1-122
F4.140 -> S1-114
F4.141 -> S1-114, S1-115
F4.147 -> S1-121
F4.154 -> S1-121
F4.156 -> S1-9, S1-10, S1-11, S1-19, S1-46, S1-47, S1-48, S1-49, S1-52, S1-53, S1-54
F4.157 -> S1-30, S1-43, S1-44
F4.158 -> S1-60, S1-61, S1-63, S1-64, S1-65, S1-66
F4.159 -> S1-67, S1-68, S1-69, S1-70, S1-71
F4.160 -> S1-71, S1-72, S1-73
F4.161 -> S1-62, S1-74, S1-75, S1-76
F7.27 -> S1-22, S1-23, S1-30..S1-42, S1-46, S1-50, S1-51, S1-56, S1-57
F7.29 -> S1-14, S1-15, S1-18, S1-35, S1-38, S1-45
F7.54 -> S1-123
F7.55 -> S1-123
F7.56 -> S1-21
F7.57 -> S1-123, S1-124, S1-128
F7.59 -> S1-114, S1-128, S1-129
F7.60 -> S1-121
F7.61 -> S1-122
F7.62 -> S1-116
F7.63 -> S1-116
F7.66 -> S1-24, S1-82..S1-90
F0.8 -> S1-21, S1-128
F2.13 -> S1-1, S1-3, S1-7, S1-100, S1-155
F2.14 -> S1-12, S1-14, S1-15
F4.19, F4.20, G4.1, G4.4, G4.5, G4.10, G7.6, G7.8, F7.31 (not owned, cited) -> see rows above
F4.160 backend refusal (B18) -> none: backend adapter, not testable at the stage 1 interface (S1-77)

F7.24, F7.21, F4.152 (draft_checks/draft, cited) -> S1-50, S1-51, S1-157

## Questions

Settled by this review (no longer open): designer Q1 (S1-38 detail is the Files string `no rules and no no_rule_reason`), Q2 (B6a: each class uses its own `to_dict`: `CheckWarning.to_dict(chunk)`, `DraftWarning.to_dict()` with its own `chunk`; tests see only the five-key dict), Q3 (a lost chunk runs no checks, so it adds no drop: S1-57), Q6 (the example is the section-2 worked example: S1-127), Q7 (global id: S1-19, S1-23), Q8 (exact drafts written), Q9 (S1-25 removed).

Q4: Does `Stage1Result.calls` (and `.partial.calls`) count the `complete` call that raised? Does `.partial.events` get an entry for the abort or pending? Not stated. Cases pin only `FakeBackend.calls`. Changes no guard, cost or run shape: lead decides and may add a case. (blocks: S1-61)
Q5: Is `names.RESERVED` read when `system_prompt` is called or at import? Not stated; no case pins it. Run shape only if the list ever changes at run time, which it does not: lead decides. (blocks: none; S1-110 removed)
Q10: `Outcome.warnings` holds the pre-round `normalize_draft` warnings, and `Applied.warnings` holds the warnings of the second `normalize_draft` call inside `apply_draft`. A `reason_with_rules` (or `bad_speaker`) warning can come out of both. Does stage1 drop duplicates? Affects only `warnings.jsonl` line count. Not guard, cost or run shape: lead decides; contract amendment request suggested (stage1 B6a or draft_checks `Outcome.warnings`). (blocks: exact counts in S1-18)
Q11: `dropped_rules[i]["id"]` is pinned to the global id (`DropRecord.global_id`) because build B13 merges these entries with Stage 2 entries that carry global rule ids and prints `DROPPED RULE <id>`. The stage1 contract does not say it. Amendment request suggested: add "global id" to the `dropped_rules` comment. (blocks: S1-19, S1-23 if overruled)
Q12: P10 says "section 2" of the lessons file. In `specs/question_style.md` section 2 is "The template" (with the worked example); the rules are section 1. S1-125 and S1-127 pin section-2 text. If the intent was section 1 (or both), S1-125 changes. Prompt only: lead decides. (blocks: S1-125, S1-127)

## Review (Opus)

Counts: fixed 42, added 1 (S1-157), removed 4 (S1-25, S1-109, S1-110, S1-115). Live cases: 131.

- Fixtures: O_BASE `renew_loan` had `kind: "tool"` (invalid; draft B17 would refuse every rule on it), no `refers_to` on the target arg, `target_source: "arg"` (invalid). Fixed to `write` / `refers_to: loan` / `foreign_key`. `IS_BIG` `value_type` was `bool` (not a value type): now `boolean`. `D_BADRULE` used a comparison (a parse error, not the unknown atom it claimed): now atom `no_such_item`.
- New exact fixtures: `RULE`, `IS_BIG`, `D_RUNNER_KEYS`, `STUB_CODE`, `Q_ITEM`, `Q_STUB`, `SUBTYPE`, `HELPER_OK`, `HELPER_BAD`, `HELPER_REC`, `D_STUB`, `D_TWO_FAULTS`, `D_ALL_PARTS`, `D_UNCHECKED_C1/C2`.
- S1-12, S1-15, S1-20, S1-21, S1-24, S1-42..S1-44, S1-55, S1-56, S1-63..S1-66, S1-70, S1-84, S1-145, S1-156: inputs made exact.
- S1-13, S1-46..S1-54: exact drafts and exact expectations (stub reason text checked by type only; the reason code belongs to draft_checks).
- S1-18: "one" became "at least one" (Q10).
- S1-19: event `part` was `rule:r1` (the `DraftProblem` form); `CheckWarning.part` is the global rule id, kind `part_dropped`. Full `dropped_rules` entry pinned.
- S1-23, S1-57: settled (global id; a lost chunk adds no drop).
- S1-38: detail pinned to the Files string.
- S1-61: `.partial.calls` unpinned (Q4).
- S1-91, S1-92, S1-127: the `quote_from` count was wrong (`quote_from` is an O key; the prompt example is the section-2 worked example). Now: no JSON object with a non-empty `rules`; one `patient_agreed_new_time`.
- S1-108: all members of the frozenset as whole words; S1-109 merged; S1-110 removed (read time not specified).
- S1-112: marks from `formula.BEGIN_MARK` / `END_MARK`, once each.
- S1-115 removed (intent wording, not a token).
- S1-125: phrases moved to section 2 (`in any words`, `Silence is not agreement`, `Second wording`).
- S1-130: P4 left out of the order chain (no fixed token); P5 uses `formula.BEGIN_MARK`.
- S1-140, S1-142: compare against `splitter.numbered`, not a hand-typed rendering.
- S1-157 added: an `Applied`/normalize warning (`derived_from_replaced`) reaches `events` (B6a had no case for the draft-side warnings).

Not covered on purpose: B18 (backend adapter, S1-77), B20 `DraftCheckError` from inside `check_and_fix` (no clean trigger through the public interface; S1-74/75 cover propagation).
