# Common rules for the p11b reviewers (wave 4, 2026-12-18)

Repo: /home/azureuser/code_projects, branch v5-extract. Code state: commit a3e01fb. Python: ~/venvs/tau-bench/bin/python (from predicate_correctness/).
Read-only review. Edit nothing except your own note file.

Read first:
- predicate_correctness/tracker/extract/AGENTS.md
- v5_architechture/rule_building/decisions.md: "User decisions 2026-12-18 (session 2)", the GATE A line, and the build logs of your modules (search for the module name).
- v5_architechture/rule_building/review/p11a_review.md: the first review. Do not repeat its fixed findings; do say if a fix is wrong or incomplete.
- specs/O_format.md and specs/draft_format.md as needed.

What to look for, in this order:
1. Fail-open: any path where an error, missing data or a wrong tag lets an action through that should block. This matters most.
2. Correctness bugs.
3. Generality: benchmark or domain names, or v4 hand-made per-domain data, reached on the v5 path.
4. Mismatch with decisions.md.

Each finding: id, type, file:line, a concrete scenario (inputs -> wrong result), suggested fix, confidence (high/medium/low), and whether you confirmed it by running a small snippet ($0, no network, no LLM, write only under /tmp/claude-1000/).
At most 12 findings, most severe first. Then a short "checked and fine" list and a "not checked" list.
Write them to your note file. Budget about 100k tokens; read the modules in your group, not the whole repo.
Final message: at most 10 lines: note path, finding counts by type, the top 3 in one line each, tool-call count.
