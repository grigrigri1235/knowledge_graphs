# Cases: stage2 (G2 lane), reviewed

Public interface only: `compile`, `check`, `write`, `load`, `bind_sources`.
Format per row: id | input | expected | source | `XG` if it needs a G1 function body.

## Setup notes (read first)
- G1 bodies (`O` lookups, `Chunk.id`, `ontology.wording_warnings`, `ontology.save`, `ontology.load`, `splitter.numbered`) are `NotImplementedError` in the skeleton. Stage 2 calls them through module attributes (lead seam rule). Tests fill them with the fakes below. That is not `XG`.
- Real G2 `formula` is used (`parse_condition`, `polarity`, `rename_negated`, `atoms`, `names_used`). So every `expr`, `skip` and condition in a case must be valid formula text (`args['k']`, `db('t', id)`, `db_all('t')`, `shown(...)`, `shown_all(...)`, `events(tool='x', ok=True)`).
- `XG` only for real `ontology.save` + `ontology.load` round trips (STG2-217). It goes in `tests/v5/test_stage2_xgroup.py`.
- Every stub fact, Stage 1 or Stage 2, has the B32 part shape. `stub.by` is `stage1` for an O-broken record, else `stage2`. `stub.reason` equals `Stub.reason` (Stage 2) or the O `broken_reason` (Stage 1). Part `about` holds the same reason.
- "Reaches" in B15/B19 is transitive over the closure (names in `expr`, `skip`, `test.item`, parent subtype). A code item whose expr names a code item that uses `args` has source `arguments`.
- A bare `db_field` binds by its `extra["type"]`; a subtype by the root type of its parent chain. `respond` binds nothing, so a respond rule that reaches a bare `db_field` or subtype makes that fact an `unbound name` stub.
- `sources` order is not given by the contract. Tests compare `sources` as a set, except STG2-71 and STG2-168 (contract examples).

## Fakes (`predicate_correctness/tests/v5/g2_fakes.py`)
One shared file. Test files import from it and never define their own `FakeO`. Stdlib, pytest and `v5` imports only.
Imports: `from v5.ontology import O, Type, Field, Subtype, Tool, Arg, Item, OProblem, OntologyFormatError`; `from v5.splitter import Chunk, Sentence`; `from v5.draft import Rule`; `from v5 import stage2`.

1. `FakeO(O)`: `@dataclass` subclass (gives `__init__` and `__eq__`). Fields in order: `domain: str`, `types: list`, `subtypes: list`, `tools: list`, `items: list`, `about: str | None = None`, `schema_version: int = 1`. Methods, each a first-match scan of the lists:
   - `tool(name)` by `name`; `tool_by_real(real)`: `original == real`, else `name == real` for a tool with `original is None`.
   - `item(name)`, `type(name)`, `subtype(name)`: by `name`, else `None`.
   - `kind(name)`: `"type"` if a type, `"subtype"` if a subtype, else `item.kind`, else `None`. Tools are never found.
   - `value_type(name)`: db_field → the type's field `value_type`; call_arg → the tool arg's `value_type`; target_id → the target arg's `value_type`; log_event, non_code, subtype → `"boolean"`; code → `extra["value_type"]`; else `None`.
   - `actions()` → `list(self.tools)` (respond is a `Tool` in `tools`, kind `respond`).
   - `unknown_effect_tools()` → `[t.original or t.name for t in tools if t.writes and t.effect is None]`.
   - `edges()` → `("subtype_of", s.name, s.parent)` per subtype, `("derived_from", i.name, n)` per item and name, `("test", s.name, s.test["item"])` per subtype with `test.item`; in that order.
   - `to_dict` is not overridden (real G1 body; only the XG test needs it).
2. Item builders, each returns a real `Item` (kind keys in `extra`):
   - `db_field(type, path)` → name `f"{type}__{path}"`, provenance `layer0`, `sentences=[]`, `derived_from=[]`, extra `{type, path}`.
   - `call_arg(tool, path)` → `f"{tool}__{path}"`; `target_id(tool)` → `f"{tool}__target"`, extra `{tool}`; `log_event(tool, arg=None, ok=True)` → `f"{tool}__ok_call"` or `f"{tool}__{arg}_ok_call"`, extra `{tool, arg, ok}`. All layer0.
   - `code(name, expr, sentences=("S1",), *, value_type="boolean", broken=False, broken_reason=None, about=None, derived_from=())` → provenance `added`, extra `{expr, value_type, broken, broken_reason}`.
   - `non_code(name, sentences=("S1",), *, question="Did the user ask?", second="Asked?", quote_from="user", key_args=(), skip=None, skip_value=None, on_unclear="block", broken=False, broken_reason=None, about=None)` → provenance `added`, extra holds every kind key. Lists are copied to `list`.
   - `subtype(name, parent, *, expr=None, item=None, sentences=("S9",), provenance="added", broken=False, broken_reason=None, about=None)` → real `Subtype`, `test={"expr": expr}` or `{"item": item}`.
3. `lib_o()` → a fresh `FakeO` for fixture LIB (below) on every call. Tests change it by editing its lists (`o.items.append(...)`, `o.item("no_fines").extra["broken"] = True`) before `compile`.
4. `FakeChunk(Chunk)`: `@dataclass(frozen=True)` subclass with extra field `cid: str = ""`. Properties `id` → `cid`, `sentence_ids` → ids of `sentences`. Builder `chunk(cid, *pairs)` with pairs `(sid, text)` → `FakeChunk(index=int(cid[1:]) - 1, title="", sentences=tuple(Sentence(i, t) for i, t in pairs), cid=cid)`. `lib_chunks()` → LIB chunks.
5. `rule(id, action, condition, sentences, *, description=None, exception_of=None, exception_subtype=None, chunk=None)` → real `Rule`; `chunk` defaults to `id.split(".")[0]`; `sentences` copied to `list`.
6. `fake_numbered(chunks)` → `"\n".join(f"{s.id} {s.text}" for c in chunks for s in c.sentences)`. Tests compare `c.policy_text == fake_numbered(chunks)`.
7. `patch_g1(monkeypatch, *, wording=())`: sets `v5.ontology.wording_warnings` → `lambda o: list(wording)`; `v5.splitter.numbered` → `fake_numbered`; `v5.ontology.validate` → raises `AssertionError("stage2 must not validate O")` (B55). Each stage2 test file has an autouse fixture that calls `patch_g1(monkeypatch)`; wording tests call it again with `wording=[OProblem("user_confirmed", "second", "wording", "second not shorter")]`.
8. `patch_o_io(monkeypatch)`: a dict store. `v5.ontology.save(o, path)` writes `json.dumps({"fake_o": o.domain}) + "\n"` to `path` and stores `copy.deepcopy(o)` under `str(Path(path).resolve())`. `v5.ontology.load(path)`: missing file → `FileNotFoundError`; text that is not JSON → raise `OntologyFormatError` with `.problems = ["bad json"]`; else return a deepcopy of the stored O for that path (copying a dir is not supported). Not patched in the XG file.
9. `compile_lib(rules, *, o=None, chunks=None, warnings=None)` → `stage2.compile(o or lib_o(), rules, chunks or lib_chunks(), warnings=warnings)`.

## Fixture LIB (built by `lib_o()`, `lib_chunks()`; cases say "LIB" and list only changes)
- Domain `library`, `about None`.
- Types: `loan` (id `loan_id`; fields `loan_id` string, `renewals` integer, `status` string, `active` boolean, `member_id` string; `foreign_keys {"member_id": "member"}`), `member` (id `member_id`; fields `member_id` string, `role` string, `tenure` integer; no fks).
- Tools in O order: `get_loan` (kind read, writes False; arg `loan_id` string refers_to `loan`), `renew_loan` (kind write, writes True, effect `update`, target_type `loan`, target_arg `loan_id`; arg `loan_id` refers_to `loan`), `open_loan` (kind write, effect `create`, target_type `loan`, target_arg None; arg `member_id` refers_to `member`), `respond` (kind respond; arg `text` string).
- Items in O order: layer-0 `loan__renewals`, `loan__status`, `loan__active`, `member__role`, `member__tenure` (db_field), `renew_loan__loan_id` (call_arg), `renew_loan__target` (target_id), `get_loan__ok_call` (log_event, arg None, ok True), `renew_loan__loan_id_ok_call` (log_event, arg `loan_id`, ok True); then added `under_renewal_limit` (code, `loan__renewals < 2`, S5), `no_fines` (code, `db_all('loan') == []`, S6), `user_asked_renew` (non_code, question `"Did the user ask to renew the loan?"`, second `"Asked renewal?"`, quote_from user, key_args [], skip `loan__renewals == 0`, skip_value True, on_unclear block, S6), `user_confirmed` (non_code, no skip, S7), `is_manager` (code, `args['role'] == 'm'`, S8).
- Subtypes: `staff_member` (parent `member`, test.expr `member__role == 'staff'`, S9, added), `senior_staff` (parent `staff_member`, test.expr `member__tenure > 5`, S9, added).
- Chunks: C1 sentences S1-S4, C2 sentences S5-S10. Texts `"Sentence <n>."`, except S5 `"A loan may be renewed twice."` and S9 `"Staff may renew without limit."`.
- Rule `C2.r1`: action `renew_loan`, condition `under_renewal_limit`, sentences [S5]. Rule `C2.r5`: action `renew_loan`, exception_of `C2.r1`, exception_subtype `staff_member`, condition `TRUE`, sentences [S9].
- Unless a case says otherwise, a rule is on `renew_loan`, and atoms used on `renew_loan` bind (`loan` via arg, `member` via fk).

---
## Slice 1: rules, ids, sentence checks, exceptions, folding, dispositions (B1-B13, B5, B8-B12)

| id | input | expected | source | XG |
|---|---|---|---|---|
| STG2-1 | LIB, rules [C2.r1] | `rule_set.rules[0].logic == "renew_loan IMPLIES (under_renewal_limit)"`; `condition` same as input | B1, F5.3, F9.7 | |
| STG2-2 | condition `under_renewal_limit  AND   no_fines` (odd spacing) | logic keeps the spacing word for word: `renew_loan IMPLIES (under_renewal_limit  AND   no_fines)` | B1, F5.3 | |
| STG2-3 | condition `under_renewal_limit AND no_fines` | facts keys `{under_renewal_limit, no_fines}`; each one boolean fact; `TRUE`/`FALSE` are not keys | B2, F5.4 | | (changed per ruling, 2026-12-19) |
| STG2-4 | condition `TRUE` | allowed; facts `{}`; one rule kept; logic `renew_loan IMPLIES (TRUE)` | B2 | | (changed per ruling, 2026-12-19) |
| STG2-5 | condition `FALSE` | rule kept, no facts, no drop, no stub (guard blocks it) | B2, G5.18 | | (changed per ruling, 2026-12-19) |
| STG2-6 | three rules in chunk order C1, C1, C2 | ids `"1","2","3"` as str (`type(id) is str`); `rule_ids == {"1":"C1.r1","2":"C1.r2","3":"C2.r1"}` | B3, B4, F5.5, F5.7 | |
| STG2-7 | rules C1.r1, C1.r2 (dropped for unknown action), C2.r1 | ids `"1"`, `"2"`: no gap; C2.r1 gets `"2"` | B3, F5.5 | |
| STG2-8 | rule list in a given input order (C2.r1 first, then C1.r1) | numbering follows input order, not sorted by chunk id | B3 | |
| STG2-9 | one kept rule `C3.r5` | entry keys exactly `id, rule_id, model_id, chunk, description, action, condition, logic, sentences, actions, folded`; `rule_id == model_id == "C3.r5"`; `chunk == "C3"`; `actions == [action]` | B4, F5.6, F5.9 | |
| STG2-10 | rule id `C3.r-5_a` (letters, digits, `_`, `-`) | kept and appears as written in `rule_ids` | F5.9 | |
| STG2-11 | rule with `action="nonexistent_tool"` | not in rules; `Drop(rule_id, chunk, "unknown action")` | B5 | |
| STG2-12 | rule with `action="respond"` (a valid O action) | kept (respond is an action), in `circuits["respond"]` | B6, B5 | |
| STG2-13 | LIB, rules on `renew_loan` and `get_loan` only | `action_names == ["get_loan","renew_loan","open_loan","respond"]` (all tools, O order, respond incl.); `circuits == {"get_loan":[..],"renew_loan":[..]}`, no `open_loan` key | B6, G5.14 | |
| STG2-14 | rules ids 1,2,3 all on `renew_loan` in order | `circuits["renew_loan"] == ["1","2","3"]` | B6 | |
| STG2-15 | rule `description=None` and rule `description="x"` | entry `description` is `""` and `"x"` | B7, G5.11 | |
| STG2-16 | rule citing `S99` (not in chunks) | dropped, reason `unknown sentence id`; also in `Compiled.drops`; no rule entry | B8, F5.16 | |
| STG2-17 | rule citing `[S5, S99]` | dropped whole, `unknown sentence id` | B8 | |
| STG2-18 | exception citing S99, parent fine | exception dropped `unknown sentence id`; parent kept with unfolded condition; `folded == []` | B8, F4.106, F5.16 | |
| STG2-19 | exception citing S99 | the drop is in `drops`, so the build treats it as a rule drop (assert `Drop.reason` and list membership) | B8, F4.106 | |
| STG2-20 | a sentence id from another chunk (C1 rule cites S5 which is in C2) | kept: check is "is a sentence of `chunks`", not "of its own chunk" | B8 | |
| STG2-21 | LIB, [C2.r1, C2.r5] | one rule only; condition `(under_renewal_limit) OR (staff_member AND (TRUE))`; logic `renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))`; `folded == ["C2.r5"]` | B10, F4.105, F5.10-F5.13 | |
| STG2-22 | same | exception rule `C2.r5` has no id, not in `rules`, not in `rule_ids` values | B10, F5.11 | |
| STG2-23 | exception condition `no_fines` (not TRUE) | condition `(under_renewal_limit) OR (staff_member AND (no_fines))` | B10, F5.17 | |
| STG2-24 | two exceptions E1 (`staff_member`, `no_fines`), E2 (`senior_staff`, `TRUE`) on `C2.r1`, input order P, E1, E2 | condition exactly `((under_renewal_limit) OR (staff_member AND (no_fines))) OR (senior_staff AND (TRUE))` (B10 applied once per exception, left to right; reviewer confirmed) | B10 | |
| STG2-25 | same two, input order P, E2, E1 | condition exactly `((under_renewal_limit) OR (senior_staff AND (TRUE))) OR (staff_member AND (no_fines))`; `folded == [E2, E1]` | B10, B12 | |
| STG2-26 | exception whose condition is `TRUE` | text kept, `(staff_member AND (TRUE))` present literally | B10 | |
| STG2-27 | plain rule, no `exception_of` | stays plain, `folded == []` | B11, F5.14, F4.107 | |
| STG2-28 | parent S5, exception S9 | parent `sentences == ["S5","S9"]` | B12 | |
| STG2-29 | parent cites [S9, S5], exception cites [S5, S2]; second variant parent [S10], exception [S9] | `sentences == ["S2","S5","S9"]`; variant `["S9","S10"]` (numeric order, not string order) | B12 | |
| STG2-30 | folded rule | the staff_member fact has `rules == [id of the parent]`; the parent id is in `rules` of every fact the exception used (`no_fines` too in STG2-23) | B12, G5.6 | | (changed per ruling, 2026-12-19) |
| STG2-31 | exception_of names a rule id that is not in the list | exception dropped `broken exception` | B9, F5.15 | |
| STG2-32 | exception listed before its parent in input | dropped `broken exception` (parent must be earlier) | B9 | |
| STG2-33 | exception_of points at another exception | dropped `broken exception` (parent is itself an exception) | B9 | |
| STG2-34 | exception action `get_loan`, parent action `renew_loan` | dropped `broken exception`; parent unfolded | B9 | |
| STG2-35 | `exception_subtype="nope"` (not an O subtype) | dropped `broken exception`; parent stays in force | B9, F5.15, F4.107 | |
| STG2-36 | `exception_subtype` names an O type (`member`), not a subtype | dropped `broken exception` | B9 | |
| STG2-37 | `exception_subtype=None` with `exception_of` set | dropped `broken exception` | B9 | |
| STG2-38 | parent has unknown action; its exception is fine | both dropped: parent `unknown action`, exception `broken exception` | B9, B5 | |
| STG2-39 | parent cites S99; exception fine | parent `unknown sentence id`, exception `broken exception` | B9, B8 | |
| STG2-40 | two exceptions, one valid, one broken | valid folds, broken dropped; `folded` lists only the valid one | B9, B10 | |
| STG2-41 | LIB with 3 sentences S1..S3 in chunk C1 (S1 cited by rule r1, S2 by exception r2 only, S3 by nobody) | dispositions in sentence order: S1 `rule`, S2 `exception`, S3 `no_rule`; every sentence exactly one | B13 | |
| STG2-42 | disposition `rule` entries | `rule_ids` = ids of kept rules that carry it; `model_rule_ids` = readable ids of the draft rules that cited it; `reason == ""` | B13, G5.14 | |
| STG2-43 | S9 cited by exception C2.r5 folded into C2.r1 | disposition S9 `exception`, `rule_ids ["1"]`, `model_rule_ids ["C2.r5"]`; S5 `rule` with `rule_ids ["1"]`, `model_rule_ids ["C2.r1"]` | B13, G5.6 | |
| STG2-44 | S5 cited by a plain rule dropped for `unknown action` and by nobody else | S5 `no_rule`, `reason == "rule dropped: unknown action"`, `rule_ids == []`, `model_rule_ids == ["<dropped id>"]` | B13 | |
| STG2-45 | S5 cited by a kept rule and a dropped rule | `rule`, `reason ""` (reason only when every citing rule dropped) | B13 | |
| STG2-46 | S6 cited by a rule and by an exception of another rule | `rule` wins over `exception` | B13 | |
| STG2-47 | `rules=[]` | no rules, `circuits == {}`, `rule_ids == {}`, all sentences `no_rule` with `reason ""`, `facts == {}`, `questions == {}`, no drops | B3, B13 | | (changed per ruling, 2026-12-19) |
| STG2-48 | rules passed as a non-list (e.g. `None`) or list of dicts | raises `Stage2Error` | Errors table | |
| STG2-49 | same input twice | `compile` is deterministic: the two `Compiled` have equal `rule_set`, `facts`, `questions`, `rule_table` | B41, B3 | |
| STG2-50 | `compile` does not mutate `o` | `o` equals a deep copy taken before | B55, Compiled.o | |
| STG2-212 | rule `C2.r1` cites [S5, S99] (only citer of S5); exception citing only S8 with a bad subtype | S5 `no_rule`, `reason "rule dropped: unknown sentence id"`; S8 `no_rule`, `reason "rule dropped: broken exception"`, `model_rule_ids` holds the exception id | B13, B8, B9 | |
| STG2-213 | S6 cited only by a respond rule dropped in the fixpoint (`mystery`) | S6 `no_rule`, `reason "rule dropped: respond rule names a Stage 2 stub"` | B13, B40 | |
| STG2-214 | every `Drop` from STG2-11, 16, 31, 123 | `rule_id` = readable id, `chunk` = the rule's `chunk`, `reason in REASONS` | Interface | |

---
## Slice 2a: facts, parts, polarity, twins, allow (B14-B31)

| id | input | expected | source | XG |
|---|---|---|---|---|
| STG2-51 | LIB, rule on `under_renewal_limit` | fact entry has exactly keys `item, kind, sources, parts, combine, blocking_value, rules, policy, missing, stub` | B14, Files | |
| STG2-52 | rule uses `under_renewal_limit` only | `facts` has only that name (no fact for names O has but no rule uses, e.g. `no_fines`) | B14, F5.18 | |
| STG2-53 | rule `no_fines` (code, expr `db_all('loan') == []`) | part `a` source `database`, `expr == "db_all('loan') == []"`, `question null`, `log_event null`, `about null`; `sources ["database"]`; `combine "a"` | B15, B16, F5.18, F5.24 | |
| STG2-54 | code item expr `len(events(tool='renew_loan', ok=True)) > 0` | source `event`; `expr` byte-equal to the O expr (O action name `renew_loan` kept, no real-name rewrite) | B15, B20, F4.153 (A2-X52) | |
| STG2-55 | rule `is_manager` (expr `args['role'] == 'm'`) | source `arguments` | B15 | |
| STG2-56 | three code items: `shown('loan', args['loan_id']) is None`, `shown_all('loan') == []`, `db_all('member') == []` | source `database` for each (one test, three items) | B15 | |
| STG2-57 | code item expr `1 + 1 == 2` | source `structure` | B15 | |
| STG2-58 | code item expr `len(events(tool='get_loan')) > 0 and db_all('loan') == []` | `event` (first match order: question, event, database, arguments, structure) | B15 | |
| STG2-59 | code item expr `user_confirmed and db_all('loan') == []` | source `question` (beats event/database) | B15 | |
| STG2-60 | code item expr `args['role'] == 'm' and db_all('loan') == []` | `database` beats `arguments` | B15 | |
| STG2-61 | layer-0 `db_field` `loan__active` as atom (rule on `get_loan`) | part `a` source `database`, `expr null`, `log_event null` | B15, F5.20 | |
| STG2-62 | layer-0 `call_arg` `renew_loan__loan_id` and `target_id` `renew_loan__target` as atoms of a `renew_loan` rule | source `arguments`, `expr null` | B15 | |
| STG2-63 | layer-0 `log_event` `get_loan__ok_call` (tool `get_loan`, arg null, ok true) as atom of a `renew_loan` rule | source `event`, `expr null`, `log_event == {"tool":"get_loan","arg":null,"ok":true}` (O action name) | B15, Files Part keys [S42] | |
| STG2-64 | subtype `staff_member` with `test.expr`, parent a type | one part `a`, expr = test.expr text; `combine "a"`; kind `subtype` | B16, F5.18 | |
| STG2-65 | subtype `managed` (parent `member`, `test.item = "is_manager"`, a code item) used as atom | part `a` `expr == "is_manager"` (bare name); source by B15 through the reached code item: `arguments` | B16, A2-X51 | |
| STG2-66 | `senior_staff` (parent subtype `staff_member`) | parts `a` and `p`; `p.expr == "staff_member"`; `combine == "p AND a"` | B16 | |
| STG2-211 | subtype `confirmed_member` (parent `member`, `test.item = "user_confirmed"`, a non_code item) used as atom | part `a` `expr == "user_confirmed"`, source `question`, `question == "K1"` (B19); `user_confirmed` gets a question entry with `facts == []`, `allow == {}` | B16, B15, B19, B44 | |
| STG2-67 | non_code item with skip (skip_value true) | parts `a` (source question, `question "K1"`, `expr null`) and `b` (expr = skip text, `question null`, `if_nonexistent false`); `combine "b OR a"` | B17, F5.19 | |
| STG2-68 | non_code item with skip, skip_value false | `combine "NOT b AND a"` | B17 | |
| STG2-69 | non_code item with no skip | only part `a`; `combine "a"` | B17 | |
| STG2-70 | only rule `NOT user_asked_renew` (skip set, blocking true) | `parts.a.if_nonexistent is True`; `parts.b.if_nonexistent is False` | B17, B21 | |
| STG2-71 | fact of `user_asked_renew` (skip on `loan__renewals`) | `sources == ["database","question"]` exactly as the contract example. Other tests compare `sources` as a set (order rule not in contract, see Review) | B15, B17 | |
| STG2-72 | skip text reaches another non_code item | the item is a Stage 2 stub, reason starts `skip reads a question`; no question entry | B18, F5.40 | |
| STG2-73 | code item reaching exactly one non_code item `user_confirmed` | part `question == "K<n>"` of that item; source `question` | B19, F5.40, G5.15 | |
| STG2-74 | code item reaching two non_code items | `question null`, source `question` | B19 | |
| STG2-75 | code item reaching no non_code item | `question null` | B19 | |
| STG2-76 | rule uses `under_renewal_limit` as positive atom | `blocking_value false`; part `a.if_nonexistent false`; `missing == "A missing or failed part takes the blocking value (false)."` | B21, B24, F5.26-F5.28 | |
| STG2-77 | rule `NOT under_renewal_limit` | fact blocking `true`; `a.if_nonexistent true`; `missing` text says `(true)` | B21, B24, B26 | |
| STG2-78 | `NOT NOT x` | positive, blocking false | B26 | |
| STG2-79 | `x AND y` / `x OR y` | both atoms positive, blocking false | B26, F5.23 | |
| STG2-80 | fact policy for item `under_renewal_limit` with own sentences [S5] used by a rule citing [S5,S6] | `policy == ["S5"]` (item's own sentences, unique, numeric) | B22, F5.21, G5.5 | |
| STG2-81 | layer-0 item `loan__active` (sentences empty) used by two `get_loan` rules citing [S5] and [S9,S2] | `policy == ["S2","S5","S9"]` | B22, F5.22 | |
| STG2-82 | fact `rules` | ids of kept rules whose logic atoms include it, sorted by int (`["2","10"]` not `["10","2"]`) with 10+ rules | B23, F5.21 | |
| STG2-83 | exceptions folded: atom used only in the exception | `rules` holds the parent id | B12, B23 | |
| STG2-84 | rule table top `facts` and `facts.json` for the same fact | `blocking_value`, `rules`, `sentences`(=policy) equal | B48, F5.21 | |
| STG2-85 | rule 1 (`renew_loan`) `under_renewal_limit`, rule 2 (`renew_loan`) `NOT under_renewal_limit` | base `under_renewal_limit` blocking false, `rules ["1"]`; twin `under_renewal_limit__bv_true` blocking true, `rules ["2"]`; rule 2 `logic == "renew_loan IMPLIES (NOT under_renewal_limit__bv_true)"`; rule 1 logic unrenamed | B27, B30, F5.26 | |
| STG2-86 | twin | full copy of base: same `item, kind, parts` shape, `policy`, `sources`, `combine`; own `blocking_value true`, `if_nonexistent true` (except skip part), `missing` with `(true)`, own `rules` | B28 | |
| STG2-87 | twin present | it is its own key in `facts` and in `predicates` (name `x__bv_true`); `predicates` keys == `facts` keys | B28, B49 | |
| STG2-88 | all rules use `NOT under_renewal_limit` | no twin key; base blocking true; logic keeps `NOT under_renewal_limit` (no rename without a twin) | B27, B30 | |
| STG2-89 | one rule `under_renewal_limit AND NOT under_renewal_limit` | `logic == "renew_loan IMPLIES (under_renewal_limit AND NOT under_renewal_limit__bv_true)"`; base blocking false, twin blocking true; `condition` keeps the original; `Compiled.warnings` has an entry with `kind == "both_polarity"`, `stage == "stage2"` | B29, B30, F5.39 | |
| STG2-90 | rule table for STG2-89 | `polarity` values only `positive`/`negative`; no `both`; `blocking_values` lists only `[false]` or `[true]`, never `[false,true]` | B26, B29, A2-X53 | |
| STG2-91 | rule table polarity words | positive atom → `"positive"`, atom under NOT → `"negative"` (file words, not `pos`/`neg`) | B26 | |
| STG2-92 | only rule `NOT (NOT (NOT under_renewal_limit))` | polarity `negative`, blocking true, no twin | B26, B30 | |
| STG2-93 | `condition` for a rule with renamed atom | `condition` unchanged, `logic` renamed | B30 | |
| STG2-94 | STG2-85 rules plus an O code item named `under_renewal_limit__bv_true` | `check(c)` returns at least one problem | B30, B54(j) | |
| STG2-95 | question item `user_asked_renew` used positive | its entry has `allow == {"user_asked_renew": True}` (= not blocking false) | B31, F5.39 | |
| STG2-96 | question item used with NOT | `allow == {"<fact>": False}` | B31 | |
| STG2-97 | rule 1 `user_confirmed`, rule 2 `NOT user_confirmed` | K entry `allow == {"user_confirmed": True, "user_confirmed__bv_true": False}`; `facts == ["user_confirmed", "user_confirmed__bv_true"]` | B31, B45 | |
| STG2-98 | one rule `user_confirmed AND NOT user_confirmed` | entry `allow == {}`; `facts` still lists base and twin | B29, B31, G5.13 | |
| STG2-99 | (removed: a non_code fact is never a stub alone; covered by STG2-104 and STG2-146) | | | |
| STG2-100 | non_code item that no kept rule names | no question entry, no K id | B31, B44 | |

---
## Slice 2b: stubs, fixpoint, bind_sources (B32-B43, B36)

| id | input | expected | source | XG |
|---|---|---|---|---|
| STG2-101 | `no_fines` with `broken=True, broken_reason="bad expr"`, rule `no_fines` on `renew_loan` | one part `a`: source `structure`, `expr == "v5_broken('no_fines')"`, `question null`, `about == "bad expr"`, `if_nonexistent` = blocking value; `combine "a"`; `sources ["structure"]`; `stub == {"reason": "bad expr", "by": "stage1"}`; `kind "code"` | B32, F5.32, F7.12 | |
| STG2-102 | broken subtype | same stub shape as STG2-101, `kind "subtype"` | B32 | |
| STG2-103 | stage1-broken item | NOT in `Compiled.stubs` (that list holds Stage 2 stubs only) | B42 | |
| STG2-104 | `user_asked_renew` broken (rule on `renew_loan` uses it and `user_confirmed`) | no entry for `user_asked_renew`; `user_confirmed` is `K1` (gapless) | B34, F7.14, F5.31 | |
| STG2-105 | code item whose `expr` names broken item `no_fines` | whole stub, `stub.by == "stage2"`, part as STG2-101 with its own name, `Stub.reason` starts `reaches broken no_fines` | B33, F5.33, F7.13 | |
| STG2-106 | chain: A names B names broken C | A and B both stubs (any depth) | B33, F5.33 | |
| STG2-107 | non_code item with `skip` naming broken item | stub `reaches broken <n>` | B33, F5.33 | |
| STG2-108 | non_code item with `key_args` naming a broken code item (O not validated, B55) | stub `reaches broken <n>` | B33 | |
| STG2-109 | subtype whose parent subtype is broken | stub | B33 | |
| STG2-110 | subtype with `test.item` broken | stub | B33 | |
| STG2-111 | kept rule reading a stub fact (non-respond action) | rule stays in `rules`, not in drops (it blocks at run time) | B39, F5.35 | |
| STG2-112 | rule atom `loan__active` on `get_loan` (one arg `loan_id`→`loan`) | fact compiled normally, `stub null`, not in `Compiled.stubs` | B35, B36 | |
| STG2-113 | rule atom `loan__active` on `open_loan` (no arg to `loan`; effect create) | fact is a stub (B32 shape, `by "stage2"`), `Stub.reason` starts `unbound name`; rule kept | B35, F5.31 | |
| STG2-114 | LIB plus read tool `swap_loans` (args `loan_id`, `other_loan_id`, both `refers_to loan`); rule atom `loan__active` on `swap_loans` | stub `unbound name` (2 binds) | B35, B36 | |
| STG2-115 | atom `loan__active` in a `get_loan` rule (bound) and an `open_loan` rule (unbound) | one fact, a stub, `rules` lists both ids | B35 | |
| STG2-116 | log_event item `renew_loan__loan_id_ok_call` (tool `renew_loan`, arg `loan_id`, ok true) as atom of an `open_loan` rule | stub `unbound name` (`loan` not bindable at `open_loan`) | B35 | |
| STG2-117 | atom name that is neither an O item nor subtype (`mystery`) | fact `item "mystery"`, `kind "code"`, stub reason starts `unknown name`, `policy` = sentences of the kept rules using it; in `Compiled.stubs` | B37, A2-X54 | |
| STG2-215 | each Stage 2 stub kind (`unbound name` STG2-113, `unknown name` STG2-117, `skip reads a question` STG2-72, `kept skip value is blocking` STG2-119) | fact has the B32 shape with its own name: one part `a`, source `structure`, `expr "v5_broken('<name>')"`, `combine "a"`, `sources ["structure"]`; `stub == {"reason": Stub.reason, "by": "stage2"}`; part `about == Stub.reason` | B32, B33, Files | |
| STG2-216 | rule `NOT mystery` on `renew_loan` | stub fact `blocking_value true`, `a.if_nonexistent true`, `missing` says `(true)` | B21, B26, B37 | |
| STG2-118 | Stage 2 stubs of: added code item (unbound, e.g. `under_renewal_limit` on `open_loan`), layer-0 `loan__active` (unbound), unknown name `mystery` | `counts_in_rate` True, False, False | B42 | |
| STG2-119 | `user_confirmed` with `skip None`, `skip_value True`; rule 1 `user_confirmed`, rule 2 `NOT user_confirmed` (both `renew_loan`) | twin blocking true == skip_value → base and twin are stubs, `Stub("user_confirmed", reason starts "kept skip value is blocking", True)`; no question entry | B38, F4.151, F7.53 | |
| STG2-120 | same item, only positive rules (blocking false), skip_value True | not stubbed | B38 | |
| STG2-121 | cleared skip, skip_value False and positive rules only | stubbed (blocking false == skip_value) | B38 | |
| STG2-122 | `user_confirmed` cleared skip with `skip_value False`; rule 1 `user_confirmed`, rule 2 `NOT user_confirmed` (base blocking false == skip_value, twin true) | base and twin both stubbed ("any of its facts"), one `Stub` | B38, B42 | |
| STG2-123 | respond rule `mystery` (only use) | rule dropped, `Drop.reason == "respond rule names a Stage 2 stub"`; no rule entry | B40, F5.36, F7.17 | |
| STG2-124 | respond rule `no_fines` with `no_fines` broken in O | `Drop.reason == "respond rule names a stub"` | B40 | |
| STG2-125 | respond rule `under_renewal_limit` (closure reaches bare `loan__renewals`; `respond` binds nothing) | `under_renewal_limit` is an `unbound name` stub; rule dropped `respond rule names a Stage 2 stub` | B35, B36, B40 | |
| STG2-126 | respond rule P `mystery` with a valid exception E (subtype `staff_member`, respond) | P dropped with `respond rule names a Stage 2 stub`; neither P nor E has a rule entry. Do not assert whether E has its own `Drop` (contract open, see Review) | B40 | |
| STG2-127 | rules: 1 `renew_loan` `under_renewal_limit`, 2 respond `no_fines AND mystery`, 3 `get_loan` `loan__active` | rule 2 dropped; `no_fines` has no fact entry; ids `"1","2"` (old rule 3 is `"2"`) | B3, B40 | |
| STG2-128 | rule 1 `renew_loan` `under_renewal_limit`; rule 2 respond `NOT under_renewal_limit AND mystery` | rule 2 dropped; no twin key; `under_renewal_limit` blocking false | B41 | |
| STG2-129 | `user_confirmed` cleared skip (`skip None`, `skip_value True`); rules R1 `renew_loan` `NOT user_confirmed`, R3 `respond` `user_confirmed`; run both input orders | round 1: twin blocks with true → item stubbed; round 2: R3 drops (`respond rule names a Stage 2 stub`). Final: only R1 kept, logic `renew_loan IMPLIES (NOT user_confirmed)` (no twin left), fact `user_confirmed` stub `by "stage2"`, blocking true. Same drops/stubs (by readable id) in both orders | B38, B40, B41 | |
| STG2-130 | fixpoint cap | no test: valid input cannot reach the cap (stubs and drops only grow). The code reviewer checks the cap and the `Stage2Error` | B41 | |
| STG2-131 | `Compiled.stubs` | one entry per name even when many rules use it | B42 | |
| STG2-132 | a Stage 2 drop | the chunk is not reported incomplete: `Compiled` has no chunk-incomplete flag; no warning of kind `incomplete` | B42 | |
| STG2-133 | question site with empty window shape (non_code item with `on_unclear allow`, no special) | not stubbed, no "no allows" stub | B43, F5.38 | |
| STG2-134 | `bind_sources(LIB, "get_loan", "loan")` | `[Bind("arg","loan_id",None)]` | B36 | |
| STG2-135 | `bind_sources(LIB, "renew_loan", "loan")` | one Bind via arg | B36 | |
| STG2-136 | LIB plus read tool `get_loans` (arg `loan_ids`, `value_type "list"`, `refers_to loan`); `bind_sources(o, "get_loans", "loan")` | `[]` | B36 | |
| STG2-137 | `bind_sources(LIB, "open_loan", "member")` | `[Bind("arg","member_id",None)]` | B36 | |
| STG2-138 | `bind_sources(LIB, "renew_loan", "member")` (update, target `loan`, fk `member_id`→`member`) | `[Bind("fk", "loan_id", "member_id")]` | B36 | |
| STG2-139 | `bind_sources(LIB, "get_loan", "member")` | `[]` (read: rule 1 only) | B36 | |
| STG2-140 | `bind_sources(LIB, "open_loan", "loan")` | `[]` (create: no rule 2) | B36 | |
| STG2-141 | LIB with `loan.foreign_keys` also `co_member_id`→`member`; `bind_sources(o, "renew_loan", "member")` | 2 binds, both via `fk`, fields `{member_id, co_member_id}` (compare as set) | B36 | |
| STG2-142 | LIB with `renew_loan` also arg `member_id` refers_to `member`; `bind_sources(o, "renew_loan", "member")` | `[Bind("arg", "member_id", None)]` only | B36 | |
| STG2-143 | `bind_sources(LIB, "respond", anything)` | `[]` | B36 | |

---
## Slice 3: questions, rule table, files, check, write, load (B44-B55)

| id | input | expected | source | XG |
|---|---|---|---|---|
| STG2-144 | two non_code items used by kept rules, O order `user_asked_renew`, `user_confirmed` (rules in reverse order of use) | ids `K1` = `user_asked_renew`, `K2` = `user_confirmed` (O item order, not rule order) | B44, F5.19, G5.2 | |
| STG2-145 | a stub non_code item between two good ones | ids stay gapless `K1`, `K2` | B44, B34 | |
| STG2-146 | a non_code item reached only through the closure of a kept rule's code item | gets a question entry | B44 | | (changed per ruling, 2026-12-19) |
| STG2-147 | question entry keys | exactly `id, item, facts, question, second, quote_from, key_args, on_unclear, skip, skip_value, allow, text_sha256`; `id == key` | B45, Files | |
| STG2-148 | entry values | `question` = O item's question text unchanged; `second`, `quote_from`, `key_args`, `on_unclear`, `skip` copied from O | B45, F5.30, F5.41 | |
| STG2-149 | item with skip, skip_value true | entry `skip_value true` | B45 | |
| STG2-150 | `user_confirmed` with `skip None`, `skip_value True`, used positive only (blocking false, so not stubbed) | entry `skip null`, `skip_value null` | B45, B38, A2-X55 | |
| STG2-151 | item with twin | `facts` lists both names, sorted | B45 | |
| STG2-152 | stub facts of an item | not in entry `facts` | B45 | |
| STG2-153 | `text_sha256` | equals sha256 hex of `json.dumps(entry_without_key, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode("utf-8")`; non-ASCII question text (e.g. `é`) hashed unescaped | B46, G5.2 | |
| STG2-154 | change `second` text | hash differs | B46 | |
| STG2-155 | question item with `derived_from` set | no fact part mentions `key_args`; `derived_from` not copied to entry | B47, F5.41 | |
| STG2-156 | non_code skip entry text | `skip` text equals fact part `b.expr` exactly (no rewrite; item reaches `events(tool='renew_loan')` unchanged) | B20, B54(l), F4.153 | |
| STG2-157 | wording fault (monkeypatched `wording_warnings` returns an `OProblem(record="user_confirmed", field="second", ...)`) | `Compiled.warnings` has a dict `{stage:"stage2", chunk, part, kind:"wording", detail}` with detail naming `user_confirmed`; question entry still present | B25, F5.29 | |
| STG2-158 | `warnings=[]` passed | same warning appended to that list too; also present in `Compiled.warnings` | B25, F5.29 | |
| STG2-159 | no wording faults | no `wording` warning; `compile(..., warnings=None)` works | B25 | |
| STG2-160 | warning dict keys | exactly `stage, chunk, part, kind, detail`, `stage == "stage2"` | Compiled.warnings | |
| STG2-161 | rule table row keys | `id, rule_id, action, facts, polarity, blocking_values, cited_sentences`; `facts` sorted; `cited_sentences` = the rule's `sentences` (after fold) | B48, F5.25 | |
| STG2-162 | rule table top on a compile with a twin and a stub | keys `version (1), domain, rules, facts, counts`; `counts.rules == len(rules)`, `counts.facts == len(facts)` (twins included), `counts.twins` = number of `__bv_true` facts, `counts.stubs` = facts with `stub` not null (reviewer reading, see Review) | B48, Files | |
| STG2-163 | rule_set.predicates entry | `{name, description, source}`; `description` = item `about` or `""`; `source` = fact `sources` | B49, G5.1 | |
| STG2-164 | rule_set `flags`, `sentences`, `domain` | `flags == {"a":True,"b":True,"label":"v5"}`; `sentences` = every sentence of chunks `{id,text}` in order; `domain == o.domain` | B50, G5.1 | |
| STG2-165 | rule_set top keys | exactly `flags, domain, rules, rule_ids, predicates, action_names, circuits, sentences, dispositions` | Files | |
| STG2-166 | `facts.json` top | `schema_version 1`, `domain`, `facts` | Files | |
| STG2-167 | `questions.json` top | `schema_version 1`, `domain`, `questions` | Files | |
| STG2-168 | LIB O, chunks `[chunk("C2", ("S5","A loan may be renewed twice."), ("S9","Staff may renew without limit."))]`, rules [C2.r1, C2.r5] | `rule_set` equals the contract `rule_set.json` example exactly; `rule_table` equals the contract `rule_table` example; `facts.json` entries for `under_renewal_limit` and `staff_member` equal the contract example | F5.8, F5.13, Files | |
| STG2-169 | code fills bookkeeping | fact `rules`, `policy`, `blocking_value`, `missing` present on every fact | F2.20, F5.22 | |
| STG2-170 | `compile` never calls a model or evaluates | pass an `O` whose items have `expr` that would raise if run (e.g. `1/0`); `compile` returns | F2.16, Intro | |
| STG2-171 | `check(compile(LIB ok))` | `[]` | B54 | |
| STG2-172 | check on example with twins, stubs, questions, folded exception | `[]` | B54 | |
| STG2-173 | `check` on `Compiled` with an unknown extra key in `rule_set` | problem string mentioning the key | B54(a), Files | |
| STG2-174 | missing required key in a Rule entry | problem | B54(a) | |
| STG2-175 | `rules[i].id` as int `1` instead of `"1"` | problem (type) | B54(a), F5.5 | |
| STG2-176 | logic atom not in `facts` | problem | B54(b) | |
| STG2-177 | `predicates` has an extra name or lacks one | problem | B54(b) | |
| STG2-178 | three tampers, one test each: `logic` without `IMPLIES`; action not in `action_names`; unparseable condition (`a AND (`) | at least one problem each | B54(c) | |
| STG2-179 | duplicate rule ids, `rule_ids` entry missing, `circuits` listing a bad id | problem each | B54(d) | |
| STG2-180 | fact `rules` differs from rule table facts membership | problem | B54(e) | |
| STG2-181 | fact `blocking_value` differs from table | problem | B54(e) | |
| STG2-182 | fact `policy` empty or has unknown sentence id | problem | B54(e), B54(g) | |
| STG2-183 | rule table lists `[false, true]` for a fact | problem | B54(f), A2-X53 | |
| STG2-184 | rule sentence id not in `sentences` | problem | B54(g) | |
| STG2-185 | a sentence with no disposition, or two | problem | B54(g) | |
| STG2-186 | `combine` uses an undeclared part id | problem | B54(h) | |
| STG2-187 | a declared part never used by `combine` | problem | B54(h) | |
| STG2-188 | part `source` not in the fact's `sources` | problem | B54(h) | |
| STG2-189 | part `question` id not in `questions` | problem | B54(i) | |
| STG2-190 | question entry `facts` names a missing fact, or `allow` key not in `facts` | problem | B54(i) | |
| STG2-191 | fact named like an action (`renew_loan`) | problem | B54(j) | |
| STG2-192 | fact name with upper case | problem | B54(j) | |
| STG2-193 | tamper with a question's text after compile | `text_sha256` mismatch problem | B54(k) | |
| STG2-194 | entry `skip` text differs from the fact's `b.expr` | problem | B54(l) | |
| STG2-195 | several faults at once | `check` returns one string per problem, a list of `str`; never raises (also on `Compiled` with `rule_set={}`) | B54 | |
| STG2-196 | `patch_o_io`; `write(c, tmp/"new"/"compiled")`, dir missing | creates dir; returns 6 `Path`s; names `rule_set.json, facts.json, questions.json, rule_table_library.json, O.json, policy.txt` | B51, F5.1, C5.1 | |
| STG2-197 | `patch_o_io`; `write` with a non-ASCII sentence (`é`) | each JSON file text == `json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"`; `é` raw in the file; list order kept | B51 | |
| STG2-198 | `patch_o_io`; `write` twice to two dirs | the four Stage 2 JSON files and `policy.txt` byte-identical | B51, G5.16 | |
| STG2-199 | `patch_o_io`; `policy.txt` | text == `c.policy_text` plus one trailing `\n` | B51, Files | |
| STG2-200 | `patch_o_io`; `write` on a `Compiled` where `check` is non-empty | still writes all six files | B52, G5.10 | |
| STG2-201 | `patch_o_io`; `write` with `other.txt` already in `out_dir` | `other.txt` untouched | B51 | |
| STG2-202 | `patch_o_io`; `load(out)` after `write(c, out)` | `rule_set`, `facts`, `questions`, `rule_table`, `policy_text` equal `c`'s (policy_text with or without the trailing newline: compare `.rstrip("\n")`); `o == c.o`; `drops == [] and stubs == [] and warnings == []` | B53, G5.16 | |
| STG2-203 | `patch_o_io`; `load` with one file deleted (parametrize over the six names) | `CompiledFormatError`, `.problems` non-empty list of str | B53, G6.14 | |
| STG2-204 | `patch_o_io`; bad JSON in `facts.json` | `CompiledFormatError` | B53 | |
| STG2-205 | `patch_o_io`; `rule_set.json` top level is a list | `CompiledFormatError` | B53 | |
| STG2-206 | `patch_o_io`; well-shaped files with a cross-file problem (a fact's `rules` edited) | no error: `load` does not run `check` | B53 | |
| STG2-207 | `patch_o_io`; `O.json` missing and `facts.json` bad | `CompiledFormatError`; `problems[0]` mentions `O.json` | B53 | |
| STG2-208 | `load` of a missing dir | `CompiledFormatError` | B53 | | (changed per ruling, 2026-12-19) |
| STG2-209 | O with a duplicate item name and a read tool with `writes=True`; `patch_g1` makes `v5.ontology.validate` raise | `compile` returns, `check` does not raise and has no problem about O | B55 | |
| STG2-210 | `compile` return type | `Compiled` with all nine fields; `Drop`/`Stub` frozen (assign raises `FrozenInstanceError`); `REASONS` tuple has the five contract strings | Interface | |
| STG2-217 | real `ontology.save` + `ontology.load` (no `patch_o_io`): `load(out)` after `write(c, out)` | `load(out).o.to_dict() == c.o.to_dict()`; other fields as STG2-202 | B51, B53 | XG |

## Trace
F4.105 → STG2-21, 24, 26, 25
F4.106 → STG2-16, 18, 19
F4.107 → STG2-27, 35
F4.151 → STG2-119, 120, 121, 122, 129
F4.153 → STG2-54, 156
F5.1 → STG2-196, 217 (XG)
F5.2 → STG2-171, 172, 173, 174, 195
F5.3 → STG2-1, 2
F5.4 → STG2-3
F5.5 → STG2-6, 7, 175
F5.6 → STG2-9
F5.7 → STG2-6
F5.9 → STG2-9, 10, 11
F5.10 → STG2-21
F5.11 → STG2-22
F5.12 → STG2-21, 26
F5.13 → STG2-21, 168
F5.14 → STG2-27
F5.15 → STG2-31, 35
F5.16 → STG2-16, 18
F5.17 → STG2-23
F5.18 → STG2-51, 52, 53, 64, 65, 211
F5.19 → STG2-67, 144
F5.20 → STG2-53, 61, 63
F5.21 → STG2-80, 82, 84
F5.22 → STG2-81, 169
F5.23 → STG2-79
F5.25 → STG2-161
F5.26 → STG2-76, 85
F5.27 → STG2-76
F5.28 → STG2-76, 77
F5.29 → STG2-157, 158
F5.30 → STG2-148
F5.31 → STG2-104, 113, 117, 116, 125, 215
F5.32 → STG2-101, 215
F5.33 → STG2-105, 106, 107
F5.34 → STG2-101 (items layer-0 never broken: STG2-61, 62, 63 compile normally)
F5.35 → STG2-111
F5.36 → STG2-123, 125, 126, 213
F5.38 → STG2-133
F5.39 → STG2-89, 95, 96, 98
F5.40 → STG2-72, 73
F5.41 → STG2-64, 67, 148, 155, 211
F7.12 → STG2-101
F7.13 → STG2-105
F7.14 → STG2-104
F7.17 → STG2-123, 213
F7.53 → STG2-119, 129
F2.16 → STG2-170
F2.20 → STG2-169
F9.7 → STG2-1
F5.24 context → STG2-53
F5.8 context → STG2-168

## Review (Opus case reviewer, 2026-12-19)
Rulings on the designer's open items:
- Fold string for two exceptions: B10 is applied once per exception, left to right. STG2-24 string confirmed; STG2-25 now has its exact string.
- `Stub.counts_in_rate` for `unknown name`: False (no O record, so not an added record). STG2-118 made concrete.
- `bind_sources`: non-list = `Arg.value_type != "list"`; via fk `arg` = the tool's `target_arg`, `field` = the fk field path of the target type (`Type.foreign_keys` key). STG2-136..142 made concrete on LIB.
- STG2-130 (fixpoint cap): no test. Valid input cannot reach the cap. The code reviewer checks it.
- `FakeO` accepted (lead seam rule). Setup notes rewritten; `## Fakes` added.

Changed:
- Fixture LIB: real layer-0 names (`loan__active` replaces `loan_active`; `loan__renewals`, `member__role`, `member__tenure` added as db_field items, so code exprs reach real items); `no_fines` expr now valid formula text (`db_all('loan') == []`); `is_manager` uses `args['role']`; S10 added to C2; respond is a `Tool` of kind `respond`.
- XG: STG2-196..208 are no longer XG. They use `patch_o_io` (fake `ontology.save`/`load`). Only STG2-217 (real round trip) is XG.
- STG2-65: `test.item` must not be a db_field. Now a code item (source `arguments`). New STG2-211 covers a non_code `test.item` (ontology B49 requires non_code; B15 then gives `question`).
- STG2-101: adds `about == broken_reason` and `stub.reason == broken_reason`.
- STG2-125: the designer's "item → skip → broken" case had two possible drop reasons. Replaced by a respond rule reaching a bare db_field (respond binds nothing).
- STG2-126: no longer asserts whether a folded exception of a respond-dropped rule gets its own `Drop` (contract open).
- STG2-129: concrete 2-round cascade with exact final state.
- Made concrete: 24, 25, 29, 53-63, 70, 85, 88, 89, 92, 94, 97, 98, 104, 108, 112-116, 118, 119, 122-124, 127, 128, 136-142, 150, 162, 168, 178, 196-209.
- STG2-168 now compares whole `rule_set` and `rule_table` with the contract examples (exact chunks given).
- STG2-209 now proves B55 by making `ontology.validate` raise.
- STG2-99 removed (cannot happen; covered by STG2-104, 211).
- Added: STG2-211 (test.item non_code), 212 (dispositions of B8/B9 drops), 213 (disposition of a respond drop), 214 (Drop fields), 215 (B32 shape for every Stage 2 stub kind), 216 (stub blocking value from polarity), 217 (XG round trip).
- Slice 2 split into 2a (STG2-51..100, 211) and 2b (STG2-101..143, 215, 216).

Final slice sizes: 1 = 53 cases (1-50, 212-214); 2a = 50 (51-98, 100, 211); 2b = 45 (101-143, 215, 216); 3 = 68 (144-210, 217; 217 goes in `test_stage2_xgroup.py`).
Open, sent to `RB/p2/g2/amendment_requests.md`: `sources` order; transitive "reaches"; `both_polarity` emitter and shape; `Compiled.stubs` after a respond drop; `Drop` for exceptions of a respond-dropped rule; `counts` definitions; `reason` when citing rules dropped for different reasons; stubs recomputed or kept across fixpoint rounds.

## Review-1 additions (lead, 2026-12-19)
Tests: `predicate_correctness/tests/v5/test_stage2_review1.py`. Item 8 (fixpoint cap) has no black-box test; STG2-226 only checks normal convergence.

| id | input | expected | source | XG |
|---|---|---|---|---|
| STG2-218 | LIB; `renew_loan: loan__active`, `respond: loan__active` | respond rule dropped; `loan__active` in `stubs`; its fact `stub` not null | B35, B40, B41 | |
| STG2-219 | `respond: zzz_unknown` plus a good rule | respond rule dropped; `stubs` lists `zzz_unknown` (reason `unknown name`); no fact for it | B37, B40, B42 | |
| STG2-220 | same O twice: kind keys as attributes (empty `extra`) vs in `extra`; one broken item | identical facts, questions, rule_set, rule_table, and written bytes; broken item is a stub; `expr` not null; skip part `b` kept | B17, B32 | |
| STG2-221 | non_code `q_skipq` whose skip reads a question; rule uses `q_skipq` | `q_skipq` in stubs; no question entry; `check` names nothing about `q_skipq` (reading atom not asserted) | B18, B34, B44 | |
| STG2-222 | `check` on a valid set with a log_event and a stub fact; 34 single tampers: bad `flags`; `schema_version`/`version` not int 1; `domain` not text; extra or missing key in predicate, sentence, disposition, table fact, counts, stub, log_event entries; bad disposition/`kind`/`quote_from`/`on_unclear`/`by` enum; `"false"` string for `blocking_value`, table `blocking_value`, `if_nonexistent`, `allow`, `skip_value`; part `question` not `K<n>` | valid set `[]`; each tamper gives at least one problem | B54a | |
| STG2-223 | table fact `rules` or `sentences` differ from facts; table fact removed or added | each gives a problem; unaltered `[]` | B54e, B48 | |
| STG2-224 | policy text ending `\n`, `\n\n`, or none; write then load (fake O io) | `load(...).policy_text` equals original exactly | B51, B53 | |
| STG2-225 | condition that does not parse; `formula.polarity` patched to return an unmappable word | `compile` raises `Stage2Error` | Errors | |
| STG2-226 | normal rules including a respond drop | `compile` returns without error | B41 | |
| STG2-227 | tool `reply` kind respond reaching a stub; tool `respond` with kind `read` reaching a bound `db_field` | `reply` rule dropped (`respond rule names a Stage 2 stub`); `respond` rule kept, no drops or stubs | B35, B40 | |
| STG2-228 | broken code item reaching non_code `user_confirmed`, plus live `user_asked_renew` | only `user_asked_renew` has a question entry; no entry with empty `facts` | B34, B44 | |
| STG2-229 | part `if_nonexistent` flipped; skip part `b` set true | `check` problem each | B21, B54 | |
| STG2-230 | `allow[f]` flipped from `not blocking_value` | `check` problem | B31, B54 | |
