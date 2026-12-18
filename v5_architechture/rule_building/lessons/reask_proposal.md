# Re-ask vs window retry: proposal (for user approval)

R = v4's re-ask (second wording, on an unresolved answer).
W = v5's window retry (wider window, on "no").

## 1. Decision

Merge them into ONE retry per question: at most 2 calls.
The first answer picks what changes in the second call.

## 2. Runtime flow

"Unresolved" means unclear, a failed quote check, or bad output. Same as v4.
"Wide window" means the window that starts at the EARLIEST id mention in the cap.
It exists only if there is an earlier mention than the one used in call 1.

1. Code picks the window (latest id mention with a user reply after it, padded one back).
2. Call 1: first wording, that window.
3. Yes with a good quote: pass. Stop.
4. "No", and no wide window exists: block. Stop.
5. "No", and a wide window exists: call 2 = FIRST wording, wide window.
6. Unresolved: call 2 = SECOND wording. Use the wide window if it exists, else the same window.
7. The answer of call 2 wins. No vote. No third call.
8. Call 2 yes with a good quote: pass. Call 2 "no": block.
9. Call 2 unresolved: `on_unclear` decides (block, or allow and log).

Max calls per question: 2. "Keep both" would be up to 4.
Typical cost: 1 call. v4 re-asked on 1.2 % of calls. The W rate is not known yet.
Cache: the key holds the wording id and the window start, so a retry is paid once.
Log on every retry: trigger (no / unclear / quote_failed / bad_output), what changed
(wording, window, or both), both answers.

## 3. What Stage 1 must write

Nothing new. The template already has these parts (question_style.md, part 2 and 3):
- `second`: one or two sentences. Shorter and plainer than the question.
  It keeps the one "no" that stops the most likely false yes.
- `on_unclear`: block (default) or allow.
Stage 1 writes nothing for W. W is code only.
Add one validator check: `second` is present and shorter than `question`.

## 4. Reasons

- They fix different things. R fixes a wording that is too long or hard, and a bad quote.
  W fixes a window cut too short. Neither covers the other, so dropping one leaves a hole.
- They fire on different answers ("no" vs unresolved). So they never need to run together.
  One retry slot is enough. This halves the worst case (2 calls, not 4).
- v5 questions get one shot and no fix rounds. Wording flaws are likely more common than
  in v4. v3 had no re-ask, and unclear made 60 block causes. Dropping R repeats v3.
- R is cheap. v4: 1.7 % of dollars, and 6 of 12 re-asks got a clear answer.
  The evidence is thin (11 of 12 on one question, correctness unknown).
  So it is not proof that R helps. It is proof that R costs little.
- Stage 1 cost is small. The second wording is a short paraphrase, not a new question.
- The v4 comparison stays clean. Triggers, "second answer wins" and `on_unclear` are the
  same as v4. The only v5 change is the window. With no earlier mention, step 6 is exactly v4.
- Nothing here depends on the domain. Triggers are answer states and id mentions.

## 5. Risks and what to measure

Risks:
- Step 6 can change two things at once (wording and window). Then we cannot tell which
  one helped. The log field "what changed" lets us split it later.
- The second wording is never tested. A looser paraphrase can turn unclear into a wrong yes.
  The quote check still applies, but it does not catch a wrong reading.
- The wide window can hold an older go-ahead for a different action. That gives a false yes.
  This risk is already in W as the user approved it.
- A "no" followed by an unresolved call 2 falls to `on_unclear`. For "allow" questions this
  turns a "no" into an allow. Likely rare. If it shows up, make this case block.
- Two calls may not be enough when both the window and the wording are bad. Then it blocks,
  and the agent asks again. That is the safe side.

Measure later:
- Retry rate, split by trigger and by question. Check if it is spread or on one question.
- Flip rate per branch (no -> yes, unresolved -> yes / no).
- Correctness of flips against labels. This was missing in v4.
- Share of unresolved from the quote check vs from the model. Also missing in v4.
- How often a wide window exists (the W rate). Check on more than one domain.
- Ablation on the same saved chats: no retry, R only, W only, merged. Blocks, wrong blocks, calls.
- Drop R if its flips are wrong as often as right. Drop W if it almost never fires.
