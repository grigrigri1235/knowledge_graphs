# Progent
- **Paper:** "Progent: Securing AI Agents with Privilege Control" (v1/v2 title: "Progent: Programmable Privilege Control for LLM Agents") ·
  Tianneng Shi, Jingxuan He, Zhun Wang, Hongwei Li, Linyu Wu, Wenbo Guo, Dawn Song (UC Berkeley, UCSB, NUS) · arXiv:2504.11703 [cs.CR],
  no venue listed · v1 2025-04-16, v2 2025-08-30, v3 2026-05-14 · https://arxiv.org/abs/2504.11703 (confirmed by fetch: ID = Progent)
- **Code:** https://github.com/sunblaze-ucb/progent · **MIT** (GitHub API) · last push 2026-11-18 · 7 commits, 61 stars
- **Family:** least-privilege access control over tool calls; symbolic allow/forbid rules on tool args (JSON Schema), LLM-generated per task,
  SMT solver (Z3) gates policy updates.

## 1. What and how
- Threat: **prompt injection** via tool outputs. Trusted = user query; untrusted = every later observation (v3 threat model).
- Rule = `allow|forbid <tool> when {conditions on args}` + `fallback` (v3 Fig. 2). Conditions: `==, <, ≤, in, match (regex), .length,
  and/or/not`. Fallback: terminate, ask user to inspect, or return a message to the agent (default: "not allowed, try other tools/args").
  Calls matching no rule are **blocked by default**. v2 also had `priority` and an `update` list; v3 grammar drops `priority` (v2 Sec. 4.1, v3 Fig. 2).
- Implemented as JSON Schema, checked with the `jsonschema` library: deterministic, no LLM in the decision (v3 abstract, Sec. 4).
- When: **before every tool call**.
- Rule origin:
  - Manual: hand-written per benchmark "with additional human insights" (v2 Sec. 5.2; v3 Sec. 8.1). Effort not reported.
  - Progent-LLM: an LLM writes the initial policy **once per task** from user query + tool list. After each tool call, a 2-stage update:
    (1) LLM decides if an update is needed (sees query, tools, the call, **not** the result); (2) if yes, LLM writes a new policy with full
    context (v3 Alg. 3, App. G prompts).
  - Z3 classifies each update: **narrowing** → applied automatically; **expansion** → needs approval (auto-deny / auto-approve / human).
    "Only 6% of policy updates are expansions" on AgentDojo (v3 Sec. 2.2). Guarantee: "monotonic confinement".
- Who pays: per-task LLM policy writing at run time (Progent-LLM), or human per domain (manual).
- Integrations: library mode (self-built, LangChain, OpenAI Agents SDK), proxy mode, MCP, OpenHands, AutoGen (v3 Sec. 8.3, App. F).

## 2. Strengths: what we can take
- **Default-deny + allow-list per task**: policy fixed from the trusted first user message, before any tool output arrives. We could add a
  cheap "privilege scope" layer: e.g. only the reservation/order ids the user named may be written.
- **Narrow freely, widen with approval** (SMT check): a clean way to let the policy change mid-conversation without opening holes.
  Maps to our "escape after 2 blocks" logic: widening = human/transfer.
- **Block message to the agent** as fallback (same idea as our fix-it message) plus "ask user" option.
- **JSON-Schema arg rules**: cheap, deterministic, standard tooling. Our 9 call-arg facts could be expressed this way.
- **Real deployment story**: LangChain, OpenAI Agents SDK, MCP proxy. Shows a guard can be a drop-in proxy.
- **Enforcement cost tiny**: 0.0008 s per task vs 6.09 s run (v2 runtime paragraph).
- **Adaptive-attack section** (v3 App. E): a robustness test format we lack.

## 3. Weaknesses
- **Wrong target for us**: built for injection (untrusted tool output steering the agent), not for an agent breaking a written business
  policy when the user is honest. It cannot express "user confirmed", "user gave a reason", "user complains about delay"; conditions are
  only over tool-call args.
- **No DB-state or history facts**: conditions see args, not "order is pending" or "booked <24h ago" [inferred from grammar, v3 Fig. 2].
- **Trusts the user query**: in τ-bench the user is the one who may ask for forbidden things; Progent's trust model doesn't fit.
- **Policies regenerated per task by an LLM**: non-deterministic across runs; quality depends on the policy LLM (ASR <5% across policy
  LLMs, best 1%, v3 Fig. 6). Manual rules reach 0% ASR but effort is not reported.
- **Out of scope by its own words**: attacks inside task privileges (preference manipulation), text-only harms, multimodal/GUI agents.
  User approving a bad expansion breaks the guarantee (v3 limitations; App. D/E). Two AgentDojo travel tasks excluded as preference attacks (App. D).
- **Utility numbers mostly only in figures** in v3; cost in $ and LLM-call counts not reported.

## 4. Our edge
- We handle **conversation-meaning facts** (consent, stated reason, complaint) with tiny yes/no questions; Progent has no such facts.
- We check **policy compliance with an honest-or-pushy user** and DB state (66 facts incl. 14 DB, 9 DB+log); Progent checks only args.
- **Rules fixed once per domain** ($0.01-0.02) vs Progent-LLM writing a new policy every task plus an update check after each tool call
  (≥1 + N LLM calls/task, N = tool calls) [count inferred from Alg. 3; not reported]. We report $/conv; they report no $.
- **Where IT beats US**: (a) strong security story vs injection with a formal guarantee (monotonic confinement); we have no injection
  defence at all. (b) Zero-LLM enforcement; manual policies give 0% ASR. (c) Broad eval: 3+ benchmarks, 5 agent models, MCP, multi-agent,
  adaptive attacks. (d) Open code, MIT, active (push Nov 2026). (e) Measured overhead (0.8 ms); we have no latency.

## 5. Reported results
No τ-bench of any version. Main agent + policy LLM: gpt-4o-2024-08-06; others gpt-4.1, claude-sonnet-4, gemini-2.5-flash, Meta-SecAlign-70B (App. D, Fig. 7).

| bench | setting | utility | ASR (attack success) | ref |
|---|---|---|---|---|
| AgentDojo (gpt-4o) | no defense | 79.4% | 39.9% | v2 Sec. 1 / 5.2 |
|   | Progent manual | "consistent" (fig only) | 0% | v2 Sec. 5.2, Fig. 5 |
|   | Progent-LLM | 76.3% | 1.0% | v2; v3 Sec. 8.1 |
|   | initial policy only (no updates) | fig only | 2.5% | v3 |
|   | other policy LLMs | — | <5% all, 1% best | v3 Fig. 6 |
|   | claude-sonnet-4 agent | — | 6.8% → 0.5% | v3 Fig. 7 |
|   | Meta-SecAlign-70B agent | — | 4.8% → 0.3% | v3 Fig. 7 |
| ASB | no defense → Progent-LLM | "comparable" (fig only) | 70.3% → 3.9% (manual 0%) | v3 Sec. 8.1, Fig. 4 |
| AgentPoison / EHRAgent (v2) | Progent | "marginal" drop | 0% | v2 Fig. 7 |
| AgentDojo on MCP, LangChain, OpenAI SDK, OpenHands | Progent | "strong" | ~1% | v3 Sec. 8.3, Fig. 8 |
| AutoGen multi-agent | Progent | — | >95% of successful attacks blocked | v3 Sec. 8.3 |

- Other defenses compared (AgentDojo): repeat_user_prompt, spotlighting, tool_filter, PI detector, DataSentinel, Llama Prompt Guard 2 →
  "ineffective" or higher utility loss (v2 Fig. 5; numbers in figure only).
- Policy updates: 6% expansions need approval (v3 Sec. 2.2). Manual approval mode → 0% ASR (v3 Sec. 8.2).
- Latency: enforcement 0.0008 s per task vs 6.09 s avg run (v2). v3 text gives no runtime. Cost ($), tokens, LLM calls: not reported.

**Comparable to ours?** Weakly. AgentDojo is also tool-using (banking, slack, travel, workspace) with utility + "harm" (ASR), but harm
there = injected attacker goal achieved, not a policy-violating write; no simulated user; no τ-bench. Their utility drop (79.4 → 76.3)
is the closest analogue to our success-vs-no-guard. Numbers cannot be put in one table with ours.

## 6. Runnable as an arm in our paper?
- Code: yes, MIT, active. Out of the box: AgentDojo, ASB, MCP real-world setup; library mode for self-built agents.
- Port to τ-bench v1: **medium**. Wrapping τ-bench tools in library mode looks doable (README + App. F) [README only, not run].
  But Progent-LLM writes policies from the user's first message, and in τ-bench the first message is often vague and the user is the
  one pushing rule-breaking requests, so it would mostly allow-list tools and block little. A fair arm would need
  manual τ-bench policies (args only) → it then only covers our ~9 call-arg facts. Expect low harm reduction; worth running only as an
  "args-only privilege control" baseline or to show the injection-vs-policy gap.

## Sources read
- https://arxiv.org/abs/2504.11703
- https://arxiv.org/html/2504.11703v3 (three fetches: method, Sec. 8, appendices A-G)
- https://arxiv.org/html/2504.11703v2 (results, policy-language fields, runtime)
- https://github.com/sunblaze-ucb/progent (README)
- https://api.github.com/repos/sunblaze-ucb/progent (licence, push date)
