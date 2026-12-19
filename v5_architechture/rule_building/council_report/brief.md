# Council brief: four small decisions (2026-12-18, session 3)

Members: Fable, Sonnet, Opus. Phase 1: each decides alone. Phase 2: each reads the others' phase-1 files and revises. Phase 3: one decision per question.
The user delegated these to the council because they are small. Decide; do not ask the user.

Context (read only what you need; all paths relative to v5_architechture/rule_building/):
- report/notes.md: the agreed brief for the v5 architecture report. Key line: "show the architecture, claim nothing from the stand-in numbers".
- report/outline.md: per-block outline of the short and full report versions.
- report/example_c3r5.md: facts on the worked example.
- council_drops/agreed.md: the approved policy for failed parts (stubs and drops).
- ../wiki/prob-silent-rule-loss.md: why dropped rules are a risk.
- review/p12/R14.md: the run-script review (findings F1, F2 and the "drop gate" notes).

## Q23. A second example for the question path
The report follows one rule through the pipeline: airline C3.r5 (gold-member free bags). It uses only code items (a formula and a helper), never a run-time question to an LLM. So the question path (question item, window, LLM yes/no) has no example. Option A: add a second, shorter example, airline C1.r6 ("the user confirmed the listed action", policy sentence S3), in the stage-1 and run-time sections. Option B: explain the question path without an example. Option C: another choice you argue for.

## Q24. How to show the baggage block
At run time the guard blocked one call: gold member, 1 passenger, cabin stored as basic economy, 3 bags, 0 paid. The guard expects 1 paid bag. If an earlier cabin change had taken effect, 0 paid would be right. So the block may or may not be correct. The report claims nothing from results. Option A: show the block as mechanics only ("the DB says basic economy, so the guard expects 1 paid bag"), no claim on who was right. Option B: use a made-up clean case instead. Option C: another choice.

## Q25. Testing in the full version
Should the full version describe how the code is checked (unit tests; proof gates that show v4 results do not change; a made-up domain run end to end with a tripwire on every v4 file read; smoke runs), with no result numbers? Option A: yes, one paragraph. Option B: no, it is not architecture. Option C: another choice.

## Q13. Should a dropped rule fail the run?
A dropped rule is a rule the model wrote that code deletes because it cannot work (example: it reads an argument its action does not have). Its action is then unchecked: the one place the policy fails open. Today every drop is listed in summary.json, but the run still exits 0. A stub-rate gate already fails the run (exit 5) above 10% stubs.
The run-script review (R14) adds: a lost chunk (a whole chunk's draft failed) also exits 0, even with 0 rules; a rerun that stops early leaves an old "OK" summary in the folder. Some respond rules are dropped on purpose by policy (a respond rule that reads a stub is dropped, because a stub would block every reply).
Decide: (a) should any dropped rule fail the run? (b) should a lost chunk fail the run? (c) do respond rules dropped on purpose count? (d) anything else the gate must cover.

## Phase 1 output
Write council_report/p1_<member>.md (member = fable, sonnet or opus). Per question: your decision, the reason in at most 5 lines, your confidence, and what would change your mind. Keep it under 600 words. Plain words, one idea per sentence.
Read-only otherwise. No git command that changes state. Do not touch predicate_correctness/output/ or vendor/. Run no code that can reach a model.
