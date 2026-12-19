# Fixes from review_short_r2 that full/ also needs

For the full editor. Each line is `block id: problem -> fix`. Each item was checked by grep in `full/` on 2026-12-19. The short wording is given so both versions read as one text.

## From the short review's blockers

- 6.1 (short B1, rule 3): "One false condition blocks the step." (full/sec_6.tex line 5) repeats 1.1 ("If C does not hold, the guard blocks the step."). -> cut it. Short opens 6.1 with "Before each step, the guard evaluates the condition of every rule on that step's action." Full's "At each check, the guard looks up the rules whose action is the pending step's action." can stay.
- 5.1 (short B2, rules 2 and 4): "Each fact also lists its blocking value, its rules and their sentences. ... Code, never the LLM, fills all of these, the missing-row value included." (full/sec_5.tex lines 15-17) clashes with 4.2: the model writes the sentence ids in its draft ("Each part cites the sentence ids that caused it"). Code only copies them. -> change only lines 15-17, so that "fills all of these" no longer covers the sentences. Lines 18-19 already say how code works out the blocking and missing-row values; do not repeat them. For example: "Each fact also lists its blocking value, its rules and the sentence ids those rules cite. Code fills the blocking value, the rules and the missing-row value. The model wrote the sentence ids in its draft. Code copies them." (Design sheet: blocking value, rules, policy and rule table are code's [2.3]; citations are the draft's [4.2].) Do not use the word "bookkeeping" without defining it.
- 7.1 bullet and 7.3 table row "Unknown tool effect" (short B3, rules 2 and 4): "facts on the changed row take the blocking value" (full/sec_7.tex line 30) and "No target row, so facts on that row take the blocking value." (line 96). For an unknown effect, code accepted no target argument. So the reader cannot tell which row "the changed row" or "that row" is. This replaces the r1 entry that told full to write "Facts on the changed row take the blocking value." -> "Code does not know which row the call changes. So a fact that reads that row takes the blocking value." Line 96 can keep its window sentence. Make it exact, in full's own term: "Its floor is the last successful call of the same tool, with any arguments (section 6)."

## From the short review's minor points

- 4.3 box (minor 1, rule 7): "All nine cells match the policy." (full/sec_4.tex line 166) is a stand-in result claim. -> cut it. The sentence before it already says the table is per tier and cabin.
- 3.5 (minor 2, rule 2): "tag" and "effect" read as near twins (full/sec_3.tex lines 148-150). -> "A tool's effect is what it does to stored data. The effect is the tag, if code accepts the tag. Otherwise the tool is a write with unknown effect. So an unclear tag always gives a write with unknown effect." Full keeps its acceptance table after this.
- 7.3 table row "Fault at run time" (minor 5): names no fault (full/sec_7.tex line 97). -> "Fault at run time, such as a missing record".
- 0.2 and 7.1 (minor 6): "Seven faults the model can write" (full/sec_0.tex line 9, full/sec_7.tex line 57), but the seventh comes from the tagger. -> "Seven faults in LLM output still get past every code check." Change both places.
- 1.3 (minor 9): "no person reads the rules before the guard uses them" (full/sec_1.tex line 32) clashes with 7.4, where a person reads each dropped rule. -> "no person reads every rule before the guard uses it."
- 4.2 (minor 9): "It can also be wrong." (full/sec_4.tex line 46): unclear whether the question or the call. -> "The answer can also be wrong."
- 3.1 (minor 10, optional for full): "O is one JSON file per domain." (full/sec_3.tex line 4). Short says "one file". Full may keep "JSON", since test writers read the format.

## Short only (full needs nothing)

- 3.3: short moved the subtype definition into 4.2, after question items, as "A subtype is a type narrowed by one test, such as gold member under user. Rules on the parent reach the subtype." Full keeps 3.3 in section 3, where it describes the whole O format.
- 6.3: short states the window start as "The window starts one message before the latest message that names one of them. In the figure, that id is FQ8APE." Full has the exact window table.
- 4.3 box: "chunk C3" -> "the baggage chunk". Full defines C3 in 4.1 ("fall in chunk C3").
- 9.2: short says "Tests check that v5's changes to these parts alter no v4 result." Full keeps its proof-gate sentence.
- Page-fit trims in 7.2 and 7.4: "A dropped rule failed code's checks and was removed." "A lost chunk has a fault tied to no single part of its draft." "Code cannot see a rule the model never wrote." Full may keep its wording.
