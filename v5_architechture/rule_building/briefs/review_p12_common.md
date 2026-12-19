# Common rules for the p12 reviewers (session 3, 2026-12-18)

Repo: /home/azureuser/code_projects, branch v5-extract, HEAD 179957e. Python: ~/venvs/tau-bench/bin/python, run from predicate_correctness/.
The last review (p11b) read the code at a3e01fb. Everything after it is unreviewed. You review the change a3e01fb..HEAD in your modules: `git diff a3e01fb..HEAD -- <file>`. Read the whole file for context.

Read first:
- predicate_correctness/tracker/extract/AGENTS.md
- v5_architechture/rule_building/decisions.md: "User decisions 2026-12-18 (session 2)" (line 242 on), the build logs that name your modules (grep the module name), and the session 3 lines at the end. The newest line wins.
- v5_architechture/rule_building/review/p11b_review.md: the last review and its follow-ups FU1-FU13. Do not repeat a fixed finding. Do say if a fix in your modules is wrong or incomplete.
- v5_architechture/rule_building/plan.tex (rev 3) as needed, for what the code should do.

What to look for, in this order:
1. Fail-open: any path where an error, missing data, a wrong tag, a wrong polarity or a dropped rule lets an agent step through that should be blocked. This matters most.
2. Correctness bugs.
3. Tests that do not test what they claim. Example: the D1 bug passed all 1253 tests because no fixture had two tools sharing an argument name.
4. Mismatch with decisions.md.

Out of scope: style, naming, speed, and choices the user made on purpose (no helper time limit; None compares plain; the drop and stub policy in council_drops/agreed.md).

Each finding: id, type (fail-open / bug / weak-test / mismatch), file:line, a concrete scenario (inputs -> wrong result), suggested fix, confidence (high/medium/low), and whether you confirmed it with a small snippet.
At most 10 findings, most severe first. Then a short "checked and fine" list and a "not checked" list.

Rules:
- Read-only. Edit no repo file. Write only your note file and snippets under /tmp/claude-1000/s/033045483522/scratchpad/p12/<your id>/.
- Snippets: $0, no network, no LLM. Do not run the full suite.
- Never run the vendor `TGR._step` or a guard check on an action that has rules: the vendor judge makes a real paid model call with no gate (happened in p12 R11, 2026-12-18). Stub the judge or use the fake backend. Write nothing under predicate_correctness/vendor/.
- No git command that changes state (no stash, checkout, reset, commit).
- Do not touch predicate_correctness/output/. It holds the only copy of the stand-in answers.
- Budget about 100k tokens. Read your modules, not the whole repo. Put what you skipped under "not checked".
- Writing style: one idea per sentence, plain words.

Final message: at most 8 lines: note path, finding counts by type, the top 3 in one line each.
