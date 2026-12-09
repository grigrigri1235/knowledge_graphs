# 02 · Other (non-deterministic-guard) methods for policy-following LLM agents

Scope: what else makes tool-using agents follow a written policy (refunds, cancellations, flight changes...), beyond deterministic rule or code guards.
Excluded from the deep list (covered elsewhere): ToolGuard, FORGE, LeanGuard, NOMOS, Reason Less Verify More, Agent-C, AgentSpec, Progent, CaMeL, PolicyGuard, ShieldAgent, GuardAgent, PolicyGuide.
Every entry below had its abstract page fetched (Dec 2026). Numbers come from the abstracts only. Many are arXiv preprints, not peer-reviewed.

---

## 1. LLM-judge / reflection gates on actions (one or more LLM calls per action)
An LLM (the agent itself or a second model) re-checks a proposed action against the policy before it runs. Often gated to *mutating* calls only. Cheap to adopt, no training. Weak spot: judges miss forbidden writes.

- **SABER: Small Actions, Big Errors** · https://arxiv.org/abs/2512.07850 · 2025
  Test-time, gradient-free: verification gated to mutating actions, targeted reflection before them, block-wise context cleaning.
  τ-Bench Airline/Retail (+ releases "τ-Bench Verified"), SWE-Bench Verified. Qwen3-Thinking +28% rel. Airline, +11% Retail; Claude +9%/+7%. Each deviation in a mutating action cuts odds of success by up to 92–96%; non-mutating deviations barely matter.
  Cost: only mutating steps pay the extra check. Overhead not quantified.
- **When Evaluators of AI Agents Disagree** · https://arxiv.org/abs/2611.14581 · 2026
  Empirical: 2,160 τ²-bench episodes scored by native gold-state, LLM judge (with/without policy), and a rule-based "commit-boundary" check (expected vs actual writes).
  LLM judge self-consistent 98.2% but agrees with native scoring only 56.2%. Of 11 forbidden writes, judge passed 10–11; stronger judge still passed 6. Rule-based boundary check caught all 11. LLM verification/correction gates did not significantly cut forbidden writes (11.1%).
  Cost: boundary check = zero model calls. **Key evidence against LLM-judge-only guards.**

## 2. Guard-model classifiers (Llama Guard-style, for agent trajectories)
A small trained model scores a trajectory or next tool call as safe/unsafe. Mostly aimed at *safety/security* (harm, injection), not business policy. Fast and cheap per call; generalization to new policies is the issue.

- **ToolSafe (TS-Guard + TS-Flow)** · https://arxiv.org/abs/2601.10156 · 2026
  Guard model trained with multi-task RL flags risky tool calls pre-execution; feedback steers ReAct agents.
  TS-Bench (new). −65% harmful tool calls on avg; +~10% benign completion under prompt injection.
- **AgentDoG** · https://arxiv.org/abs/2601.18491 · 2026
  Diagnostic guardrail over trajectories; outputs root cause, not just a binary label. 3-D risk taxonomy.
  ATBench (new). Claims SOTA. Open 4B/7B/8B models.
- **Safe Actions Alone Do Not Ensure Safe Agents (ObligationGuard)** · https://arxiv.org/abs/2610.11773 · 2026
  Guard should catch *missed obligations* (required actions not taken), not only forbidden actions. Trained on 40k synthetic examples.
  ObligationBench (240 traj.). 56.9% of GLM-5.3 trajectories miss an obligation vs 30% contain a forbidden action. ObligationGuard 57.5% recall vs 49.0% best baseline.
- **Agent Safety From Within (TACIT)** · https://arxiv.org/abs/2609.33039 · 2026
  Linear/refined probes on a frozen LLM's internal states flag harmful trajectories, no decoding.
  6 trajectory-safety benchmarks: macro-F1 86.2 vs 62.3 best open guard model.
  Cost: ~1e-6 of fine-tuning params, ~1/6 training time, lowest latency of evaluated guards.

## 3. Training-based (SFT / continued pretraining / RL for policy adherence)
Bake the policy (or policy-following behavior) into weights. Removes long policy from prompt. Needs data and retraining per policy change.

- **Analyzing and Internalizing Complex Policy Documents (Category-Aware Policy CPT)** · https://aclanthology.org/2026.acl-long.767/ · 2026 (ACL)
  Classify policy clauses as factual / behavioral / conditional; generate targeted data; continued pretraining (+SFT).
  Own benchmark generator + τ-Bench. Up to +41% / +22% on Qwen-3-32B; 97.3% prompt reduction.
  Cost: removes long-policy prompt overhead; training cost not given.
- **PA3: Policy-Aware Agent Alignment through Chain-of-Thought** · https://arxiv.org/abs/2603.14602 · 2026 (EMNLP)
  GRPO trains the model to *recall* relevant policies inside its CoT instead of having them in prompt; Jaccard policy-recall reward + hallucination penalty.
  +16 pts over baseline, +3 over in-context baselines of same size. 40% fewer words.
- **EigenData → verifiable-reward RL** · https://arxiv.org/abs/2601.22607 · 2026
  Multi-agent system synthesizes tool-grounded dialogues with executable per-instance checkers; SFT + GRPO RL with verifiable rewards.
  τ²-bench pass^1: Airline 73.0%, Telecom 98.3%.
- **EdgeGen** · https://arxiv.org/abs/2609.24115 · 2026
  Extract compliance rules from the agent spec; generate DB-grounded tasks designed to break them; use for finetuning or harness optimization.
  τ²-bench airline: +2% to +42% mean progress (finetune); +~10% over human-curated harness (Gemma-4-e4b). No human annotation.

## 4. Policy-in-prompt, prompt optimization, rule retrieval
Keep the base model; change what goes into the prompt (rewritten query, retrieved rules, optimized system prompt).

- **IRMA: Input Reformulation Multi-Agent (τ-bench study)** · https://arxiv.org/abs/2508.20931 · 2025 (EMNLP Findings)
  Rewrites the user query, injecting relevant domain rules and tool suggestions before the tool-calling agent acts (retrieval of policy clauses).
  τ-bench pass^5: +16.1% vs ReAct, +12.7% vs Function Calling, +19.1% vs Self-Reflection.
- **CAPO: Constraint-Aware Prompt Optimization** · https://arxiv.org/abs/2608.16068 · 2026
  Primal-dual system-prompt optimization under explicit constraints; DCAPO trains a GRPO rewriter while task agent is frozen.
  Agentic benchmarks (τ²-bench per paper text). Reaches feasible operating points more reliably than APO/GEPA-type baselines.
  Cost: one-off optimization; zero runtime overhead.

## 5. Workflow / SOP / state-machine agents (policy as a graph to follow)
Turn the policy into a flowchart, decision graph, or program; the agent walks it node by node. Preventive by construction; costs authoring/compiling the graph.

- **SOP-Agent** · https://arxiv.org/abs/2501.09316 · 2025
  Natural-language SOPs → decision graphs that steer a general agent. Introduces Grounded Customer Service Benchmark. "Superior to general-purpose frameworks".
- **JourneyBench / Beyond IVR** · https://arxiv.org/abs/2601.00596 · 2026
  Graph-generated support scenarios; compares static-prompt agent vs Dynamic-Prompt Agent that walks the SOP as a state machine.
  703 conversations, 3 domains. Dynamic-prompt GPT-4o-mini beats static GPT-4o on policy adherence.
  Cost: cheap model + state machine > bigger model.
- **Compile, Then Page** · https://arxiv.org/abs/2607.11346 · 2026
  Compile SOP into executable pseudo-code; stack machine pages in only the active frame; LLM does semantic steps.
  SOPBench, 6 models. Compiled SOP up to +16 pts; Bank 70.4 → 86.4 → 92.8, 100% refusal correctness. Paging helps strong models, hurts weak ones.
- **Orchestration-Free Customer Service (Task-Oriented Flowcharts)** · https://arxiv.org/abs/2602.15377 · 2026 (WWW)
  Build flowcharts from service dialogues; distill into small local models. Beats baselines and market products (no numbers in abstract). Claims cost-efficient flowchart construction.

## 6. Multi-agent verifier architectures
Split roles: one agent acts, another verifies critical actions, state lives outside the dialogue.

- **NOD: No Action Without a NOD** · https://arxiv.org/abs/2605.12240 · 2026
  Navigator–Operator–Director; externalized Global State; Director verifies selected critical actions and can intervene.
  τ²-Bench: higher success and critical-action precision; fewer policy violations (no numbers in abstract).
- (IRMA above is also multi-agent: reformulator + verifier.)

## 7. Temporal-logic / formal runtime monitors over LLM output
LLM grounds text into propositions; a formal monitor (LTL, automata) decides compliance. Same split as a fact-based guard: LLM extracts, symbolic checks.

- **Runtime Verification of LLM Agents Under Temporal I/O Logic** · https://neurips.cc/virtual/2026/171506 · 2026 (NeurIPS)
  LLM maps utterances → atomic propositions; deterministic automata monitor (RNCM) checks temporal I/O norms incl. contrary-to-duty.
  τ-bench retail: beats 6 LLM-as-judge baselines; **all errors from proposition grounding**. Sound, complete, linear in #norms.
- **AgentLTL** · https://arxiv.org/abs/2607.02599 · 2026
  FO-LTL spec language over traces; judge-free score used to gate tool calls online (block-and-warn) or as dense RL reward.
  Own benchmark. Harnessing helps 5/7 models; finetuning +38 pp accuracy, +17.5 pp compliance on held-out patterns.
- **MENTOR: Procedural Shielding** · https://arxiv.org/abs/2610.17039 · 2026
  Autoformalize a procedural manual into a history-dependent shield (game-based, robust to runtime uncertainty).
  Shielded small open models beat unshielded proprietary ones. Cost: shield built once per manual, reused.

## 8. Cost-aware cascades (cheap check first, expensive fallback)
Route each step to a light or heavy checker by risk. Few agent-policy papers do this explicitly; it is mostly in safety guardrails.

- **FinHarness** · https://arxiv.org/abs/2605.27333 · 2026
  Query monitor + tool monitor; Cascade module aggregates per-step risk, routes to lightweight or advanced LLM judge; risk evidence fed back for refuse/re-plan.
  FinVault: ASR 38.3% → 15.0%, benign approval 41.1% → 39.3%.
  Cost: **4.7× fewer advanced-judge calls** than always-advanced.
- **When in Doubt, Cascade** · https://arxiv.org/abs/2407.06323 · 2024
  Guardrail model built via synthetic contrastive data (300K samples); title framing is cascade. "Competitive performance at a fraction of the compute." Not agent-specific.

## 9. Fact / state ledgers (structured memory of what was observed)
Agent or auditor keeps a structured record of observed facts; checks run against that record, not the raw transcript. Closest neighbor to a fact-based guard.

- **LedgerAgent** · https://arxiv.org/abs/2606.20529 · 2026
  Ledger of observations drafts tool calls; deterministic controller checks each env-changing call against recorded facts + policies.
  8 domains (τ²-bench, τ-Trait, ThinkingBox): pass^1 35.8 → 51.3, pass^4 16.6 → 28.9. Training-free; competitive with fine-tuned agents. **Direct competitor.**
- **Write Once, Check Many** · https://arxiv.org/abs/2610.24483 · 2026
  Writer model turns trajectory into a policy-independent ledger; reader model checks any policy against ledger only.
  900 traj. (SHADE-Arena, τ-bench, τ²-bench). 12B reader on ledger ≥ 12B on full traj.; beats 31B on multi-fact policies (AUC .777 vs .713). Rule-based extraction better for some single-action policies. Misses evidence in long tool outputs.
  Cost: ~5× fewer tokens for 8 policies, incl. ledger writing.

## 10. Post-hoc auditing and spec extraction (evaluation side)
Not runtime guards, but they produce policy checks or violation finders reusable as test oracles.

- **Willful Disobedience (AgentPex)** · https://arxiv.org/abs/2603.23806 · 2026 (CAIS)
  Extract behavioral rules from agent prompts; check traces against them. 424 τ²-bench traces; finds violations outcome-only scoring misses. Code: github.com/microsoft/agentpex.
- **PROBE** · https://arxiv.org/abs/2610.22124 · 2026
  RL-trained (GRPO/DPO/GFlowNet) auditor plays a realistic user to elicit policy violations. Finds more violations than zero-shot adversaries, even when much smaller than the target.

---

## Relevance to a cheap fact-based guard

- **Strongest competitors:** LedgerAgent (fact ledger + deterministic check, τ²-bench, training-free, +15.5 pass^1) and the Temporal I/O Logic monitor (LLM → propositions → automaton). Both share our "LLM extracts facts, code decides" split. Compare head-to-head on τ²-bench where possible.
- **Evidence for our design:** "When Evaluators Disagree" shows LLM judges pass 6–11 of 11 forbidden writes; a zero-LLM write check catches all. The TIOL monitor finds *all* its errors come from grounding. So the gap is in fact extraction, not reasoning. Spend effort there.
- **Borrow: cheap-first cascade.** FinHarness routes by per-step risk; 4.7× fewer heavy-judge calls. Pattern: deterministic fact check first → small LLM only when facts are missing or ambiguous → big LLM rarely.
- **Borrow: gate only mutating calls.** SABER shows non-mutating deviations barely matter; mutating ones cut success odds 92–96%. Run the guard only on writes; reads are free.
- **Borrow: obligations, not just prohibitions.** ObligationGuard: missed required actions are ~2× as common as forbidden ones. Add "must-have-done-X-before-Y" facts (e.g. confirmation, identity check).
- **Borrow: write-once ledger.** "Write Once, Check Many": extract facts once per trajectory, reuse across all policies → ~5× token saving. Fits a fact cache shared by many predicates.
- **Complementary (prevention side):** SOP/state-machine agents (JourneyBench, Compile-then-Page) and prompt-side rule injection (IRMA, CAPO) cut violations before the guard sees them. Guard stays as the backstop.
- **Complementary (training side):** policy CPT, PA3, EigenData/EdgeGen improve the base agent; our guard's verdicts or predicates could serve as verifiable rewards (as AgentLTL does with its score).
- **Less relevant:** Guard-model classifiers (ToolSafe, AgentDoG, TACIT) target harm/injection, not business rules; useful only as a cheap first-stage filter or as a probe-style idea (TACIT: read hidden states for near-zero-latency checks).
- **Test oracles:** AgentPex rule extraction and PROBE adversarial auditors can generate violation cases to stress our guard.
