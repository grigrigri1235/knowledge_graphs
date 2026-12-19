VERDICT: FAIL

Report: report_full.pdf, 26 pages, all pages viewed at 110 dpi. Page numbers are PDF pages. No `[TODO: source?]`, no `NEEDS-TERM`, no LaTeX error text (rule 9 clear). Layout (rule 8) is clear: no overflow, no clipped table or figure, body-size fonts throughout, the O-slice figure now matches its text.

## Round-1 blockers: status

| R1 | Status | Left over |
|---|---|---|
| B1 two ideas in a sentence | Gone, five of six | Table row "Field fault" still holds three outcomes (minor 8). One new sentence, see B1 below. |
| B2 terms | Mostly gone | domain, backend, run summary, log, unclear/unknown, fact/link, live DB, jargon words: fixed. New gaps: see B2 below. |
| B3 repetition | Partly gone | Live database, "no real model", v4 copy, key arguments, derived_from: fixed. The K2 paragraph and the worked-example story still repeat the figures. Exit codes are now said three times. See B3. |
| B4 idle blocks | Gone | Layer 0, prompt-test paragraphs and the work-plan paragraph are cut. |
| B5 order | Partly gone | K2 and window now come before the figure, stub rate and exit codes come before the table, exceptions have a lead-in, the "six checks" are four and numbered. Still broken: the window figure, and the Stage 1 "The prompt" paragraph. See B4. |
| B6 section 7 taxonomy | Gone | Box says four kinds, and the four headings match it. |
| B7 warm-up lines | Gone | Figure-retelling lines, "Two terms first", "starting guess" are cut. |
| B8 build history | Gone | |
| B9 figure vs text | Gone | |

## Blockers

### B1. Two ideas in one sentence (rule 1)
- p1, section 1, last sentence of the fail-closed paragraph: "Section 7 says where code makes it hold, and where v5 can still fail open." Fix: "Section 7 says where code makes it hold. It also says where v5 can still fail open."
- p9, field table, question item cell: "When it does not, code gives a wording warning and keeps the part." Fix: "When it does not, code gives a wording warning. The part is kept."

### B2. Terms used before they are defined, or never defined (rule 2)
- "pending" (p11 first, then p17 to p21 about 20 times): "the pending call's arguments", "the pending action", "pending call", "pending reply". It is never defined. p5 says "the call being checked" for the same thing. Fix: in section 1, after the guard sentences: "The step the guard is checking is the pending step." Then use "pending" only, and change p5's "the call being checked" to "the pending call".
- p16, fact box: the fields "part a", "combine" and "value when the row is missing" are never explained. Section 5 says only that "a stub compiles to a fact with one part". Fix: one lead-in sentence before the box. "A fact is built from one or more parts, each read from the database or the conversation. The combine field says how the parts join into one value. Here there is one part, so the fact is its value. The missing-row value is what the fact takes when a record is absent."
- p15 "It checks the rules again in the next round." and p23 "A stub can still fail in a later check round." "Round" is never defined. Fix: define it once in step 3 of the checks (p15): "Code repeats all four checks until no part changes. One pass is a round."
- p9 "the strip step leaves it for the shape checks". "Strip step" and "shape checks" are never defined. Fix: "Code removes that key from every part before any check. If a part list is not a list at all, the field checks of the draft table reject it."
- p17 says the LLM "answers yes or no". p20 then speaks of an answer that is "unclear", and of a "quote", with no word on how the LLM can give either. Fix, in section 6 on p17: "It answers yes, no or unclear. A yes carries a quote from the conversation (see Quote check, below)."
- p11 "the checker" and p23 "the formula checker" are used with no definition. Fix: in the sentence "Code runs the checker on every expression", write "Code runs a checker, a program that tests the expression against the language below, on every expression".

### B3. The same point made twice or more, and blocks that retell a figure (rules 3 and 4)
- p17 text before the figure retells the figure. "The user asked for three changes on one reservation: 3 checked bags, a change of passenger and an upgrade to economy. The agent changed the cabin first. But the tool result and a fresh read both still show basic economy. The call says 0 paid bags. The rule gives 1, so the guard blocks the call." The figure shows all of it (user message, three tool calls, rule arithmetic, block). Fix: keep only what the figure cannot say: "The block rests on the cabin stored in the database. If the cabin change had taken effect, a gold member in economy would have 3 free bags. Then 0 paid bags would be right."
- p18: "For K2 the id is the reservation number FQ8APE. The latest message that names it is the agent's list of the changes. The user answers that message. So the window starts one message before the list. It runs to the bag-update call." This is step 4, the window box on p17 and panel 3 of the p18 figure, a third time. Fix: delete these five sentences. Under the figure keep one sentence: "The saved example does not hold the window text, so the window is rebuilt from the rule."
- p18 line under the figure: "The last message is the user's 'Yes, please make those changes ...'" is the last box of the p17 window. Fix: delete.
- p18, "The floor is the lower edge of the window ... Reason: the floor stops a yes from counting twice. A yes said before the floor lies outside the window. So the LLM does not see it again when the next call is checked." Three sentences, one idea. Fix: "Reason: a yes said before the floor lies outside the window, so it never counts for a second call."
- "Exact id only" is said three times: p17 "Code picks it by matching ids", p18 "It matches the exact id only, never a paraphrase", p19 step 3 "Code matches no other values. It never matches loosely." Fix: keep the step 3 wording, delete the p18 sentence.
- Exit codes are given three times: p23 intro ("Above its limit, the run fails with exit code 5. A dropped rule or a lost sentence fails the run with exit code 6."), the p23 table column ("Yes, exit 6"), and the p24 exit table. Fix: in the p23 paragraph drop the two exit-code sentences. In the table use "Yes" only. Put the exit table (p24) before the failed-parts table so the codes exist by then, or keep it where it is and point to it.
- p17, opening of section 6: "It evaluates each rule's condition. If a condition is false, the guard blocks the step. If none is false, the step runs." p1 says the same ("If C does not hold, the guard blocks the step") and p2 again ("Then the guard allows or blocks the step"). Fix: "The guard runs before every agent step. It looks up the rules whose action is the step's action and evaluates each condition. One false condition blocks the step."
- p18 "K2's answer is not shown, because no model gave it." The figure box on p17 already says "Its answer is not shown here", and the status line and section 8 say no model ran. Fix: delete.

### B4. The order breaks (rule 5)
- p8, "The prompt." paragraph: "It shows no example draft. It carries rules for writing a good question, with one made-up question as an example. ... The draft can still add items and subtypes then." It uses "draft", "question" and "subtype" two paragraphs before the next paragraph defines draft, and before "question item" is defined. Fix: move "The prompt." to after the paragraph on skips and helpers (p8 end), just before "The fields of a draft", and say "question item".
- p17 to p18, the window figure (three panels). It uses "floor", "retry window", "fallback window" and "mention" before the text defines them. The text defines floor after the figure and the retry and fallback windows only in steps 5 and 6 on p19 and p20. The figure also cuts the sentence "To build a window, code searches ... such / [two figures] / as a reservation number." Fix: place the window figure after step 6, as the summary of the six steps, and keep the p17 worked-example figure where it is. Then the sentence "To build a window ..." is no longer split.
- p17 to p20, K2 and "yes or no": see B2, last bullet but one. The reader meets "unclear" and "quote" on p20 as if known.

### B5. Stand-in detail and a build-run number in the body (rule 7)
- p16: "Rule 17, the guard's number for C3.r5, in the rule file:" and "So rule “17” is C3.r5." The 17 comes from the stand-in run. Fix: "Rule n, the guard's number for C3.r5" and "So rule “n” is C3.r5." The fact table row "rules 17" becomes "rules n".
- p18: "The saved record of the example holds only the kind of window, not its text." This is a fact about what one run saved. Fix: cut it (see B3, second bullet).

## Minor points (10 max)
1. p9, p10: the "Example, as run" box splits after two lines, leaving a blank band at the foot of p9. p15 and p25 also end with large blank bands. Let the p9 box start on p10, or shorten it.
2. p5: "Stage 0 makes the four kinds of items in the table." The table has five rows, and "log event" appears twice. Say "five rows, four kinds" or name the two log rows "log event, plain" and "log event, per argument".
3. p4: "One link in the slice does not come from structure." "Slice" is not defined. Write "One link in the figure".
4. p14: "The prompt says that every field name is checked only for the shapes the check covers." The meaning is not clear. Fix: "The prompt tells the model that field names are checked only in the shapes the check covers."
5. p22: the "What stays open" table has the header "then" in lower case. Use "When the model writes / Then / The prompt asks".
6. p21 to p22: "The floor of a write with unknown effect is never earlier than an update's floor (section 6)." Section 6 does not say this, so the reader cannot check it from the floor table. Add one sentence to section 6, or state why in the bullet.
7. p21: "This section keeps the two kinds apart. It uses the blocking value and the stub of section 4." and p23 "This is the first code check above, in detail", p24 "This is the last code check above, in detail." These are signposts with no content. Cut the first two sentences, and merge the other two into the lead-in of their blocks.
8. p23, failed-parts table: the row "Field fault" holds four outcomes (speaker, on_unclear, name in O, name given twice). Split it into three rows.
9. p25: "the extraction model" is not a term used earlier. Use "the Stage 1 model" or "the model that writes the rules".
10. p26: "A comparison of results needs a v4 rerun on the live database. That rerun has not been done." The brief allows one open note only: no real model has run. Cut the last two sentences, or fold them into the status line.
