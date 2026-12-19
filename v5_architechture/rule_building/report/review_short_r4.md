VERDICT: FAIL

Checked: 6 pages (limit met). All 6 pages viewed at 110 dpi. PDF is newer than every short/ and fig/ source. No `[TODO]`, `NEEDS-TERM` or LaTeX error text. No overflow or clipped figure or table. No file or module names, no build history, no stand-in result numbers in the body (the commit id in the status line is allowed).

Rounds 1 to 3: all earlier blockers are gone. Checked one by one: "real model" (status line and section 8 now agree), "unknown tool effect" (the row no longer has no referent), "run" versus "build" (no noun "run" is left; "test" is used), the seven-faults and v4 repeats, the window reason, the formula-language order. The terms "build" and "run time" are used the same way from section 2 to the end. The new blockers below are new findings, except B5, which r3 raised as minor point 1 and which is still there.

## Blockers

**B1. Page 1 (Point box and section 1.3). Rule 2.** "Build" is used before it is defined.
- Point box: "the steps that need it are blocked, or the build fails."
- Section 1: "it blocks the step or fails the build."
- The definition comes on page 1 at the end of section 2: "The build is every stage before the guard."
A reader meets "the build" twice with no meaning, and the reader has no pipeline yet. Section 1 is also where fail closed is defined, so the definition of fail closed leans on a later term.
Fix: define it in section 1.1, after the domain sentence: "The rules are made once per domain, before the agent serves anyone. That step is the \emph{build}. Run time is later, while the agent serves a customer." Section 2 then keeps only the "live database" sentence. Point box: "or the rule-making stops." (Then no term is used before its home.)

**B2. Page 6 (section 7 table and intro). Rules 4 and 5.** "The build fails" is the whole fail-closed mechanism for broken rules and lost chunks, and the report never says what a failed build does.
- "A dropped rule failed code's checks and was removed. It no longer checks its action."
- Table: "Broken rule ... It is dropped and listed. The build fails." Same text in the "Fault tied to no single part" row, and "Above 10% stubs, the build fails."
A reader reads that a dropped rule leaves its action unguarded, then that the build fails, and cannot tell if the guard still runs without the rule. The claim "fails closed" depends on this, so it is a gap in the argument, not a missing detail. Per the full version (section 7, gates), a failed build ends with an error and a report, but it still writes its files.
Fix: one sentence before the table, true to the full version: "A failed build ends with an error and a report that names the fault. Its rule files are not to be used until a person has read the report." Then "What a person has to read" has a reason to exist.

**B3. Page 6 ("What the prompt asks, and what still gets past"). Rule 6 (claim contradicted two sentences later).**
- "A fault that comes only from what the model writes is fixed in the prompt, not in code."
- Then: "A prompt line lowers the chance of each one. It does not rule it out."
So the fault is fixed, and it is not fixed. The first sentence also overstates what a prompt does.
Fix: "Code cannot check a fault that comes only from what the model writes. The prompt is the only defence against it. For example, the prompt asks the model to word every question so that ``yes'' allows." Keep "A prompt line lowers the chance of each one. It does not rule it out."

**B4. Page 3 (the tagger paragraph). Rules 2 and 3.** The effect rule is circular, split over five sentences, and the last sentence repeats the one before it.
- "A tool's effect is what it does to stored data. The effect is the tag, if code accepts the tag. Otherwise the tool is a write with unknown effect. So an unclear tag always gives a write with unknown effect."
- "effect" is defined after "read tool" uses the idea, "write" is never tied to the tags update and create, and the last sentence says again what "Otherwise" already covers.
Fix: "A tool's \emph{effect} is what it does to stored data: read, update or create. With an update tag the tagger also names the argument that holds the changed row's id, and that row's type. Code accepts an update tag only when that argument holds an id of that type. A tool is a read tool only if its tag is exactly read. Any other tool whose tag code does not accept, including every unclear tag, is a write with unknown effect." (Drop "So an unclear tag always gives ...".)

**B5. Page 1 (section 1.3). Rule 3.** A sentence restates the one just before it.
- "The second goal is that every fault fails closed. A part fails closed when ... Failing closed has a price: ... Fail closed is the goal, not a result."
The last sentence says "this is the goal" right after "The second goal is". Section 7 and the Point box already say where it holds and where it does not. Raised in r3 (minor 1), not fixed.
Fix: cut "Fail closed is the goal, not a result."

## Minor points

1. Page 6: "Each gives the same value at every check." Write "Each gives the same wrong value at every check." (r3 minor 7, not fixed.)
2. Page 6: the seven faults sit in one 14-sentence paragraph. A three-column table (fault, where it comes from, why code cannot see it) would be easier to hold. "A wrong key in a read of a call argument" is hard to parse; "a call argument named wrongly" is plainer.
3. Page 6: the lead-in "What code checks." introduces two term definitions, then a table of what happens. "Two terms, then what happens." (r3 minor 5, not fixed.)
4. Page 5: the text never says where the window ends. In the figure it stops at the user's yes and leaves out the three tool calls that follow. One clause fixes it. (r3 minor 4, not fixed.)
5. Pages 2 and 3: the figure on page 2 says "adds items" and "compiles the drafts", and the example says "S22 to S24", before "item", "draft" and "sentence id" are defined. Meaning is guessable, so not a blocker. Add "sentence 22 to 24" at first use.
6. Page 5 figure: "No model answered it in the test." The fake backend is only explained on page 6. Write "A fake backend answered it in the test (section 8)." or "answered it with a set answer".
7. Page 4: the formula language is "not Python", yet the example looks like Python and helpers are Python. One clause on why this is safe (helpers are checked how, or run how) would close the question the reader will ask.
8. Page 3 and 4: "subtype ... Rules on the parent reach the subtype." The subtype is not used in the example. Either one example clause or cut it.
9. Page 6 table, "Unknown tool effect": "every fact that needs to know this" is still vague. Write "every fact that needs to know which row".
10. Page 6 "What a person has to read" against the title "no hand work per domain": add one sentence that no person reads rules that pass, only what failed.
