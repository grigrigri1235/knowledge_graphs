VERDICT: FAIL

Checked: 6 pages (limit met). All 6 pages viewed at 110 dpi, plus a zoom on the page 3 figure. No `[TODO]`, `NEEDS-TERM` or LaTeX error text. No overflow, no clipped figure or table. No file or module names, no build history and no stand-in numbers in the body (the commit id sits in the status line, as allowed).

Rounds 1 and 2: all earlier blockers are gone (v4 twice, outcome stated three times, hole/open door, seven faults not shown, unused "Derived from", box before the formula language, window reason before section 6, "rule 17", section 6 opening, "bookkeeping field"). One r2 blocker (B3, unknown tool effect) is only half fixed and returns as B2 below.

## Blockers

**B1. Page 1 (status line) vs page 6 (section 8). Rule 2.** "Real model" is undefined, and the two places read as a contradiction.
- Page 1: "No real model has run the pipeline."
- Page 6: "In the test runs, Claude Sonnet 5.5 played gpt-5.3-codex, the model that writes the rules."
A reader sees a real model (Claude Sonnet 5.5) run the pipeline and then reads on page 1 that none did. The reader also meets "test run" and "Example, as run" on pages 2 to 5, and learns only on page 6 what that run was (section 2 points to section 8, but section 8 gives no policy and no context).
Fix: page 1: "The model it is built for, gpt-5.3-codex, has not run the pipeline." Section 8: "The example comes from a test run on an airline policy. Claude Sonnet 5.5 played gpt-5.3-codex, the model that writes the rules. A fake backend, code with set answers, answered the run-time questions. So the model the pipeline is built for has not run." (This also fixes the forward lean from section 2.)

**B2. Page 6 (section 7 table), row "Unknown tool effect". Rules 2 and 4.** The sentence contradicts itself.
Sentence: "Code does not know which row the call changes. So a fact that reads that row takes the blocking value."
If code does not know the row, "that row" has no referent and the reader cannot tell which facts are blocked. This was r2 B3. Only the first half was fixed.
Fix: "Code does not know which row the call changes. So every fact that reads a row the call might change takes the blocking value." (If the design is narrower, say which facts in plain words.)

**B3. Pages 1, 2 and 6. Rule 2.** One thing has two names, and "run time" clashes with "run".
- Page 1 and the Point box: "fails the build", "or the build fails".
- Page 1 (section 2): "One build, from the tagger to the rule files, is a run. Run time comes after the run, while the agent works."
- Page 2 figure: "Build time: once per domain" (this is the "run"), "Run time: at every agent step".
- Page 6: "the run fails" three times.
So "run" is the build, but "run time" is not the time of a run. A reader cannot hold this. It is also a term defined by a second term.
Fix: keep one word, "build". Section 2: "One pass from the tagger to the rule files is a build. Run time comes after the build, while the agent works." Page 6: "Above 10% stubs, the build fails." and "The build fails." (two rows). Keep "test run" only for the example (section 8).

## Minor points

1. Page 1: "Fail closed is the goal, not a result." repeats "The second goal is that every fault fails closed." Cut it.
2. Page 1 and page 2 figure: the figure says "adds items" and section 2 says "S22 to S24", "sentence S3" before "item" (section 3) and "sentence id" (section 4) are defined. A short gloss ("sentence 22, 23 and 24") would help.
3. Page 5: "Code picks the window by matching ids, not the LLM." is restated by "To build a window, code searches the recent messages for the ids the pending call works on" and by the figure label. Keep the first as the summary and let the later paragraph carry only the new facts (start, limit).
4. Page 5: the text never says where the window ends. In the figure the three tool calls sit after the window. One clause fixes it.
5. Page 6: the lead-in "What code checks." introduces two definitions, not checks. Write "Two terms first." or move the definitions into the table.
6. Page 6: "Broken item ... Above 10% stubs": 10% of what? Write "of items".
7. Page 6: "Each gives the same value at every check." Write "Each gives the same wrong value at every check."
8. Page 6: "wrong key in a read of a call argument" and "wrong tool name" are names, yet section 2 says code checks every name against O. Add "Code does not check names inside an expression" if true.
9. Page 3: "Only an exact read tag makes a read tool." is terse. Write "A tool is a read tool only if its tag is exactly read."
10. Page 6: last line "This section compares designs, not results." is fine as a guard but the table already says "Against v4"; cut if space is needed.
