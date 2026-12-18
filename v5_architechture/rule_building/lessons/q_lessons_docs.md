# Lessons on writing tiny yes/no questions (from the v3/v4 docs)

Scope: docs only. Code and data files are covered by another agent.
Marks: GENERAL = holds in any domain. TAU = tied to τ-bench data or policy (kept, flagged).
Enforced: CODE = the docs say code does it. PROMPT = only in question text, docs or a checklist. NOT CHECKED = I did not verify in code.

Short names for sources (all under /home/azureuser/code_projects/docs):
- R = reports/tracker_v4_report.md
- TQ = planning/tracker_v4/reading_notes/tiny_questions.md
- PT = planning/tracker_v4/predicate_table.md
- CS = planning/tracker_v4/cases_spec.md
- OV = planning/tracker_v4/overview.md
- PR = planning/tracker_v4/preregistration_v4.md
- V3S = planning/tracker_v4/reading_notes/v3_structure.md

Notes on sources:
- The v3 lessons file (lessons_learned.md) is not on disk. Its 18 question lessons are copied in TQ:88-123 and R:964-996.
- docs/planning/reorg_2026_12/findings/ does not exist, so J_behaviour_changes.md was not read.
- No question was A/B tested for any single rule below. Every "evidence" line is a v3 post-mortem or a v4 dev check.

## A. Wording of the question

### A1. Ask about one thing, in one sentence, over one short text
- Evidence: v3 K2 put all detail lines in one question. Cause of losses: string-match job, all lines in one question, one-message window (TQ:285-286). K2 explains 11-12 of 17 long-task losses (R:436-437). Stated as L1.4 (R:969, TQ:95-97).
- v4 result: every question is one sentence in its short form (R:317-319, R:899-911). Merged K8+K9 into one "complains about a flight problem" (TQ:479-481).
- GENERAL. PROMPT (design rule, no code test).

### A2. Name the messages by role and write the window into the question
- Evidence: "Message A is the agent's message. Messages B are the user's replies after it." (R:317, R:900). v3 K1 read only the first user reply, so a real "yes" after a short agent aside was missed (24 hold-out rows, TQ:199-200). v4 reads every user message after the listing (R:459-460, PT:297).
- Rule: say which message is whose, and which messages are in scope. A detail one message earlier must still work (L1.5, R:970, TQ:97-99).
- GENERAL. The window itself is chosen by code (the user says that is now a general code rule). PROMPT + CODE.

### A3. Ask only what the policy asks. Never demand extra
- Evidence: K2 demanded date of birth, country and "N paid" bags. The policy asks for none of them (L1.3, R:453, R:968, TQ:93-95, TQ:281-285). 24 of 45 sampled K2 blocks were too strict (TQ:282-284).
- Rule: write each question from the policy sentence its rule cites (R:327, R:405-406).
- GENERAL rule. The dropped lines are TAU. PROMPT.

### A4. Name the forms that count as yes. Check each form exists in real text
- Evidence (cost case): K2 insisted on the database "last four" of a card. Users say "the card ending in 3714", the end of the id. Match rate: 0 of 239 retail, 0 of 503 airline. This one line caused 8 of K2's 11 long-task losses (R:463-472, R:966-967).
- Evidence (meaning case): K3 "make sure all items are included" was open. The usual forms ("only item?", "any other items?") were not named, so it missed them (TQ:343-348). v4 K3 lists them (PT:321-324).
- Rule: for each accepted form, show that real agents or users write it. Do not invent the form from how people talk in real life (R:471).
- GENERAL. The card finding is TAU. Form-count scripts are CODE-side ($0 scripts, TQ:667-688); the wording is PROMPT.

### A5. Spell out both sides: what is yes, what is no, with the near-miss cases
- Evidence: K3 wrongly said yes to "Please confirm you want to exchange both items" (a confirm, not a completeness check). v4 K3 lists this as "No: asking only to confirm the change itself ('Shall I proceed?', 'Please confirm you want to {verb} both items')" (TQ:343-344, PT:324-328).
- K6: a message that only mentions health or weather without making it the reason is "no" (PT:372-373). K8: only asking about a flight's status is "no" (PT:402-404). K12: a refund, a price difference and fees are not compensation (PT:432-433).
- Rule: for each question, name the most common wrong neighbour and put it in the "no" side. Pattern used: "Yes: ... No: ..." (R:320-322).
- GENERAL. PROMPT.

### A6. Say "in any words". Do not tie yes to one wording
- Evidence: the simulated user is told to use its own words, so a literal "yes" is not guaranteed (PT:165-167). v4 K1: "a clear go-ahead in any words, for example yes, confirm, go ahead, proceed, please do it, ..., or the user restating the action as an instruction" (PT:285-287, TQ:223-226).
- Cases that v3 misread: "go-ahead without yes", "restated instruction", yes plus a remark (PT:309-312).
- GENERAL. PROMPT.

### A7. Define every open word, and write the defaults into the text
- Evidence: "another person" was undefined. K5 said yes on poets (Shakespeare, Robert Frost) and on the user's own name. All 11 live yeses were wrong (TQ:407-414). v4 K4 defines it: "another customer or account holder ... not a public person, an author, a character or a company, and not the user" (PT:347-355, R:975-976).
- Defaults seen: "names, emails, zip codes and ids count as the user's own unless the message says otherwise" (PT:115-116, R:977). "A message that asks for nothing new (only an id, a date, a choice, a thank-you or a yes) is no" (PT:113-114, R:978). "No default to yes on silence" (PT:300).
- System prompt line added in v4: "If the question names a default or defines a word, use it." (PT:272, CS:112).
- GENERAL. PROMPT. The "asks nothing new" default is stated per question, not enforced by code (NOT CHECKED).
- Exception: K1 (agreement), where a bare yes is the point (PT:114).

### A8. Do not ask the LLM what the text cannot show
- Evidence: K4 v1 asked who owns an account. The model could not know, said unclear, and the login was blocked (TQ:382, L1.12 in R:977). Fix: ownership comes from the database in code. The question only has the default "user's own unless the message says otherwise".
- Also: K13 v3 could not see a tool failure or the agent's earlier "policy does not allow it", so it judged the task type and said no (TQ:571-572, R:394-397, PT:473-476).
- Rule: if the answer lies outside the window, either add that message to the window as read-only context (K13 v5 added the agent's message, quote still from message A) or move the fact to code.
- GENERAL. CODE (ownership) + PROMPT.

### A9. Keep the question text free of facts that confuse the reading
- Evidence: K1 v3 showed the whole call ("unchanged passengers and details, card brand + last four + id"). The model read "a change" in "Yes, change Mei Lee to Mei Garcia" (14 hold-out rows, TQ:200-204). v4 passes one short line only: tool phrase + object id. "No other details (details are code)" (PT:295-296).
- Also: "exactly this action, with these details" contradicted the design of one go-ahead for a batch (TQ:208-211).
- GENERAL. PROMPT.

### A10. Let one confirmation cover a listed batch, and test it
- Evidence: one "yes" for several listed actions read as no: 21 hold-out rows (TQ:196-198). Lost retail/92 (TQ:196). K1 v4 text and made-up cases include it (PT:287-288, PT:311-312). Marked a lesson in R:971 (L1.6).
- This is a policy-design choice (Q7), so it is domain-dependent. TAU for the batch case, GENERAL for "state the batch rule in the question".
- PROMPT. Found on one lost test task (R:971 flags it as a task detail).

## B. What to ask, and what not to ask

### B1. If code can know it, do not ask
- Evidence: K2 (string match), K5 and K14 (database data), K11 (event log), K15 (airports + listing) all moved to code. 16 questions became 12 (R:451, R:938-951, TQ:6-16).
- Rule: strings, ids, amounts, kinds and statuses come from code. The LLM reads meaning only. Even inside a kept question, take the kind (delayed vs cancelled) and the amount from the database (K8, K12; TQ:479-481, TQ:534-536).
- GENERAL (L1.1). Sorting step was drafted by an LLM, no person checked (R:200-201, R:738). PROMPT + CODE.

### B2. Do not ask for a risk code already covers. Do not ask on every message
- Evidence: K5 was asked on every reply for a risk code already covered. 1,678 live asks, 11 yeses, all wrong, 1 task lost (TQ:401-418, TQ:81-82).
- v4 gates each question: asked only when code could not settle the rule, via a cheap word screen or a code precondition (R:301-303, TQ:109, PT:272-275). Screens only decide whether to ask, never the value (L2.7, TQ:127-128).
- Screen weakness: a spelling mistake or unusual word skips the question and may block a good write (R:238-242).
- GENERAL. CODE (lazy evaluation, screens).

### B3. Keep the number of asks per check small
- Evidence: live tiny calls per conversation 11.2 on B2, 28.0 on B3; K2 alone was 9.4 per B3 conversation (TQ:74-78). Many-step tasks multiply error: a task with n writes passes with (1-p)^n (L1.17, TQ:121-123).
- GENERAL. CODE (cache, lazy), plus a test design lesson.

## C. Answer format, quotes, re-asks

### C1. Answer yes / no / unclear, plus a short exact quote. Code checks the quote
- Evidence: answer JSON with "quote" copied character for character from the named message. A failed quote counts as unclear (TQ:46-58, R:311-312, PT:97).
- Quote clean-up: accents, curly quotes, markdown, spaces (TQ:55-56). Quote is split at punctuation, each piece must match (L1.8, R:972, PT:108-110). Quote may come from any message of B for K1 (PT:297). For context-only messages (K13 B) the quote comes from A (PT:473).
- Why: v3 K2 quote failures: 29 of 337 on dev, 18 of 381 on hold-out. Hand review: 14 of 25 "judge right" rows were failed quotes (TQ:272-273). Many-line checks should skip the quote and let code check values (TQ:101-102).
- GENERAL. CODE (quote check D12).

### C2. Unclear is not no. Ask once more with a second, plainer wording
- Evidence: v3 blocked on unclear at once; v3 went live at 3.9x the judge's blocks (R:453, R:456). Dev check unclear rate: 2.1% after fix round 1, 0.5% after fix round 2 (R:385-386). The re-ask effect is not isolated from the other fixes.
- v4: every question has a short second wording `<id>b`, used only after unclear, with the same input (PT:98-99, PT:274). The short wordings are plainer, with fewer clauses (R:899-911).
- GENERAL. CODE (D10).

### C3. Decide what unclear does by the cost of a wrong block
- Evidence (R:333-336, PT:98-101):
  - write: ask again, then block. A wrong block costs one turn.
  - reply (K12): ask again, then block. The agent rewrites one reply.
  - transfer or login (K4, K13, K16): ask again, then allow and log. A wrong block leaves the user with nothing. In v3, 45 of 90 K13 blocks came right after a K1/K2 block, and 10 of 11 lost conversations had a blocked transfer (TQ:563-565).
  - user-only facts that allow compensation (K8): false (PT:407).
- GENERAL (as a method). The mapping of question to class is policy-dependent. CODE.

### C4. A new allow needs two keys, and an unclear branch must not hide another branch
- Evidence: a yes alone never opens a write. The code part must hold too (R:338-341, L2.3/L2.4 in R:984). Dev check: 0 conflicts (R:387).
- GENERAL. CODE.

### C5. Always leave a way out
- Evidence: after 2 question blocks on the same write, a transfer is allowed. Without it one wrong answer loops until the step limit (R:353-356, R:455, PT:103-106).
- GENERAL. CODE. Not a wording rule, but the question writer must know that a question that can block may need an exit.

## D. Few-shot examples

### D1. v3 had no few-shot. v4 added 1 yes + 1 hard no only where the boundary is subtle
- Evidence: v3 "Few-shot: none" (TQ:50-51). v4 decision per question, with a written reason `few_shot_why` (OV:148-151, OV:287-290).
  - With few-shot: K1, K3, K6, K8, K12, K13, K17, K18 (PT:301-306, 335-338, 377-380, 408-411, 438-442, 478-481, 513-516, 531-534).
  - Without: K4 ("0 wrong in 302 live asks"), K7, K10, K16 (PT:360, 393, 423, 494).
- Cost: about +100 tokens on ~370, about +$0.00001 per call (TQ:80-82, OV:150-151).
- Effect: not measured by A/B. v3 to v4 changed many things at once.
- GENERAL (as a method). PROMPT.

### D2. Examples must be made up from the policy, never copied from a conversation
- Evidence: some few-shots were chosen to target v3 loss types (for example one-word "Yes." read alone). This was admitted as a small leak (PR:348, OV:287-292, R:411-412).
- A script checks that no made-up test case nearly copies a few-shot (text ratio below 0.9). An audit found 3 near copies and replaced them (OV:289-291, R:661).
- GENERAL.

### D3. The hard-no example should be the common confuser
- Evidence: K6 no = weather mentioned, other reason (PT:380). K8 no = "Can you check whether my flight tomorrow is on time?" (PT:411). K12 no = refund language (PT:441-442). K13 no = "escalate" wording on an in-scope task (PT:481). K3 no = "confirm you want to exchange both items" (PT:338).
- Reason given: the screen sends many near-misses, so one hard no shows the boundary (PT:377-378, 438-439).
- The yes example in K1 has no "yes" word ("That all sounds right, please take care of both") to teach "any words" (PT:304-306).
- GENERAL. PROMPT.

## E. Testing and measuring a question

### E1. Test every question on made-up cases before real data
- Evidence: 30 yes + 30 hard-no per question, written blind by a separate agent from the policy. Mark: at least 28 of 30 per side (R:759, PR:261-264, PT:309-316, R:1010, R:1016). First real run failed K3, K4, K13 (PR:361). After fix 1: K3 30/30 and 30/30, K4 29/30 and 30/30, K13 30/30 and 27/30 (PR:363). Cost: about $0.05 per 1,000 calls (TQ:118).
- Case design: every accepted form, every design decision, the window edge, the default case, typos ("dleayed", "cxld") (PT:309-316, PT:412-414, TQ:116-118, L1.15).
- GENERAL. CODE (v4_cases.py); wording of cases is by agents.

### E2. Test with real answers early, not fake ones
- Evidence: in v3 fake answers and the judge stand-in hid K2's strictness. Real answers came only after the full offline test. A serial K2 fix loop took 1 h 46 min (V3S:109).
- GENERAL (process). Not enforced by code.

### E3. Set a strictness mark before the data, and read disagreements by pattern
- Evidence: v3 had no strictness mark, went live at about 3.9x the old judge's blocks. K1 dev disagreements (22) were called "noise, no change" and hold-out showed 74 of 475 (15.6 %) (TQ:188-191, R:456, L1.16 R:981). v4 mark: at most 1.5x; it came in at 1.16x after round 2 (R:383-386).
- Other marks: unclear at most 2 %, 0 two-key conflicts, 0 state errors, 100 % of block messages fixable in one turn (PR:259-266).
- GENERAL. CODE (v4_dev_check).

### E4. Fix definitions only; aim fixes at kinds of mistakes
- Evidence: round 1 changed the texts of K3, K4, K13. The real regressions were a wiring bug (K3 got a new input and v3's helper crashed, 64 of the extra blocks, R:391-394) and K13 seeing too little (24 of 30 dev blocks, R:394-397, PT:473-476).
- Rule: a crash is a block. Add a test that each new input reaches the code path. Do not tune on task success (R:401-404).
- GENERAL.

### E5. Version every question and cache by hash
- Evidence: key = sha256 (question id, version, model, effort, clean input); save the conversation id (L1.18, L3.10; R:983, TQ:59-60, PT:127-128). The fix rounds re-asked only changed questions.
- GENERAL. CODE.

## F. Block messages written with the question

### F1. Say what is missing, its expected value and one fix
- Evidence: v3 messages told the agent what failed but not what to do, so agents repeated the same call (R:454). v4 format: policy line, missing detail with expected value, one step (R:347-351, PT:120-123, L1.9). Dev check: 37 of 37 messages fixable (R:389).
- Messages carry only code values, never LLM text (R:350-351).
- Example for a question block: K3: "Before this exchange, ask the user: 'Are these all the items you want to exchange in order #...?'" (TQ:356-357); K6: "Ask the user for the reason; do not suggest one" (TQ:436-437).
- GENERAL. CODE (D14).

## G. Smaller points worth keeping

- G1. Copy the policy's own words into the text, and do not add words it lacks. Example: K6 v4 keeps "health or weather", no "of whom" (TQ:700-701). Check the policy diff when it changes (TQ:694-713). GENERAL. PROMPT.
- G2. A refused-list in a question (K13) must come from the policy only. The hand-written list in v3 conflicted with one task (airline/36); do not tune it on tasks (TQ:576-580, TQ:566-567). GENERAL principle, TAU case.
- G3. Say if money or credit that comes with an action counts as separate. K13 v4 has a long clause: "Money back that comes with an action is part of that action" (PT:458-461). TAU-leaning.
- G4. Question only on the speaker it concerns: user messages for user intent (K6-K10, K16), agent messages for agent behaviour (K3, K12) (R:304-307, R:889). The agent must not lead: compensation facts read user words only (TQ:483). GENERAL.
- G5. Model and size: gpt-6-luna, low effort, about 354 input and 21 output tokens per call (TQ:44-48, TQ:71). Questions must stay short enough for a small model. GENERAL. NOT CHECKED beyond the v4 setup.
- G6. User prompt layout: "label:\n<<<text>>>" blocks, then "Question: ...", then "Answer yes, no or unclear. For yes, the quote is copied exactly from <message>" (TQ:52-54). GENERAL. CODE.
- G7. K17 shows a three-way answer (added / not_added / not_said). Use a typed answer when yes/no hides a third state (a one-word "Yes." depends on the agent's question; PT:502-507, R:891, TQ:205). GENERAL; found on a lost task (airline/0/t1).

## Top 10 rules for the v5 question writer

1. One question, one meaning, one short sentence; the other facts (ids, amounts, kinds, ownership) go to code.
2. Name the messages by role (A agent, B user) and state which messages are in scope.
3. Write the yes forms ("in any words") and the nearest wrong neighbour as a "no". Take the words from the policy sentence.
4. Define every open word once, with what counts and what does not.
5. State a default, usually no. "A message that asks for nothing new is no."
6. Ask only what the policy asks. Never add lines, forms or conditions the policy does not state.
7. Answer is yes / no / unclear plus an exact quote from the named message. Code checks the quote. Failed quote = unclear.
8. Write a second, shorter wording for the re-ask on unclear.
9. Give 1 yes + 1 hard-no example only where the boundary is subtle. Make them up from the policy. The no is the common confuser.
10. Test on made-up cases first: 30 yes + 30 hard no, pass at 28 of 30; measure blocks against a reference with a mark set before the data.

## Open doubts

1. Few-shot effect was never isolated. v3 had none, v4 added them along with many other changes (D1). Examples were also chosen to target v3 losses (PR:348).
2. The re-ask effect is not isolated. Unclear fell from 2.1 % to 0.5 % at the same time as a crash fix and a K13 change (R:385-386).
3. Short wording vs long definition. The docs praise short general questions (R:687-689), but K13 v4 is about 200 words with many clauses (PT:451-463), and it still failed 27/30 on hard-no cases (PR:363, PR:366). One shot at that size is not shown to work.
4. "Default no" lowers recall. K3 missed "only item" forms in v3 (TQ:343-348). Whether the default or the missing forms did it is not clear.
5. The window was fixed per question by hand. Now code picks it, so A2 and the K13 context rule (agent's message before) need a fresh check in v5.
6. Word screens: weakness is stated (R:238-242), blind tests found 0 misses (TQ:430-431) but on made-up cases only.
7. Most evidence comes from the same τ-bench tasks. R:998-1000 says "general" means fits any policy, not found on other data.
8. A one-word "Yes." only has meaning with the agent's question (K17 pair input, PT:502-507). It is unclear how to state this as a general rule for any domain.
9. No lesson on how many examples the model can take, or on text length, beyond cost. Not checked.
10. Which of these are enforced by code in v4 (for example "asks nothing new is no" in every user-reading question, the system-prompt default line) is NOT CHECKED. The code agent should confirm.
11. The file lessons_learned.md (31 lessons) and tiny_question_audit.md are not on disk. Counts here come from their copies in R and TQ.
