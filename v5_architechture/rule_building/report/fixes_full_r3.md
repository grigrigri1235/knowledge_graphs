# Fixes in full/ after review_full_r3 (changes inside [S] blocks)

For the short builder. Each line is `block id: old -> new`. Tags: [r3] = review_full_r3 fix, [sweep] = term-before-definition or repeat sweep, [fs2] = entry of fixes_short_r2.md applied to full (short may already have its own wording). "(full-only part)" = the text sits in the part of the [S] block that short cuts, so short needs nothing.
[F]-block changes are not listed (B1 split of 4.9, B3 cut in 7.6, 3.4 items table, 3.6 head renamed "Two names for an update.", 3.6 table cells "No effect" and "Effect" removed so they match the new 3.5 wording, 4.5 trap sentence, 4.8 helper ask, 6.5, 6.6, 7.6 reports line, layout breaks).

## 0-2
- 0.2 [fs2]: "Seven faults the model can write still get past every code check (section 7)." -> "Seven faults in LLM output still get past every code check (section 7)."
- 1.3 [fs2]: "The catch is that no person reads the rules before the guard uses them." -> "The catch is that no person reads every rule before the guard uses it."
- 2.4 [r3 minor 9]: "It comes from a test run on an airline policy. Section 8 says how that run was made." -> "It comes from a test run on an airline policy (section 8)."

## 3
- 3.3 [sweep]: "Code computes the derived-from list from the item's expression: exactly the O names the expression reads." -> "Code computes the derived-from list from the item's expression (section 4): exactly the O names the expression reads."
- 3.5 [fs2]: "A tool's effect is what it does to stored data: read, update, create, or unknown. An unclear tag gives a write with unknown effect. So does an update or create tag that fails code's checks." -> "A tool's effect is what it does to stored data. The effect is the tag, if code accepts the tag. Otherwise the tool is a write with unknown effect. So an unclear tag always gives a write with unknown effect."

## 4
- 4.2 [fs2]: "It can also be wrong." -> "The answer can also be wrong."
- 4.2 (full-only part) [r3 minor 8]: rule row: `sentences.` moved from the end of the cell to after `action`, so the cell ends with "... are refused."
- 4.2 (full-only part) [sweep]: question-item row: "speaker: user, agent or either. A yes must quote a message of this speaker (section 6)." -> "speaker: user, agent or either. It is used by the quote check (section 6)."
- 4.2 (full-only part) [sweep]: "second: ... be shorter than the whole question. When it does not, code gives a wording warning. The part is kept." -> "second: ... be shorter than the whole question (section 7)." The question-item row is split in two table rows (layout).
- 4.2 (full-only part) [sweep]: "Each part must cite at least one sentence id." -> "A part's sentences list must not be empty."
- 4.2 (full-only part) [r3 B2]: "The model cannot mark a part as broken. Code removes any such mark from every part before any check. When a part list is not a list at all, code leaves it as it is. That fault is tied to no single part, so the whole draft is dropped (section 7)." -> "Code marks a part as broken when a check fails. The model cannot do this. If a part arrives with such a mark, code removes the mark before any check. When a part list is not a list at all, code removes nothing from it. That fault is tied to no single part. So the whole draft is dropped (section 7)."
- 4.3 [fs2]: "All nine cells match the policy." -> cut.
- 4.4 second part [sweep, stub used before its definition]: "It runs on every expression in every draft. An expression it refuses is never run. Its item becomes a stub. The blocking value of an item is ... A stub is a placeholder item that always takes the blocking value. So a rule that reads a stub blocks its action." -> "It runs on every expression in every draft. The blocking value of an item is the value that makes the guard stop the step. A stub is a placeholder item that always takes the blocking value. An expression the formula checker refuses is never run. Its item becomes a stub. So a rule that reads a stub blocks its action."

## 5
- 5.1 [sweep, fact used before its definition]: "Each name in the condition is one fact. A fact is the compiled form of an item, as the guard evaluates it." -> "A fact is the compiled form of an item, as the guard evaluates it. Each name in the condition is one fact."
- 5.1 [fs2]: "Each fact also lists its blocking value, its rules and their sentences. The rule table holds the same three for every fact. Code, never the LLM, fills all of these, the missing-row value included." -> "Each fact also lists its blocking value, its rules and the sentence ids those rules cite. The rule table holds the same three for every fact. Code fills the blocking value, the rules and the missing-row value. The model wrote the sentence ids in its draft. Code copies them."

- 5.2 box [follows the 5.1 fs2 change]: row "sentences | the ids of the three baggage sentences | code" -> "... | model, copied by code". (Short's box has no sentences row at the time of writing.)

## 6
- 6.1 [fs2]: "One false condition blocks the step." -> cut.
- 6.2 [r3 minor 3, sweep: "the cabin change" was never set up]: after "... the confirmation question." add "The figure shows the conversation and both checks." Then "The block rests on the cabin stored in the database. If the cabin change had taken effect, a gold member ..." -> "The block rests on the cabin stored in the database. Earlier, the agent made a call to change the cabin to economy. The stored cabin still shows basic economy. If the change had taken effect, a gold member ..."
- 6.3 [r3 minor 3]: "To build a window, code searches ..." -> "The confirmation question needs a window. To build a window, code searches ..."

## 7
- 7.1 [sweep, repeat of the 7.3 field-fault row]: "A missing or bad on_unclear setting counts as block." -> "A missing on_unclear setting counts as block. So does a bad one (table below)."
- 7.1 [r3 minor 7]: "Gates at the end of the build fail the run on too many stubs, a dropped rule or a lost sentence. The end of this section gives them." -> "... a dropped rule or a lost sentence (both defined below). The end of this section gives the gates."
- 7.1 (full-only part) [fs2]: "For a write tool with unknown effect, facts on the changed row take the blocking value." -> "For a write tool with unknown effect, code does not know which row the call changes. So a fact that reads that row takes the blocking value."
- 7.1 [r3 B4]: "The others sit with the part they cover: the tagger in section 3, the formula language, helpers and draft checks in section 4." -> "The others sit with the part they cover, in sections 3 to 5. The table below gives the prompt line for each fault that stays open."
- 7.1 [fs2]: "Seven faults the model can write still get past every code check." -> "Seven faults in LLM output still get past every code check."
- 7.1 holes table, last column [r3 B4]: row 1 "``Yes'' allows. No NOT on a question item (above)." -> "As above."; row 2 "Name the kind of row the call changes." -> "See section 3 (the target type)."; row 6 "The language notes state both facts." -> "The prompt's language section states both facts."; row 7 "The language notes state this fact." -> "The prompt's language section states this fact." (Rows 5-7 are now the only place these asks are said. Full cut its copies in 4.5 and 4.8.)
- 7.2 (switched off in full, short's table) [fs2]: "Unknown tool effect & No target row, so facts on that row take the blocking value. The window starts after the last call of the same tool." -> "Unknown tool effect & Code does not know which row the call changes. So a fact that reads that row takes the blocking value. Its floor is the last successful call of the same tool, with any arguments (section 6)."; "Fault at run time &" -> "Fault at run time, such as a missing record &".

## 8-9
- 8.1 [r3 minor 5]: "No real model has run the pipeline." -> cut (the status line in 0.1 says it).
- 9.2 [r3 B4]: "The formula language is v4's, with arithmetic, a few functions and the check-time rules of section 4 added." -> "The formula language is v4's, with the additions in the table and the check-time rules of section 4."
