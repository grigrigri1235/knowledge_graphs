# Step 1e user batch (agent-facing)

Answer by letter. A is always the recommendation. Merged: A2 'question_style source' = item 10; B-F9 item 1 = item 19; U5/U6/U3/U7 repeats from slice B merged into items 13, 15, 16, 17.

1. [Build] A rule is dropped during the build (src: X.1, C0.1)
   - today: The report and the sheet disagree on what happens when the build drops a rule.
   - A: Build fails with exit code 6.
   - B: Build passes and only logs the drop.
   - recommend: A. Both the report and the sheet already decided a drop is a failure.
2. [Build] Build with no env package (src: A1-X10, X.4)
   - today: The spec only allows an empty database at run time. It says nothing for the build.
   - A: Stop the build with exit code 2.
   - B: Build on an empty database.
   - recommend: A. The build needs all three inputs. An ontology with no tools drops every rule anyway.
3. [Build] TAU_BENCH_DIR must be set (src: A1-X20)
   - today: If you pass no env path, the build uses a fixed path on this machine.
   - A: Require the TAU_BENCH_DIR variable. Run scripts must set it.
   - B: Keep the fixed machine path.
   - recommend: A. A wrong machine then fails loudly instead of building on an empty database.
4. [Build] Which draft faults lose a whole chunk (src: U10, G7.1, G4.7)
   - today: The spec names two fates (lose the chunk, or stub one item) but not which fault gets which.
   - A: Lost chunk for: not JSON, parts not a list, unknown top key, or no rules with no reason. A reason given with rules is only a warning. An empty or missing second question stubs that one item.
   - B: Lose the chunk for every fault.
   - C: Stub the item for every fault.
   - recommend: A. Each choice fails closed. The spec already sets the two fates.
5. [Build] The 'unknown effect' window (src: X.8, X.10)
   - today: Two texts disagree. One says the strictest window. One says the same-tool floor rule.
   - A: Use the same-tool floor rule (F7.46). Say it only over-blocks when the answer is yes. A failed build exits 6.
   - B: Use the strictest window.
   - recommend: A. This matches the numbered facts. The strict window would block more than needed.
6. [Build] Imports allowed in helper code (src: X.3)
   - today: Sources differ on which imports helper code may use.
   - A: Allow only datetime and math (F4.110).
   - B: Allow no imports.
   - recommend: A. F4.110 names these two.
7. [Build] Report text fixes (no code effect) (src: X.2, X.5, X.6, X.7, X.9, X.11, X.12)
   - today: Seven sentences in the report contradict the sheet.
   - A: Apply all seven. Example: three sentences S22-S24. Check fields the check can type. Key arguments 0 to 2. Drop the claim that every failure blocks. Say the one open door code can see, plus seven prompt-only holes. Say the formula language is v4's plus listed additions, and the decision code is new. Define skip and lost chunk in the glossary.
   - B: Apply some. Say which.
   - recommend: A. Report and sheet already agree on each one. It changes words only.
8. [Stage 1-2] Check tool names in events() (src: A2-1, F4.155, F7.65)
   - today: A question can name a tool in events(tool=...). Nothing checks the name today.
   - A: Check it at build. A name that is not an O action makes the item a stub.
   - B: No check.
   - recommend: A. It fails closed and costs nothing. The open hole shrinks to a wrong name that is still a real action.
9. [Stage 1-2] Do not rewrite tool names in events() (src: A2-3, F4.153)
   - today: F4.153 says code rewrites the O tool name inside events(). Events already carry the O name.
   - A: No rewrite. Events match the O name directly. This needs spec amendment A3.
   - B: Keep the rewrite.
   - recommend: A. The outcome is the same. No rewrite is simpler.
10. [Stage 1-2] Restore the question-writing lessons (src: S54, A2-2 (same as old file question))
   - today: The lessons file for writing questions was deleted. Stage 1 needs it. The old copy is in git tag v5-old (15 rules plus a template).
   - A: Restore question_style.md from v5-old as a Stage 1 prompt input.
   - B: Write new lessons later.
   - recommend: A. It holds tested rules, like asking one thing and listing look-alike wrong cases. Rewriting loses them.
11. [Run time] Who decides to block, and where (src: U1, G6.1, G6.2, G9.1)
   - today: The old guard was a subclass with three paid paths and a special epsilon.
   - A: New v5 guard object. A step is blocked when any chosen rule's condition is false.
   - B: Subclass the old guard.
   - recommend: A. F1.5 and F6.10 say so. It removes the three paid paths.
12. [Run time] Text the agent sees on a block (src: U2)
   - today: The spec gives no text.
   - A: Fixed text: BLOCKED by policy guardrail: rule <ids> (<sentence ids>).
   - B: Free text per rule.
   - recommend: A. Offline runs never show it. A fixed line is simplest.
13. [Run time] Ask when code already blocks the step (src: U3, B-5, U7)
   - today: A step may already be blocked by code facts while questions are still open.
   - A: Ask every question the chosen rules reach. The step stays pending until the answers arrive. It never allows early.
   - B: Skip the questions once code blocks.
   - recommend: A. The spec example asks at a blocked check and the log stays complete. Cost: more calls and answer rounds.
14. [Run time] Call to an unknown tool (src: U4, G6.29)
   - today: A pending call may use a real name that is not an O tool.
   - A: Block it and log unknown_tool.
   - B: Let it through.
   - recommend: A. F1.9 says fail closed. Letting it through caused bug P12-20.
15. [Run time] How exact is the quote check (src: U5, B-3, G6.7)
   - today: The judge returns a quote. Code must check it sits in the chat.
   - A: Ignore case, collapse spaces, unify curly quotes and bold marks. One message only. The quote must start and end on a word boundary. No v4 whole-span pre-check.
   - B: Plain substring check.
   - recommend: A. The report says word for word inside one message. A plain check accepts 'es' from 'yes'.
16. [Run time] Fallback window and the floor (src: U6, B-4, G6.25)
   - today: If the first window finds nothing, a wider one is tried.
   - A: Messages before the floor never enter any window.
   - B: Let the wide window reach before the floor.
   - recommend: A. F6.38: one yes must never approve two calls.
17. [Run time] Answer backend errors (src: U7, G6.9)
   - today: The question backend may fail, or a saved answer may be missing or stale.
   - A: Missing or stale answer: mark the check pending. replay exits 3 with a count. Any other error: use the blocking value and log it.
   - B: Every error uses the blocking value.
   - recommend: A. D:449 says errors block. The stand-in run needs the pending rounds.
18. [Run time] Empty database at run time (src: X.4, C6.8, G6.30)
   - today: The env package may be missing at run time.
   - A: Only a missing env package gives the empty DB. Other load errors stop. On the empty DB every database read takes the blocking value, even 'no record' tests.
   - B: Treat 'no record' as real.
   - recommend: A. 'No record' on an empty DB means unknown. Treating it as real would let the call pass.
19. [Run time] Saved answers under NOT (src: B-F9, B-O7, F6.92)
   - today: A rule may wrap a question in NOT. A saved answer could be yes/no or block/allow.
   - A: Store block/allow per question. NOT never flips it. replay --policy takes allow|block|unclear.
   - B: Store yes/no and let NOT flip it.
   - recommend: A. F6.92: a NOT does not flip a set answer, so a saved block still blocks.
20. [Run time] Reply step with an empty window (src: B-F10, G6.26)
   - today: A reply rule may have no earlier messages to show the judge.
   - A: Ask the judge with only the pending reply shown.
   - B: Skip the check.
   - recommend: A. Otherwise reply rules are never checked, or always block after a write.
21. [Run time] Shape of the stand-in run (src: U8, plan Q2)
   - today: Phase 3 needs a test run with no paid calls.
   - A: Replay about 10 saved airline conversations from data/partner_runs through replay. Port only the guard seam of the online runner.
   - B: Port the online runner.
   - recommend: A. The online runner always needs paid agent and user-simulator calls.
22. [Run time] Paid-run approval path (src: U9)
   - today: The plan says the paid gate refuses unless approved.
   - A: No approval path now. RealBackend always refuses.
   - B: Build an approval path now.
   - recommend: A. Every run in this plan costs $0. Add paid runs later as their own step.
23. [Setup] Where pytest is installed (src: new)
   - today: No env has pytest. The test ran with PYTHONPATH=/tmp/v5_pytest_pkgs. Envs here: base (3.12), graph_project_env (3.12), shieldagent-poc (3.10). Nothing installed yet.
   - A: New venv ~/.venvs/v5 on Python 3.12 with pytest. Other envs stay untouched.
   - B: Install into graph_project_env.
   - C: Install into base.
   - D: Keep the /tmp PYTHONPATH.
   - recommend: A. /tmp may be wiped. A clean venv cannot break the other projects.

## Lead decided (say no to change)
- L1: Internal errors (DraftCheckError, Stage2Error, TaggerError, Stage0Error, any other exception). Exit 2, failed: true, reason 'internal error: <Class>'. Exit 1 stays for cross-file gate problems. Why: Exit 1 is a gate result (F7.77, F7.78). An internal error stops the build first.
