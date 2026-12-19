# G2 lane brief (Stage 2 + formula), 2026-12-19

Read first: `RB/briefs/phase2_common.md` (the walls). This file adds G2 paths and rules.
RB = `v5_architechture/rule_building/rebuild/`. Pytest: `cd <worktree>/predicate_correctness && ~/.venvs/v5/bin/python -m pytest <path> -q`.

## Worktrees
- Group (builders, reviewers, lead): `/home/azureuser/wt/v5-p2-g2` (branch `v5-p2-g2`).
- Tests (case designers, case reviewers, test writers): `/home/azureuser/wt/v5-p2-g2-tests` (branch `v5-p2-g2-tests`). Code there is the skeleton.
- Test agents never open `/home/azureuser/wt/v5-p2-g2/predicate_correctness/`. They read only this brief from the group worktree.

## Modules
| module | contract | facts (ids in `RB/module_map.md` "facts per module") | code files | builder | code reviewer |
|---|---|---|---|---|---|
| formula | `RB/contracts/formula.md` | F4.27, F4.28, F4.64, F4.67-F4.94, F4.98-F4.100, F7.34-F7.37, F1.6, F9.5, F9.9, F9.11 | `predicate_correctness/v5/formula/*.py` | Opus medium | Fable high |
| helpers | `RB/contracts/helpers.md` | F4.109-F4.123, F4.127-F4.129, F6.18-F6.20 | `predicate_correctness/v5/helpers.py` | Sonnet medium | Opus medium |
| stage2 | `RB/contracts/stage2.md` | F4.105-F4.107, F4.151, F4.153, F5.1-F5.36, F5.38-F5.41, F7.12-F7.14, F7.17, F7.53, F2.16, F2.20, F9.7 | `predicate_correctness/v5/stage2/*.py` | Sonnet medium | Opus medium |
| build | `RB/contracts/build.md` | F3.78, F3.79, F4.162, F5.37, F7.18, F7.20, F7.28, F7.30, F7.49, F7.50, F7.64, F7.67-F7.88, F0.1, F0.6, F0.7, F0.9, F1.7, F1.8, F1.10, F2.1-F2.3, F2.19, F8.1-F8.3, F8.7, F8.8, F9.13 | `predicate_correctness/v5/build.py` | Sonnet medium | Opus medium |
Facts live in `RB/facts/sec_*.md` (F3.x in sec_3, F0/F1/F2/F8/F9 in sec_misc, and so on; grep the id).

## Cross-group rule
- G1 owns ontology, envload, tagger, stage0, splitter, draft, draft_checks, stage1, backends. G3 owns paid_gate, guard, fact_eval and runtime.
- Their dataclasses and types are fine to construct in tests. Their function bodies are `NotImplementedError` until they merge.
- A case that can only run with another group's function body is tagged `XG` in the case list.
- `XG` tests go only in `tests/v5/test_<module>_xgroup.py`. G2 is green when every other G2 test passes. `XG` tests run in Session C.
- Where the contract has a seam (callable, injected object), tests pass a fake. That is not `XG`.
- Inside G2, tests may use real G2 modules (stage2 tests may call real formula).

## Output paths
- Case list: `RB/cases/<module>.md` in the tests worktree. Rows: case id (`<MOD>-<n>`), input, expected output or error, source fact id or contract section, `XG` if so. End with `## Trace`: one line per fact id → case ids.
- Tests: `predicate_correctness/tests/v5/test_<module>_<slice>.py` in the tests worktree.
- Disputes, questions, amendment requests: `RB/p2/g2/*.md` in the group worktree (append only).
- Agents do not commit and do not `git add`. The lead commits.

## Seam rule for build (lead, 2026-12-19)
- `run_build(cfg)` has no injection point. So `build.py` calls every other v5 module through a module attribute: `from v5 import stage0` then `stage0.build_o(...)`. Never `from v5.stage0 import build_o`.
- Tests fake a stage by `monkeypatch.setattr("v5.<module>.<func>", fake)`. That is not `XG`.

## Seam rule for helpers.from_o (lead, 2026-12-19)
- `O` in the skeleton is not a dataclass, and its methods are G1 code. So tests never build a real `O` for helpers.
- Tests pass a fake: `SimpleNamespace(items=[SimpleNamespace(kind="helper", name=..., params=[...], python="...", docstring="..."), ...])`. Contract helpers "Uses" row: records expose `kind`, `name`, `params`, `python`.
- The builder reads those attributes. It falls back to `item.extra[...]` when the attribute is missing (the skeleton `ontology.Item` keeps kind keys in `extra`). Tests for the `extra` path may use the real `v5.ontology.Item` dataclass (not XG).

## Seam rule for all G2 modules (lead, 2026-12-19; widens the build rule)
- Every G2 module calls other-group module functions through a module attribute (`from v5 import ontology` then `ontology.wording_warnings(o)`). Tests monkeypatch `v5.<module>.<func>`.
- Tests may build a test-only `FakeO(O)` subclass that fills in the G1 methods (`tool`, `item`, `subtype`, `kind`, ...) from plain lists, plus a stand-in `Chunk`. This is a seam fake, not `XG`.
- Shared fakes live in one file: `predicate_correctness/tests/v5/g2_fakes.py`. Test files import from it. They do not define their own `FakeO`.
- `XG` is for cases that need real G1/G3 behavior (e.g. real `O.save` + `ontology.load` round trips).
