# Rules for v5 extraction code (tracker/extract/)

Purpose: build the rule set (O, draft, stages 0-2) from a domain policy. Read before you edit.
Plan: /home/azureuser/code_projects/v5_architechture/rule_building/plan.md
Decisions: /home/azureuser/code_projects/v5_architechture/rule_building/decisions.md
Formats: /home/azureuser/code_projects/v5_architechture/rule_building/specs/O_format.md and specs/draft_format.md

## Generality
- Put no benchmark or domain names in code, prompts or tests.
- Derive every name, type and rule from the schema or the data.

## Answer key
- Never use "gold" in an identifier or a path string. Use "vip" in fixtures.
- "gold" as a plain data value is fine.
- Never import a scoring module or gold code.
- tests/test_no_gold_scan.py enforces this. Keep it passing.

## v4 safety
- v4 behaviour must not change.
- Edit a v4 file only if the change is additive and your brief names the file.
- After any v4 file edit, run `scripts/proof_gates.sh light`.
- It must print OVERALL PASS, with G1 equal to the baseline.
- Exception (2026-12-18): when your brief says other agents run in parallel, do not run proof gates yourself. The named final checker runs them once, while nothing else runs. Say in your report which v4 files you edited.

## Tests
- Work from predicate_correctness/. Python is ~/venvs/tau-bench/bin/python (not the default python).
- One module: `~/venvs/tau-bench/bin/python -B -m unittest -v tests.test_<name>`
- Full suite: `scripts/run_tests_parallel.sh [globs]`. It prints the summary path. Read the *_totals.txt file there.
- Add a test for every change.
- When you fix a bug, write the failing test first and see it fail.
- Tests use the standard library only. No network.

## Paid calls
- Never make a paid LLM call.
- Use the standin, saved or fake backends.
- The real Stage 1 backend runs only when the user sets an explicit approval flag. Never set it yourself.

## Commits
- Never commit. Never push. Leave changes in the working tree.

## Build log
- Append one line per decision to the end of decisions.md, under a heading "## Build log <part>".
- Never edit or delete old lines.

## Ownership
- Edit only the files your brief names.
- If you need a change elsewhere, report it. Do not make it.
- If the full suite fails in a file you did not touch, report it. Do not fix it.

## Budget
- Aim for about 100k tokens.
- If you are about to go over, stop with the tests passing and report what is left.
- Report your real token use.

## Reading
- Before you read a large v4 file, read the specs and research notes first (specs/, research_O.md).

## Safety direction
- When unsure, fail closed. Return the blocking value.
- Never fail open.

## Testing while others work (retro 2026-12-18)
- During your work run only your module's tests: `cd predicate_correctness && ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_<module> -v` (plus `tests.test_no_gold_scan` if you add files).
- Run the full suite (`scripts/run_tests_parallel.sh`) only if your brief says you are the final checker. Other agents may be mid-edit.
- A brief has at most 3 deliverables and touches 1-2 modules. If yours is bigger, say so and stop.

## Running v5 and test fixtures (2026-12-18)
- End to end at $0: `scripts/v5_smoke.py` (compile canned drafts) and `scripts/v5_e2e.py` (guard arm offline on saved conversations). The τ-bench runner (`cmd_run`) is two-domain only; do not use it for v5 domains.
- A made-up domain for tests already exists: `tests/fixtures/v5_nodeps/` (env package, DB, 4 tools, policy, tagger answer, draft). Reuse it; do not build a new one. `tests/test_v5_no_v4_deps.py` has the tripwire helper.
- Stand-in model runs: `--backend standin --standin-dir DIR` (tracker/extract/backends.py).
