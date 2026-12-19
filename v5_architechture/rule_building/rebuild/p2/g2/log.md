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
