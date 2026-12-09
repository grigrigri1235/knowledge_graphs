# 01 — Candidate deterministic tool-call guards (new to us)

Date: 2026-12-08. Read-only web search. Every listed source was fetched (abstract or HTML), unless marked otherwise.

## Inclusion rule
The method checks an agent's tool calls **before they run**, using rules, code, formal logic, a policy compiler, or a solver. An LLM may help (compile the policy, answer a sub-question), but the allow/deny decision is **not one LLM judge**.
Policy compliance (business rules, customer service, τ-bench style) ranks first. Security guards (prompt injection, info flow) count too and are tagged **[SEC]**.
Already known, excluded: ToolGuard, FORGE, LeanGuard, NOMOS, Reason Less Verify More, solver-aided policy checker, Agent-C, AgentSpec, Progent, CaMeL, PolicyGuard, ShieldAgent, GuardAgent, PolicyGuide.

## Search queries used
1. deterministic policy enforcement LLM agent tool calls runtime verification τ-bench
2. arXiv 2025 LLM agent tool call guard formal verification SMT policy compliance customer service
3. arXiv runtime enforcement temporal logic LLM agent actions pre-execution check rules
4. "Policy Compiler for Secure Agentic Systems" arXiv
5. LLM agent business rules guardrail Datalog OR Prolog tool call validation airline retail benchmark
6. tool-using agent pre-execution checker standard operating procedure SOP compliance deterministic arXiv 2026
7. tau2-bench guard tool call verifier policy rules compiled code LLM agent 2026 arXiv retail airline telecom
8. information flow control LLM agent tool calls deterministic policy FIDES OR "AgentArmor" OR Conseca arXiv
9. "Agent Behavioral Contracts" LLM agents runtime enforcement arXiv
10. LLM agent tool call authorization policy-as-code Cedar OR OPA OR Rego deterministic enforcement arXiv
11. Conseca contextual agent security deterministic enforcement LLM generated policies arXiv
12. neuro-symbolic guardrail tool-calling agent policy adherence preconditions verified before execution tau-bench 2026

## Included (ranked, max 6)

| # | Name | Link | Year | Method (one line) | Benchmark(s) | Code | Why relevant to τ-bench-style policy guards |
|---|------|------|------|-------------------|--------------|------|------|
| 1 | **Soteria**: Formally Verified Planning with Runtime Enforcement | arxiv.org/abs/2611.17880 | 2026 (NeurIPS'26 oral) | Agent writes a structured plan; Dafny/Z3 verify it against tool contracts + policy before any tool runs; a runtime SpecMonitor checks each call's preconditions and blocks violations. | τ²-Airline (50), τ²-Retail (114), Toolathlon (43) | none seen | Same benchmark as us. Baselines: NeMo Guardrails, AgentSpec, ABC. Reports 1.7x task success of best baseline, 0 violations. Direct competitor. |
| 2 | **Symbolic Guardrails** ("Don't Make Models Guess Security and Safety") | arxiv.org/abs/2604.15579 | 2026 | Hand-written symbolic guardrails that wrap tool APIs: argument validation, schema limits, user confirmation; reject non-compliant calls. Claims 74% of policy requirements are symbolically enforceable. | τ²-Bench-Verified airline, CAR-bench, MedAgentBench | github.com/hyn0027/agent-symbolic-guardrails | τ²-airline: unsafe runs 52%→0% (GPT-4o), pass^1 0.36→0.48. Strong hand-coded baseline and a "what share of the policy is enforceable" taxonomy. |
| 3 | **Autoformalization of Agent Instructions into Policy-as-Code** | arxiv.org/abs/2606.26649 | 2026 | LLM generator-critic loop compiles prompts, MCP tool descriptions, and NL policy docs into formally verified Cedar policies; Cedar decides per tool call. | MedAgentBench | none seen | Closest to an "LLM compiles, engine decides" pipeline for business-rule policies. Not on τ-bench. Pre-execution check implied, not stated in abstract. |
| 4 | **Agent Behavioral Contracts (ABC / AgentAssert)** | arxiv.org/abs/2602.22302 | 2026 | Design-by-Contract for agents: preconditions, invariants, governance rules in a YAML DSL (ContractSpec); runtime library, <10 ms per action. | AgentContract-Bench (200 scenarios, 7 models) | Zenodo 10.5281/zenodo.18775393 (no GitHub seen) | Used as a τ²-bench baseline by Soteria. Contract preconditions map onto per-tool policy rules. Caveat: abstract does not confirm pre-execution or deterministic decision; single-author preprint. |
| 5 | **ActGov** **[SEC]** | arxiv.org/abs/2609.24446 | 2026 | Builds a policy set from tool specs, benign tasks, failure traces; SMT counterexample checks on policy updates; at runtime each call is reduced to finite policy records and allowed only if in task scope and all policies hold. | AgentDojo, AgentDyn | none seen | Security target (indirect prompt injection), but the pipeline (learn policy, verify with SMT, deterministic per-call check) carries over to business rules. |
| 6 | **FIDES** (Securing AI Agents with Information-Flow Control) **[SEC]** | arxiv.org/abs/2505.23643 | 2025 | Planner tracks confidentiality/integrity labels on messages, tool calls, results; deterministically enforces IFC policies on consequential actions. | AgentDojo | github.com/microsoft/fides | Info-flow, not business rules. Relevant only for label-tracking design. Shipped in Microsoft Agent Framework (experimental). |

## Near misses (excluded)
1. **PCAS / "Formal Policy Enforcement for Agentic Systems"** (arxiv.org/abs/2602.16708): fits perfectly (Datalog/Soufflé monitor, τ²-airline+retail), but v4 of this paper *is* FORGE (code github.com/sasy-labs/forge). Known.
2. **VIGIL** (arxiv.org/abs/2606.26524): SMT over finite traces, deterministic, but monitors skill traces; abstract does not say checks run before execution; office/ops tasks, not policy benchmarks.
3. **Open Agent Passport** "Before the Tool Call" (arxiv.org/abs/2603.20953) [SEC]: deterministic declarative pre-call authorization, but a spec/authz layer evaluated on social engineering, not policy logic.
4. **Runtime Policy Enforcement for MCP-Based LLM Agents** (mdpi.com/2079-9292/15/13/2829) [SEC]: 5 fixed first-match rules at a Policy Enforcement Point; code github.com/wilesanGH/mcp-pep-agent-security. Too small (custom 30-task set) and label-based, not business rules.
5. **Conseca** "Contextual Agent Security" (arXiv 2501.17070) [SEC]: LLM writes per-context policy, deterministic enforcer checks actions. Workshop prototype (HotOS'25), no benchmark. *Seen in search results only; not fetched.*
6. **When Evaluators of AI Agents Disagree** (arxiv.org/abs/2611.14581): evaluation study on τ²-bench; rule-based commit-boundary evaluator is a scorer, not a guard; its gates had no significant effect. Useful as a cautionary result.
7. **Agentic Behavior Engineering** (arxiv.org/abs/2611.05454): Design-by-Contract *methodology*; release gating, no pre-execution tool-call check described.
8. **ToolRosetta** (arxiv.org/abs/2610.24055): evaluates 11 tool-call guards for surface-form invariance; not a guard itself (mostly LLM guards).
9. **TRAC** (arXiv 2605.16198) and **Pro2Guard** (arXiv 2508.00500): LTL monitoring / probabilistic Markov-chain prediction; predictive or offline, not a deterministic pre-call allow/deny. *Search results only; not fetched.*
10. **Formal RV study on AgentDojo/STAC** (arXiv 2610.09793): offline MonPoly study, not a deployed pre-call guard. *Search results only; not fetched.*

Also seen, not fetched: student ASP guard on τ-bench retail (github.com/Unknown021/PolicyGuard), and small τ²-retail rule-guard repos (github.com/prithsk/aop-guard, github.com/hieucnm/retail-guard). Hobby-scale, but direct τ²-retail rule examples.

## Known guards: confirmed links
| Guard | Link | Status |
|-------|------|--------|
| FORGE (ex-PCAS) | arxiv.org/abs/2602.16708 · github.com/sasy-labs/forge | fetched |
| ToolGuard | arxiv.org/abs/2507.16459 | search hit only |
| Agent-C | arxiv.org/abs/2512.23738 | search hit only |
| Solver-aided policy checker | arxiv.org/abs/2603.20449 | search hit only |
| Reason Less, Verify More | arxiv.org/abs/2607.07405 | search hit only |
| NOMOS | arxiv.org/abs/2610.11030 | search hit only |
| LeanGuard | arxiv.org/abs/2611.02332 | search hit only |
| PolicyGuard | arxiv.org/abs/2606.29225 | search hit only |
| PolicyGuide | arxiv.org/abs/2608.19861 | search hit only |
| AgentSpec | arxiv.org/abs/2503.18666 | search hit only |
