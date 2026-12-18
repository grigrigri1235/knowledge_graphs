# Decision: one merged retry per question

Category: Decisions. Related: [window rule](dec-window-rule.md), [sub: runtime v5](sub-runtime-v5.md).

- Open question on 2026-12-18: v4's re-ask (second wording on an unresolved answer) versus v5's window retry (wider window on "no"). Sonnet agents researched why v4 re-asks (`lessons/reask_why_docs.md`, `lessons/reask_why_data.md`). Fable proposed a merge (`lessons/reask_proposal.md`).
- On 2026-12-18, the user approved Fable's merged single retry (decisions.md, "User decisions 2026-12-18", Q1). Widening on "unclear" was also approved (Q2: yes).
- Flow, max 2 calls:
  1. Call 1: first wording, primary window.
  2. Yes with a good quote: pass.
  3. "No" and no wide window: block.
  4. "No" and a wide window exists: call 2 = same wording, wide window.
  5. Unresolved (unclear, failed quote, bad output): call 2 = `second` wording, wide window if it exists.
  6. Call 2 wins. Still unresolved: `on_unclear` decides.
- Stage 1 must write `second` for every question. It must be shorter than the question and differ from it.
- Evidence from v4 (`reask_why_docs.md`, `reask_why_data.md`): v3 had no re-ask and unclear answers made 60 block causes. v4 re-asked 12 times in 991 stored answers. Evidence for the re-ask helping is thin.
- Code: working tree, uncommitted, 2026-12-18: `predicate_correctness/tracker/extract/runtime_v5.py`. The review (2026-12-18) found the flow correct for at most 2 calls (`review/p11a_review.md`, "Checked and found fine").
- Measurements the proposal asked for, not done as of 2026-12-18: retry rate, flip rate, flip correctness, ablation.
