# How to write the tiny questions: lessons from the v4 code and data

Source: code and data only. A second agent covers the report and docs.
Short names (all under `/home/azureuser/code_projects/predicate_correctness/`):
- `Q` = data/questions/questions.json (line numbers are for this file)
- `QP` = tracker/questions/questions.py
- `TT` = tests/test_question_texts.py
- `CR` = output/eval_v4/cases_check_real.md (first real run, 720 made-up cases), `fix1/`, `fix2/` = the re-runs
- `PRE` = docs/planning/tracker_v4/preregistration_v4.md (rows 361-366 are the fix-round log; docs, cited only for the "why")

Git note: the v4 questions file has ONE commit (efa0f84, 2026-10-24, "Tracker v4: code, pre-registration..."). Later commits only move or rename it (b58821a, 5fd0876). The fix rounds were never committed on their own. The pre-fix texts survive in `output/eval_v4/backup_pre_fix2/questions_v4.json` (K13 v4), in the asks log `output/eval_v4/questions_answers_v4.jsonl` (K3 v3, K4 v4, K13 v4/v5 prompts) and in the v3 file (`git show f2a9b58^:predicate_correctness/data/questions/questions_v3.json`). The K3 v2 and K4 v3 texts are lost. Their changes below are inferred from the failures.

Tags: GENERAL = holds for any domain. TAU = specific to τ-bench (the lesson is kept, the example is τ-bench). ENFORCED = code or test fails if broken. CONVENTION = only followed by habit.

## 1. The shared template (what every v4 question has)

Fields in each entry of `Q`: `id`, `version`, `text_sha256`, `question`, `second` {id `<id>b`, version, question, hash}, `inputs`, `quote_from`, `facts`, `defaults`, `few_shot`, `few_shot_why`, `on_unclear` + `on_unclear_note`, `window`, `system_version`, `replaces`. Optional: `code_before`, `accepted_answers`, `answer_compare`, `kind_note`, `merges`, `asked_when`.

Rules for the file are in `QP:569` `check_doc` (ENFORCED):
- the hash of each text must match (a changed text needs a new version and hash);
- every question has a second wording with its own hash;
- at least 3 distinct answers, `unclear` among them;
- `{placeholders}` only from choice or text inputs;
- at most one choice input without `follows`;
- every few-shot quote must pass the quote check;
- model `gpt-6-luna`, effort `low`.

Prompt the small model sees (`QP:832` `render_question`), in this order:
1. Header `Question K13 (version 5).`
2. If any: `Made-up examples (not from this conversation):` then 2 examples, each as inputs plus `Answer: {json}`.
3. `The messages to judge:`, then each message input as `Label:` and `<<<` text `>>>`. Choice inputs are inlined in the question. Text inputs (action line, tool list) are shown as a block.
4. `Question: <text>` comes LAST.
5. `Answer yes, no or unclear. For yes, the quote is copied exactly from <message label>.`
6. `Also give "missing": ...` (system v2 only).

System prompt (`Q:859`, v2 at `Q:861`): one narrow yes/no question; use only the messages and facts given; JSON `{answer, quote}`; yes = clearly shown, quote = shortest exact words copied character for character from the named message; no / unclear = empty quote; "Do not explain"; v2 adds: "If the question names a default or defines a word, use it."

Typical question text, in this order (CONVENTION, seen in all 12):
1. One sentence: `Does message A <one thing>?`
2. Definitions of loaded words (K4 "another person", K6 "health reason", K8 "complaint").
3. Yes examples, or "any reason counts".
4. The "No:" boundary: the look-alikes that must be no.
5. The default for a message that does nothing relevant: "A message that asks for nothing new is no."

Length: simple questions 156-460 chars (K16, K18, K10, K8, K7, K6). The hard ones are 800-1440 (K1 818, K3 817, K4 968, K13 1441). Second wordings are 52-398 chars, a short paraphrase.

## 2. Lessons

### A. Wording

**A1. Ask one narrow thing about named messages.** One question, one meaning, "message A" / "messages B", each labeled with its sender ("Message A, from the user"). GENERAL. CONVENTION (the system prompt says "one narrow yes/no question"). Evidence: system text `Q:859`; labels in every `inputs` block. The labels also fix the quote source (`QP:858-866`).

**A2. Keep the question about meaning only; move details to code.** K1 v1 asked "agree to exactly this action, with these details". K1 v4 asks only "go ahead with this action ({action})", and the action is one short line (tool phrase + object id). Details are checked by code lines. GENERAL. CONVENTION + code (`QP:1303` `action_line`, docstring "No other details (they are code)"). Evidence: K1 question `Q:98`, inputs `Q:74-95`, v3 file K1. Six v3 questions (K2, K5, K9, K11, K14, K15) were dropped or merged because code or the DB decides them (`TT` `test_removed`, ENFORCED).

**A3. Merge questions with the same meaning; get the variant from data.** K8 + K9 became one "complaint about a flight problem (delayed or cancelled)". The kind (delayed or cancelled) comes from the DB, not the answer (`Q:812` kind_note, `Q:813` merges). GENERAL. CONVENTION.

**A4. Define every loaded word inside the question, with the plain boundary.** K4: "Another person means another customer or account holder...". K6: health = illness, injury, other medical problem of the user or a person on the trip; weather = storm, snow, hurricane. K8: "A complaint is the user saying the flight was delayed or cancelled and that this is a problem for them." The system line "If the question names a default or defines a word, use it" exists to make the model obey these. GENERAL. ENFORCED in part: `TT:258` `test_defaults_are_in_the_text` (every `defaults` item must appear verbatim in the text) and `TT:275` (system line).

**A5. Say that "mentioned" is not "used as the reason".** Hard-no traps that failed in the first run: health mentioned with another reason (K6, 1 miss), a question about insurance rules ("if I cancel because of a hurricane, would I...") (K6, 1 miss), a policy question about cancelling (K16 default). Fix: "A message that only mentions health or weather without making it the reason for cancelling is no" (K6 question `Q:704`) and "A question about the cancellation rules without asking to cancel is no" (K16 question `Q:337`). GENERAL (topic word vs real intent). Evidence: `CR` K6 rows; cases `output/eval_v4/cases/K6.jsonl` kinds `health_mentioned_other_reason`, `insurance_rules_question`.

**A6. List the look-alikes that must be "no", by kind.** Every hard question has a "No:" list or default sentences: K1 (question, maybe, "wait", change of a detail, different option, taken back, only thanks or an id), K3 (confirm the change itself, "right item?", options, "anything else I can help with?"), K10 and K12 (refund, price difference, fees, "not eligible"). GENERAL. CONVENTION. The hard-no case kinds in `output/eval_v4/cases/*.jsonl` mirror these lists, so the lists came from the traps.

**A7. Name the yes forms, including the indirect ones.** First-run yes-side misses were all indirect: "It's not under my email, it's under my sister-in-law's" (K4, 3 misses), "I hit the buy button twice" (K18 paraphrase), "let me know if there's anything else to add" as a statement (K3), "what will you give me for this" (K10, 2 unclear), complaint plus compensation request (K8). Fixes in the text: "in any words" (K1), "also when it is said as a statement" (K3), "The same meaning in other words counts" (K18), "A message that only says the account ... belongs to another person or is under their name ... is yes, even if it asks for nothing else" (K4). GENERAL. Evidence: `CR` "Wrong cases by kind"; K1 `Q:98`, K3 `Q:594`, K18 `Q:504`, K4 `Q:642`.

**A8. Resolve the clash between two defaults inside the text.** Likely cause of the K4 first-run misses (inferred, the pre-fix text is lost): the default "asks for nothing new is no" clashes with "belongs to another person is yes", since a message that only names the owner asks for nothing new. v4 K4 states the winner: such a message "is yes, even if it asks for nothing else". GENERAL. Evidence: K4 question `Q:642` and `CR` K4 `indirect_under_name`; fix1 raised K4 to 29/30 yes-side. CONVENTION.

**A9. Say whose it is by who holds it, not by who benefits.** K4: "an order in the user's own account is the user's own, also when it was bought for someone else, is a gift, or is used by someone else". This removed the false yes on a gift. GENERAL (ownership vs beneficiary). The first-run K4 miss `gift_bought_for_someone`; K4 hard-no passed 30/30 after fix1. TAU in the wording, GENERAL as a pattern.

**A10. Judge only what the message itself says; do not guess facts.** K4 and K13: "Judge only what message A itself asks for ... do not guess facts they do not give (such as an order's status)". Ids, names, zip codes in the message count as the user's own unless the message says otherwise. GENERAL. Evidence: K13 `Q:290`, K4 `Q:642`; v3 file notes (`_about`: K4, K5, K13 version 2 "judge only what the message itself says"). CONVENTION.

**A11. A long pile of exceptions does not fix a hard boundary.** K13 grew from 4 sentences (v2, v3 file) to 1441 chars (v5). After two fix rounds the hard-no side was still 27/30, all misses in the lenient direction (a transfer allowed that should be blocked): `escalate_wording_in_scope`, `human_plus_in_scope`, `asks_nothing_new`. Also, K13 has the most unclear answers (first run 1 of 60 hard-no, fix1 2, fix2 2; dev check 3 of 164 asks). The user accepted the failure. GENERAL: when the model must apply many rules at low effort, accuracy and the unclear rate get worse. Better to split the question or move rules to code. Evidence: `CR`, `fix1/cases_check_real.md`, `fix2/cases_check_real.md`, `PRE:363,366`.

**A12. A word list of "magic words" can mislead the model; say the words do not matter.** K13: "Words such as 'escalate', 'supervisor', 'complaint' do not change the answer: judge only the task." Still the single most common miss (3 of 8 `escalate_wording_in_scope` wrong in run 1). GENERAL (surface cue vs task). Evidence: K13 few_shot_why `Q:265`, question `Q:290`.

**A13. Give previous-turn context only when a yes depends on it, and say how.** K13 round 2 added message B (the agent's message just before A): if B says the policy does not let the agent do it and A still insists, the answer is yes. This cut dead-end blocks (dev check D1 from 3.75x to 1.16x). The exception explicitly excludes the refused list. Second wording K13b got the same context. GENERAL (context message with a stated role). TAU in content. Evidence: K13 `Q:290`, `Q:295-303`, `backup_pre_fix2/questions_v4.json` (K13 v4 text without B), `PRE:365-366`.

**A14. Enumerated values need a plain gloss.** K18 gives `reason` (two enum strings from the tool) and `gloss` ("the user does not need or want the item any more" / "the order was placed by accident or is not what the user meant to order"), tied by `follows`. K3 has `verb` follow `items_action` so the question reads right. GENERAL. ENFORCED structure (`QP:664` follows rule in `check_doc`), CONVENTION for the gloss.

**A15. Domain facts the model needs go in a text input, not in the question.** K13 gets "What the agent's tools can do" from `domain_texts`, with the refused-by-policy requests listed and tagged with rule ids ("removing checked bags (S29)"). The retail text says "but nothing else" for pending-order modifications. TAU (content), GENERAL (pattern: a capability list as an input). ENFORCED: `TT` `TestDomainTexts` (every tool described, refused list matches rules S29-S32, "but nothing else").

### B. Strictness, defaults, unclear

**B1. Pick on_unclear by what a wrong block costs.** `block` (answer false, the guard blocks, counted) for questions that gate a write or a reply: K1, K3, K6, K7, K8, K10, K12, K17, K18. `allow` (+ log) for questions that gate a transfer or login: K4, K13, K16. A blocked transfer or login is a dead end for the user. GENERAL (decide by the cost of the wrong side). ENFORCED: `TT:284` `test_on_unclear` pins the allow set {K4, K13, K16}; `QP:1454` `_still_unclear` raises if the expression does not match the file. Note: K12 is "block" but its note says the agent "rewrites one reply", so a block is cheap there (`Q:203`).

**B2. Unclear gets exactly one re-ask, then the policy applies.** Wording 1; on `unclear`, `quote_failed` or `bad_output`, ask the second wording on the same input once; its answer is final (`QP:1429` `_ask_with_reask`). ENFORCED. Real use is small: 3 re-asks and 4 of 783 calls unclear (0.5%) in the dev check. Whether re-asking helps is not shown (see doubts).

**B3. Defaults for silence are written into the text.** D13 default "A message that asks for nothing new is no" is in K4, K6, K8, K10, K13, K16. ENFORCED: `TT:269` `test_d13_nothing_new_default`. K7, K17, K18 state their own no (K7: "Only saying 'cancel it', or only giving an id, a date, or a yes, is no"). K1 does the reverse: "No default to yes on silence." GENERAL.

**B4. Be strict on the side the guard cannot undo.** K1 is strict: "A message B that neither agrees nor asks for a change (only thanks, or only an id) does not count as a go-ahead." K3 and K18 block on unclear. The cost is paid by the exit valve and the re-ask, not by lenient wording. GENERAL. CONVENTION.

**B5. Do not let a keyword screen decide the answer.** The screen only picks which messages are asked (K6, K10, K17). K18 runs only "when the exact phrase is not in T (a word list may not decide a value)" (`Q:434`). Code also answers some cases first: K1 has strict-no, clash and fast path before the call (`Q:27`); K16 has a code path for an earlier cancel call (`Q:312`). GENERAL. CONVENTION in the facts file; not tested in the question tests.

**B6. A 3-way answer is allowed when code compares it.** K17 answers `added | not_added | not_said | unclear`. Code compares to the call's value (`Q:360 answer_compare`). Quote needed for added and not_added; a no-like answer may have an empty quote. GENERAL. ENFORCED: `QP:514 answers_of`, `quote_needed_of`, `TT:251` pins K17's answers.

### C. Quotes

**C1. Yes needs a real quote; otherwise it counts as unclear.** The quote is split at any punctuation, each piece (>= 2 chars) is normalized, and all pieces must be in the SAME named message. Pieces check, not a full-string check, so "..." and quote marks are tolerated. A failed quote becomes `quote_failed` and goes to the re-ask. GENERAL. ENFORCED: `QP:877-899` `quote_pieces`, `quote_in`; `QP:914` `answer_status`; `TT:344`.

**C2. The quote is "the shortest exact words" that show it; a no has an empty quote.** Few-shot yes quotes are a clause ("my son came down with pneumonia and can't fly"), or the whole short message (K13), or a piece of the agent's text ("no travel insurance", K17). GENERAL. System prompt; few-shot quotes ENFORCED by `check_doc` (`QP:690`).

**C3. Name where the quote comes from.** `quote_from` lists message inputs (K1: only `replies`, any one of them; K17: agent or user message). The prompt line says "copied exactly from Message A". GENERAL. ENFORCED (`check_doc`: `quote_from` must name message inputs).

**C4. The "missing" field is dead weight.** System v2 asks for `missing` (a few words on what is missing, for a no). Block messages never read it (`tracker/guard/block_message.py:440`: "an LLM's free 'missing' text is never read"). Facts reference only. Not a lesson to copy.

### D. Second wording ("re-ask")

**D1. The second wording is a shorter, plainer paraphrase, not a copy.** K1b 362 chars vs 818; K4b 186 vs 968; K13b 398 vs 1441; K10b "Does the user in message A ask to be given something to make up for a problem?" It keeps the question's meaning and drops most defaults. GENERAL. ENFORCED in part: `TT:218` (id `<id>b`, own hash, placeholders subset, text differs from the first), `QP:569` checks.

**D2. Keep the one default that prevents a false yes.** K4b: "If message A does not say the details belong to someone else, answer no." K6b: "Answer yes only if that is given as the reason." K12b: "A refund of what the user paid is no." K3b: "A request to confirm the action, or a question about options, is no." GENERAL. CONVENTION.

**D3. When the first wording gets a new context input, update the second too.** K13b version 2 got message B and the same exception (`Q:295`). GENERAL. CONVENTION.

### E. Few-shot examples

**E1. Use two examples: one yes, one hard no. Or none.** 8 of 12 questions have exactly 1 yes + 1 no (K1, K3, K6, K8, K12, K13, K17, K18); K4, K7, K10, K16 have none. Each has `few_shot_why`. GENERAL. ENFORCED: `TT:315` (2 or 0, as the table says).

**E2. Add examples only where a real failure showed up; none where the question was already right.** None: K4 "0 wrong answers in 302 live asks", K7 "any reason counts; 0 disagreements", K10 "2 live asks, 2 right", K16 "a plain meaning". With: K1 "batch go-ahead without 'yes' and a clear go-ahead in other words", K3 "the 'only item' forms and one wrong yes on 'confirm you want to exchange both'", K13 "wrong yeses were in-scope requests worded as 'escalate'". GENERAL. CONVENTION (the reason is stored in `few_shot_why`, `Q:73`, `Q:131`, `Q:265`, `Q:325`, `Q:556`, `Q:630`, `Q:737`).

**E3. The "no" example is the most common trap, not an easy no.** K8: a status question. K12: refund wording. K13: "please escalate ... I just need the shipping address changed". K18: "delivery is taking too long" (an allowed reason vs another). K6: "weather is lovely ... I have to cancel because my job changed". GENERAL. Evidence: `few_shot_why` of each.

**E4. Examples are made up, labeled "not from this conversation", with no real ids.** ENFORCED: `TT:371` `test_no_real_v1_id` (no id from the data, and no digit run of 4+ at all). Examples show message and choice inputs only; text inputs (K13 tool list, K1 action) are left out (`QP:797 _input_lines`, `example=True`). Note that K13's examples therefore show a request without its tool list.

### F. Answer schema, model

**F1. One schema for all: `{answer: yes|no|unclear, quote}` (v1) + `missing` (v2).** `Q:35-60` and `Q:880-930`; K17 swaps in other answer words. ENFORCED by schema (`strict: true`, `QP:1040`). `parse_answer` rejects any other text as `bad_output`.

**F2. The model is small and cheap: gpt-6-luna, effort low.** ENFORCED (`check_doc`). Price 0.1 / 0.5 USD per M tokens. The whole 720-case run (733 calls) cost $0.054. Implication: the question must work with no multi-step reasoning. GENERAL.

**F3. Answers are cached per (question id, version, model, effort, normalized input) and asked once.** A text change needs a new version, or the old answer is reused. ENFORCED (`QP:239 cache_key`, hash checks). GENERAL.

### G. Windows and scope (short)

**G1. The question sees one or two messages, picked by code, newest first, first yes wins.** K7, K8, K13, K16: "all user messages, newest first, first yes". K4: one user message. K12: the pending reply only. K1: A = listing, B = all replies after it. K18: at most 4 messages. GENERAL (now replaced by the general window rule). CONVENTION (the `window` string is checked against the table in ``test_window_exact``, not by behavior).

**G2. Each question has one scope: user message, or agent message, never mixed.** K3, K12: agent text. K4, K6, K7, K8, K10, K13, K16: user text. K1, K17: a pair. K18: "from the agent or the user". GENERAL. ENFORCED by `who` and quote sources.

**G3. No question knows the world.** The model sees only the messages, the one action line, the gloss or the tool list. Facts like order status are not given; "do not guess" (A10). GENERAL.

## 3. What failed in the case checks (where the traps are)

First real run on 720 made-up cases (30 yes + 30 hard-no per question, mark 28/30 per side):
- K3 24/30 hard-no: 5 `different_order_window_edge` + 1 `right_item_question`; yes side 29/30 (`statement_plus_question`).
- K4 27/30 yes: 3 `indirect_under_name`; hard-no 29/30 (`gift_bought_for_someone`).
- K13 26/30 hard-no: 3 `escalate_wording_in_scope`, 1 `refused_list`.
- K1 28/30 hard-no (`question_price_refund`, `changed_detail`), K6 28/30 (the two mention traps), K10 28/30 yes (2 unclear on "what will you give me for this"), K8 29/30, K18 29/30, K3/K4 as above. K7, K12, K17 passed 60/60 (K17 even with `window_edge_other_booking`), K16 ended 60/60 after one re-ask (29/30 yes on the first wording).
- After fix 1: K3 30/30 both sides, K4 29/30 and 30/30, K13 30/30 and 27/30. After fix 2: K13 still 27/30. All 12 passed everything else; the freeze list says "all dev checks pass" (`output/eval_v4/freeze_list.txt`, first line) with K13 an accepted exception.

Which questions never failed: the ones with the shortest text and an obvious yes (K7, K12, K16, K17; K16 needed one re-ask). Failures sit where the question has a hard boundary or an unusual role: shared words with a different intent (K6, K13), implicit asks (K4, K10, K18), and window or context edges (K3, K13).

## 4. Top 10 rules for the v5 writer

1. Ask one narrow thing about named, labeled messages; put checkable details (ids, amounts, lists) in code, not in the question.
2. Define each loaded word in the question (who counts, what counts), and say the model must use the definition.
3. Write the "No:" list from the traps: question vs action, mention vs reason, topic vs intent, one thing vs completeness, beneficiary vs owner.
4. Write the yes forms in their indirect shape too: "in any words", "also as a statement", "same meaning in other words".
5. If two defaults can clash, state which one wins in the text.
6. Say what a message that does nothing relevant is (usually no). For agreement questions say silence is not yes.
7. Keep it short. Past ~800 chars accuracy and the unclear rate drop; split a rule pile or move part of it to code.
8. Choose `on_unclear` by the cost of a wrong block: block for writes and replies, allow for transfers and logins. Write one re-ask wording, shorter, that keeps the one default that stops a false yes.
9. Give a yes quote that is the shortest exact words from the named message; a no has an empty quote; a quote that is not in the message counts as unclear.
10. Add one yes and one hard no example only where a real failure exists, made up, with no real ids. Otherwise none.

## 5. Open doubts

- Re-asks rarely change anything: over the 3 real case runs 7 answers changed from first to final (all from unclear). 5 ended right, 2 ended wrong (K13 unclear -> yes, in fix1 and fix2). No test shows the second wording beats the first.
- Few-shot value was never tested. No run compares with and without examples, so E1-E2 rest on intent.
- `missing` field (F1, C4) costs tokens and is never read.
- K13 stayed below the mark after two rounds. The v4 data does not say whether splitting it into smaller questions would pass.
- The cases were written by blind writers from the policy (`cases_spec.md`), then the texts were fixed on the failing kinds. K3, K4, K13 are tuned to those kinds, so an overfit to the case set is possible. The 200 dev conversations are marked in-sample.
- The pre-fix1 texts (K3 v2, K4 v3) are lost; the exact wording change in fix round 1 is inferred.
- Text and table are tied: `TT` parses `docs/planning/tracker_v4/predicate_table.md`, so a text typed in the file must match the doc. A v5 writer has no such table unless it builds one.
- TAU-specific content in the questions: tool list and refused list (K13), once-only warning (K3), insurance and certificate wording (K12, K17), "ordered by mistake / no longer needed" (K18). The patterns (A4-A10, B1-B5, D, E) are general.
- Nothing in v4 asks about timing ("before the call") or negation across turns beyond K1's "taken back in a later message". Not covered.
