VERDICT: FAIL

Report: report_full.pdf, 25 pages (compiled 02:12), all pages viewed at 110 dpi. Page numbers are PDF pages. Checked clear: rule 7 (no file or module names, no build history, one stand-in sentence), rule 9 (no TODO, no NEEDS-TERM, no LaTeX error text; the log has only two small underfull-box warnings), rule 10 (not applicable). Rule 1 is clear: I scanned every sentence over 34 words and all "and / which / dash" joins. Only the three S22 to S24 policy quotes are that long.

## Round-3 blockers: status

| R3 | Status |
|---|---|
| B1 "Checks on each draft" mixed jobs | Split done. One order problem is left, see B5 below. |
| B2 "mark" undefined | Gone. |
| B3 "per-rule accept list" | Gone (cut). |
| B4 repeats (traps, catch errors, row 1, section 9 closing) | Gone. |
| B5 "target id" row leaned on later text | Gone ("From tag to effect, below"). |

Round-3 minor points 1, 3, 5, 7, 8, 9 are fixed. Point 4 is half fixed (B2 below).

## Blockers

### B1. Floats cut text in the wrong place (rule 8, and rule 5)
Three places. All three can be fixed in the source.
- p15 to p16, section 5. The paragraph ends "Exceptions. Stage 2 rewrites the condition of each exception's parent rule to this:". The next page opens with the baggage-rule box. The line it points to, `(parent condition) OR (subtype AND (exception condition))`, comes after the box. The reader reads "to this:" and gets an unrelated box. Fix: put the formula in the same paragraph as the lead-in, so no float can come between them. Or make the box `[H]` right after block 5.1, before "Rule ids".
- p16 to p17, section 6. A sentence is cut in two by the runtime figure: "To find the window, code searches the recent messages [figure] for the keys: the ids the pending call works on, such as a reservation number." Fix: move `\input{fig/runtime}` below the 6.3 sentence, or put a `\FloatBarrier` before block 6.3. The sentence then stays in one piece.
- p19 to p20, section 6. The window figure floats three pages away from the six steps. It splits the "Where the live database comes from" paragraphs: "Offline, the guard checks a saved conversation..." is on p19, and the next paragraph, "A domain with no environment package gets an empty database", comes after the figure on p20. Nothing in the text announces the figure, and it has three panels. Fix: add a lead-in at the end of step 6: "The figure below shows the window rule in three cases. Panel 3 is the example." Place a `\FloatBarrier` before "Key arguments." so the figure stays near the steps.

### B2. A point made twice, and a block with no job, in the tagger part (rules 3, 4)
p5 to p6, "The tagger." and "Two names for an update."
- p5: "For an update the tagger also names the argument that holds the changed row's id, and that row's type." p6: "For an update, the two names the tagger gives are the target argument and the target type." The point is the same. The second paragraph only gives the two names their terms.
- p5: "The tagger exists because a schema does not say whether a call changes stored data." p6: "...because a schema alone cannot tell create from update." This is the same reason again.
- p6: "The tag tells adding a row apart from changing one. It does not decide which steps get checked." The paragraph has no job. The second sentence also reads as false for the general reader. Section 6 picks the floor and the keys from the tag.
- Fix. In "The tagger." paragraph, write: "For an update the tagger also gives two names: the *target argument*, the argument that holds the changed row's id, and the *target type*, the type of that row. Each answer has a one-line reason." Delete the paragraph "The tag tells...". Replace "Two names for an update." with one sentence placed after the tag-table paragraph: "Code never guesses an effect from the schema or from words in the tool name." Drop the second "because".

### B3. Two words for the fixed terms (rule 2)
The text keeps "build" and "run time", but it also uses other words for the same two things.
- "check time" (= run time): p12 table head "At check time, when"; p14 "At check time, a helper that raises..."; p2 figure "read at check time"; and "the check-time rules of section 4" on p25.
- "build time" (= the build): p2 figure "Build time: once per domain"; p21 "At build time, a broken draft part...".
- Fix: "At run time, when" / "At run time, a helper..." / "the run-time rules of section 4" / "read at run time" / "At the build, a broken draft part ..." (or "In the build, ..."). Figure band: "Build: once per domain".

### B4. "build" is used before it is defined (rule 2)
p1: the Point box says "...or the build fails." Section 1 says "it blocks the step or fails the build" and "v5 builds the rules from three inputs only". Section 2 defines "the build" first, on p2. The reader of the Point box has no meaning for it.
- Fix: in section 1, in the sentence "v5 builds the rules from three inputs only", write "v5 makes the rules in one build, once per domain, from three inputs only: ...". Or add to the Point box: "(the build makes the rules, once per domain)". Section 2 then needs only "The build is every stage before the guard."

### B5. A transition that points at four checks, then a different paragraph (rule 5)
p14. "Checks on each draft. ... Then four checks look at what the parts mean." The next paragraph is "Derived-from lists and tool names". It is not one of the four. Then "1. O after the merge." comes. The reader loses the thread. This is what R3 B1 asked to move. It moved, but to the wrong side of the announcement.
- Fix: move "Derived-from lists and tool names." ahead of "Checks on each draft." (right after the helper paragraph), or after check 4 under the head "Two more jobs of code on a draft." Then "Then four checks ..." leads straight into check 1.

## Minor points
1. p9: `yes_forms`, `no` and `definitions` are listed with no meaning. The box on p10 says they are "left out". Say what they hold in one clause each, from the design sheet (for example "yes_forms: the wordings that count as a yes"). If the sheet has no meaning, say "the lists of yes and no wordings".
2. "key" has four senses: JSON keys (p7, p8), a record's key (p4), "key arguments" (p9, p19) and the window "keys" (p18). The window one is the odd case. Call it "match ids", since section 6 already says "by matching ids".
3. "log event" (an item that is true when a call ran, p5) clashes with "a log, with one line per event worth noting" (p2). Rename the item kind "call record", or the p2 phrase "one line per notable step".
4. p7 to p8, section 4: "Splitter details." comes after the paragraph "For each chunk, the model sees...". Move it up, directly after the first paragraph, so the splitter text is in one place.
5. p7: "The tagger prompt asks three more things of the model." There is no earlier list. Write "The tagger prompt asks three things of the model."
6. p5: "Log events come in two forms, so the table has five rows. They cite no policy sentence." "They" can mean the log events or all the items. Write "None of these items cites a policy sentence or has a derived-from list."
7. Section 7 bullets "Code counts every doubt about a tool's tag as a write", "A skip that fails its check never loosens a rule" and "A backend or network error stops the build" repeat what sections 3, 4 and 6 already say. They are pointer bullets, so this is not a blocker. Consider cutting the first, which is now said in sections 3, 6 and 7.
8. p6: "Section 6 says how the guard treats a call with unknown effect." Section 6 gives only the floor and the keys. The blocking value for facts on that row is in section 7. Write "(sections 6 and 7)".
9. p20: the section 7 head and its two lead sentences sit alone at the bottom of the page. The big box starts p21. Keep the head with the box.
10. p2: the pipeline figure has no lead-in. Add "The figure shows the stages." before "The build is every stage before the guard."
