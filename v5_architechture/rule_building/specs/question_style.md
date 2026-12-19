# How to write a non-code question

You add a non-code item when a fact needs meaning, not data. The item is a yes/no question. A small, cheap LLM (the judge) answers it. The judge sees a span of chat that code picks, the key arguments of the pending call, and your question. The span starts a little before the last message that names the id of the thing being changed (at most the last 8 messages after the previous change to it). If nothing names it, the span is the last agent message and the last 2 user turns. If the call names no record (no argument refers to one), no id can anchor the span, so it holds the recent user and agent messages, up to a size cap. For a question whose quote comes from the agent, code also adds the agent messages after the previous change, up to the cap. A second try may use a wider span, from the first message that names it. It answers yes, no or unclear, plus a short exact quote. Code checks the quote. You get one shot: nobody tests or fixes your question before it is used.

Pointers in brackets name the v4 lesson file: "docs" = q_lessons_docs.md, "code" = q_lessons_code.md. They are for readers of this file. The Stage 1 prompt pastes the text without them.

## 1. Rules, most important first

1. **If code can know it, do not ask.** Ids, amounts, dates, statuses, kinds and ownership come from O. Put them in `skip` or in the rule, not in the question. A time window (within N hours of a stored time) is code too: `hours_since(x) <= N`.
   Why: six old questions were string or database checks; all were moved to code or merged [docs B1, code A2].
2. **Ask one thing, in one sentence, about one speaker.** Start with "Does the user ...?" or "Does the agent ...?". Never mix two facts in one question.
   Why: one question that checked all details at once caused 11-12 of 17 long-task losses [docs A1, code A1, code G2].
3. **Ask only what the policy sentence asks.** Copy its words. Add no extra condition, detail or form.
   Why: a question that asked for details the policy never named was too strict in 24 of 45 sampled cases [docs A3, docs G1].
4. **Never require one exact form.** Say "in any words". Name the indirect forms too: as a statement, as a restated instruction, as a hint.
   Why: a required form that users never write matched 0 of 742 times; all first-run yes-side misses were indirect forms [docs A4, docs A6, code A7].
5. **Write a "No:" list of the look-alikes.** Name the nearest wrong neighbours: a question vs an action, a mention vs a reason, a topic word vs a real intent, a confirm vs a check, who benefits vs who holds it.
   Why: most hard-no misses in the first test run were one of these neighbours [docs A5, code A5, code A6, code A9].
6. **Define every open word inside the question.** Say what counts and what does not. The judge will use your definition.
   Why: an undefined "another person" gave 11 live yeses, all wrong (it matched poets and the user's own name) [docs A7, code A4].
7. **State the default.** Say what a chat with nothing relevant is. Usually: "If no message does this, answer no." For agreement, say "silence is not agreement".
   Why: half of the old questions carry "a message that asks for nothing new is no", and a test pins it [docs A7, code B3].
8. **If two parts of the text can clash, say which wins.** For example: "A message that only says X is yes, even if it asks for nothing else."
   Why: a clash between a default and a yes form likely caused 3 yes-side misses [code A8].
9. **Point at the arguments that matter.** Code shows the judge only the arguments you list in `key_args`, as the action name plus those arguments. It does not show the others. List the one or two the question is about, and do not copy their values into the question. For an action whose only arguments are free text, list that argument in `key_args`, so the judge sees what the agent wrote. The quote must still come from the chat.
   Why: showing a whole call made the judge read a detail as a change in 14 cases [docs A9].
10. **Do not ask what the chat cannot show.** The judge sees only the chat span and the key arguments. If the answer needs a fact from outside, get it from O, or drop the question.
    Why: a question about who owns an account got "unclear" and blocked a login [docs A8, code A10, code G3].
    Scope: for a question about whether a request is outside what the agent can do, a request that no tool of O can carry out is outside scope, even when the agent words its refusal as a rule. A request a tool can carry out but the policy forbids is inside scope. Name the tools; do not paraphrase them.
11. **Say "judge only what is written; do not guess".** Facts the message does not give are not there.
    Why: the judge sees no data, so a guess is not grounded; the old questions about ownership and scope carry this line [code A10].
12. **Handle the time order.** The span can hold several turns. Say that a later message that takes it back counts as no. Say when one yes covers a listed batch.
    Why: one "yes" for several listed actions read as no in 21 cases [docs A10, plan window step 7].
13. **Say that surface words do not decide.** If a common word suggests yes but is not the point, say the word does not change the answer.
    Why: alarm words on a normal request were the most common miss of the hardest question [code A12].
14. **Keep it short.** Aim for under about 600 characters. If you need more, split into two items or move a part into code.
    Why: the longest question (about 1,400 characters) stayed below the pass mark after two fix rounds. This is one question, so treat it as a hint [code A11].
15. **For approval or consent, ask about THIS change.** Ask whether the user approved the change shown in the call (its action and key arguments), not "a change" or "the changes". An approval of a different change does not count.
    Why: a general "did the user approve changes" question let an earlier approval of another change pass [council agreed3 D].

## 2. The template

Each question has these parts, in this order:
1. **The question:** one sentence, "Does the <speaker> ...?", naming the arguments that matter.
2. **Definitions:** each open word, with what counts and what does not.
3. **Yes forms:** "in any words", plus the indirect forms.
4. **"No:" list:** the look-alikes from rule 5.
5. **Default:** what a chat with nothing relevant gets.
6. **Second wording:** a shorter, plainer paraphrase, asked once if the first answer is unclear. Keep the one "no" that stops the most likely false yes.

Then set `skip`, `skip_value` and `on_unclear` on the item.

Worked example (made-up clinic domain). Policy sentence S12: "Before moving an appointment, staff must get the patient's explicit agreement to the new time." Pending call: `move_appointment(appointment_id="APT-48213", new_slot="2027-03-04 10:30", reason="clinic_change")`.

```
name: patient_agreed_new_time
sentences: [S12]
question: |
  Does the patient agree to move the appointment to the new time in the call (new_slot)?
  The other arguments do not matter for this question.
  Agree means a clear go-ahead in any words: yes, ok, that works, book it,
  or the patient restating the move as an instruction.
  One go-ahead for a listed set of changes covers each change in the set.
  No: only asking about the time ("is 10:30 free?"); maybe or "let me check";
  asking for or agreeing to a different time than new_slot; only thanks or only an id;
  a go-ahead that a later patient message takes back.
  Judge only what is written. If no patient message gives a go-ahead, answer no.
  Silence is not agreement.
second: |
  Does the patient clearly say yes to moving to the new time in the call, and not take it back?
  A question about the time, or a different time, is no.
skip: null
on_unclear: block
```

## 3. Choosing on_unclear

Decide by the cost of a wrong block.
- **block** (default): the item gates a write or a reply. A wrong block costs one turn: the agent asks again.
- **allow**: a block would leave the user with no way forward. Examples: handing the user to a person, letting the user in, ending a dead end. Code logs each allow.
Why: in the old system, half of the blocked hand-offs came right after another wrong block, and 10 of 11 lost chats had a blocked hand-off [docs C3, code B1].

Be strict in the text on the side the guard cannot undo. Do not make the text lenient to avoid blocks. The re-ask and the exit path pay for strictness [code B4].

## 4. Few-shot examples: write none

Put no examples in the question. Put each trap in the "No:" list instead.
Why:
- The old system added 1 yes + 1 hard no only after a real failure showed where the boundary was. You have no failures to look at, so an example would repeat your guess in a longer form [code E2].
- The effect of examples was never measured. Four of twelve old questions had none and passed their tests (one after a fix round) [docs D1, code E1].
- Examples add about 100 tokens to every call, and length hurts a small judge (rule 14).
Examples can be added later, in a fix round, once real failures are known.

---

## For builders (not in the prompt)

Things v4 enforced in code. P6 (draft format) and P8 (Stage 2 compiler) must keep them. O_format.md `non_code` has only `question`, `skip`, `skip_value`, `on_unclear` today.

P6, draft format:
- Add a field for the second wording. Required, non-empty, different from the first, with its own hash [code D1].
- Add a field for the speaker the quote must come from (user, agent, or both). v4 called this `quote_from` [code C3].
- No few-shot field for Stage 1 (section 4). If one is added later: exactly 0 or 2 (1 yes + 1 no), made up, no real ids, no 4+ digit runs [code E1, E4].
- Keep items boolean. v4's three-way answer (one question) needs code to compare values. Not in v5 for now [code B6].

P8, compiler and question backend:
- Answer schema `{answer: yes|no|unclear, quote}`, strict. Any other output = `bad_output` [code F1]. Drop v4's `missing` field: it was never read [code C4].
- Quote check: split at punctuation, normalize each piece, every piece must be in ONE message of the named speaker. Never from the attached arguments. Failed quote = unclear [code C1].
- Re-ask: on unclear, failed quote or bad output, ask the second wording once on the same input. Its answer is final [code B2].
- Then apply `on_unclear`. Log every allow [code B1].
- Hash each text. A changed text gets a new version. Cache key = (item, version, model, effort, normalized input) [code F3, docs E5].
- Add the system line "If the question names a default or defines a word, use it." [code A4].
- Render: inputs first, question last, then "Answer yes, no or unclear. For yes, the quote is copied exactly from <speaker>." [code, render order].
- Attach the action name and the `key_args` values as a labeled block, outside the chat span, so they cannot be quoted.
- Two-key rule: a yes never opens a write alone; the code part must hold too [docs C4].
- Exit path: after 2 question blocks on the same write, allow a hand-off [docs C5].
- Lint (warning only): no K-ids or τ-bench words; length over about 600 characters; a "No:" list and a default are present.
- OPEN: how the second-wording re-ask (on unclear) and the window retry from the earliest mention (on no, agreed2) combine. Neither file says. Suggest: re-ask first, then the window retry on a final no. Decide and log in decisions.md.

## Open doubts

1. v4 found that showing the whole call caused misreads [docs A9]. Since F3a the judge sees only the action name plus the `key_args` the question lists (not the full call). This is a guess at a fix. Not tested.
2. No rule here was A/B tested. The effects of few-shots, the re-ask and the defaults were never isolated [docs D1, code doubts].
3. v4 questions were fixed after 30+30 made-up case tests. v5 questions are one shot with no test. Whether one shot reaches v4 quality is not known.
4. v4 windows were fixed per question by hand, with role labels ("message A"). v5 uses one code-picked span of mixed speakers. Rules 2 and 12 need a fresh check on that span [docs open 5].
5. Nearly all evidence comes from τ-bench airline and retail. "General" here means "not tied to those domains", not "shown on other data" [docs open 7].
