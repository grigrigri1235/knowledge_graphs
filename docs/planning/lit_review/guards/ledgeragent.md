# LedgerAgent
- **Paper:** "LedgerAgent: Tracking Observations and Verifying Actions for Tool-Calling Language Agents" (v1 title on HF: "LedgerAgent: Structured State for Policy-Adherent Tool-Calling Agents") · Md Nayem Uddin, Amir Saeidi, Gengyu Wang, Eduardo Blanco, Chitta Baral · arXiv 2606.20529 (cs.AI/cs.CL) · v1 18 Jun 2026, v2 5 Dec 2026 · no venue · https://arxiv.org/abs/2606.20529 (ID confirmed)
- **Code:** none found (no link on the abs page or in the paper text read; a web search found no repo).
- **Family:** hybrid: code-built fact ledger + deterministic per-write controller (hand-coded rules) + a propose/approve protocol with the user.

## 1. What and how
- **Ledger (§3.1, App. A.1).** "Built by code from the tool results and the user's replies to proposed changes; **no language model is involved**." It has two parts:
  1. **Tool-result log.** A fixed per-domain table `ENTITY_RETURNS` maps each read tool to an entity key (e.g. `get_reservation_details` → reservation/reservation_id; searches keyed by origin/destination/date). Every result is appended and old versions are kept. `current()` returns the latest version.
  2. **Commitments.** One per change shown to the user. Each holds the exact tool calls, the change as the user saw it, the user's reply, and a status (proposed → answered → executed).
  - The ledger is shown to the agent at the end of the system prompt (~173 tokens at the last turn, App. C.2). The agent drafts its next tool calls from it.
- **What is *not* in the ledger:** facts from user messages. "Whether the user's reason is covered by insurance cannot be read from a tool result, so it is left to the agent" (App. A.2). User text appears only as the raw reply attached to a commitment.
- **Controller (§3.2, Fig. 11b).** Runs on every **environment-changing** call. Reads and replies pass through. **No LLM call.** Order of checks:
  1. Already executed → Feedback.
  2. Run the tool's rule against the ledger. The rule returns a violation, a missing fact ("look up first"), repaired args, or computed consequences (e.g. refund amount).
  3. Violation or missing fact → Feedback. Repairable value → **Repair** (the controller fixes the argument and runs the call).
  4. Matches an answered commitment (same tool+args, or a narrowing to a subset or to a payment the user named) AND recomputed consequences equal what the user saw → Emit. **If the user's reply contains a fixed cue word for refusal, change, or delay** ("do not", "only", "instead", "wait", "not yet"...; full list not given), the call is withheld once.
  5. Needs approval → **Propose**: the controller shows the change and its consequences to the user via a fixed template and opens a commitment.
- **Who decides "user approved"?** **The agent LLM.** It reads the reply and decides whether to redraft the call. The controller only checks that the draft matches the proposal and runs the keyword veto.
- **Rules:** one rule per write tool. **τ² and τ-Trait rules hand-written** ("We wrote the τ2-bench and τ-Trait rules by hand", App. A.3): airline 24, retail 15, telecom 19, telehealth 9. ThinkingBox rules were drafted by Claude Code and hand-checked. Only rules labelled "certain" became gates; rules marked partial or dependent on user wording were dropped. Total: 132 rules, ~4,005 LOC (Table 10). Policy constants (e.g. NOW) are taken from the policy text.
- **On fail:** short Feedback ("not allowed: ...", "look up first: ..."), up to **K = 2 redrafts per turn**. After that, a violating call is dropped (the rest of the draft still goes out), and a missing-fact call is shown to the user without consequences (§3.2, App. A.2).

## 2. Strengths: what we can take
- **Versioned entity log.** Keep every tool result keyed by entity with versions, and expose `current()`. This is the same idea as our DB replay, but built from *observed* outputs, so it needs no replay match. It also handles "the agent never looked it up" naturally (missing fact → "look up first").
- **Commitment object for confirmation.** Store exactly what the user was shown (call, args, *computed consequences*), and later require the executed call to match it. This is a stronger form of our K1. "Yes" only counts for the change actually shown, and a changed price invalidates it. We could add a code check "executed args == args in the listing the user said yes to".
- **Repair outcome.** When policy fixes a value (e.g. a refund method), correct it rather than block. This saves a redraft turn.
- **Missing-fact outcome** separate from violation ("look up first"). Our unclear → re-ask path could use the same split.
- **Bounded redrafts (K = 2)**, then drop the call. This is similar to our 2-block escape.
- **Ledger in the prompt also helps the agent** (ledger-only ablation: +0 to +11.4 pass^1). Prevention, not only blocking.

## 3. Weaknesses
- **Meaning facts are left to the acting agent.** Is the reason covered by insurance? Did the user really approve? Did they ask for compensation? None of these is checked by code or by a separate judge. The keyword veto is a crude backstop ("only" fires on many benign replies; paraphrased refusals pass). §6 admits most remaining policy violations "depend on interpreting user statements".
- **Hand rules per domain.** ~4k LOC across 8 domains. Incomplete or ambiguous rules miss violations or block valid ones (Limitations). Rules marked "dependent on user wording" were simply dropped.
- **It changes the conversation protocol.** The Propose turn inserts a templated message to the user (+1.4 user turns on airline, Table 19). This is part of why pass^k rises, but it means LedgerAgent is an *agent design*, not a pure guard.
- **Token cost.** Agent calls rise 10.3→13.9 and input tokens 88k→155k per airline conversation (Table 19), from redrafts and proposal turns.
- **Checks only what the agent drafts.** It cannot force missing required actions (Limitations).
- **No harm metric.** Only pass^k, plus an LLM-labelled error analysis (82% agreement on 28 re-annotated trials).
- **No code released.**

## 4. Our edge
- **Closest neighbour. The split, side by side:**

| Aspect | LedgerAgent | Ours (v4) |
|---|---|---|
| Tool-derived facts | code, from observed tool outputs | code, from replayed DB + tool log |
| Arg facts | code, in per-tool rules | code (9 facts) |
| Message-structure facts | none | code (7: user typed email, listing names every detail) |
| Meaning facts (consent, reason, complaint, comp. ask) | **left to the agent LLM** (+ keyword veto for refusal) | **tiny yes/no LLM question, quote-verified** (26 facts) |
| Rules | hand-written, 24 airline / 15 retail | LLM-generated from policy (TGR), 34 / 64, frozen |
| LLM calls in guard | 0 | ~4-7 tiny questions/conv |
| Changes the user protocol | yes (Propose turn) | no |

- **We actually guard meaning facts.** They hand those to the agent being guarded. Our K7/K8/K12 have no analogue in LedgerAgent.
- **Rule cost:** ours are generated for $0.01-0.02/domain with no human edits. Theirs are hand-written.
- **We are a drop-in guard** (same agent, same user protocol). LedgerAgent mixes prevention (ledger in prompt + proposals) with enforcement, so its gains are not guard-only gains.
- **Where it beats us:**
  - **Zero LLM calls in the check**, so fully deterministic.
  - Commitment matching is stronger than our K1 on *what* was confirmed.
  - The Repair outcome.
  - Big, broad evaluation: 8 domains, 4+ open models plus GPT-5.2, pass^1-4, comparisons against 6 training-free and 6 fine-tuned methods.
  - Large gains: +15.5 pass^1 on average.
  - Works with no DB access, only observed outputs. We need replay from the start DB.

## 5. Reported results
Benchmarks: **τ²-bench** airline (50) and retail (114); τ-Trait telecom (18) and telehealth (20), ported into the τ² harness without persona traits; ThinkingBox booking/auto/bank/consulting (~100 each). 611 tasks total. τ² version not stated. 4 trials/task. pass^k = C(c,k)/C(n,k), domains weighted equally. User sim: GPT-5-mini.

Table 2, pass^1 / pass^4, base → LedgerAgent (τ² only):

| Agent | Airline | Retail |
|---|---|---|
| Qwen3.5-27B | 70.5/52.0 → 78.0/62.0 | 63.4/28.1 → 68.2/36.8 |
| Kimi-K2.6 | 69.0/48.0 → 75.5/56.0 | 57.0/25.4 → 70.4/34.2 |
| MiniMax-M2.5 | 60.5/30.0 → 70.5/48.0 | 65.1/27.2 → 67.3/35.1 |
| GLM-5.2 | 68.0/44.0 → 82.0/62.0 | 61.6/26.3 → 74.3/48.2 |

- Average over 8 domains × 4 models: **pass^1 35.8 → 51.3, pass^4 16.6 → 28.9**. The biggest gains are on ThinkingBox (e.g. auto 3.2 → 37.2). Only 3 cells show no gain or a loss.
- GPT-5.2 (Fig. 4): airline +13.0 pass^1 / +24.0 pass^4; retail +20.8 / +29.8.
- Table 3 (Qwen3-8B, GLM-5.2 user): airline 37.5/14.0 → 54.0/30.0; retail 49.1/18.4 → 55.9/24.6. Best of the training-free methods; some fine-tuned methods are higher (AReaL retail 65.6/42.1).
- Ablation (figure only, GLM/Kimi): controller alone +10.0-18.4 pass^1; ledger alone +0-11.4; ledger on top of controller −2 to +6. **The controller does most of the work.**
- Error analysis (Fig. 8, GLM-5.2): 262 failed trials fixed, 39 newly broken. Policy violations: 82 fixed, **0 introduced**. Wrong args: 60 fixed, 16 introduced.
- Cost (Table 19, avg of 4 models, per conversation): airline agent calls 10.3→13.9, input tokens 88k→155k, user turns 5.6→7.0; retail 10.2→13.5, 75k→127k. **Latency not reported.** No $ figures.
- The fetch summarizer flagged figure-number mix-ups in the text (ablation/user-sim figures), and a Table 11 typo.
- **Comparable to ours?** Partly. Same domain family (airline/retail), but τ² rather than v1, different models (open-weight), and 4 trials. Pass^k only, with no harm or unexpected-write metric and no guard-vs-judge baseline. Their gains include prompt-side prevention and an extra proposal turn, while ours are guard-only with an unchanged agent. A head-to-head needs a guard-only LedgerAgent arm (controller rules + commitment check, without the ledger in the prompt or Propose) on v1.

## 6. Runnable as an arm in our paper?
- Code: **none found**, so it must be re-implemented from the paper. Table 8 gives the airline cancel rule. App. A gives the decide() logic.
- **Port to τ-bench v1: medium.** v1 airline/retail tools ≈ τ², so the logic of their 24+15 rules maps over. But the rules would need writing ourselves (~1-2 k LOC est.), and the Propose step would need a user-facing template in v1's harness. A simpler fair arm: "deterministic controller over observed tool outputs + commitment match + keyword veto, no meaning questions". This isolates exactly what our tiny questions add.

## Sources read
- https://arxiv.org/abs/2606.20529
- https://arxiv.org/html/2606.20529v2 (full; two parts via offset, plus a focused re-read of App. A.2 / Table 8-9 / Fig. 11)
- Web search "LedgerAgent Tracking Observations and Verifying Actions github" (no repo; HF paper page title only, https://huggingface.co/papers/2606.20529.md [not read])
