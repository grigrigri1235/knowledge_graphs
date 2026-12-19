# Facts: section 5, Stage 2 (compile)

Sources only: TEX = `report/full/sec_5.tex`, SHEET = `report/design_sheet.md`, DF = `specs/draft_format.md` (cited by section), OF = `specs/O_format.md`.
`specs/v4_formats.md` was removed by the lead (commit 1722bfb) and is not used. Anything that depended on a v4 file format is a gap.
Tags `[built]` and `[decided, not built: X]` are copied from SHEET. Untagged = stated in TEX/DF/OF only.
Stage 2 is code only (no LLM call). Input: the drafts applied to O, plus the numbered policy.

## Outputs
- F5.1 Stage 2 writes `rule_set.json`, `facts.json`, `questions.json` and `rule_table_<domain>.json`, plus `O.json` and `policy.txt`, into `compiled/`. [built] (SHEET:290; TEX:4 says "four files for the guard")
- F5.2 Stage 2 runs the v4 validators on the compiled files. [built] (SHEET:107)

## Rules
- F5.3 Each rule compiles to `logic = "<action> IMPLIES (<condition>)"`, the condition word for word. [built] (TEX:6; DF "Condition"; SHEET:291)
- F5.4 Each name in a condition is one boolean fact. [built] (TEX:8; SHEET:291)
- F5.5 Rule ids are digit strings `"1"`..`"n"`, not JSON ints. Reason: the vendor guard sorts ids as integers and joins them as text. [built] (SHEET:309; TEX:54-55)
- F5.6 Each rule keeps its readable id (chunk id, `.`, local id, e.g. `C3.r5`) in `rules[i].rule_id` and `rules[i].model_id`. [built] (SHEET:310, SHEET:303)
- F5.7 A top-level map `rule_ids` in the rule file links each integer id to its readable id, `{"1": "C1.r2"}`. [built] (SHEET:310; TEX:57)
- F5.8 Example from run 2c: rule id `"17"`, `model_id` and `rule_id` `C3.r5`, logic `update_reservation_baggages IMPLIES (baggage_update_count_correct)`, actions `[update_reservation_baggages]`. [built] (SHEET:303)
- F5.9 The global id is `<chunk_id>.<local id>`; a local id has letters, digits, `_`, `-`, no `.`. (DF "Rule")

## Exceptions
- F5.10 Stage 2 folds each exception rule into its parent: parent condition becomes `(parent condition) OR (subtype AND (exception condition))`. [built] (TEX:65-75; SHEET:236, SHEET:311; DF "Exception link")
- F5.11 The folded exception is not a rule of its own (dropped from the rule list). (TEX:68; DF "Exception link")
- F5.12 The exception condition may be `TRUE`. `under_renewal_limit` + staff `TRUE` gives `(under_renewal_limit) OR (staff_member AND (TRUE))`. (TEX:70-75)
- F5.13 Library example: `C2.r1` becomes `renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))`, `C2.r5` is dropped. (DF Example 1)
- F5.14 A rule with no `exception_of` stays a plain rule. [built] (TEX:69; SHEET:238)
- F5.15 A broken exception is dropped and the parent stays in force. [built] (SHEET:238, SHEET:433)
- F5.16 Stage 2 checks the sentence ids of every rule, exceptions included, before it rewrites parents. An exception citing a sentence that does not exist (S99) is an error. [decided, not built: P12-46, ticket W1-L] (SHEET:237; TEX:81-82)
- F5.17 An exception waives the parent's whole condition for its subtype. (TEX:77; DF "Exception link")

## Facts
- F5.18 A fact is the compiled form of an item. A code item's fact holds its expression. (TEX:7-9)
- F5.19 A question item becomes a fact plus an entry in the question file. (TEX:10)
- F5.20 A fact's value comes from its fact parts. Its `combine` field says how. (TEX:11-12)
- F5.21 Each fact lists its blocking value, its rules and the sentence ids those rules cite. The rule table holds the same three for every fact. (TEX:15-16)
- F5.22 Code fills the blocking value, the rules and the missing-row value. The model wrote the sentence ids; code copies them. (TEX:17-19)
- F5.23 Code works out blocking values from the compiled rules. (TEX:20)
- F5.24 Fact example `baggage_update_count_correct`: one part `a` (source `database`, the code item's expression), combine `a`, blocking_value false, if_nonexistent false, policy [S22,S23,S24], rules ["17"]. [built] (SHEET:304; TEX:39-44)
- F5.25 Rule table example `rule_table_airline.json`: `blocking_values {baggage_update_count_correct: [false]}`; the fact blocks when it is false. [built] (SHEET:305; TEX:48)
- F5.26 Each fact's `if_nonexistent` is set to the blocking side. [built] (SHEET:294; TEX:21)
- F5.27 A missing row blocks. [built] (SHEET:292)
- F5.28 Each fact's `missing` text says the part takes the blocking side (today says false). [decided, not built: P12-85, ticket W1-J] (SHEET:299)
- F5.29 Wording faults (`second` equal to or not shorter than `question`) are warnings, collected through `compile_facts(..., warnings=list)`. (OF "Broken records")
- F5.30 A non-code item's question text is `D.render_question`: ask, "The arguments that matter: ..." line, definitions, "Yes, in any words: ...", "No: ...", default. (DF "QuestionItem")

## Stubs
- F5.31 An unbindable fact becomes a stub. [built] (SHEET:292)
- F5.32 A broken fact compiles to one part `v5_broken('<name>')` (source `structure`) that raises UseBlockingValue, kind `broken_item`. It always gives the blocking value and asks no question. [built] (SHEET:293; TEX:60-61; OF "Broken records")
- F5.33 A fact whose closure holds a broken name (expression, skip, `key_args`, parent subtype), at any depth, is compiled as a stub whole. [built] (SHEET:293; TEX:62; OF "Broken records")
- F5.34 Helpers and layer-0 items cannot be broken. (OF "Broken records")
- F5.35 A rule that reads a stub is kept, so it blocks. [built] (SHEET:382, SHEET:431)
- F5.36 A respond rule whose fact Stage 2 stubs is dropped and listed with reason "respond rule names a Stage 2 stub", so the drop gate fires. [decided, not built: CP Q2(c), ticket W2-D item 3] (SHEET:296, SHEET:436)
- F5.37 Both runners pass `warnings=`; Stage 2 stubs join `summary["stubs"]` and the stub rate. [decided, not built: P12-75, ticket W2-D item 2] (SHEET:297)
- F5.38 Stage 2 does not stub "no allows" question sites, and the guard adds no belt on an empty window. (SHEET:300)

## Questions
- F5.39 Each question entry stores `allow: {fact: value}`: the answer that makes the fact differ from its blocking value. A site with conflicting or unknown polarity gets no entry. [built] (SHEET:295)
- F5.40 A code part with one ask site gets a question id. [decided, not built: P12-32, ticket W1-J item 1]. Until then a skip part with source `question` stays refused. (SHEET:298)
- F5.41 The question item's `speaker`, `key_args`, `second`, `skip`, `skip_value`, `on_unclear` come from O. `derived_from` of a question item = names its skip uses; key args are not in it. (DF "QuestionItem")

## Gaps
- G5.1 Formats of all four files (required keys, types, allowed values, validators) are not in the allowed sources. Only the example fields in SHEET:303-305 and TEX:33-48 exist. Builder needs: top keys of `rule_set.json`, `facts.json`, `questions.json`, rule table; the part/fact field lists; `predicates`, `action_names`, `circuits`, `sentences`, `dispositions`.
- G5.2 Question file entry format (ids `K<n>`, inputs, hashes, `second`, system block, `quote_from` vs speaker) is not stated.
- G5.3 Rule id order. How "1".."n" are assigned (chunk order, draft order, before or after folding, renumber after drops) is not stated. (SHEET:309)
- G5.4 Which parts of a fact take the missing-row value, and whether it is a fact-level or part-level field. TEX calls it "missing-row value"; SHEET calls it `if_nonexistent`; the example shows it beside part `a`. (TEX:13; SHEET:294, 304)
- G5.5 `policy`/sentences of a fact: is it the union over the item's closure, or only the item's own `sentences`? TEX says "the model wrote them, code copies them". (TEX:18)
- G5.6 `rules` of a fact used only in an exception subtype or exception condition: which rule ids? After folding, which rule cites the exception's sentences? (TEX:65-81)
- G5.7 How blocking value and polarity are worked out for folded conditions (a fact under OR/AND/NOT); what happens when one fact needs two blocking values across rules. Not stated.
- G5.8 How a bare name is bound per rule (OF "Binding" gives rules 1-3), and whether failure is a stub (SHEET:292) or a reported problem (OF "Binding" rule 3). Not reconciled.
- G5.9 Error type, exit code and message for the S99 exception error (F5.16).
- G5.10 What Stage 2 does if the v4 validators report problems (raise, exit, still write). (SHEET:107)
- G5.11 Content of `O.json`, `policy.txt`, `facts.json` fields such as `_about`, `update`, `evidence`, `reason`; descriptions of rules and predicates. Not stated.
- G5.12 Source kinds of a fact part for each item kind (db_field, call_arg, log_event, subtype, code) and the `combine` shape for a question plus skip part. Only "database" for the baggage example is given. `ask_first_yes`, `v5_window` and other part helpers are not named in the allowed sources.
- G5.13 How `allow` polarity is decided, and where in the question entry `allow` sits. (SHEET:295)
- G5.14 `dispositions` (per-sentence rule/exception/no_rule), `circuits`, `action_names`: no statement in the allowed sources.
- G5.15 Meaning of "one ask site" for a code part (F5.40).
- G5.16 Determinism: key order in files, order of facts and lists. Not stated.
- G5.17 Tag/rename of atoms when an action is split or a fact needs the other blocking value: not mentioned in the allowed sources.
- G5.18 Rule whose condition is only `TRUE`/`FALSE` (no atoms): allowed? Not stated. (DF allows `TRUE`/`FALSE` as tokens.)
- G5.19 SHEET:306 "redraw the example if prompt batch 1 changes how it compiles": no testable behavior.

## Contradictions
- C5.1 File count. TEX:4 says four files. SHEET:290 says four plus `O.json` and `policy.txt` in `compiled/`. Likely TEX counts guard files only.
- C5.2 Unbindable names. SHEET:292 "an unbindable fact becomes a stub". OF "Binding" rule 3: "P8 reports it as a problem". Both are in the spec.
- C5.3 Question-source for code parts. SHEET:298 says a skip part with source `question` stays refused, but SHEET:296-300 elsewhere and the question file description allow question-source parts for question items only. Unclear whether the refusal is for code items only.
- C5.4 Who writes sentence ids. TEX:43 "model, copied by code". SHEET:304 shows `policy [S22,S23,S24]`, the three baggage sentences. Consistent for the example; unclear for composite facts (see G5.5).
