# G1 disputes

Format: `## D-<module>-<n>` then test id, the claim, the spec/contract line, builder name. Arbiter ruling goes under it.

## D-splitter-1
- Test: `test_splitter_b.py::test_SPL_52_continuation_then_cut` (`split("# T\n- A.\nB.")` expects `["A.", "B."]`).
- Claim: `A.` is "a single capital letter then `.`", so B9 forbids the cut after it and the result is one sentence `"A. B."`. The test input uses a one-letter sentence that B9 reads as an initial. Fix: use a longer text such as `"- Item one.\nNext."`.
- Contract line: splitter B9 (no cut after an initial) vs B6/B7.
- Builder: G1 splitter builder. Code follows B9; this is the only failing test (129/130 pass).
- Ruling (Fable): the test is wrong; the code stays. B6 joins the two lines into one unit `A. B.`. In that unit `A.` is a single capital letter then `.`, so B9 forbids the cut. The unit is one sentence `A. B.`.
  - B9 is clear here, not a spec gap. SPL-127 (`Plan B. Next step.` → one sentence) already pins the same literal reading, so SPL-52 as written contradicts SPL-127.
  - The case meant to test B6 + B7 (continuation, then a cut). The one-letter text hit B9 by accident.
  - New input: `split("# T\n- Item one.\nNext.")`. New expected: sentences `["Item one.", "Next."]`, ids `S1`, `S2`. Change both the test `test_SPL_52_continuation_then_cut` and the SPL-52 row in `RB/cases/splitter.md`.
  - No user question. Whether B9 should cut after a lone capital at a real sentence end is already logged as cases Q3; it changes no guard outcome.

## D-ontology-1
- Test: `test_ontology_d.py::test_ONT_190_duplicate_arg_path` (renames arg `new_fare` of `change_booking` to `booking_id`, expects `codes(ps) == {"tool"}`).
- Claim: the rename also leaves the `call_arg` item `change_booking__new_fare` pointing at path `new_fare`, which is no longer an arg of the tool. B53 requires that path to be one of the tool's args, so a `reference` problem is correct too. Code reports both `tool` (duplicate path, B42) and `reference` (B53). Fix: the test should expect `"tool" in codes(ps)`, or also drop/repoint the `call_arg` item.
- Contract line: ontology B42 (code `tool`) vs B53 (code `reference`).
- Builder: G1 ontology builder (continued). Only failing ontology test (363/364 pass).
- Ruling (Fable): the test is wrong; the code stays. `BASE_IN` has the `call_arg` item `change_booking__new_fare` with path `new_fare`. The test renames that arg away, so the item's path is no longer an arg of the tool. B53 then gives `reference` (B70), same as ONT-252. `tool` (B42) and `reference` (B53) are both correct for this input.
  - The test also drifted from its case row. ONT-190 says "two args both with path `new_fare`"; the test made two `booking_id` args instead.
  - Renaming `args[0]` to `new_fare` does not fix it. That orphans the item `change_booking__booking_id` (B53) and `target_arg` (B44).
  - New input: keep both args and append a third: `d = base(); tool(d, "change_booking")["args"].append({"path": "new_fare", "value_type": "number", "owner": False})`. Expected stays `ps and codes(ps) == {"tool"}`. Every item still points at a real arg, so only B42 fires.
  - Change the test `test_ONT_190_duplicate_arg_path` and the ONT-190 row in `RB/cases/ontology.md` (input: "BASE with a third arg `{path: new_fare, value_type: number, owner: False}` appended to `change_booking`").
  - No user question. The contract is clear and no guard outcome changes.

## D-S1-1
- test: tests/v5/test_stage1_b.py S1-62/63/64 area (lines 307, 319, 328, 334, 382)
- claim: `AnswerPending("k")` / `StaleAnswer("k")` raise TypeError: `backends.py` requires `request_path` / `answer_path` as a 2nd positional arg. Test fixtures are wrong (or backends needs defaults).
- contract line: stage1 B16 (only names the exceptions, not their constructors).
- Ruling (Opus): test wrong. `contracts/backends.md` Interface fixes two fields on each exception, no default: `AnswerPending: key, request_path: Path`; `StaleAnswer: key, answer_path: Path`. The B6/B7/B27 prose `AnswerPending(key)` is shorthand, not a one-argument constructor. So code stays as is.
  - Fix the tests at lines 307, 319, 328, 334, 382 (add `from pathlib import Path`): `AnswerPending("stage1_C2", Path("stage1_C2.request.json"))`, `StaleAnswer("stage1_C1", Path("stage1_C1.answer.json"))`, same pattern per key.
  - No user question. No guard outcome changes.

## D-draft_checks-1
- Test: `test_draft_checks_b.py::test_FT_42_respond_rule_no_stub_kept`.
- Claim: `d0()` code item `fare_positive_now` reads `args['booking_id']`. The rule's action is `respond`, whose only arg is `text`. B36 drops the rule with `args read not on action`, so `dropped == []` cannot hold. Fix: the test should use a rule/item with no `args` read, or B36 should exempt `respond`.
- Contract line: draft_checks B36 vs B22 (case FT-42).
- Builder: G1 draft_checks builder. Code follows B36.
- Ruling (Opus): test wrong; code stays. B36 is clear: a rule's reads must be args of its action. `respond` has only `text` (ontology B38). `d0()`'s `fare_positive_now` reads `args['booking_id']`, so B36 drops the rule. B22 has no exemption.
  - New input: `raw = d0(code_items=[CI("fare_positive_now", "1 == 1", "boolean")]); raw["rules"] = [R("r1", "fare_positive_now", action="respond")]`. Expected stays: `out.dropped == []`, `"C2.r1" in rule_ids(out)`.
  - Change the FT-42 row in `RB/cases/draft_checks.md` input to: "rule action `respond`, condition `fare_positive_now` redefined as `1 == 1` (no stub, no `args` read)".
  - No user question. No guard outcome changes.

## D-draft_checks-2
- Test: `test_draft_checks_c.py::test_CK_7_subtype_chain_no_false_cycle`.
- Claim: the test sets subtype `test_item="cx"`, a code item. ontology B49 (code in `ontology.validate`) requires a `non_code` item, so the merge reports `test item 'cx' is not a non_code item` and the subtype is stubbed. The case also says "chain s1 -> cx -> agent_confirmed", which needs `cx` to be a valid test item. Fix: ontology B49 allows code items, or the test uses a non_code item.
- Contract line: draft_checks B27 vs ontology B49 (not my module).
- Builder: G1 draft_checks builder.
- Ruling (Opus): test wrong; code stays. ontology B49 is clear: a subtype `test.item` names a `non_code` item. `cx` is a code item, so the problem is correct. draft_checks B27 lists edge sources only; it does not widen B49.
  - The chain is kept through a test expression. B27 counts `names_used` of the subtype test expression as edges.
  - New input: `d["code_items"].append(CI("cx", "agent_confirmed", "boolean")); d["subtypes"] = [ST0(name="s1", test_item=None, test_expr="cx")]`. Expected stays `assert_clean(out)`.
  - Change the CK-7 row in `RB/cases/draft_checks.md` input to `ST0[name="s1", test_item=null, test_expr="cx"]` (chain s1 -> cx -> agent_confirmed via test expression).
  - No user question. No guard outcome changes.
