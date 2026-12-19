# G2 log

## 2026-12-19 lead (Opus, G2 session)
- Worktrees: `/home/azureuser/wt/v5-p2-g2` (group), `/home/azureuser/wt/v5-p2-g2-tests` (tests). Both from `v5-extract@bae2e0c`. Brief: `p2/g2/brief.md` (commit c07c2a9).
- Lead decided: cases that need another group's function body are tagged `XG` and go in `tests/v5/test_<module>_xgroup.py`. G2 green = all non-XG G2 tests pass. XG tests run in Session C. Reason: G1/G3 run in parallel; G2 must not wait.
- Lead decided: case files live in the tests worktree and reach the group branch with the tests merge.
- Lead decided: builders draft from the contract in parallel with case design (plan Session B step 3). They share the group worktree, own disjoint files, and never commit. The lead commits per module with named paths.
- Wave 1 launched: 4 case designers (Sonnet medium), 4 draft builders (formula Opus medium, others Sonnet medium).
- helpers draft done (uncommitted). Builder's open points for the test round: `from_o` reads `python`/`params` from item, then `extra`, then `extra["helper"]` (ontology must say which); too-long + unparsable source returns size problems plus `syntax` (vs B1 "exactly one problem"); `call` error precedence guessed (unknown, arg_count, not_runnable, none_arg).
- build cases: 95 (BLD-1..122 with gaps), 5 XG (BLD-22, 58, 59, 120, 121). Lead decided seam rule (brief "Seam rule for build"): build calls stages via module attributes; tests monkeypatch `v5.<module>.<func>`. Reason: contract gives `run_build(cfg)` no injection point; monkeypatch needs no contract change.
- helpers cases: 148 (HELPERS-1..148), 0 XG. Lead ruled the from_o seam (brief "Seam rule for helpers.from_o"); AR-G2-1 filed, non-blocking.
- build draft done (uncommitted), seam rule applied. Builder's open points: B3 literal (non-empty `--out` without `build.log` exits 2); B29 unbindable-stub lines not built; assumed `Drop.rule_id == Rule.id`.
- stage2 cases: 210 (STG2-1..210), XG only write/load (STG2-196..208). Lead accepted `FakeO(O)` subclass + monkeypatch of `ontology.wording_warnings`, `splitter.numbered` as seam fakes (brief "Seam rule for all G2 modules"). Shared fakes in `tests/v5/g2_fakes.py`. Reason: otherwise every compile case is XG.
- formula cases: 405 (FORMULA-1..405), 0 XG, 3 slices. Lead decided AR-G2-2 (B41b kind names are typos for `not_bool`/`missing_field`, per T18).
- stage2 draft done (uncommitted), new file `stage2/check.py`. Reads O attributes `tools/items/subtypes/types` directly, and `o.item/o.subtype` in check. Builder's open points: B15 source for a subtype with `test.item` (closure source); folded exception dropped with its respond parent gets no own Drop; both_polarity warning shape guessed.
- formula draft done (uncommitted, Opus). Builder lead-choices to check in review: `is` only with None/True/False else `bad_operand`; loop over non-list `bad_operand`; generators in min/max/sum/any/all run fully; recursion/memory error → `internal`; helper missing from `env.helpers` → `type_error`; code items read `extra['expr']`.
- AR-G2-2 updated: both B41b rows `not_bool` (T54). Sent to formula case reviewer.
- build case review done: 5 added, ~45 sharpened. Slices A 28, B 33, C1 27, C2 28. XG: BLD-22, 58, 59, 120, 121, 124. AR-G2-B1..B4 filed by reviewer (non-blocking; B2/B3 pinned to reviewer reading).
- helpers case review done: 152 cases, 3 slices (1..43, 44..95, 96..153). Lead accepted `skeleton-green` exemption for HELPERS-1..7 and 140 (constants the skeleton already defines). HELPERS-42 accepts `import` or `top_level` (both block).
- 2026-12-19 disk hit 100% (6 full worktrees x 1.4G; 1.2G is tracked `predicate_correctness/output/`). Lead set both G2 worktrees to sparse checkout without `predicate_correctness/output/` and `handbook/`. Freed about 5G. Helpers slice-2 writer died on it; respawned. Lesson for next time: make phase worktrees sparse from the start.
- helpers tests: check_shape 88 (81 NIE fail, 7 skeleton-green), set 97 (96 NIE fail, 1 skeleton-green). build fakes `tests/v5/g2_build_fakes.py` written.
- stage2 case review done: 216 cases (STG2-1..217, 99 removed), slices 1=53, 2a=50, 2b=45, 3=68; XG only STG2-217. `## Fakes` spec added. Reviewer filed 10 non-blocking ARs (cases avoid asserting them). Reviewer ran 125k tokens / 7.4 min: over the 100k budget; next time split stage2 review in two.
- build C1 tests: 33, all NIE. Shared `g2_build_fakes.make_o` builds real `O(...)` → TypeError on skeleton; C1 writer patched it locally. Lead: fix in shared file after all build slices land, then drop local patches (no workarounds).
- helpers builder: 338/338 pass, committed f99d60f. Opus code review 1 running.
- build tests: A 30 (+1 XG), B 37 (+2 XG), C1 33, C2 36 (+3 XG); all NIE on skeleton. Shared `make_o` bug fixed once by a cleanup agent; local workarounds removed.
- formula case review done: 423 rows, 4 slices (check ~93, eval_access ~132, eval_math 111, cond_spec ~86). `## Fakes` spec added. AR-G2-F1 filed (positional `events('x')` follows `tool=` rule). Tests rely on: `FUNCTIONS` a plain dict read at call time; `content_problems` calls `helpers.check_helper` via module attribute, uses `Scope.from_o`, skips `broken: true`. Reviewer ran 126k tokens / 7.4 min (over budget).
- build builder: 136/136 non-XG pass. `--tags` builds `TagResult(source="table", tags=<raw dict>)` itself (BLD-36); stage2 stub `kind` None (BLD-124 XG).
## 2026-12-19 11:30 UTC: STOPPED, usage limit hit (resets 13:30 UTC)
Done: helpers green (f99d60f, review not done). build green (this commit, review not done). Tests committed: helpers, build, stage2 slices 1 (rules) and 2b (stubs) in tests branch.
Left, in order:
1. stage2 tests: slice 2a `test_stage2_facts.py` is PARTIAL (untracked in tests worktree; writer died). Slice 3 `test_stage2_files.py` not written. Re-run both writers.
2. formula tests: 5 writers died (check, eval_access_a 116-180, eval_access_b 181-238+409-415+417, eval_math 239-349, cond_spec). Any partial files are untracked in the tests worktree. Re-run.
3. Merge tests branch into group; stage2 builder and formula builder (Opus) to green.
4. Code reviews: helpers, build, stage2 (Opus medium); formula (Fable high). Opus helpers review died mid-write: check log.md for a partial section.
5. Rule the stage2 reviewer's 10 ARs and AR-G2-B1..B4, AR-G2-F1. Merge to v5-extract. Write next_time_g2.md.
- helpers code review 1 (Opus, `review_helpers_1.md`): FIX, 4 items. Blocking: attribute store through an alias rewrites `math` process-wide (fail open). Lead filed AR-G2-H1 (any attribute store = `module_attr_write`). Other items: bad `params`/`name` types make building raise (B19); import alias names skip B11; unhashable name in `call` raises TypeError. No test covered them, so a blind test writer adds HELPERS-154+ first, then the builder fixes.
- formula tests: 752 total, draft passes 749. stage2 tests: 233 non-XG, draft passes 191.
- Arbiter (Fable) ruled 17 open items (`ar_rulings.md`): 10 RULED, 7 CONTRACT-FIX (for Session C), 0 USER.
- build code review 1 (Opus, `review_build_1.md`): FIX, 7 items. Items 1-3 are test/fake errors against G1 contracts (tests pass only because fakes match the code). Filed D-G2-1..3 to the arbiter. Items 4-7 are code fixes (refused dir still gets build.log; stage2 stub kind None; substring filter hides unbindable lines; argparse allows abbreviations).
- formula code review 1 (Fable, `review_formula_1.md`): FIX, 5 items. HIGH: `events('book', tool='cancel')` runs as `book` (AR-G2-F1 wants `events_argument`); NaN/inf inside list/tuple/dict operands of `== != in not in` and `exists(nan)` not blocked (T21/T39). MED: kind keys read only from `extra` (AR-G2-1 says attribute first); `content_problems` raises on malformed helper params/name (B46). Lead ruled item 5 (helper `SystemExit` escapes `evaluate`) no change: a checked helper cannot name `SystemExit` or import `sys` (B5/B11), and `KeyboardInterrupt` must propagate. Blind test writer adds FORMULA-425+, then Opus builder fixes.
- stage2/formula disputes (7 + D-G2-F1) all TEST-WRONG; tests fixed. build disputes D-G2-1..3 TEST-WRONG; tests and code fixed.
- 2026-12-19: formula review-1 fixes in (cf6f9cf), 766/766 after dropping FORMULA-429a (lead ruling D-FORMULA-429a). Fable review 2: FIX, 1 LOW that fails closed: a subtype whose name is not text makes `Scope.from_o` raise TypeError (B46). Note: code `bad_record` is not in B45 (CONTRACT-FIX for Session C).
- 2026-12-19: early merge of formula + helpers into v5-extract (39c5c34), on request of the planning session (G1 was blocked). G1 notified.
- On hold (planning session: usage limit): stage2 review-1 fixes (tests STG2-218..230 committed), build review-2 fix (tests BLD-125..128 committed), formula LOW item.
