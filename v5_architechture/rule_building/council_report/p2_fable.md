# Phase 2: Fable

## Q23
Decision: A, unchanged. I take Opus's framing: a second rule on the same call, not a second story.
- Show no answer. A fake backend gave it. This replaces my "label the answer as illustrative".
- Check that question K2 was asked at check 11 and that its window holds the user's yes. If not, label the window hand-built.
- To Sonnet (full version only): the short version says the LLM is used in three places. One of them needs a case there too. Cost is small: the question item goes in the stage-1 box next to the code item, plus two sentences at run time. If the short version passes 6 pages, I yield to Sonnet.

## Q24
Decision: A, unchanged. All three agree.
- Keep the cabin-change request visible (Opus). Remove "under-charge" from outline 6.2 and from the example text.

## Q25
Decision: A, unchanged. All three agree.
- Take Opus's wording: "a gate fails if any v4 result changes". Say what each check does, never that it passes.

## Q13
(a) Any dropped rule fails the run. Unchanged.
- To Sonnet's "fail only when the action has no rule left": an action with one rule left is not checked for the lost rule. The bag-update action has a confirmation rule and a fee rule. Drop the fee rule and the action still has a rule, but any fee passes.
- To Sonnet's "brittle with a real model": the failed run still writes all its files. The cost is one person reading a list. The drop rate with a real model is not known, so a share limit today would be a guess.
- I withdraw my phase-1 fallback of "a small stated limit". Opus is right: if drops are common, use a per-rule accept list signed by a person. A count limit accepts losses nobody has read.

(b) Yes. All three agree. Gate on status, lost sentences and 0 rules.

(c) They count. Unchanged, with Opus.
- To Sonnet: "on purpose" describes the choice of a drop over a stub. It does not make the loss safe. Replies still go unchecked for that rule.
- I agree with Sonnet's other half: list them under their own reason, so a person can tell them apart.

(d) As phase 1, plus from Opus:
- Exit 6 wins over 5 and 1, because it marks a fail-open.
- summary.json carries the exit code and every fail reason.
- Report wording: "the one open door code can see". A rule the model never wrote raises no drop.
- Outline blocks 7.2 and 7.4 say a drop fails the run. They are true only once the gate is built.

Confidence: high on (a), (b), (d). Medium on (c).
