# G2 amendment-request rulings (arbiter, Fable high, 2026-12-19)

Read: contracts, facts, specs, case lists. No code read.
Bins: RULED = builders follow it now. CONTRACT-FIX = text slip, wording for the Session C merge (builders follow it now too). USER = none.
Counts: RULED 10, CONTRACT-FIX 7, USER 0.

Why no USER item: every open point either is settled by contract text, or only changes a build that already fails (exit 6 or 1, so no `compiled/build_ok.json` and the guard is never told to run).

## build

| id | bin | ruling |
|---|---|---|
| AR-G2-1 | RULED | ontology contract (line "dataclasses with exactly the keys in Files" + Item table: helper own keys `params`, `docstring`, `python`) says they are attributes of `Item`. G2 keeps "attribute first, then `extra`". Session C: the XG test checks the attribute path on G1's real `Item`. If G1 keeps them in `extra`, G1 fixes `Item` (or gives `o.helper_items()`, helpers "Uses" row). No guard effect. |
| AR-G2-B1 | CONTRACT-FIX | Write nothing into a refused out dir: no `summary.json`, no `build.log`, no `warnings.jsonl`. The summary is only in `BuildResult`; stdout still ends with `build: exit 2`. Reason: A1-X15 exists so a non-build folder is not touched. A `build.log` written there would make the next rerun treat it as a build dir and clear `compiled/`. Fix, exit table row 2, last cell: "yes, except for bad arguments and `out dir is not a build dir` (nothing touched)". Add to B3: "On that exit the build writes no file into `--out`." |
| AR-G2-B2 | RULED | Tagger `BackendError`: reasons always hold `aborted at tagger`. Add `paid call refused` after it when `__cause__` is `PaidCallRefused`, or when the gate count rose (B5 already says this). Exit 2 either way. BLD-61 stays as is (extra reason allowed). Wording for B9 at merge: "Tagger abort → reason `aborted at tagger`, plus `paid call refused` when `__cause__` is `PaidCallRefused`." |
| AR-G2-B3 | CONTRACT-FIX | B37 is explicit: validate problems fire exit 1. B20's "only" was written to keep unbindable-stub lines out (A1-X12), not B37. Reason text is `cross-file problem` for both; each `OProblem` goes into `problems` as `str(p)`. BLD-92 is right. Fix B20: "Gate 1 fires when `stage2.check(c)` is non-empty or `ontology.validate` returned problems (B37). Unbindable-stub lines in `problems` never fire it (smoke B21 aside)." Fix exit table row 1: "`stage2.check` or `ontology.validate` found a problem (and nothing higher fired)". |
| AR-G2-B4 | RULED | Copy, filtered. Numerator = entries of `rule_set["rules"]` whose `rule_id`, or one of its `folded` ids, is in `Stage1Result.rules_reaching_stub`. Denominator = `len(rule_set["rules"])`. 0 rules → 0.0. Stage 2 stubs are not added (they show in `stubs` with `stage: 2`). Stage 2 not reached → 0.0 (B32). Report only. **Flag for the lead:** S34 and the stage1 contract type `Stage1Result.rules_reaching_stub` as `list[str]` (global rule ids). Case BLD-100/101 text gives it as a float (25.0, 0.0). If the tests pass a float, the tests are wrong against S34: send them back to the case reviewer (input = a list of ids, e.g. 1 id of 4 kept rules → 25.0). A build that copies a float would break on the real stage1 in Session C. |

## formula

| id | bin | ruling |
|---|---|---|
| AR-G2-2 | CONTRACT-FIX | The lead's update is right. T54 blocks a non-bool `and` operand with `not_bool`; the left operand `args` is a dict in both rows. `not_boolean` and `missing_argument` are not in the Blocking-kinds list. Fix B41b: "Both an empty and a non-empty `args` give `not_bool` (the left operand of `and` is a dict, T54)." Rows: `(…, args={}, not_bool)` and `(…, args={'other': 1}, not_bool)`. Blocks either way. |
| AR-G2-F1 | CONTRACT-FIX | Reviewer reading stands. The Reader signature is `events(self, tool=None, ok=None)`, so the one positional arg is `tool`. It follows B12: a text constant in `scope.actions`, else `events_argument`. Giving `tool` both ways (`events('a', tool='b')`) → `events_argument`. Fix B12 opening: "`events(tool=X)` or `events(X)` (the one positional arg is `tool`): X must be a text constant in `scope.actions` …". FORMULA-407, 409 are right. |

## stage2 (case reviewer items 1-10)

| id | bin | ruling |
|---|---|---|
| S2-1 | RULED | `sources` is sorted (plain text sort), no repeats. Fits the example. Add to the Fact table at merge: "sorted". |
| S2-2 | RULED | "Reaches" is transitive: the closure over names in `expr`, through code items, subtype `test.expr`, `test.item` and parent subtype. Same meaning as "closure" in B33, B35, B44. Reason: B44 gives a K entry to a non_code item anywhere in the closure, so B19 must see it too; B18 is only safe if it is transitive. |
| S2-3 | RULED | Stage 2 emits it. One line per (rule, atom) in `Compiled.warnings` (and in `warnings=` when given): `stage "stage2"`, `chunk` = the rule's chunk, `part` = the rule's readable id, `kind "both_polarity"`, `detail` = one sentence that names the atom. No other contract mentions this warning. Warn only. |
| S2-4 | RULED | The `Stub` stays in `Compiled.stubs` (and in the stub rate when `counts_in_rate`), even when its fact leaves `facts`. Reason: the drop reason says "names a Stage 2 stub", so the summary must show that stub. No pass/fail effect: a respond drop already gives exit 6, which wins over 5. |
| S2-5 | RULED | No own `Drop` for an exception folded into a rule that B40 drops. B10: after the fold it is not a rule of its own. One `Drop` for the parent. Sentences cited only by that exception get disposition `no_rule`, reason `rule dropped: <the parent's reason>`. (B9 is different: there the exception was never folded, so it gets its own `Drop`.) |
| S2-6 | RULED | Kept (monotone). Once a name is a Stage 2 stub in any round it stays a stub, also when the rule that caused it drops later. Fits B35 ("the stub is global"), the B41 round cap (each round adds a stub or a drop) and fail-closed. Only B40 drops happen after stubbing, and each gives exit 6, so the guard never runs on such a build. |
| S2-7 | RULED | Cases' reading stands. `counts.rules` = len of rule rows. `facts` = len of `facts`, twins included. `twins` = facts named `<x>__bv_true`. `stubs` = facts with `stub` not null (Stage 1 and Stage 2, twins included). Report only. |
| S2-8 | RULED | Use the reason of the first citing rule in input order (chunk order, then draft order). |
| S2-9 | CONTRACT-FIX | The ontology contract owns it: module functions `ontology.save(o, path)` and `ontology.load(path)`. There is no `O.save` method. Cases that patch `v5.ontology.save`/`load` are right. Fix: replace `O.save` with `ontology.save(o, path)` in stage2 B51 and "O.json" note, and in build (calls list, Files row `O.json`). |
| S2-10 | CONTRACT-FIX | Spec `O_format.md` line 89 and ontology B49: `test.item` names a `non_code` item. Build B37 fails any other O with exit 1. So on a valid O the part source is `question` by B15 and `question` = the K id by B19 (STG2-211). Stage 2 does not validate O (B55), so it still compiles a code `test.item` by B15 (STG2-65 stays as a defensive case). Fix B16 sentence: "A subtype with a `test.item` holds the item's bare name as `expr`; its source and `question` come from B15 and B19 like any other part (so `question` and the K id for the `non_code` item that ontology B49 requires)." Drop the words "not `question`". |
