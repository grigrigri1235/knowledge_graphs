# G2 amendment_requests

## AR-G2-1 (non-blocking, 2026-12-19): helper item keys on `ontology.Item`
- helpers contract B29 / "Uses": `from_o` reads `kind`, `name`, `params`, `python` from each item. The skeleton `ontology.Item` keeps kind keys in `extra`.
- G2 reads attributes first, then `extra`. Ask for G1/Session C: confirm where `params`/`python` live on `Item`, so XG tests can check the real path.
## AR-G2-2 (non-blocking, lead reading applied, 2026-12-19): formula B41b kind names
- B41b says `not_boolean` and `missing_argument`. The Blocking-kinds list and table rows T13/T18/T38 say `not_bool` and `missing_field` (T18: `args['m']` missing → `missing_field`).
- Lead reading: B41b typos. G2 uses `not_bool` and `missing_field`. Ask: fix B41b text in the shared contract.
## AR-G2-B1 (non-blocking, build case review, 2026-12-19): summary.json in a non-build out dir
- B3 refuses an out dir that is not empty and has no `build.log` (exit 2, `out dir is not a build dir`). The exit table says the summary is written for every exit 2 except bad arguments. Writing `summary.json` would add a file to a folder the build just refused to touch.
- Reviewer reading: return the summary in `BuildResult` only; write nothing into that dir. Tests (BLD-33) assert neither way. Ask: state it in the contract.
## AR-G2-B2 (non-blocking, 2026-12-19): tagger BackendError caused by PaidCallRefused
- B9 gives reason `paid call refused` when `Stage1Aborted.__cause__` is `PaidCallRefused`. For the tagger it says only "tagger abort → `aborted at tagger`".
- Tests (BLD-61) require `aborted at tagger` and allow an extra `paid call refused`. Ask: should the tagger get the same `__cause__` rule as Stage 1?
## AR-G2-B3 (non-blocking, 2026-12-19): reason text for exit 1 from ontology.validate
- B37 says validate problems fire exit 1. B20 says gate 1 fires only on `stage2.check`. The reason table has one exit-1 text, `cross-file problem`.
- Reviewer reading: B37 problems use `cross-file problem` too; each `OProblem` goes into `problems` as `str(p)`. Tests (BLD-92) pin this. Ask: fix B20 wording to include B37.
## AR-G2-B4 (non-blocking, 2026-12-19): rules_reaching_stub after Stage 2
- B24 defines it on kept rules. Build reads `Stage1Result.rules_reaching_stub`. With Stage 2 drops or Stage 2 stubs the two can differ. The contract does not say if build recomputes.
- Tests pin only the case with no Stage 2 drops or stubs (BLD-100, BLD-101). Report-only key, so the lead decides. Ask: state copy or recompute.
- AR-G2-2 update (lead, 2026-12-19): T54 blocks a non-bool `and` operand with `not_bool` when it runs. In `args and args['k'] > 5` the left operand is the dict `args`. So both B41b rows (args={} and args={'other': 1}) give `not_bool`. This supersedes the `missing_field` reading above. No guard effect: both rows block either way.

## stage2 (case reviewer, 2026-12-19)
None of these blocks a test: the cases avoid asserting them. Lead may rule and log.
1. Fact `sources` order is not stated. The example `["database","question"]` fits both "sorted" and "B15 list order". Proposal: sorted.
2. B15/B19 "reaches": the cases read it as transitive over the closure (a code item naming a code item that uses `args` → `arguments`). Confirm.
3. B29 "the `both_polarity` warning stays": no contract line says who emits it or its `chunk`/`part`/`detail`. Cases assume Stage 2 adds it to `Compiled.warnings` (`stage "stage2"`, `kind "both_polarity"`). Confirm or move.
4. B40/B42: when a respond drop removes the only user of a Stage 2 stub fact, the fact leaves `facts` (B14). Does its `Stub` stay in `Compiled.stubs`? Affects the stub rate (exit 5).
5. B40 "exceptions folded into a dropped rule go with it": does each such exception get its own `Drop` (and which reason)? B9 gives one for B5/B8 parents.
6. B41: is a stub caused only by a rule that later drops kept (monotone) or recomputed? Example: an `unbound name` stub found only through a respond rule that then drops.
7. Rule table `counts`: `facts` includes twins? `stubs` counts Stage 1 stubs too? Cases assume: facts = len(facts) with twins, twins = `__bv_true` facts, stubs = facts with `stub` not null.
8. B13 `reason` when every citing rule dropped but for different reasons: which reason? Proposal: the first citing rule in input order.
9. Contract says `O.save`; the skeleton has module function `ontology.save(o, path)`. Cases patch `v5.ontology.save`/`load`.
10. Ontology B49 limits `test.item` to non_code items, but A2-X51's reason says it may be a code item or field. Cases cover both (STG2-65 code, STG2-211 non_code).

## AR-G2-F1 (non-blocking, reviewer reading applied, 2026-12-19): formula positional `events` argument
- B5 allows `events` 0-1 positional args. B12 checks only `events(tool=X)`. The contract does not say what a positional arg means.
- Reviewer reading (fail closed): a positional arg is the tool and follows the B12 rule. `events('nosuch')` → `events_argument`; `events('book')` runs as `tool='book'`. Cases FORMULA-407, 409.
- Ask: state this in B12 of the shared contract.
## AR-G2-H1 (lead reading applied, 2026-12-19): helpers B10 attribute stores
- Review 1 found that `m = math; m.isfinite = bool` passes B10 and rewrites the real `math` module for the whole process. Aliases through subscripts, walrus and loop variables do the same. Then a NaN result passes the B26/B28 plain-value check: fail open.
- Lead reading: every attribute store or delete in a helper (`x.a = v`, `x.a += v`, `del x.a`, on any target) is problem `module_attr_write`. Reason: B10's purpose is to stop module writes, and static code cannot track aliases. A helper refused this way is not runnable, so its facts block. Ask: confirm B10 wording "any attribute store".
