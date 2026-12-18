# Common rules for session-2 fix agents (2026-12-18)

Repo: /home/azureuser/code_projects, branch v5-extract, base commit 27540c7. Work from predicate_correctness/. Python: ~/venvs/tau-bench/bin/python.

Read before you start:
- predicate_correctness/tracker/extract/AGENTS.md (binding rules).
- v5_architechture/rule_building/run_plan_finish.md, section "Wave 2".
- The study notes your brief names (rule_building/study/). They already sum up the code. Do not re-derive what they say.
- specs/v4_formats.md before you read any big v4 file.

User decisions that bind you (decisions.md, "User decisions 2026-12-18 (session 2)"):
- No dependency on hand-made per-domain v4 files (data/tool_table.json, v4 rule_set/rule_table/facts/questions files, policies wiki, rules manifest) anywhere on the v5 path. v4 defaults stay unchanged for v4 callers: add optional parameters, never change a default.
- Tools are tagged read or write by an LLM reading their descriptions. Unclear or missing = write (fail closed).
- When unsure, fail closed.

How to work:
- Other agents edit other files in parallel. Edit only the files your brief names. Need a change elsewhere? Report it, do not make it.
- Write the failing test first and see it fail. Then fix.
- Run only your own test modules (your brief names them) plus tests.test_no_gold_scan. Never the full suite. Never proof_gates.sh: the final checker runs them. List every v4 file you edited in your report.
- No paid call, no network, no approval flag, no commit.
- Never run git stash, checkout, reset, restore or clean: other agents' uncommitted work in the same tree would be lost (an agent tried `git stash` on 2026-12-18; auto mode denied it). Use `git diff` to look.
- Build log: at the end, append your lines with ONE shell append (`cat >> v5_architechture/rule_building/decisions.md <<'EOF'` ... ), under the heading your brief gives. Never use an editor on decisions.md (others append at the same time). Never edit old lines.
- Budget: about 100k tokens. Proxy stop: after about 40 tool calls, finish with tests passing and report what is left.
- Final message: at most 12 lines: what changed (file:function), tests run and their result, v4 files edited, anything left or blocking, your tool-call count.
