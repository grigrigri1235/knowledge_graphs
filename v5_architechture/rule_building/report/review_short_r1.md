VERDICT: FAIL

Checked: 6 pages (limit met). No `[TODO]`, `NEEDS-TERM` or LaTeX error text on any page. Every page was viewed. No rule-1 blocker found: the sentences are short and split well.

## Blockers

**B1. Page 1 (section 1) vs page 6 (section 9). Rule 3.** v4 is described twice.
Sentence (p1): "v4, the version before this one, closed this gap with files made by hand for each domain. So each new domain needed new hand work."
The section 9 table row "Per-domain data: Files made by hand / None" says the same. The brief also says v4 appears once, at the end.
Fix: in section 1 replace both sentences with "A person could write these tests by hand for each domain. Then every new domain needs new hand work." Introduce v4 in section 9: "v4 is the version before this one." The table then carries the comparison.

**B2. Page 5 (section 7). Rule 3.** The same outcome is stated three times: "It is dropped and listed. The run fails." and "The chunk is lost. Its sentences are listed. The run fails." in the table, then "So code lists each drop and each lost sentence. Each one also fails the run." in "The one open door code can see".
Fix: keep the table rows. Cut "So code lists each drop and each lost sentence. Each one also fails the run." The paragraph then starts: "A drop leaves an action unchecked by the dropped rule. A person has to look at each one."

**B3. Page 5 (section 7). Rule 2.** Words used with no definition, and several words for one thing.
- "target row" (table) and "target argument" ("a wrong target argument with a type that fits it"): section 3 never uses "target". It says "the argument that holds the changed row's id".
- "hole", "open door" and "faults"/"failures" all name the same kind of thing. "Hole" and "open door" are never defined. The heading "The one open door code can see" is a metaphor that the text then reuses ("open doors of the same kind").
Fix: say "the changed row" and "the argument that holds its id", as in section 3. Pick one word for what the guard fails to block. Define it once at "What the prompt asks...": "A fault that gets past every code check is an *open fault*." Retitle the last paragraph "What a person has to read".

**B4. Page 5 (section 7). Rule 4 (argument gap).** The Point box and section 7 both claim "seven faults still get past every code check". The body names only two: the NOT on a question item, and the wrong argument from the tagger. The reader cannot see what the other five are, so cannot judge the claim. The sentence "The seven holes are open doors of the same kind. Code cannot see them either." only repeats the claim.
Fix: replace it with one line that sorts the seven by cause. For example: "Of the six from Stage 1 drafts, two are logic slips (a NOT on a question item, a condition that is too wide), ... [fill from the design sheet]. The seventh is the tagger's wrong argument." Cut the closing two sentences. Pay for the space with B1, B2 and B5.

**B5. Page 3 (section 3). Rule 4.** "*Derived from* links an item to the items it is built from." The term is never used again in the short version. The block does no job here.
Fix: delete the sentence. Keep "Subtype of", which section 4 uses. The paragraph then reads: "O has one more link, added in Stage 1. *Subtype of* links ..."

**B6. Page 4 (section 4, example box). Rule 5.** The box shows the expression `args[...]`, `db('reservation', ...)`, `max`, `len` and a helper call before the reader is told what the formula language is, what `args` and `db` mean, or that helpers are called from it. The definition paragraph ("A code item is one expression in the formula language...") comes after the box.
Fix: put that paragraph before the box. Add to it: "`args` is the pending call's arguments. `db(type, id)` reads one record of that type."

**B7. Page 3 (section 3, "The tagger"). Rule 5.** "The tag matters for the user's approval. Whether a step changes a row decides how far back in the conversation the guard looks for the user's approval (section 6)." This depends on the window, which is explained only in section 6. "Approval" is a new word. Elsewhere the report says "explicit yes" and "confirm". The reader gets a reason they cannot follow yet.
Fix: move the paragraph into section 6, after "To build a window ...". Use "yes" there. In section 3 end with: "So code counts every doubt as a write (reason in section 6)." Better: drop the pointer and state the reason once, in section 6.

**B8. Page 4 (section 5). Rules 7 and 4.** "In the example run, C3.r5 compiles to rule 17. Its fact blocks when false." "Rule 17" is an output id of the stand-in run, and it tells the reader nothing. It is also the only place the spine shows the compiled rule. The "compiled rule" step is therefore missing from the argument.
Fix: "In the example, C3.r5 becomes `update_reservation_baggages IMPLIES (baggage_update_count_correct)`. The fact `baggage_update_count_correct` has blocking value false, so a false count blocks the call."

## Minor points

1. Point box (p1) and the "v5 has two goals" paragraph state the same two aims. Keep the box. Cut the first goal's restatement ("v5 builds the rules from the policy text, the database records and the tool schemas only") down to the catch about no person reading the rules.
2. "run" and "build" are used in the Point box and section 1 ("fails the run") before section 2 defines "run". Define "run" at its first use or avoid it before section 2.
3. Section 2: "Four of them carry a number. The guard is Stage 3." is awkward. Write: "Four stages are numbered, 0 to 3. The guard is Stage 3."
4. Section 6 restates section 4: "A question item is answered by an LLM at each check ... It answers yes or no." Replace with: "At each check, the LLM gets a question item, the pending action and a window: a slice of the conversation. Code picks the window by matching ids."
5. Section 9: "expression engine" is a new term. Section 4 calls it the "formula language". Also "A test fails if any change alters a v4 result." has no stated reason for the reader. Say "The v4 test cases still pass unchanged" or cut it.
6. Section 8: "extraction model" is new. Everywhere else it is "the model". Write "played the model that writes the rules (gpt-5.3-codex)". Section 2 says the example comes "from a test run on an airline policy (section 8)", but section 8 never says so. Add "on an airline policy".
7. Table, section 7: "Fault at run time | Blocking value." is not a sentence. Write "The item takes its blocking value. An empty window answers 'no'." The first column ("Fault tied to no single part") almost touches the second column.
8. Page 3, text below the slice figure: "(see The tagger, below)". The tagger paragraph follows at once, and the capital T is odd. Write "(see the tagger paragraph)" or delete.
9. Section 4: "A helper is a small pure Python function" uses "pure" and "Python", yet the next paragraph says the formula language is "not Python". Write "a small function the model writes in a restricted subset of Python". Also "Stage 1 makes one pass" is unclear. Write "Stage 1 asks the model once per chunk. A part that fails a check is not sent back."
10. Layout: grey sub-labels in the slice figure (p3: "regular, silver or gold", "its id") and the code listing are visibly smaller than the 11 pt body. The window figure label "rebuilt from the rule" does not match the text, which builds the window from ids, not from the rule.
