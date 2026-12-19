# Rebuild session A (2026-12-19)

Category: history. Source: `rule_building/decisions.md` "Session A", `rule_building/rebuild/`.

- On 2026-12-19, step 0 deleted v4 and v5 code (ce04449). It is kept at tag `v5-old`.
- On 2026-12-19, inventory a §6 showed that unset keys do not stop paid calls on this VM (Azure Managed Identity). As of `9682643`, `predicate_correctness/tests/v5/conftest.py` blocks network, IMDS, LLM client imports and key env vars, self-contained.
- On 2026-12-19, pytest was not installed in any env. The conftest writer used `PYTHONPATH=/tmp/v5_pytest_pkgs`. User item.
- Subagent budget: 9 of about 50 agents went over 100k (inventories, design lead about 200k, seam judge, council). Cause: slices too big for one reader (12-19k code lines; 1,100+ contract lines plus facts). Lesson: about 600 lines of contract plus facts per reviewer, one reviewer per slice.
- The user asked if the six-agent council was overkill; the lead agreed (see [pref-councils](pref-councils.md)). The user wants the lead's context under about 200k; this session handed off at 223k.

## End of session A (2026-12-19)
- On 2026-12-19, the council was merged by 3 Opus medium agents, one per slice (about 62k tokens and 2 min each). The lead settled 15 cross-slice conflicts (`rule_building/rebuild/council/fixes.md` L1-L15). Source: `council/fix_log.md`.
- On 2026-12-19, the user answered the 1e batch: all A. Contracts v1 were frozen at `3d0a670`. Supersedes the pytest line above: pytest lives in `~/.venvs/v5` (Python 3.12).
- As of `predicate_correctness@fcfaef6` (this repo), `predicate_correctness/v5/` is a stdlib-only skeleton. Every body raises `NotImplementedError`.
- Lesson (2026-12-19): parallel editors drift on shared seams (step index vs `Step`, yes/no vs block/allow). A lead grep for the old form before freeze caught them.
