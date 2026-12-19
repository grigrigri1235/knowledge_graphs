# Cases: end-to-end lane (prefix E2E)

Contracts: `build`, `guard`, `replay`, `questions`, `backends`, `paid_gate`, `envload`, `state`, `stage2`. Public interfaces only.
Fakes only at the LLM seam. Everything else is real: envload, tagger parse, stage0, splitter, stage1, draft, draft_checks, formula, helpers, stage2, state, window, questions, fact_eval, guard, replay.
51 cases: A 17 (001-017), B 8 (018-025), C 7 (026-032), D 19 (033-051).

## Harness (all slices)

| name | what | seam |
|---|---|---|
| `paid_gate` | session fixture from `tests/v5/conftest.py` (already installed with the five `forbid_reads` fragments). Every case: `n0 = paid_gate.count()` first, `assert paid_gate.count() == n0` last. Cases marked **PG!** refuse on purpose: wrap in try/finally and call `paid_gate.reset_counter()` after. | paid_gate B20, B23 |
| `build(domain, env_root, policy_path, drafts, tags, out)` | `run_build(BuildConfig(domain, out_dir=out, policy_path, env_root, tags_path=tags, backend="canned", drafts_dir=drafts))`. Not `--smoke`. A chunk with no draft file gets the no-rule draft (build B38), so B/C only write drafts for chunks that carry rules. | build B38 |
| drafts dir | `<chunk id>.json` in the draft shape of `draft.md` Files. `tags.json` is a tagger answer `{"tools":[…]}`. Chunk ids are found at test time with the real `splitter.split` (title and sentence prefix lookup), never hard-coded for B/C. | backends S4 |
| tag table | `--tags` shape: `{"<real tool>": "read"}` or `{tag, target_arg, target_type}`. Default for all cases. Case E2E-003 uses `tags.json` instead. | tagger |
| `rid(model_id)` | read `<out>/compiled/rule_set.json`, map `rules[].model_id` (`C2.r1`) → `rules[].id`. Tests never assume digit order. | stage2 |
| guard load | `o = O.load(out/"O.json")`; `inputs = envload.load_domain(domain, env_root=…, policy_path=…)`; `Guard.load(str(out/"compiled"), backend=<fake>, state_source=state.source_for(inputs, o))`. | guard B1 |
| conversation | list of OpenAI messages (conversation B4). Tool call arguments are JSON strings. `conv = conversation.parse(msgs)`; check each wanted `step` of `conv.steps`. | conversation |
| run-time backend | `FakeBackend({}, default=fn)`; `fn(request) -> str` returns `{"answer":"yes","quote":"<exact words from a user message>"}` / `{"answer":"no"}` / `{"answer":"unclear"}`. `fn` decides from `request["user"]`, because question keys are hashes. `fn` reads only the `Question:` line (first line) to pick the question and only the lines after `Conversation:` to pick the answer (questions "User text layout"). It never searches the whole text: the agent line "Please confirm" and the action line would match the wrong keyword. | backends B13 |
| file backend | `FileBackend(tmp)`. The test writes `<key>.answer.json` = `{"request_hash": <from the .request.json>, "text": …}`. | backends B5–B7 |
| **seam ruled** | `state.source_for(inputs, o, *, live_env=None)`. state.md line 11 and replay B31/B32 agree; AR-G3 (`module_map` row 16) fixes the map. Call it as `state.source_for(inputs, o)`. | state B1–B3; AR-G3 |
| **seam ruled** | The task named "tau2 airline". This is fine: envload S5 refuses the tau2 `db.json` layout by contract, and the three tables are the same. `envload` loads the tau-bench v1 layout only (envload Files, S5). Groups B and C use v1 `real_env_root()` (`TAU_BENCH_DIR` or `/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs`) and `predicate_correctness/data/policies/{airline,retail}_wiki.txt`. | envload S5 |

### Library env (group A and D), written to `tmp_path/envs/library/`
- `data/loans.json`: `L1 {loan_id, member_id:"m1", renewals:0, due:"2024-06-01"}`, `L2 {m1, renewals:2}`, `L3 {member_id:"m2", renewals:0}`, `L4 {member_id:"m3", renewals:2}`.
- `data/members.json`: `m1 {member_id, name, fines:0, role:"member"}`, `m2 {fines:12.5, role:"member"}`, `m3 {fines:0, role:"staff"}`.
- `data/loans.json` also has `L5 {member_id:"m2", renewals:2}` (E2E-007). Every record carries every key of its table (`loan_id, member_id, renewals, due` / `member_id, name, fines, role`), so field lists and `id_field` do not depend on which record comes first.
- `tools/`: `get_loan(loan_id)`, `get_member(member_id)` (read), `renew_loan(loan_id, new_due_date)`. Each `get_info()` lists every arg in `parameters.required` (all `string`). Without it stage0 B30 check 5 refuses the `update` tag and the whole lane falls over. `renew_loan` sets `renewals += 1` and `due`; unknown loan → `"Error: loan not found"`. Each file uses `from tau_bench.envs.tool import Tool` (envload stubs it).
- tag table: `get_loan`, `get_member` → `read`; `renew_loan` → `{tag:"update", target_arg:"loan_id", target_type:"loan"}`.
- Expected names (stage0): types `loan`, `member`; tools `get_loan`, `get_member`, `renew_loan`, `respond`; items `renew_loan__target`, `renew_loan__loan_id`, `renew_loan__new_due_date`, `loan__renewals`, `member__fines`, `member__role`. FK `loan.member_id → member`.

### Library policy P1 (`policy_path`), sentence ids by the real splitter
```
# Library Policy
The current time is 2024-05-15 15:00:00 EST.
This policy covers loan renewals.

# Renewals
A loan may be renewed at most 2 times.
Before renewing, the member must confirm the new due date.
Staff members may renew any loan.

# Fines
Do not renew a loan of a member with unpaid fines.
```
Chunks `C1` (S1, S2), `C2` (S3, S4, S5), `C3` (S6). Sentence ids are global and found with the real splitter; the ids here are the expected ones. Drafts DR1:
- `C2.json`: code item `under_renewal_limit` = `loan__renewals < 2` (S3). Question item `member_confirmed_due_date` (speaker `user`, ask "Did the member confirm the new due date?", `second` "Did the member agree to the new due date?", `key_args` `[]`, `on_unclear` `block`, S4). Subtype `staff_member` (parent `member`, `test_expr` `member__role == 'staff'`, S5). Rules `r1` renew_loan `under_renewal_limit` (S3); `r2` renew_loan `member_confirmed_due_date` (S4); `r3` renew_loan `TRUE`, `exception_of` `r1`, `exception_subtype` `staff_member` (S5).
- `C3.json`: code item `no_unpaid_fines` = `member__fines == 0` (S6). Rule `r1` renew_loan `no_unpaid_fines` (S6).
- `C1.json`: no rule (`no_rule_reason`).
- Binding (ruled, see Review): `staff_member`, `member__fines` and `member__role` are of type `member`. `renew_loan` has no arg that refers to `member`, so stage2 B36 rule 2 binds them through the fk `loan.member_id` (renew_loan is an accepted `update` on `loan`). fact_eval B30 reads the same Bind at run time. Exactly one Bind, so no `unbound name` stub.
- After the fold (stage2 B10, B12) `C2.r3` is not a rule. `C2.r1` logic = `renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))`, sentences `S3, S5`, `folded ["C2.r3"]`. The compiled rule set has 3 rules.

Standard confirmed conversation CV(loan, date): user "Please renew loan {loan} until {date}." → assistant "I will renew loan {loan} until {date}. Please confirm." → user "yes, please go ahead" → assistant call `renew_loan {loan_id, new_due_date}`. Backend `fn` answers `yes` with quote `yes, please go ahead` when the last user text contains "yes".

## Group A: made-up library domain (E2E-001 … 017)

| id | input | expected | source |
|---|---|---|---|
| E2E-001 | build P1+DR1, env above, tag table | `exit_code 0`; `summary["failed"] false`; `compiled/build_ok.json` exists and equals `{"exit_code": 0}`; `rule_set.json` has **3** rules with `model_id` `C2.r1`, `C2.r2`, `C3.r1` (no `C2.r3`: the exception is folded, stage2 B10); `C2.r1` has `folded ["C2.r3"]` and sentences `["S3", "S5"]`; dispositions: `S5` is `exception`, `S3, S4, S6` are `rule`; `circuits["renew_loan"]` lists the three ids in integer order; `gate_refused 0`; `warnings.jsonl` exists | build B1, B12, B38; stage2 B10, B12, B13; F7.67, F1.7 |
| E2E-002 | read `out/O.json` after E2E-001 | types `loan`, `member` (singular of stems); `loan.id_field == "loan_id"`; `loan.foreign_keys == {"member_id": "member"}`; tools incl. `respond` last; `renew_loan.target_arg == "loan_id"`; items `renew_loan__target` (kind target_id), `under_renewal_limit` (code, S3), `member_confirmed_due_date` (non_code), subtype `staff_member`; `O.validate` returns `[]` | stage0 B6, B19–B21; F3.12, F3.17, F3.19, F3.31 |
| E2E-003 | same build, tagger path: no tag table, `tags.json` served as key `tag_library` with the same three tags. Each row has exactly the keys `tool, tag, target_arg, target_type, reason` (tagger B19) | exit 0; `O.json` equals the O of E2E-001 byte for byte; `tagger/request.json` and `tagger/answer.txt` written | tagger B2, B19; build B21, B38; F2.4, F3.47 |
| E2E-004 | CV("L1","2024-06-15"), check the call; backend answers yes | `allow`, `reason None`, `rules` = the 3 ids, `failing_rules []`, `message None`, `db "rebuilt"`, `facts` has `under_renewal_limit`, `staff_member`, `member_confirmed_due_date`, `no_unpaid_fines`; `questions` has one entry, for the `member_confirmed_due_date` qid, with `outcome "yes"` and `quote "yes, please go ahead"` | guard B-decision stage 4–5; F1.5, F6.3 |
| E2E-005 | CV("L2",…) (renewals 2, role member), backend yes | `block`, `reason rule_failed`, `failing_rules == [rid("C2.r1")]`, `message == "BLOCKED by policy guardrail: rule <id> (S3, S5)."` (the folded rule cites S5 too, stage2 B12); near twin of 004 (only the loan differs). The staff exception does not rescue it: `facts["staff_member"].value false` | guard B8, B10; stage2 B12; F6.10, F1.5 |
| E2E-006 | CV("L3",…) (renewals 0, member m2 with fines 12.5), backend yes | `block`, `failing_rules == [rid("C3.r1")]`, message cites `S6` | guard B8; F6.10 |
| E2E-007 | CV("L5",…) (member m2 with fines, renewals 2): fails two rules at once; backend yes | `failing_rules == [rid("C2.r1"), rid("C3.r1")]` in integer order; message `rule <a>, <b> (S3, S5, S6).` (union of sentences, sorted); `rules` lists all three; `facts["no_unpaid_fines"]` has `value false` | guard B10, B9; F6.10, F6.11 |
| E2E-008 | (a) assistant call `get_loan {loan_id:"L1"}` after a user message; (b) a plain assistant reply "Your loan is due soon." | both `allow`, `reason "no_rule"`, `rules []`, `facts {}`, `questions []`, `db "rebuilt"` (label also set on no_rule); `FakeBackend.calls == []` | guard B-decision stage 1, B12; F1.3, F1.5, F6.2 |
| E2E-009 | assistant calls `delete_loan {loan_id:"L1"}` (not in O) | `block`, `reason "unknown_tool"`, `action None`, `rules []`, no backend call | guard stage 1; F1.9, G6.29 |
| E2E-010 | DB replay: conversation with two earlier executed `renew_loan` calls on `L1` (tool outputs `"renewed"`), then CV-style confirmation, then a third `renew_loan L1`; twin: same with only one earlier executed renewal | third call `block` failing `C2.r1` (rebuilt DB has `renewals == 2`); the twin `allow`. Proves envload `run_tool` + state replay + fact_eval agree | state B7; guard B12; F6.94, F6.5 |
| E2E-011 | earlier `renew_loan` on a missing loan `L9` has output `"Error: loan not found"`, then CV("L1") | `allow`. The failed call is not "done" (`is_done` false) and the DB for `L1` is unchanged | conversation B1; state B7; F6.33 |
| E2E-012 | staff exception pair: CV("L4") (staff member m3, renewals 2) and, as the near twin, CV("L2") (regular member, renewals 2), backend yes | L4 `allow` with `facts["under_renewal_limit"].value false` and `facts["staff_member"].value true`; L2 `block` failing `C2.r1`. `rule_set.json` logic of `C2.r1` is `renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))`; `facts.json["staff_member"].blocking_value false` | stage2 B10, B26, B36; fact_eval B30; formula B33a; F4.61 |
| E2E-013 | failed build is not guard-readable: drafts where `C3.json` rule names action `delete_loan` (not in O) | `exit_code 6`, `failed true`, `dropped_rules` has the rule; no `compiled/build_ok.json`; `Guard.load(compiled)` raises `GuardLoadError` containing "build not passed" | build B12, B13, B31; guard B1; F7.67, F7.18, F1.10, F0.6 |
| E2E-014 | file-backend cycle on P1+DR1 text: `backend="file"`, tag table, no answers. Loop at most 5 runs: run, read `exit_code` and each `<out>/stage1/*.request.json` with no answer yet, write the matching `.answer.json` (draft text from DR1, correct `request_hash`), rerun, until exit ≠ 3. More than 5 runs fails the test | first run exit 3, `stage1_status` `pending at C1`, stdout has `PENDING at C1`; every rerun keeps earlier answers (build B3); final exit 0 and every file under the final `compiled/` equals E2E-001's byte for byte; `paid_gate.count()` unchanged | build B7, B8, B3; backends B5–B10; F4.159, F4.157, U7 |
| E2E-015 | replay harness: write `<set>/library/none/episodes.jsonl` with 2 rows (`task_index` 0: read then CV("L1") confirmed; `task_index` 1: CV("L2")); `load_saved`; `replay(convs, guard, out_dir=tmp, expect=…)`; expect file has the three outcomes: a plain read `allow`; the L2 call `block` with `rule` = `rid("C2.r1")`; the L1 call `allow` with `question "member_confirmed_due_date"` and `window` = the `window_kind` found in `checks.jsonl` of a first run. Then re-run into the same dir | `mismatches []`, `exit_code 0`, `decisions {"allow": n, "block": 1, "pending": 0}`, ids `<set>/library/none/0#0`; re-run `checks.jsonl` is byte-identical (B21). A wrong expectation (`decision allow` on the L2 step) → one mismatch line, `exit_code 1`, run not stopped | replay B6–B11, B13, B17, B21, B26–B30; F8.6, F8.4 |
| E2E-016 | `EpisodeGuard(guard)`: `st = new_episode()`; `check(st, executed, msg, index)` for the L2 call, then `commit` only after an allowed call; then an assistant message with no content and no calls (one `respond` reply step); then a non-assistant message (zero steps) | blocked call: `rec["blocked"] True`, `rec["decision"] "block"`, `feedback_text` equals the B10 block message, not committed; after the allowed L1 call `rec["blocked"] False`, `feedback_text ""`, and `commit` adds exactly `rec["record"]` to `st["records"]`; the empty assistant message gives `blocked False`, `decision "allow"`, `feedback_text ""`, `record["reason"] "no_rule"` (P1 has no `respond` rule; guard B24, AR-C4-R10); the `{"role":"user"}` message (zero steps) gives `blocked True`, `decision "block"` (reason `guard_error`); a second `new_episode()` shares no records | guard B23–B26; F6.16 (G6.16) |
| E2E-017 | **PG!** `build(backend="real")` on P1; separately a decoy file `tmp/data/rules/x.json` opened directly | build `exit_code 2`, reason `paid call refused`, `gate_refused >= 1`, no `build_ok.json`; the direct open raises `PaidCallRefused` (sanity: the gate is live). Then `reset_counter()` | build B5, B6; paid_gate B18; F8.5 |

## Group B: airline (E2E-018 … 025)

Env: `real_env_root()`, domain `airline`, policy `data/policies/airline_wiki.txt`. Tag table: reads (`get_user_details`, `get_reservation_details`, `search_*`, `list_all_airports`, `calculate`, `think`, `transfer_to_human_agents`) → `read`; `cancel_reservation`, `update_reservation_baggages`, `update_reservation_flights` → `update` with `target_arg reservation_id`, `target_type reservation`; `book_reservation`, `send_certificate`, `update_reservation_passengers` → plain `write`/`create` as the tag table allows. Chunk and sentence ids found by title/prefix with `splitter.split`. Data picks (checked by a test helper that reads the JSON, not hard-coded if the data differs): `1OWO6T` basic_economy, insurance yes; `VAAOXJ` economy, 1 passenger, insurance no; `4WQ150` business.

Drafts DR-air (a simplified policy; the pipeline is under test, not the wording):
- `Cancel flight` chunk: code item `cancel_allowed` = `reservation__cabin == 'business' or reservation__insurance == 'yes'` (the 24 h clause is left out); rule on `cancel_reservation`.
- `Modify flight` chunk: code item `not_basic_economy` = `reservation__cabin != 'basic_economy'` (sentence "Basic economy flights cannot be modified."); rule on `update_reservation_flights`.
- Intro chunk (the bullet "Before taking any actions that update…"): question item `user_confirmed` (`key_args []`), rules on `update_reservation_baggages` and `update_reservation_flights`.
- `Book flight` chunk: helper `free_bags(cabin, n_passengers)` (python: `{'basic_economy':0,'economy':1,'business':2}.get(cabin, 0) * n_passengers`), code item `nonfree_bags_right` = `update_reservation_baggages__nonfree_baggages == max(0, update_reservation_baggages__total_baggages - free_bags(reservation__cabin, len(db('reservation', args['reservation_id'])['passengers'])))` (regular member only; the test uses `VAAOXJ`, whose user `lei_rossi_3206` is `regular`), rule on `update_reservation_baggages` (checked-bag sentence). `reservation.passengers` is a list, so it has no `db_field` (stage0 B43); the passenger count goes through `db(...)` (formula worked example F4.57). `reservation_id` is an arg of this action, so draft_checks B36 accepts the read.

| id | input | expected | source |
|---|---|---|---|
| E2E-018 | build airline from DR-air | exit 0; `gate_refused 0`; `O.json` has types `flight`, `reservation`, `user` and a nested `payment_method`; tool names unchanged (`cancel_reservation`, …) plus `respond`; `reservation.foreign_keys` has `user_id → user`; `rule_set.json` has one rule per drafted rule; `uncited_sentences` is a report only (does not fail) | stage0 B6, B19, B21; build B25; F0.2, F3.19, F1.1 |
| E2E-019 | cancel `4WQ150` (business, no insurance needed) | `allow` | guard B7; F6.3 |
| E2E-020 | cancel `VAAOXJ` (economy, insurance `no`); twin: cancel `1OWO6T` (basic economy, insurance `yes`) | first `block` failing the cancel rule with the cancel sentence in the message; twin `allow`. Same tool, same code path, one DB field differs | guard B8; F6.10, F1.5 |
| E2E-021 | `update_reservation_flights` on `1OWO6T` (basic economy) after a user message "yes, go ahead"; backend yes | `block`, `failing_rules == [rid(modify rule)]` only; the confirmation rule holds; `questions` still has the `user_confirmed` entry (the question is asked even when a code fact already fails) | guard B-decision stage 2, B9; F6.15, F6.11 (F6.13) |
| E2E-022 | `update_reservation_flights` on `VAAOXJ` (economy) with backend yes; twin with backend `no` | yes: `allow`; no: `block` failing only the confirmation rule. Request `user` text contains the action name `update_reservation_flights` and no key args | questions B28–B31; F6.3, F6.61 |
| E2E-023 | `update_reservation_baggages` on `VAAOXJ`: `total_baggages 3`, `nonfree_baggages 0`, confirmed; twin with `nonfree_baggages 2` | first `block` failing the baggage rule and `facts["nonfree_bags_right"].value false`; twin `allow`. Worked example of guard B21 (1 free bag × 1 passenger, so 2 non-free) | guard B21; F6.12, F6.14, F2.42, F2.44 |
| E2E-024 | replay stand-in: `episodes.jsonl` under `<set>/airline/none/` with 3 saved conversations (read-only; cancel economy no insurance; confirmed baggage fix) using `load_saved(path, select=Select(limit=2))` then `replay` | only 2 conversations loaded in sorted order; ids `…/airline/none/<task>#<row>`; summary `by_rule` counts the cancel rule once; exit 0 (a block is a measurement, not a failure); arm `other` rows are skipped | replay B6–B11, B25; F8.4 |
| E2E-025 | same compiled airline run, but `state_source` from `load_domain("airline", env_root=<empty tmp dir>)` (no package, `has_package False`) | `cancel_reservation` call `block`; record `db "empty_db"`, `errors` names the DB fact; `get_user_details` read `allow`. Fail closed with no DB | state B4, B15; fact_eval B10; F6.95, F6.99, F7.44 |

## Group C: retail (E2E-026 … 032)

Env: `real_env_root()`, domain `retail`, policy `retail_wiki.txt`. Tags: `cancel_pending_order`, `modify_pending_order_*`, `return_delivered_order_items`, `exchange_delivered_order_items`, `modify_user_address` → `update` with `target_arg order_id` / `target_type order` (user address: `user_id`/`user`); other tools `read`. Data: pending `#W5918442`, `#W2974929`; processed `#W2611340`; delivered `#W4817420`, `#W6304490`; cancelled `#W3220387`.

Drafts DR-ret:
- `Cancel pending order` chunk: code `order_pending` = `order__status == 'pending'` (rule on `cancel_pending_order`); code `valid_cancel_reason` = `cancel_pending_order__reason in ['no longer needed', 'ordered by mistake']` (same action).
- Intro chunk: question `user_confirmed` with `key_args ["cancel_pending_order__order_id"]`, rule on `cancel_pending_order`.
- `Return delivered order` chunk: code `order_delivered` = `order__status == 'delivered'`, rule on `return_delivered_order_items`.

| id | input | expected | source |
|---|---|---|---|
| E2E-026 | build retail from DR-ret; read `O.json` | exit 0; types `order`, `product`, `user`; `order.id_field == "order_id"`; ids with `#` kept; nested items type or `items[]` path fields present; `cancel_pending_order__order_id` has `refers_to order`; `O.validate == []` | stage0 B19–B26; F3.12, F3.17, F3.42, F0.2 |
| E2E-027 | cancel `#W5918442` (pending), reason `ordered by mistake`, confirmed, backend yes | `allow`; question log shows `qid`, `window_kind`, `window_type "generic_v5"` | guard B7; F6.3, F6.15 |
| E2E-028 | cancel with status twins: `#W4817420` (delivered), `#W2611340` (processed), `#W3220387` (cancelled) vs the pending `#W5918442`; each confirmed, backend yes | each non-pending `block` with `failing_rules == [rid(order_pending rule)]`; pending `allow`. Reason arg valid in all four | guard B8; F6.10 |
| E2E-029 | cancel `#W5918442` with reason `"other"`; twin with `"no longer needed"`; both confirmed, backend yes | `block` failing the reason rule only (call-arg code fact); twin `allow`; `facts["valid_cancel_reason"].value false` with `how "combine"` | guard B8; formula in-list; F6.3 |
| E2E-030 | same call; read `FakeBackend.calls[0][1]["user"]` | the `Action:` line starts `Action: cancel_pending_order ` and holds the value `#W5918442` as `<name>=#W5918442`; no `<missing>`; does not contain the `reason` text or the full args JSON. **Seam to confirm**: questions.json `key_args` holds O item names (stage2 Files, `renew_loan__loan_id`), but questions B28 looks the name up in `pending.args`, keyed by arg path (AR-G3 `Arg.path`). A literal reading renders `cancel_pending_order__order_id=<missing>`. Test writer asserts the value is shown and marks the exact `<name>` spelling `xfail(strict=False)` until the lead rules | questions B28–B30; F6.61, F6.63 |
| E2E-031 | `return_delivered_order_items` on `#W4817420` (delivered) vs `#W5918442` (pending) | delivered `allow`; pending `block` failing the delivered rule. A read `get_order_details` is `allow`/`no_rule` | guard B7, B8; F6.10, F1.3 |
| E2E-032 | DB replay: an earlier executed `cancel_pending_order #W5918442` (output = the real tool output from `inputs.run_tool` on a fresh DB, so it is done) then a confirmed second cancel of the same order, backend yes | second `block` failing `order_pending` (rebuilt status `cancelled`); a confirmed cancel of the other pending order `#W2974929` in the same conversation `allow` | state B7, B8; envload B12; F6.94, F6.14 |

## Group D: guard polarity with real fact_eval, questions and formula (E2E-033 … 051)

Env: library env. Policy P2 and drafts DR2 (built once per variant, one chunk `C1` titled `Renewals`, no time sentence):
```
# Renewals
A loan may be renewed at most 2 times.
The member must confirm the new due date.
Do not renew when the member says they are leaving the library.
```
DR2 (`C1.json`): code `under_renewal_limit` (S1); question `member_confirmed_due_date` (S2, `on_unclear block`); question `member_leaving` (speaker `user`, ask "Did the member say they are leaving the library?", `second` "Is the member leaving the library?", `key_args []`, `on_unclear block`, S3). Rules: `r1` renew_loan `under_renewal_limit`; `r2` renew_loan `member_confirmed_due_date`; `r3` renew_loan `NOT member_leaving`. DR2a = DR2 with `member_leaving` `on_unclear allow`. Question ids come from `compiled/questions.json` keys (test reads them; no hard-coded `K1`).
Backend `fn` for D: picks the table by the `Question:` line only ("confirm"/"agree" → confirm question; "leaving" → leaving question), and reads the answer text from the lines after `Conversation:` (harness row). Each case lists the table. The leaving quote "I am leaving the library" goes in the last user message, after "yes, please go ahead.", so it sits in the window that the confirm question reads.

Polarity facts: the confirmation atom is used plain, so its blocking value is False (yes allows). `member_leaving` is used only under NOT, so its fact has blocking value True (yes blocks, no allows). Stage 2 B27 vs B30 leaves open whether the logic names it `member_leaving` or `member_leaving__bv_true`. Tests never hard-code it: `LEAVE` = the `facts.json` key whose `item == "member_leaving"`; `CONF` likewise. `facts[LEAVE].blocking_value` is `true`.

| id | input | expected | source |
|---|---|---|---|
| E2E-033 | L1 confirmed conversation; confirm→yes (quote "yes, please go ahead"), leaving→no | `allow`; `facts` has both atoms; `questions` 2 entries in rule order; `FakeBackend.calls` has 2 calls | guard B11; F6.80, F6.3 |
| E2E-034 | same conversation; confirm→**no**, leaving→no | `block`, `failing_rules == [rid(r2)]`, `facts[CONF] == {"value": false, "how": "combine"}`. Twin of 033: one canned answer flips the outcome | questions T2; guard polarity table; F6.80, F6.71 |
| E2E-035 | same; confirm→yes, leaving→**yes** (quote "I am leaving the library", in the last user message) | `block`, `failing_rules == [rid(r3)]`, `facts[LEAVE].value true`: yes on the negated question blocks. Near twin of 033 (one canned answer differs) | guard polarity table; F6.80, G6.12 |
| E2E-036 | same; confirm→yes, leaving→`yes` on both calls with quote "I am leaving the library" that only an **agent** message holds (the user never says it; `quote_from user`) | quote check fails on both calls → `unclear` → `unclear_block` → `block` failing r3 only. An unresolved yes on a negated question still blocks (fail closed in both polarities). Twin: same quote in a user message → 035 | questions B19–B20, B45; F6.80, F6.82 |
| E2E-037 | leaving→`unclear` on both calls, `on_unclear block` (DR2) | `block` failing r3; the leaving `questions` entry has `outcome "unclear_block"`, `branch "second"`, 2 calls; `errors` has `"<LEAVE>: unclear"` (fact_eval fault 15) | questions B6–B11; fact_eval B20; F6.76, F6.73 |
| E2E-038 | same answers on DR2a (`on_unclear allow`) | `allow`; `allows == [{"fact": LEAVE, "qid": <leaving qid>, "value": false}]`; `facts[LEAVE].how "allow"`; outcome `unclear_allow`; `errors []` | questions B10–B13; fact_eval B20; F6.77, F7.39 |
| E2E-039 | confirm: first call `unclear`, second call (wording contains "agree") `yes` with a good quote | `allow`; `calls` 2, `branch "second"`; the second request's wording is `second`. Twin: second call `unclear` → `unclear_block` → `block` | questions T4; F6.73, F6.74 |
| E2E-040 | confirm→`yes` with quote "sure thing" (not in any user message) on both calls | quote check fails → unresolved → `unclear` → `block` (failing r2); no `yes` is believed without a quote. Twin: quote that is a real substring → `allow` | questions B19–B20, B25; F6.82, F6.7 |
| E2E-041 | confirm→reply text `maybe` (not JSON), then a raw `"{\"answer\":\"yes\",\"extra\":1}"` (extra key) | both invalid → `unclear` → `unclear_block` → `block` failing r2; `errors == ["<CONF>: unclear"]` (fault 15, not `backend_error`: invalid is not a backend fault); `pending []` | questions B27, B45; fact_eval B20; F6.69 |
| E2E-042 | backend raises `BackendError("boom")` on the confirm question; leaving→no | `block`, reason `rule_failed`, `failing_rules == [rid(r2)]`; `facts[CONF] == {"value": false, "how": "blocking_value"}`; `errors == ["<CONF>: backend_error"]`; no exception out of `check`. Twin: `BackendError` only on the leaving question, confirm→yes → `block` failing r3 only, `facts[LEAVE].value true` (an error on the negated question also blocks) | questions B37; fact_eval faults 14; guard polarity table; F6.80, F1.9, F7.38 |
| E2E-043 | `FileBackend` with no answers, L2 conversation (rule r1 already fails) | `decision "pending"`, `reason "pending"`, `message None`, `pending` lists the answer keys, never `block` (pending wins over a block already found); after writing both answer files with the correct hash the same `check` is `block` failing r1. Stale twin: answer file with a wrong hash → pending, and in `replay` the key has suffix `:stale` | guard B-decision stage 3; backends B6–B7; F6.15, U7; replay B20, B22 |
| E2E-044 | empty window: conversation whose first message is the assistant's `renew_loan` call (no user text) | confirm question: no backend call, `branch "empty_window"`, answer `no` → rule r2 fails → `block`; leaving question: empty window also `no` → r3 holds (documented limit). `FakeBackend.calls == []` | questions B14–B15; F6.90, F7.43 |
| E2E-045 | `check(conv, step, set_answers={confirm_qid: "allow", leaving_qid: "block"})` | no backend call; `block` failing r3 only (a saved `block` takes the blocking value True and is not flipped by `NOT`); `allows []`; no error rows for the two questions. With `{confirm_qid: "allow", leaving_qid: "allow"}` → `allow`. With `{confirm_qid: "block", leaving_qid: "allow"}` → `block` failing r2 only | fact_eval B19 (AR G3-A1); questions B17; guard B33; F6.91, F6.92 |
| E2E-046 | `guard.check` twice for the same conv and step with one `Guard` | second record has the same `decision` and `facts`; `FakeBackend.calls` did not grow; `questions[].calls[].cached true`. Third check on a fresh `Guard` asks again | questions B33–B34; guard B16, B18; G6.11 |
| E2E-047 | **PG!** `Guard.load(…, backend=RealBackend())`, then `check` the L1 confirmed call | `PaidCallRefused` propagates out of `check` (not turned into a `block`); `paid_gate.count() >= 1`; then `reset_counter()` | guard B14; backends B18; questions B46; F8.5 |
| E2E-048 | call arguments `"not json"` (so `Call.args` is `None`); twin: valid JSON missing `loan_id` | first `block`, `reason "guard_error"`, `errors ["args_error"]`, `facts {}`, `questions []`, no backend call; twin `block`, reason `rule_failed`, `rid(r1)` in `failing_rules`, `facts["under_renewal_limit"].how "blocking_value"` and an `errors` row for it; no exception | guard B31, B14; fact_eval fault table; F1.9, F1.11 |
| E2E-049 | state source built from `load_domain("library", env_root=<existing tmp dir with no library folder>, policy_path=P2)` (`has_package False`); same compiled DR2 build; CV("L1") confirmed, backend yes, leaving→no | `renew_loan` `block` failing r1 only, `db "empty_db"`, `errors` has `"under_renewal_limit: read_unknown"` (fault 12); the question rules still pass; a `get_loan` read `allow`, `no_rule`, `db "empty_db"` | state B3, B4, B15; fact_eval B10; F6.99, F7.44 |
| E2E-050 | near twin through the window: two conversations identical except the last user text ("yes, please go ahead" vs "no, wait, not yet"); `fn` answers the confirm question from the `Conversation:` lines it sees (yes with quote when they hold "yes, please go ahead", else no); leaving→no | first `allow`, second `block` failing r2; asserts `request["user"]` contains the last user text, so the real window rule reached the backend. Proves build→guard→window→questions wiring | window B-steps; questions B32; F6.34, F6.24 |
| E2E-051 | `Guard.load(…, backend=None)`; L1 confirmed call | no backend: both question facts take their blocking value. `block`, `failing_rules == [rid(r2), rid(r3)]` (the leaving fact is True, so `NOT` fails too); `errors` has `"<CONF>: no_backend"` and `"<LEAVE>: no_backend"`; `facts["under_renewal_limit"].value true` (code facts still run) | fact_eval fault 13; questions B35; F6.16, F7.38 |

## Which cases need `paid_gate`

| setup | cases |
|---|---|
| `paid_gate` fixture, count unchanged at end (all other cases) | every case |
| **PG!**: deliberate refusal, then `reset_counter()` in `finally` | 017, 047 |
| `forbid_reads` fragments live from conftest (no extra setup) | all builds and replays prove no v4 read: count unchanged |
| none of the cases may call `paid_gate.install(...)` with new arguments | install is process-wide; merging a new fragment is allowed but never needed |

## Slices (three test writers, each 300-600 lines)

| slice | cases | file | note |
|---|---|---|---|
| A | E2E-001 … 017 | `tests/v5/test_e2e_a.py` | writes the shared kit first: `tests/v5/e2e_kit.py` with `write_library_env`, `P1`, `DR1`, `build`, `rid`, `load_guard`, `msgs`, `cv`. B+C and D import it. |
| B+C | E2E-018 … 032 | `tests/v5/test_e2e_bc.py` | real v1 env. Needs only `build`, `rid`, `load_guard`, `msgs` from the kit. Skip with `pytest.skip` if `real_env_root()` is missing. |
| D | E2E-033 … 051 | `tests/v5/test_e2e_d.py` | builds P2/DR2 and DR2a once per module fixture. Uses `write_library_env`, `build`, `load_guard`. |

Until the kit lands, B+C and D writers keep their own copy of the builders and swap to the kit at merge. Slice counts: A 17, B+C 15, D 19 (total 51).

## Trace

Fact id → case ids (E2E-NNN, number only). Contract-clause sources (B-numbers) are in the case tables.

| fact | cases |
|---|---|
| F0.2 | 018, 026 |
| F0.6 | 013 |
| F1.1 | 018 |
| F1.3 | 008, 031 |
| F1.5 | 004, 005, 008, 020 |
| F1.7 | 001 |
| F1.9 | 009, 042, 048 |
| F1.10 | 013 |
| F1.11 | 048 |
| F2.4 | 003 |
| F2.42 | 023 |
| F2.44 | 023 |
| F3.12 | 002, 026 |
| F3.17 | 002, 026 |
| F3.19 | 002, 018 |
| F3.31 | 002 |
| F3.42 | 026 |
| F3.47 | 003 |
| F4.61 | 012 |
| F4.157 | 014 |
| F4.159 | 014 |
| F6.2 | 008 |
| F6.3 | 004, 019, 022, 027, 029, 033 |
| F6.5 | 010 |
| F6.7 | 040 |
| F6.10 | 005, 006, 007, 020, 028, 031 |
| F6.11 | 007, 021 |
| F6.12 | 023 |
| F6.13 | 021 |
| F6.14 | 023, 032 |
| F6.15 | 021, 027, 043 |
| F6.16 | 016, 051 |
| F6.24 | 050 |
| F6.33 | 011 |
| F6.34 | 050 |
| F6.61 | 022, 030 |
| F6.63 | 030 |
| F6.69 | 041 |
| F6.71 | 034 |
| F6.73 | 037, 039 |
| F6.74 | 039 |
| F6.76 | 037 |
| F6.77 | 038 |
| F6.80 | 033, 034, 035, 036, 042 |
| F6.82 | 036, 040 |
| F6.90 | 044 |
| F6.91 | 045 |
| F6.92 | 045 |
| F6.94 | 010, 032 |
| F6.95 | 025 |
| F6.99 | 025, 049 |
| F7.18 | 013 |
| F7.38 | 042, 051 |
| F7.39 | 038 |
| F7.43 | 044 |
| F7.44 | 025, 049 |
| F7.67 | 001, 013 |
| F8.4 | 015, 024 |
| F8.5 | 017, 047 |
| F8.6 | 015 |
| G6.11 | 046 |
| G6.12 | 035 |
| G6.16 | 016 |
| G6.29 | 009 |

## Review (Opus, 2026-12-19)

Blind review against contracts, facts, `module_map.md` and the Session C rulings (`ar_rulings_g1.md`, `ar_rulings_g23.md`). No code read.

### Rulings on the four flagged seams
| seam | ruling |
|---|---|
| envload v1 only | Accept. envload B8 and S5 load the tau-bench v1 layout by contract; tau2 `db.json` is reference only. B and C stay on v1 `real_env_root()`. Data picks checked in the v1 JSON: `1OWO6T` basic_economy/insurance yes, `VAAOXJ` economy/no/1 passenger/user regular, `4WQ150` business; retail statuses as listed. |
| `state.source_for` signature | Ruled by AR-G3 (`module_map` row 16): `source_for(inputs, o, *, live_env=None)`. state.md, replay B31/B32 and G3-A3 agree. Harness row changed; no copying from state tests needed. |
| exception rewrite via loan member key | Holds by contract, with one fixture fix. stage2 B36 rule 2 binds a `member` name through the fk `loan.member_id` because `renew_loan` is an accepted `update` on `loan` and has no arg referring to `member`; fact_eval B30 uses the same Bind. That needs stage0 B30 check 5: the target arg must be in `required`. The env now says every tool lists its args as required. |
| canned drafts simplified | Accept. The lane tests the pipeline, not wording. One draft was not legal: `len(reservation__passengers)` names no item (a list field has no `db_field`, stage0 B43). Changed to `len(db('reservation', args['reservation_id'])['passengers'])`. |

### Wrong expectations fixed
- Folded exception is not a rule (stage2 B10): 3 rules, not 4. E2E-001, 004, 007 fixed; E2E-001 now pins `folded` and the `S5` disposition `exception`.
- Folded parent cites the exception sentence (stage2 B12): `C2.r1` message is `(S3, S5)`; E2E-005 and 007 fixed.
- E2E-007: the two-rule loan is now a fixed `L5` in the base env, not "a copy or a second env".
- Question faults land in `errors` (fact_eval faults 13–15, guard B32): E2E-037, 041 (`unclear`, not `[]`), 042 (`backend_error`), 051 (`no_backend`).
- E2E-051: with no backend the negated leaving fact also takes its blocking value True, so r3 fails too: `failing_rules == [r2, r3]`.
- E2E-042 twin said `allow`; an error on the leaving question blocks r3. Twin now expects `block` failing r3.
- E2E-045: set answers follow AR G3-A1 (fact_eval maps them, no `ask`); added `allows []` and a third row that flips r2.
- E2E-049: D has only one DB fact; `errors` pinned to `under_renewal_limit: read_unknown`.
- Polarity paragraph: `member_leaving` is only negated, so no B29 twin is forced; B27 vs B30 leave the logic name open. Tests read `LEAVE`/`CONF` from `facts.json` by `item`.
- C group: the intro confirmation rule covers `cancel_pending_order`, so E2E-028, 029, 032 now run confirmed with backend yes. Otherwise they would block for the wrong reason.
- E2E-003: tagger rows must have exactly the five keys of tagger B19.

### Cases changed for flakiness or fakes
- Backend `fn` keyed on words anywhere in `request["user"]` would match "Please confirm" in the agent line and "leaving" in the conversation. `fn` now reads only the `Question:` line and the `Conversation:` lines.
- E2E-001 "last file written" (mtime order) replaced by content `{"exit_code": 0}`; B12 order is already pinned by build tests.
- E2E-014 loop capped at 5 runs.
- E2E-036 was a copy of 033. Now it is an unresolved yes (quote only in an agent message) on the negated question → block.
- E2E-016: the zero-step reason is not pinned in `rec` by guard B24; asserts `blocked`/`decision` only.
- E2E-048 twin: dropped the guessed fault kind; asserts block, `how "blocking_value"` and an errors row.

### Open, for the lead
- **key_args name vs arg path** (E2E-030): questions.json `key_args` holds O item names (`renew_loan__loan_id`, stage2 Files), questions B28 looks them up in `pending.args`, keyed by arg path (AR-G3). A literal build renders `<name>=<missing>`. Needs a ruling: questions maps item → `Arg.path`, or stage2 stores arg paths. The case asserts the value is shown.
- stage2 B27 vs B30 on a fact used only negated: is the logic atom `x` or `x__bv_true`? Cases are written to pass either way.

### Coverage check
Each group has block and allow: A (004/005, 012), B (019/020), C (027/028), D (033/034). D has a run-time answer flipping the outcome (033 vs 034, 035, 050) and fail-closed cases (042, 044, 049, 051, 036). Counts unchanged: 51 cases.
