# G3 lane brief (every G3 subagent reads this, after `RB/briefs/phase2_common.md`)

G3 modules, in lane order: paid_gate, conversation, state, window, questions, fact_eval, guard, replay.
RB = `v5_architechture/rule_building/rebuild/` inside your worktree.

## Two worktrees (pick the one for your role)
| role | worktree | may edit |
|---|---|---|
| case designer, case reviewer, test writer | `/home/azureuser/wt/v5-p2-g3-tests` (branch `v5-p2-g3-tests`, code = skeleton `fcfaef6`) | `RB/cases/<module>.md`, `RB/p2/g3/notes/<module>.md`, `predicate_correctness/tests/v5/test_<module>_*.py` |
| builder | `/home/azureuser/wt/v5-p2-g3` (branch `v5-p2-g3`) | `predicate_correctness/v5/<module>.py` only (plus `RB/p2/g3/disputes.md`, append only) |
| code reviewer | `/home/azureuser/wt/v5-p2-g3` | its review file `RB/p2/g3/reviews/<module>_<n>.md` only |

- Never use the other worktree. Never edit another module's files. Do not commit, do not `git add`. The lead commits.
- Never run `git stash`, `git checkout -- <file>`, `git reset` or `git restore`. Other agents edit files in the same worktree at the same time, and the stash is shared by every session on this machine. To see a run without a file, use `pytest --ignore=<test file>`; never move other files aside.
- Case and test agents: the wall in `phase2_common.md` section 1 holds. You read only the contract, facts, `RB/module_map.md`, skeleton signatures (in your worktree they are the `fcfaef6` skeleton), `~/.claude/skills/tdd/SKILL.md` (+ `tests.md`, `mocking.md` there).
- Facts: `RB/module_map.md` "facts" table names the fact ids per module. They are in `RB/facts/sec_*.md`. Grep the ids; do not read whole fact files.

## Cross-group modules (not built in this branch)
G1 owns envload, ontology, backends. G2 owns formula, helpers, stage2. In this branch they are skeletons that raise `NotImplementedError`.
- A test never relies on their real code. It passes a fake through the contract's seam (callable argument, dataclass, protocol object).
- If the contract has no seam for a needed call, the test uses `monkeypatch.setattr` on that module's public function (for example `v5.stage2.load`). Mark such a case `seam: monkeypatch <name>` in the case list. Say so in your report.
- Data types the other group owns (ontology `O`, `Compiled`, ...): build them with the skeleton's dataclasses if they exist; else use a minimal fake object with only the fields the contract names.
- `paid_gate` is G3's own. Its tests must run its side effects (audit hook, socket block) in a subprocess (`subprocess.run([sys.executable, "-c", ...])` with a timeout) because the conftest already installs a process-wide gate and audit hooks cannot be removed. The subprocess must import only stdlib and `v5.paid_gate`, with `cwd` = `predicate_correctness`.

## Case designer (Sonnet)
Write `RB/cases/<module>.md`:
- Table: `case id | input | expected output or error | fact id(s)`. Ids `<MOD>-001` up (short prefix, e.g. `PG`, `CV`, `ST`, `WN`, `QS`, `FE`, `GD`, `RP`).
- Behavior through the public interface only. One behavior per case. Cover every contract clause and every fact the module map lists. Include error cases and edge cases (empty, boundary, unicode, order).
- Group cases under `## Slice A`, `## Slice B`, ... of about 25-45 cases each, so one test writer takes one slice.
- End with `## Trace rows` (`fact id -> case ids`) and `## Open points` (contract gaps, unclear spec; each with your proposed reading).
- Report: path, case count, slice count, top 3 open points.

## Case reviewer (Opus)
Read the contract, the facts and the case list. Fix the case list in place: add missing behaviors, fix wrong expectations, delete tests of internals. You have the final call.
For each open point: settle it if a fact or the contract settles it (write the ruling next to it). Else move it to `RB/p2/g3/notes/<module>.md` as either `AMENDMENT:` (contract must change; name the case ids it blocks) or `QUESTION:` (changes what the guard blocks or allows, cost or run shape) or `LEAD:` (no behavior effect; your suggested ruling).
Report: cases added/changed/deleted, blocked case ids, top 3 points.

## Test writer (Sonnet)
Take your slice of `RB/cases/<module>.md`. Write `predicate_correctness/tests/v5/test_<module>_<slice letter lower>.py`.
- One test per case; put the case id in the test name (`test_pg_001_...`). Shared fakes go in your own file (no shared conftest edits).
- Run `cd predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/test_<module>_<x>.py -q`. Every test must fail with `NotImplementedError` (or be xfail-free failing on it), never with ImportError, NameError or a fixture error. Paste the tail count in your report.
- Do not skip a case. If a case is untestable, write why in `RB/p2/g3/notes/<module>.md` under `TESTWRITER:`.
- Report: file, test count, fail reason count (`NotImplementedError` vs other), any case you could not write.

## Builder
Work in `/home/azureuser/wt/v5-p2-g3`. Read the contract, the facts, the tests `tests/v5/test_<module>_*.py` and `RB/cases/<module>.md`. You may read v4/v5-old code as a reference only (`git show v5-old:<path>`); never import or run it.
- Edit only `predicate_correctness/v5/<module>.py`. Never edit `tests/`. Do not touch other modules, even if they are skeletons. If you need another module's real behavior, depend on it only through the contract seam.
- Run only `cd predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/test_<module>_*.py -q`. Never run module code outside pytest.
- Work in case-list order until all pass. If you think a test is wrong, append to `RB/p2/g3/disputes.md`: `## <case id>`, the test name, what it expects, why you think the contract says otherwise (quote the contract line). Skip it and go on. Never weaken code to fit a wrong test silently.
- Replace skeleton placeholders as `next_time.md` "State" says (guessed names, empty tables).
- Report: pass/fail/disputed counts, lines of code, top 3 things for the reviewer.

## Code reviewer (Opus, Fable for paid_gate and guard)
Read the contract, the facts, `RB/cases/<module>.md`, the diff (`git diff HEAD -- predicate_correctness/v5/<module>.py` or the commit the lead names), and the pytest result (run it). Write no code.
Check: every contract clause is implemented, fail-open paths, behavior the tests do not cover, wrong error types, hidden coupling to other modules' internals, $0 rules.
Write `RB/p2/g3/reviews/<module>_<n>.md`: verdict `ACCEPT` or `FIX`, then a numbered fix list (each: file:line, what is wrong, contract or fact line). Also list missing cases (case id ideas) for the lead.
Report: verdict, fix count, top 3.

## All agents
- Budget about 100k tokens and well under 10 minutes. If you will run over, stop and report what is left.
- Final reply: 5 lines max.
