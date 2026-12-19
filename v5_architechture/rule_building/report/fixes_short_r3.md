# Fixes from review_short_r3 that full/ also needs

For the full editor. Each item gives the coordinator's decision, the exact short wording now in `short/`, and the matching lines in `full/` (grep on 2026-12-19). Use the same wording in full so both versions read as one text.

## B1 (rule 2): "real model" undefined, status line clashes with section 8

Decision: the status line says the model the pipeline is built for (gpt-5.3-codex) has not run it. Section 8 says Claude Sonnet 5.5 played that model in a test on the airline policy. A fake backend (code with set answers) answered the run-time questions.

Short now reads:
- 0.1 status line (short/sec_0.tex): "The pipeline is built for gpt-5.3-codex. That model has not run it yet."
- 8.1 (short/sec_8.tex): "In the test on the airline policy, Claude Sonnet 5.5 played gpt-5.3-codex. A \emph{fake backend}, code with set answers, answered the run-time questions."
- 2.4 (short/sec_2.tex): "It comes from a test of the pipeline on an airline policy (section 8)."

Full needs:
- full/sec_0.tex line 2: "No real model has run the pipeline." -> the 0.1 sentence above.
- full/sec_8.tex lines 4-6: "Claude Sonnet 5.5 played gpt-5.3-codex, the model meant for Stage~1." -> "In the test on the airline policy, Claude Sonnet 5.5 played gpt-5.3-codex." Full may keep "It wrote the answers of the tagger and Stage~1 into files." Do not end 8.1 with "So the model the pipeline is built for has not run." The status line already says it (rule 3).
- full/sec_2.tex line 49: "It comes from a test run on an airline policy (section~8)." -> the 2.4 sentence above.

## B2 (rules 2 and 4): unknown tool effect, "that row" has no referent

Decision (design_sheet.md, unknown-effect window): such a call has no target item. So every fact about the row this call changes takes the blocking value. Plain words, no "that row", no "the changed row" (rejected in r2).

Short now reads (short/sec_7.tex, table row "Unknown tool effect"): "Code does not know which row the call changes. So every fact that needs to know this takes the blocking value."

Full needs: this replaces the r2 entry in fixes_short_r2.md that told full to write "So a fact that reads that row takes the blocking value."
- full/sec_7.tex line 30 (bullet): "For a write tool with unknown effect, code does not know which row the call changes. So a fact that reads that row takes the blocking value." -> "For a write tool with unknown effect, code does not know which row the call changes. So every fact that needs to know this takes the blocking value."
- full/sec_7.tex line 97 (table row): same second sentence. Keep its floor sentence. Full defines "target", so it may add: "Code accepted no target argument for it."

## B3 (rule 2): "run" and "build" name one thing; "run time" is not the time of a run

Decision, one term set for the whole text:
- "build" = making the rule files from the policy (Stage 0 to Stage 2), once per domain.
- Short writes the build as "every stage before the guard". Reason: 2.1 lists the tagger and the splitter as stages, and the figure puts both inside build time. So "Stage 0 to Stage 2" could read as leaving the tagger out.
- "run time" = while the agent serves a customer and the guard checks each step.
- Never use "run" as a noun for either. "Test run" becomes "test". "Run" as a verb stays ("before it runs", "What has run", "Example, as run").

Short now reads:
- 2.2 (short/sec_2.tex): "The \emph{build} is every stage before the guard. It makes the rule files from the policy, once per domain. \emph{Run time} is later, while the agent serves a customer. At run time, the guard reads the \emph{live database}: the database at the moment of the check."
- 7.2 table (short/sec_7.tex): "Above 10\% stubs, the build fails." and twice "The build fails."
- 6.3 (short/sec_6.tex): "To build a window" -> "To find the window", so "build" keeps one meaning.

Full needs (many hits; the full editor decides the wording for full-only terms):
- full/sec_2.tex lines 28 and 32: "One build, from the tagger to the rule files, is a \emph{run}." and "\emph{Run time} comes after the run, while the agent works." -> the 2.2 sentences above. Line 12 "Build time runs once per domain." can stay.
- full/sec_2.tex lines 29-30: "The run also writes a log" and "run summary ... the run's counts". "Run summary" is a full-only named term. Rename to "build summary" or keep the name and define it as the build's summary. Then fix every "run summary": full/sec_3.tex line 231, full/sec_4.tex lines 402, 421, 452, full/sec_7.tex lines 112, 188, 191.
- full/sec_7.tex lines 12, 27, 99, 100, 114, 119, 165, 166, 172, 176, 177, 182, 185, 188, 192, 194: "fails the run", "The run fails", "A failed run", "The run ends", "the run has 0 rules", "A run first deletes" -> "build" in each.
- full/sec_7.tex line 23: "stops the build or the Stage~1 run" -> "stops the build at Stage~1" or similar.
- full/sec_8.tex line 22: "Smoke run" is a check name. Rename to "Smoke test" to follow the "test" rule.

## Not fixed (fig/ is off limits)

- fig/runtime.tex line 34 still says "No model answered it in the test run." The text now says "test". Whoever owns fig/ should change it to "No model answered it in the test."

## Page-fit trims in short only (full needs nothing)

To stay at 6 pages after the fixes above:
- 6.1: cut "Code picks the window by matching ids, not the LLM." Review r3 minor 3 asked to keep this one and trim 6.3. The repeat is resolved the other way round, because only a cut before the `\newpage` in section 6 saves the page. 6.3 still says code finds the window by ids.
- 3.5: "It reads each tool's name, description and argument schema. It reads nothing else." -> "It reads only each tool's name, description and argument schema."
- 4.4: "So a part that fails a check is never sent back to the model. Section 7 says what happens to it instead." -> "So a part that fails a check is never sent back. Section 7 says what happens to it."
