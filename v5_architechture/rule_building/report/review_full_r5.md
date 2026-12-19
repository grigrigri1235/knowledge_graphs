VERDICT: FAIL

Report: report_full.pdf, 25 pages (compiled 02:24), all pages viewed at 110 dpi. Page numbers are PDF pages. Checked clear: rule 1 (I scanned every prose sentence over 24 words and every "and / which / dash" join; none holds two ideas that split easily), rule 7 (no file or module names, no build history, the stand-in is named once in section 8, no result numbers), rule 8 (no overflow, no clipped table, no small fonts, figures match their text; white space before pinned boxes ignored), rule 9 (no TODO, no NEEDS-TERM, no LaTeX error text; the log has two small underfull-box warnings), rule 10 (not applicable). "build" and "run time" are now the only words for the two phases: no "check time", "check-time" or "build time" is left on any page or in any figure.

## Round-4 blockers: status

| R4 | Status |
|---|---|
| B1 floats cut text (formula box on p15/16, runtime figure on p16/17, window figure on p19/20) | Gone. The formula now follows its lead-in on p16. The 6.3 sentence is whole on p18. The window figure sits right after step 6 with its lead-in ("Panel 3 is the example"). |
| B2 tagger point made twice | Gone. One "The tagger." paragraph, one sentence "Code never guesses an effect...". |
| B3 "check time" / "build time" | Gone. |
| B4 "build" before its definition | Gone. Section 1 defines it ("The build makes the rule files from the policy, once per domain") before the first "fails the build". The Point box no longer uses it. |
| B5 transition to "Derived-from lists" | Gone. It is now "Two more jobs of code on a draft" after check 4. |

Round-4 minor points 3 to 10 are fixed. Points 1 and 2 are still open (below: B2 and minor 1).

## Blockers

### B1. The Point box and section 1 use "part" with no meaning (rule 2, and clarity of the key sentence)
p1, Point box: "When code finds a part broken, the steps that need it are blocked, or none of the rules is used."
p1, section 1: "So a fault in any part can reach the guard unseen." and "A part fails closed when, broken or unsure, it blocks the step or fails the build."
"Part" is first defined in section 4 (p8, "A draft holds four kinds of parts") and used as "draft part" in section 7. On p1 the reader has no idea what a part is, what "the steps that need it" are, or how "none of the rules is used" follows. It is the most-read sentence of the report.
Fix.
- Point box: "When code finds a broken piece, such as a rule, a test or a helper, it blocks the steps that need it. When the fault is larger, the build fails and the guard uses no rule."
- Section 1: "So a fault in any rule, or in anything a rule uses, can reach the guard unseen."
- Section 1: "A fault fails closed when it blocks the step or fails the build. It never lets the step through."

### B2. "keys" and "key arguments" clash inside section 6 (rule 2)
p18 to p20, section 6. "Keys" are the ids code searches for in the messages ("Code takes the keys from the pending call", the table column "Keys", step 3 "Keys"). "Key arguments" (p19 to p20) are the call arguments the question shows the LLM. The keys are built from the call's arguments, so the reader cannot tell the two apart. "Key" also means a JSON key (p6, p7, p8 "six top keys") and a record's key (p4, p14 "a literal key"). Round 4 asked for "match ids" (minor 2). It was not applied, and the clash is now the main confusion in the section.
Fix: call the window ids "match ids". p18: "code searches the recent messages for the match ids: the ids the pending call works on, such as a reservation number." Table column head "Match ids". Step 3 head "Match ids", and "A match id is ignored when ...". Step 1: "code finds the match ids first". p22, row 2: "The floor and the window's match ids then follow the wrong argument." Keep "key arguments" as it is.

## Minor points
1. p9 and p10: `yes_forms`, `no` and `definitions` are never explained. The p10 box says "the no list". If the design sheet gives no meaning, write once in the table: "yes_forms and no: the lists of wordings that count as a yes and as a no."
2. p15: "First, code computes each item's derived-from list (section 3)." Section 3 (p4) and the p9 table already say this. Cut to "First, derived-from lists (section 3). A read of args['k'] adds no call-argument item to the list."
3. p12: the table "At run time, when / The expression gives" follows the function table with no sentence. Add "At run time, an expression can still fail. The table gives each case."
4. p15, p23, p24: "the Stage 1 status" ("aborted at", "pending at", "complete", "incomplete") is never introduced. Add one sentence at the end of section 4: "Stage 1 ends with a status in the build summary: complete, incomplete, aborted at a chunk or pending at a chunk."
5. p7: section 4 opens with the splitter, but its head says only "Stage 1". Add one bridge sentence before it: "Stage 1 reads the policy as chunks. The splitter makes them."
6. p20: "Under NOT, such an answer keeps its sign: a saved block still blocks." "Keeps its sign" is jargon. Write: "A set answer is not flipped by NOT: a saved block still blocks."
7. p2 and p16: the figure labels the output "Rule files: rules and questions". Section 5 lists four files: the rules, the facts, the questions and the rule table. Label the box "Rule files" only, or "rules, facts, questions".
8. Words a general reader will stop on: "reserved word" (p5, Names), "type compares" (p6), "the guard engine" (p25, not defined). Say "a Python keyword or respond", "the two type checks", "the guard".
9. p3: "The next policy line, 'Each extra baggage is 50 dollars.', is not part of it." The sentence does no job the reader needs. Cut it.
10. p25: "Claude Sonnet 5.5 played gpt-5.3-codex." "Played" is vague. Write "stood in for". p19, panel 1: the labels "never read" and "not searched" sit tight under the bracket text. Move the bracket text up by one line.
