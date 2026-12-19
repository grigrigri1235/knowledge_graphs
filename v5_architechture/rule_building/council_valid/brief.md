# Council brief: is each p12 finding valid? (2026-12-18, session 3)

Members: three Fable reviewers (A, B, C). Phase 1: each judges alone. Phase 2: each reads the others' files and settles disagreements. Phase 3: one final verdict per finding.
The user asked for this council so that no fix is built on a wrong finding.

Input: review/p12_review.md section 1, "Merged findings", 92 rows (P12-1 .. P12-92). Each row cites its reviewer notes in review/p12/R01.md .. R15.md. Many notes point to $0 snippets under /tmp/claude-1000/s/033045483522/scratchpad/p12/<id>/.
Code: /home/azureuser/code_projects/predicate_correctness, branch v5-extract, HEAD 179957e. Python: ~/venvs/tau-bench/bin/python, run from predicate_correctness/. Paths here are relative to v5_architechture/rule_building/.

For every finding decide:
- verdict: valid / partly valid / invalid;
- if valid or partly valid: is the type right (fail-open / bug / weak-test / mismatch), and is the reach right (hit today on airline or retail / possible with a new model answer / needs a new domain / not a live path)? Give the corrected value if not;
- reason in at most 2 lines;
- how you checked: code read, snippet run, or note only.
Spend your effort where it matters: check every fail-open and every "hit today" row against the code yourself. For weak-test and mismatch rows a careful read is enough. Do not trust a reviewer's snippet without reading what it does.

Phase 1 output: council_valid/p1_<member>.md (member = fableA, fableB or fableC). One table, 92 rows: id, verdict, type ok?, reach ok?, reason, how checked. Then a short list of findings the review missed, if you saw any while checking (do not hunt for new ones).

Rules:
- Read-only. Edit no repo file. Write only your file and snippets under /tmp/claude-1000/s/033045483522/scratchpad/valid/<member>/.
- Snippets: $0, no network, no LLM. Never run the vendor TGR._step or a guard check on an action that has rules: the vendor judge makes a real paid model call with no gate. Stub the judge (as tests/test_guard.py setUpModule does) or use the fake backend. Write nothing under predicate_correctness/vendor/.
- Do not run the full suite. No git command that changes state. Do not touch predicate_correctness/output/.
- Plain words, one idea per sentence.
