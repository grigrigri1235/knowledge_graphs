VERDICT: FAIL

Report: report_full.pdf, 25 pages, all pages viewed at 110 dpi. Page numbers are PDF pages. Rule 9 is clear: no `[TODO: source?]`, no `NEEDS-TERM`, no LaTeX error text, no overfull box in the log. Rule 8 is clear: no overflow, no clipped table or figure, body-size fonts, the window figure now sits after step 6 and matches its text. Rule 10 does not apply (full version). Rule 7 is clear: no file or module names, no build history, no stand-in numbers. The one stand-in sentence names the model once, as the brief allows.

## Round-2 blockers: status

| R2 | Status |
|---|---|
| B1 two ideas in a sentence | Gone (both sentences split). |
| B2 terms | Gone: pending, fact part and combine, round, formula checker, yes/no/unclear and quote are defined where first used. New gaps: B2 and B3 below. |
| B3 repeats | Gone: the K2 retell, window retell, "exact id only", exit codes (now once, in the exit table) and the figure retell are cut. A different set of repeats is left: B4 below. |
| B4 order | Mostly gone: "The prompt." paragraph moved, the window figure now follows step 6, K2 comes before the table. One order problem is left: B1 below. |
| B5 stand-in detail | Gone ("rule n", no saved-record line). |

Round-2 minor points 3, 4, 5, 8, 9 and 10 are fixed. Points 1, 2 and 7 are partly still there (see minor 1, 2, 5).

## Blockers

### B1. A paragraph that mixes jobs and points at something never explained (rules 5, 4)
- p14, "Checks on each draft." The paragraph says "The field rules of the draft table come first." Then it runs six sentences on the derived-from list, key arguments and `events()` renaming. Only then does it say "Then four checks look at what the parts mean." and define a round. The reader loses the thread between "come first" and "then four checks". It also says code rewrites the tool name "as it does for log-event items". No block says code does that for log-event items.
- Fix: split into two paragraphs. First: "Checks on each draft. Code checks every draft before it applies it. The field rules of the draft table come first. Then four checks look at what the parts mean. After a pass of all these checks, code stubs or drops the parts that failed (section 7). It then runs the checks again. One pass is a round. Code stops when a round finds no fault." Then the four numbered checks. Move the derived-from and `events()` sentences into a short paragraph headed "Two more jobs of code on a draft", placed before the numbered checks. Replace "as it does for log-event items" with "so that a typo is not caught (section 7, row 4)" or cut the clause.

### B2. A term used with no meaning given (rule 2)
- p9, "The model cannot mark a part as broken. Code removes any such mark from every part before any check." The text never says what a "mark" is. The next sentence ("a part list that is not a list") does not explain it either.
- Fix: "Code marks a part as broken when a check fails. The model cannot do this. If a part arrives with such a mark, code removes the mark before any check."

### B3. A new idea dropped in with no explanation (rules 2, 6)
- p24, last bullet before "Five more reports": "If a real model drops rules often, a person signs a per-rule accept list. A count limit is never used." "Per-rule accept list" is not defined anywhere. The reader cannot tell what the list does, whether the gate reads it, or who the person is. It also reads as a plan for later, and the brief allows no open list.
- Fix: either define it in one sentence ("A person can accept one dropped rule by writing its id in an accept list. The gate then skips that rule.") or cut both sentences if the design does not include it.

### B4. The same point made twice in the body (rule 3)
- p13 and p22. The prompt's ask on traps is said in section 4 and again in the section 7 table. p13: "The prompt also warns of three traps: < on two texts and sum over bools (both in the table above), and date(x) == today. No code check stops them (section 7, rows 6 and 7)." Section 7 rows 6 and 7 then give the effect and "The language notes state both facts". Fix: delete the p13 sentence. The check-time table already shows the `<` and `sum` effects, and the section 7 rows carry the rest.
- p14, "The prompt asks the model not to catch errors in a helper (section 7, row 5)." Row 5 says "Do not catch errors in a helper." Fix: delete the p14 sentence, or delete the row's third-column text and write "As in section 4".
- p21 to p22, same page, three times. The bullet "The prompt asks the model to word every question so that 'yes' allows. It asks for no NOT on a question item in a rule. It also asks for no not q inside a code item ..." is repeated by row 1 ("NOT on a question item in a rule, or not q in a code item" and "'Yes' allows. No NOT on a question item (above)"). Fix: keep the bullet, and in row 1 write only "As above." in the last column. Or drop the bullet and keep the example sentence ("The confirmation question of the example is worded this way: a 'yes' lets the bag update through.") under the table.
- p26, Section 9 closing paragraph: "The formula language is v4's, with arithmetic, a few functions and the check-time rules of section 4 added." The table row "Expressions" already says arithmetic, a few functions and helpers. Fix: "The formula language is v4's, with the additions in the table and the check-time rules of section 4."

### B5. A section leans on something that comes later (rule 5)
- p5, items table, row "target id": "Each write tool whose update tag code accepted." "Accepted" and what an update tag is are explained only on p6 ("From tag to effect"). A reader at the table cannot read this row.
- Fix: add one clause in the row or before the table: "target id: each write tool the tagger tagged update, when code accepts the tag (see 'From tag to effect', below)." Alternatively move the whole "Items" block to follow the "From tag to effect" table.

## Minor points
1. p5: "Stage 0 makes four kinds of items." The table has five rows. Say "five rows, four kinds", or name the last two rows "log event, plain" and "log event, per argument" and say "four kinds" only after the table. (Carried from round 2.)
2. Blank bands: p3 (about a third of the page, the O figure floats to p4), p20, p24. The example box on p9 splits after its first two lines; start it on p10. The function table on p12 leaves one row ("exists") alone at the top of the page.
3. p17: the worked-example figure has no lead-in. Add one sentence before it ("The figure shows the confirmation question's window and the baggage block."). Add a bridge before "To build a window": "The confirmation question needs a window."
4. p6: the run-in head "How code checks the tags." covers a paragraph that only names target argument and target type. The real check is the table below. Rename it "Two names for an update." The sentences "The tag tells adding a row apart from changing one. It does not decide which steps get checked." add little. Cut the second one.
5. p1 and p24: the status line ends "No real model has run the pipeline." and section 8 opens with the same sentence. Keep the status line. In section 8 start with "Claude Sonnet 5.5 played gpt-5.3-codex ..." and keep the no-real-model point only once.
6. p20, p6, p14: "set answers" and "answers from files" are used before section 8 introduces the fake backend. Add "(a fake backend, section 8)" at the first use, or say "saved answers" once.
7. p21: "a dropped rule or a lost sentence" is used before "dropped rule", "lost chunk" and "lost sentence" are defined on p22. Add "(defined below)" or move the definition paragraph ahead of the lists.
8. p9, rule row: "NEXT and UNTIL are refused. sentences." ends with a bare field name. Put `sentences` before the sentence on refused words so the line does not trail off.
9. p2: "The report follows one example through every stage. It comes from a test run on an airline policy." The pointer to section 8 is enough. The name of the test run is not needed twice (p17 box also says "in the test run").
10. p6: "From tag to effect." sits directly under a paragraph with no space. Add a blank line so the run-in head does not look like the paragraph's last line.
