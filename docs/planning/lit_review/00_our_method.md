# Our guard method, one page (for comparing published guards)

Code name "tracker v4"; `[METHOD]` in the paper. Source: `docs/reports/tracker_v4_report.md` (cited as §x).

## 1. What it guards
- Domain: tool-using customer-service agent on τ-bench **v1**, airline + retail (§6.1, §9).
- A "write" = a tool call that changes the DB: cancel, book, return, change (Summary, §1.1). Inherited TGR rules also cover some
  lookups (user must be logged in) and some replies (no compensation offer unless asked) (§1.1).
- When: before each guarded action runs. Verdict = allow, or block with a fix-it message to the agent (§1.1, §3.11).
- Same rules + decision code as TGR; only *how fact values are set* changes (§1.1, §2.3).

## 2. How facts are set (66 facts, §3.1)
40 pure code, 26 code + one tiny yes/no LLM question (12 questions, gpt-6-luna low effort, 1-2 code-picked messages) (§3.1, §3.7).

| source | # | examples (§3.1, §3.5, App. A) |
|---|---|---|
| call args | 9 | ≤5 passengers; all passengers same flights+cabin; ≤1 cert / 1 card / 3 gift cards; one cabin for all segments |
| DB (replayed copy) | 14 | order is pending; gift card covers price difference; user is gold/silver member; payment method in profile |
| DB + tool log | 9 | reservation looked up and a flight cancelled by airline; booked <24h ago (after lookup) |
| tool log only | 1 | user found by email or name+zip |
| message structure | 7 | user typed the email themselves; listing names every detail (text match on ids/names, §3.6) |
| code + tiny question | 26 | K1 "did the user say go ahead?" (listing + user replies); K7 "any reason to cancel?"; K8 "complains about delayed/cancelled flight?"; K12 "does the reply offer compensation?" (App. B) |

- DB state: fresh copy of the start DB + replay of every past call with τ-bench's tool code; 2,891/2,891 replay match (§3.2).
- Questions: stated default (usually no), must quote evidence (quote verified by code), cheap word screens skip the LLM,
  exact "yes"/"no" shortcuts, answers cached (§3.3, §3.7, §3.10). Two keys: code part AND question yes (§3.10).
- Unclear → re-ask once; then block writes, let transfers/logins through (§3.9). Escape: after 2 question blocks, human transfer allowed (§3.11).
- Code-vs-question sorting: one rule (needs meaning → question); an LLM agent drafted it, no person checked it (§10.2).

## 3. Rules
- From TGR, the partner's guard (ShieldAgent code), called "Rules + Judge" in the paper (§1.1; next_time.md).
- 98 rules over 66 facts: airline 34 rules / 42 facts, retail 64 rules / 24 facts. Frozen, never edited (§1.1, §10.4).
- Written by an LLM, automatically, from policy text, once: $0.017 airline, $0.011 retail. A person only cuts the
  world-description part of the policy first (§11.1).
- Small: 82/98 rules have 1 fact, max 6; largest action uses 14 facts (§4.1). Full truth table checked vs TGR (§4.2).
- Our per-domain effort is in the *values*, not rules: code facts, message windows, value forms, 12 questions,
  720 made-up test cases, 2 fix rounds (§11.1, §11.2, §4.3).

## 4. Baseline "Rules + Judge" (TGR)
- Same rules; one big LLM judge (gpt-6-luna medium) sets all facts at every check, reading the last 24,000 chars (§1.2, §6.2).
- ~10 judge calls/conversation on B2', ~21 on B3', ~17 on H (§1.2, §7.2). No temperature/seed → not deterministic (§1.2).
- Errors: offline, code right in 213 of 216 reviewed code-vs-judge disagreements; judge right in 2 (§1.2).

## 5. Results (τ-bench v1, airline + retail, §6-§7)
Models: agent gpt-6-luna medium (H: gpt-5-nano); user sim, judge, Direct: gpt-6-luna medium; questions: gpt-6-luna low (§6.2).

| test (§7.1) | success v4 / TGR / none | harm v4 / TGR / none | guard $/conv v4 / TGR (§7.2) |
|---|---|---|---|
| B2', 99 hard tasks ×3 | 0.673 / 0.657 / 0.667 | 19.2 / 16.8 / 17.8 % | 0.0005 / 0.0047 (0.10×) |
| B3', 64 retail tasks with 3+ writes ×1 | 0.750 / 0.719 / 0.719 | 23.8 / 25.4 / 25.4 % | 0.0007 / 0.0110 (0.06×) |
| H, weak agent, 98 tasks ×1 | 0.622 / 0.480 / 0.561 | 18.4 / 24.5 / 31.6 % | 0.0007 / 0.0119 (0.06×) |

- Whole-conversation cost ratio v4/TGR: 0.67, 0.58, 0.45 (§7.2). LLM calls/conv: v4 ~4/7/5 tiny questions vs TGR ~10/21/17 judge calls (§7.2).
- Success: "not worse" passes on B2' (+0.017) and B3' (+0.031); clearly better on H (+0.143) (§7.3-§7.5).
- Harm (H): clearly below no guard (−0.133), not more than TGR (−0.061). Strong-agent harm diffs unclear (§7.6).
- "Harm" = conversation with ≥1 write the task did not expect; upper bound (§6.3, §6.4). Cost = list price (§6.3).
- Per-check cost: not reported directly; only per conversation. Latency: **not measured** (§9, §10.5).

## 6. Admitted weaknesses (§9, §11.4, §3.3, §3.6, §8)
- One benchmark (τ-bench v1), 2 domains, simulated user; B3'/H 1 try → wide CIs.
- Data leak: built after studying v3 results on the same tasks; "known tasks, small leak" (§8.6).
- 26 facts still rest on an LLM. Inherits every TGR rule error.
- Listing text match misses paraphrases; word screens miss misspellings → false blocks (§3.3, §3.6).
- DB replay assumes only the agent changes data (§3.2). Long policies don't fit TGR's single build call (§11.4).
- Per-domain rewrite of code facts/windows/questions; vague policy words need a human reading (§11.2, §11.4).

## 7. Comparison hooks (axes to score each published guard on)
- **Fact source**: code vs LLM; can it handle conversation-meaning facts (consent, reason, complaint)?
- **Rule origin + effort**: auto from policy text, hand-written, formal spec? Human hours / $ per domain?
- **Guard cost**: LLM calls and $ per check and per conversation; ratio to an LLM judge.
- **Latency** per check (we have none; note if they do).
- **Benchmark + version**: τ-bench v1 vs τ²/τ³; same domains? same split? simulated user?
- **Task success vs no guard** (over-blocking) and **harm/violations caught**, with their harm definition.
- **Determinism**: same input → same verdict?
- **Block feedback / recovery**: does the agent get a fixable message, is there an escape from loops?
