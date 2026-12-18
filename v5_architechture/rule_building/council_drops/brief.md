# Council brief: what Stage 1 does when a drafted part fails a check

## Context (pointers, read as needed)
- Method: /home/azureuser/code_projects/v5_architechture/rule_building/plan.md, decisions.md (newest lines win).
- Stage 1 runner and its drop policy: predicate_correctness/tracker/extract/stage1.py (`prune`, `run`) and the "Build log P7" lines in decisions.md.
- Draft checks: predicate_correctness/tracker/extract/draft.py `validate_draft`.
- The finding: review/p11a_review.md (search "drops a whole safety rule").
- The user's earlier decisions: NO fix loop (rules are built in one pass: O first, rules over O, anything missing added to O). Full automation, no person in the pipeline. Method must be general.

## The problem
Stage 1 (gpt-5.3-codex) writes one draft per policy chunk. Code checks it. With no fix loop, a failing part is dropped, plus everything that names it. If a rule's question item fails a check (e.g. its `second` wording is not shorter than the question), the rule is dropped. A dropped rule means the guard ALLOWS that action: the policy constraint silently disappears.

## Proposal on the table (from the coordinator, not yet reviewed)
- Wording checks (second shorter, length, phrasing) become warnings: logged, rule kept.
- Structural errors still drop the part: unknown names, broken expressions, unsafe helpers.
- Every dropped RULE is listed in the run summary.

## Asked
1. Which checks are "wording" (safe to warn) vs "structural" (must drop)? Go through validate_draft's checks.
2. For structural failures: is dropping right, or is there a safer general option with no fix loop (e.g. keep the rule but make the failed fact always take its blocking value = fail closed; or one automatic repair pass that is not a loop)? Weigh: fail closed blocks good agent actions (success cost), fail open loses policy (safety cost).
3. One recommendation, concrete enough to code.
