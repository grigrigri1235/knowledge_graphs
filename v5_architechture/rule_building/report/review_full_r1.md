VERDICT: FAIL

Report: report_full.pdf, 27 pages, all pages viewed at 110 dpi. No `[TODO: source?]`, no `NEEDS-TERM`, no LaTeX error text found (blocker 9 clear). Page numbers are PDF pages.

## Blockers

### B1. Two ideas in one sentence (rule 1)
Each is easy to split.
- p1: "A guard is code that checks each agent step before it runs and can block it." Fix: "A guard is code that checks each agent step before it runs. It can block the step."
- p4: "An LLM call supplies that fact, and code checks it (described below)." Fix: "An LLM call supplies that fact. Code then checks it (see The tagger, below)."
- p5: "A layer-0 item cites no policy sentence and has no derived-from list." Fix: two sentences. (Better: delete, see B4.)
- p9: "Every rule and every added part cites at least one sentence id, and only ids of this chunk." Fix: "Every rule and every added part cites at least one sentence id. Each id must be from this chunk."
- p21: "They carry no quote. They skip the quote check." says one thing twice. Fix: "They carry no quote, so the quote check does not apply."
- p24 table, row "Broken rule, helper or exception": one cell holds four separate rules (drop, helper stubs, exception leaves parent, nameless part). Fix: split into four rows.

### B2. Terms used undefined, defined twice, or in two senses (rule 2)
- "backend" is first used on p6 ("The backend raises an error: the answer is pending or stale, or the network or the API fails."). It is never defined. "fake backend" appears on p26. "pending" and "stale" are never explained. Fix: define once in section 2 or at first use: "the backend is the connection that returns the model's answer". Explain pending and stale where the answer comes from files.
- "domain" is in the title and in section 1, and is never defined. Fix: one sentence in section 1: "A domain is one policy with its database and tools, such as the airline."
- "run summary" and "the log" are used from p6 and never defined. They are first explained by use on p25. Fix: define both at the first use, in one line each.
- Tag "unclear" (p2, p6) versus effect "unknown" (p5, p7). The reader cannot tell if they are one idea. The text says a tool "counts as unclear", then "unknown effect". Fix: say once that an unclear tag becomes an unknown effect, then use one word each way.
- "fact" has two senses. p4: "One fact in the slice does not come from structure." p16 defines "fact" as the compiled form of an item. Fix on p4: "One link in the slice does not come from structure."
- "live DB" is defined in three places (see B3). "DB" and "database" are mixed.
- Jargon where a plain word works: "allow polarity" and "allow map" (p24), "tripwire" and "canned drafts" (p26), "folds" (p13), "pad" (p19, step 4), "span" (p19). Fix: "the answer that lets the step through", "a check that raises an error on any read", "ready-made drafts", "merges", "widen by one message", "the last 8 messages".

### B3. The same point made twice or more (rule 3)
- Live database. p2: "It reads stored data from the database as it is at the moment of the check." p2 figure: "Live database, read at check time". p17: "Code items read the live DB: the database as it is at the moment of the check." p21 has a separate paragraph "The live DB. Online, the guard reads ...". p27 table repeats it. Fix: one definition, in section 2. Section 6 keeps only the online/offline detail.
- Window rule. The p20 figure legend ("The message names the pending call's target id. It must be a whole word. Case is ignored. An id never counts if it is shorter than 4 characters ...") repeats steps 3 and 4 on p19 almost word for word. The fallback window is defined three times: p18 text, p20 panel 2, p19 step 6. The K2 paragraph on p18 ("the window starts one message before the list") repeats step 4 and panel 3. The p18 sentence "For an update, it is the last successful earlier call of the same tool on the same row" repeats the table row "Update". Fix: keep the table and the six steps. Cut the legend to "id = a message that names the pending call's id (step 3)". Cut the fallback definition on p18.
- Key arguments are defined in the p9 table ("key_args: ... At most 2 items, no repeats, each a call-argument or target-id item of one tool") and again on p19 ("A question item names 0 to 2 key arguments ... Each is a call-argument item or the target-id item of one action"). Fix: define once, in section 4.
- "Code computes derived_from" is stated four times: p4, the p9 table, p13 ("The prompt says that code computes derived_from"), p15 ("Derived from. Code computes ..."). The subtype test (expression or question) is stated on p4, p8 and in the p9 table. Fix: one home each.
- Section 7 restates earlier sections instead of adding to them. Examples: "Code counts every doubt about a tool's tag as a write (section 3)" (p5 says it). "On the empty database, a read that needs a record takes the blocking value" (p21 says it). "An empty window gets no call and answers no" (p21). "A backend or network error stops the build" (p6, p16). "Bad skip" on p24 repeats the p16 Skips paragraph. "A skip never names a question item" is a prompt line on p16 and on p22. Each of the seven holes is also told twice: once in section 4 ("Section 7 lists this hole") and once in the p22-23 table. Fix: section 7 keeps one sentence per item with a pointer, or the detail lives only in section 7.
- "No real model has run the pipeline" appears on p1 (status line), p2 ("No real model wrote it") and p26 (first sentence). The brief allows it once, plus the status line. Fix: drop the p2 sentence. Cut the p26 stand-in paragraph to one sentence.
- v4's private copy of the database is explained in section 6 (p21, "Reason: v4 kept a private copy ...") and again in the p27 table. Section 9 is meant to be the one v4 comparison. Fix: delete the p21 sentence.
- p27 closing paragraph: "v5 widens its expression engine. The expression engine gains arithmetic ... A final value that is not True or False takes the blocking value." This repeats the section 4 tables. Fix: keep only "The rule form and the guard engine are v4's. v5 adds arithmetic and a few functions. A proof gate (section 8) fails if any change alters a v4 result."

### B4. A block that does no job the reader needs (rule 4)
- p5: "Layer 0" is defined (a bold paragraph) and never used again anywhere. Fix: delete the term. Keep the table under a plain lead-in: "Stage 0 makes five kinds of items before any rule exists."
- p13: the three paragraphs "The prompt's language section is generated", "Three more tests tie the text to the engine" and "The prompt says that code computes derived_from. Three more loose lines are corrected ..." describe how the prompt text is kept in step with the engine. That is test-suite work. A reader of the architecture does not need it here. Fix: move one sentence to section 8, or cut.
- p26 end: "A new test suite is written from this report. It runs beside these checks. Later, an old test is removed when mutation testing shows it adds nothing." This is a work plan, not architecture. Fix: cut it.
- p17-18: "The figure shows the worked example at the bag-update call. The saved conversation, shortened, is on the left. The guard is on the right." and "The call says 0 paid bags. The rule expects 1. So the fact is false." re-tell the figure. See B7.

### B5. Order breaks (rule 5)
- p17 figure uses "Window of question K2" and "Question K2" before either term exists. "K2" is introduced after the figure on p18 ("K2 is the compiled form of the question item"), and "window" is defined on p18 ("The window is that slice"). Fix: move the three paragraphs "The same call also raises question K2", "A question item is answered ...", "The window is that slice" before the figure. Or add a one-line "K2 and window" legend line to the figure intro.
- p23-24 tables say "Counts toward the stub rate" and "Yes, exit 6". "Stub rate" and the exit codes are defined on p25. Fix: define both before the "Failed draft parts" table, or put the gates before it.
- p4 and p5 use "run summary" and "log" before anything has said what they are (see B2).
- p13: the Exceptions paragraph jumps in after the prompt-test paragraphs, with no lead-in. It also describes a Stage 2 fold inside the Stage 1 section. Fix: one transition sentence ("One kind of rule needs a special form: the exception."), and point forward to section 5 for the fold.
- p13: "Then six checks look at what the parts mean" is followed by six unnumbered paragraphs ("O after the merge", "Field check", "Derived from", "Arguments per rule", "Tool names in events()", "Skips"). "Derived from" is not a check. The reader cannot tell where the six end. Fix: number them 1 to 6, or drop the count.

### B6. Section 7 does not follow its own taxonomy (rules 4 and 5)
The p21-22 box says "Each rule in this section is one of" three kinds: code checks, the prompt asks, stays open. The section then has four headings, "What code lets pass, by design" being the fourth. It then adds "The one open door code can see", "Three more safeguards" and "Gates and reports". These are never labelled with a kind. "Bad skip", "Unknown-effect window" and "Allow polarity" are code checks, but they come after the failed-parts table and not under "What code checks". The box also splits across p21 and p22 with one bullet alone on p22. Fix: make the box say four kinds, or fold "lets pass" into "code checks". Move the three safeguards under "What code checks". Keep the box on one page.

### B7. Warm-up and figure-restating sentences (rule 6)
- p23: "Two terms first."
- p17: "The figure shows the worked example at the bag-update call. The saved conversation, shortened, is on the left. The guard is on the right." (The figure has column heads.)
- p18: "The right lane of the figure shows the arithmetic. The call says 0 paid bags. The rule expects 1. So the fact is false." (All in the figure.) Fix: keep "The call says 0 paid bags. The rule gives 1, so the guard blocks the call." Cut the rest.
- p18: "The three-panel timeline figure shows the window rule. Panels 1 and 2 are schematic. Panel 3 is the K2 call." Fix: put this in the figure title.
- p26: "The table says what each one runs and when it fails." p27: "The table sets the two designs side by side, part by part." p4: "The rules below turn the records, the schemas and the tagger's tags into O." p11: "Three tables give the language. The first says ... The second ... The third ..." The tables carry their own headers.
- p19: "The 8 is a starting guess." is a hedge with no reason. Fix: state the reason, or drop it.

### B8. Build history in the body (rule 7)
- p20: "Reason: an earlier version had no second call. There, unclear answers were a frequent cause of blocks." Fix: "Reason: one call alone blocked too often on unclear answers."
- p19: "Reason: in earlier runs, a question that showed the whole call made the LLM read a detail of the call as a change." Fix: "Reason: a question that shows the whole call can make the LLM read a detail of it as a change."
- p13: "Three more loose lines are corrected: the label for generator expressions, the rule for loop variables, and an example marked as discouraged that in fact blocks." This is a fix log. Fix: delete.
- p8: "It carries the question-writing lessons learned with v4 ..." Fix: "It carries rules for writing a good question, with one made-up question as an example."
- p21: "Reason: v4 kept a private copy of the database." is v4 history outside section 9 (see B3).
- p26: the stand-in paragraph runs five sentences ("This is the stand-in. A fake backend answered ..."). The brief asks for one sentence. Fix: "No real model has run the pipeline: Claude Sonnet 5.5 played the extraction model (gpt-5.3-codex) by writing its answers into files, and a fake backend answered the run-time questions." Delete "This is the stand-in."

### B9. A figure does not match its text (rule 8)
p3, the O-slice figure. The text (p3-4) says the rule reads three arguments (reservation_id, total_baggages, nonfree_baggages) and three reservation fields (passengers, cabin, user_id), plus user.membership. The figure shows more: `payment_id` on the tool, and `total_baggages` and `nonfree_baggages` as fields of the reservation type. The caption says nothing of that, and the text says "the part of O that the baggage rule needs". Fix: remove the three extra rows, or mark them as "in O, not used by this rule". Also add the p4 sentence "These are the fields in the figure" so the reader can match.

## Minor points (10 max)
1. p1: the "Sections:" line uses different names from the headings ("3 Stage 0, the object map" versus "3. Stage 0: the object map and the tagger"; "6 the guard at run time" versus "6. Stage 3: the guard at run time"). Make them match, or drop the line.
2. p2: "six stages: the tagger, Stage 0, the splitter, Stage 1, Stage 2 and the guard" then "The guard is also called Stage 3". Two of the six have no stage number. Say "six parts" and number only the four.
3. p5: "For the baggage tool, Stage 0 makes four call arguments. It makes the target id ... It makes three log events." The count is off: the next sentences list a target id and log events, not call arguments. Fix: "Stage 0 makes four call-argument items, one target id and three log events."
4. p18: "a new passenger" but the figure on p17 says "change the passenger to me". Use one wording.
5. p16: "Rule 17, the guard's number for C3.r5" comes from the stand-in run. Write "Rule n" or "its number in the rule file".
6. p6, p7: the tag-to-effect table splits after its first row ("read, exactly"), leaving a blank third of p6. p9: the "Example, as run" box splits and leaves a blank third of p9. Keep both whole.
7. p6: "The first table below applies to the tagger's answer only. A given table goes straight to the second. A tool it leaves out counts as unclear." The "it" is unclear. Name the tables ("the answer-reading table", "the tag-to-effect table").
8. p2: "v4's validators check them" and p25 "v4's file validators" use v4 before section 9 and do not say what they are. One clause: "the validators carried over from v4".
9. p20: figure panel 1 greys a box labelled "never read agent" and "not searched" for the user message. The legend never explains these. Add one line, or remove the boxes.
10. p9: the field table says "(see Checks below)" and "(see Exceptions below)". The headings are "Checks on each draft" (p13) and "Exceptions." (p13). Use the exact heading names.
