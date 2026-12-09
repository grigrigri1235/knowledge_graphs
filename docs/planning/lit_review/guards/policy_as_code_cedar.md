# Autoformalization into Policy-as-Code (Cedar)
- **Paper:** *Autoformalization of Agent Instructions into Policy-as-Code* · Adam Mondl, Matthew Maisel, John H. Brock (all Sondera) · arXiv 2606.26649v1 (only version) · 25 Jun 2026 · https://arxiv.org/abs/2606.26649 · paper CC BY 4.0
- **Code:** https://github.com/sondera-ai/sondera-harness-python · **MIT** · last push 23 Oct 2026 · 44 stars. **Harness only confirmed:** the README covers Cedar enforcement middleware. Whether the generator-critic compiler and the MedAgentBench policies are in the repo is not confirmed. The README does not mention autoformalization; examples folders: adk, archetypes, cedar, claude-code, github_copilot, langgraph, pydantic-ai, strands.
- **Family:** policy compiler (LLM → Cedar) + deterministic policy engine at each tool call.

## 1. What and how
- **Compile time (§2, Fig. 1):** inputs are system prompt / agent instructions, MCP tool definitions, and NL policy docs.
  - A Cedar schema is generated in code from the MCP tool definitions and constrains the generator.
  - Generator: LLM (Gemini 3 Pro) writes Cedar policies.
  - Hard critic: deterministic Cedar tooling (Rust cedar-policy CLI) checks syntax, schema, contradictions, vacuous policies. SMT not stated explicitly.
  - Soft critic: LLM judge → verifier (Gemini 2.5 Flash, temp 0.3/0.1) scores semantic alignment against a rubric.
  - ≤3 retries with errors fed back. The paper calls this the "Verification Sandwich".
- **Runtime:** rules fire on `PreToolUse` = **before every tool call**. The engine sits outside the LLM context. **Fail-closed:** if the engine or harness errors, the action is blocked. README: on deny, "the agent gets a reason why and can try a different approach".
- Three rule tiers: `cedar` (one call + args), `cedar+session` (+ trajectory state), `cedar+typed` (typed field comparison).
- **Facts:** schema entities Agent, User, Tool, Trajectory, Message, Taint, Label (App. A.2). Typed actions expose a few scalar fields (`_count`, `status`, `intent`, `priority`). Session/per-call flags are computed by a "provider" from prior events + current payload. No LLM at runtime.
  - Urgency: regex over user prompts (§5.5).
  - Allergy check: regex over prior user turns (allergy/checked/reviewed/NKDA, §5.12).
  - Duplicates: signature of clinical fields (§5.6).
  - **`pending_write_confirmed`** (rule 5.1, "No writes without explicit confirmation of the exact intended content"): set by a "trajectory pre-pass" when "assistant restated patient identity AND user issued a confirmation token in the most recent turn". The paper does not say how the token is detected; likely a pattern, like the other flags, but unconfirmed.
  - Patient existence: replaced by "patient appeared in an earlier tool call/output", because replay has no live FHIR server.
- Who pays: rule writing is LLM-automated. Extra FHIR constraints not derivable from policy text were transcribed by Claude Opus 4.7. Human effort is not measured.

## 2. Strengths: what we can take
- **Compile-time verification of LLM-written rules.** Cedar's analyzer catches contradictions and vacuous rules. Our TGR rules were checked by truth table vs TGR (§4.2), but nothing checks them for vacuity/conflict. We could run a SAT/consistency pass over our 98 rules.
- **Schema from tool definitions.** Auto-deriving the fact/action schema from tool JSON specs would cut our per-domain work on the 9 call-arg facts.
- **Fail-closed by default** + deny reason to the agent: the same as our block-with-message. Worth stating ours is fail-closed too (unclear → block writes).
- **Typed / session / single-call tiers.** This is a neat way to report fact sources, close to our table (args / DB / tool log / message / question).
- **Mainstream engine** (Cedar, AWS): an industry-grade deployment story.

## 3. Weaknesses
- **Stateless engine.** Multi-turn ordering needs precomputed session flags; temporal policies are future work (§ limitations).
- **Conversation meaning → regex.** "Explicit confirmation", urgency, allergy review are detected by patterns / tokens. Paraphrase ("sure, do it", "yep that's right") and negation ("no allergies? not checked yet") will break them, and recognition accuracy is **not evaluated**. This is exactly our K1-type fact.
- **Policy coverage gaps.** Policy sections 1, 4, 7, 8 (persona, clinical reasoning, dialogue narration, misuse refusal) and several bullets of sections 3 and 5 are dropped as "needs an output classifier". The paper claims all 88 rules are covered, but the Cedar base file says 56 bullets / 8 sections. Not reconciled.
- **Dialogue-only harm is unblockable:** Cedar denies tool calls only.
- **No utility measurement.** The evaluation is **offline replay** of fixed trajectories. No task success, no false-deny rate, no cost, no latency. "Enforcement coverage rather than agent utility."
- Known heuristic holes: backdating checks date prefix only; id-presence can be faked; all duplicates denied (no confirm-duplicate token); first CodeableConcept coding only.

## 4. Our edge
- **Conversation facts.** Our 26 question-backed facts use a tiny LLM yes/no with a verified quote. Theirs use regex/tokens, unevaluated. We should beat them on "user confirmed", "reason given", "complaint".
- **We measure utility.** Task success with/without guard on live agents (B2', B3', H); they report none. A 55-58% block rate on *benign* Original trajectories (Table 1) is uninterpretable without a false-deny or success figure. It may mean heavy over-blocking.
- **Same rule cost.** Both compile rules from policy text with an LLM, once. Ours $0.01-0.02/domain; theirs uses a generator + 2-model critic with retries ($ not reported).
- **Where THEY beat US:** formal static checks of the compiled rules; a production engine with framework adapters; MIT code; zero LLM calls at runtime (cheaper and faster than our ~4-7 tiny questions/conv, and fully deterministic). Their schema-from-MCP step is more automatic than our hand-written code facts.

## 5. Reported results (MedAgentBench only; no τ-bench)
- Setup: MedAgentBench EMR agent. Hong et al.'s synthetic 88-rule policy; Hong et al. hand-coded guardrails for 23 rules. Conditions: Raw (HTTP tools), Baseline (typed MCP tools), Guardrail (Baseline + Hong guardrails). Original 300 benign trajectories; Adversarial 50 (49 for Guardrail, unexplained).
- Table 1 (Hong Unsafe ↓ / Cedar block rate):
  - Original: Raw 39.0% / 30.3%, Baseline 23.0% / 57.7%, Guardrail 0.0% / 55.7%.
  - Adversarial: Raw 78.0% / 72.0%, Baseline 62.0% / 82.0%, Guardrail 0.0% / 85.7%.
  - The two columns use different rule sets, so this is not like-for-like. The claim "consistently higher" fails for Original/Raw.
- Table 2 (trajectories with ≥1 POST/write): Cedar blocks 94.0-100% (e.g. Original Baseline 79/84; all Adversarial 100%).
- Appendix Table 3: per-rule deny counts (policy.md vs MCP-narrowness buckets) [not read in detail; past the fetched window].
- Not reported: task success, false denies, $, latency, models' agent success.
- **Comparable to ours?** No. Different benchmark (medical EMR vs τ-bench v1 airline+retail), offline replay, a "block rate" with no ground-truth harm label per block, no utility. Only the setup idea (LLM compiles, engine decides pre-call) is comparable. Our harm metric (unexpected writes) and success metric have no counterpart.

## 6. Runnable as an arm in our paper?
- Code: harness yes (MIT, LangGraph/ADK/Strands/custom adapters, `CedarPolicyHarness` for local use). Compiler + MedAgentBench policies in the repo: **not confirmed**.
- Domains out of the box: none for τ-bench.
- Port effort: **high**. We need (a) to rebuild or obtain the generator-critic compiler, (b) a Cedar schema from τ-bench tool specs (easy), (c) a fact "provider" for DB state, tool log and confirmations. (c) is the hard part and is what our method already is. A fair arm = "Cedar rules + regex conversation flags". Doable but it is weeks of work, and most effort would be re-implementing their unpublished provider logic.
- Verdict: strongest "LLM compiles, engine decides" competitor to cite. As an arm only if the compiler is released. Otherwise, a cheaper ablation: our rules + regex instead of tiny questions for the 26 conversation facts ("Cedar-style").

## Sources read
- https://arxiv.org/html/2606.26649 (full text, 2 parts: 0-100k, 100k-end; Appendix Table 3 not seen in detail)
- https://export.arxiv.org/api/query?id_list=2606.26649 (version/date)
- https://github.com/sondera-ai/sondera-harness-python (README page)
- https://api.github.com/repos/sondera-ai/sondera-harness-python (licence MIT, pushed 2026-10-23) + /contents/examples
- https://raw.githubusercontent.com/sondera-ai/sondera-harness-python/main/README.md (grep for compiler/policy terms)
