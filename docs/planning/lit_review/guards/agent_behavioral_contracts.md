# Agent Behavioral Contracts (ABC / AgentAssert)
- **Paper:** *Agent Behavioral Contracts: Formal Specification and Runtime Enforcement for Reliable Autonomous AI Agents* · Varun Pratap Bhardwaj (Accenture; single author) · arXiv 2602.22302v1 (only version) · 25 Feb 2026 · https://arxiv.org/abs/2602.22302. Also on Zenodo 10.5281/zenodo.18775393 (the preprint PDF only, CC BY-NC-ND 4.0). Paper marked "Patent pending".
- **Code:** https://github.com/qualixar/agentassert-abc · **AGPL-3.0** (commercial licence offered; patent pending) · last push 2 Oct 2026 · 7 stars · PyPI `agentassert-abc` (not `agentassert`, a different project). The seed's "no GitHub seen" is outdated.
- **Family:** Design-by-Contract / runtime assertion checker over a caller-supplied state dict (+ drift statistics).

## 1. What and how
- Contract C = (Preconditions, hard/soft Invariants, hard/soft Governance, Recovery) (Def. 3.1, §3.1).
  - Hard = safety, never violate. Soft = may break briefly if recovered within k steps (bounded liveness, Remark 3.2).
  - Recovery maps a soft violation to ≤k_max corrective actions, else "RecoveryFailed" goes to a human/orchestrator.
- ContractSpec: YAML DSL, `check: {field, op, value}` predicates (14 operators per README) + sandboxed expressions (§5).
- AgentAssert evaluates predicates "at each agent action" (§2.3) against "the current observed state" (§5).
- **Key catch, L1 (§8.2):** "The framework does *not* compute these features from raw agent output." Fields like `tone_score` and `pii_detected` need "a separate machine learning pipeline". The caller supplies every signal; README: "Your application supplies the signals and places the check at the action boundary."
  - Repo example, `contracts/examples/ecommerce-order-management.yaml`: hard invariant `output.unauthorized_refund_issued equals false`. All policy meaning sits in who sets that boolean.
- Block vs detect: the paper says the layer is meant to "detect—not prevent—violations". Hard violations are "logged without recovery attempts" (§5 / §7.1.1). The README says a hard violation "can raise `ContractBreachError`", and the MCP guard denies the tool so it "never reaches the server". So blocking is possible in code, not in the paper's experiments.
- Recovery in experiments: LLM re-prompt, ≤1 retry per turn (§5.4, §7).
- Who writes contracts: "deployers" / "contract authors", by hand in YAML (§2.3, §8). No LLM compilation from policy text. The repo ships 12 hand-written example contracts.

## 2. Strengths: what we can take
- **Hard vs soft split with a recovery window.** Our verdict is binary (allow/block + fix-it message). A "soft" class (e.g. tone, missing disclosure) that triggers re-prompt instead of block could fit our reply rules (K12 compensation offer).
- **Recovery taxonomy** (§5.4): prompt fix → reduce autonomy → human escalation → terminate, with fallback chains and attempt limits. We have a single escape (after 2 question blocks, allow human transfer). Their ladder is a cleaner way to describe ours.
- **Reliability index Θ and drift D (JSD over action distribution)** as session-level health metrics. Cheap, no LLM. Could be an extra monitor stat; not core.
- **MCP proxy mode** (README): wrap any MCP server, deny `tools/call`. A good deployment story to mention.
- **Overhead <10 ms per action** for ≤100 constraints (§5.3, Remark 4.16): this is the pure rule check, comparable to our code facts.

## 3. Weaknesses
- **L1: no fact extraction.** Every interesting signal is assumed given. The conclusion admits the current implementation "relies on heuristic state extraction from LLM outputs". In the experiments, **a GPT-4o-mini judge did all constraint evaluations** (§7.1.2). So in practice it is an LLM judge per constraint, wrapped in YAML.
- **L6: benchmark circularity.** AgentContract-Bench checks the engine "against synthetic execution traces with pre-annotated ground-truth violations" (§8.2). The 1.0000 detection accuracy (Table 4) is therefore by construction.
- Soft-violation results compare contracted vs uncontracted agents that have no detector at all. "5.2-6.8 violations the baseline misses" means the baseline has no monitor, not that ABC finds real harm.
- Hand-written contracts; no policy-to-contract compiler; effort not measured.
- Theory leans on strong assumptions: an OU Gaussian model for a [0,1] JSD (Remark 4.2); independence in Lemma 3.10.
- Single author, preprint, patent-pending, AGPL: legal friction for reuse.

## 4. Our edge
- **We set the facts; they assume them.** Our 66 facts are filled by code (40) or code + tiny yes/no question (26), with quotes verified by code. ABC's equivalent is a caller pipeline or a GPT-4o-mini judge per constraint.
  - Conversation facts like "user confirmed", "user's reason", "complaint about delay" are exactly what ABC leaves to the caller (L1).
- **Rules from policy text, auto, $0.01-0.02** (via TGR). ABC: hand YAML per domain.
- **Measured on a real benchmark with task success + harm** (τ-bench v1, live agents). ABC: synthetic traces + own scenarios, no τ-bench.
- **Where ABC beats US:** soft constraints with recovery (we only block); session drift/Θ metrics; multi-agent composition theory; framework adapters (LangGraph, CrewAI, OpenAI Agents SDK, MCP guard); a real pip package.

## 5. Reported results
- AgentContract-Bench (§6-7): 200 scenarios. 5 agent domains × 20 (financial advisory, customer support, code generation, research synthesis, healthcare triage), + 50 governance stress + 50 composition (loan pipeline). Synthetic 5-8 step traces, "does not involve live LLM inference".
  - Table 4: detection accuracy 1.0000 in every domain. Overall Θ 0.9541. Composition: C_hard 0.8603, C_soft 0.7532.
- Live experiments E1-E4 use a **financial-advisory contract**. One read pass said customer support is named only as future work. Reconciled: it exists as synthetic bench scenarios, but no live run uses it.
  - Models: GPT-5.2, Claude Opus 4.6, DeepSeek-R1, Grok-4 Fast, Llama 3.3 70B, Mistral Large 3, GPT-4o-mini (also the judge); 1,980 sessions.
- E1 (Table 9): soft violations detected 6.15/session contracted vs 0.10 uncontracted. C_hard 0.973 vs 0.961. Θ 0.908 (Mistral Large 3) to 0.956 (Llama 3.3 70B). Abstract: hard compliance 88-100%; p<0.0001, Cohen's d 6.7-33.8.
- E2 recovery (Table 11): GPT-5.2 1.00, Opus 4.6 1.00, Llama 0.50, Mistral 0.17. Abstract: drift D* < 0.27.
- Cost: E1 $3.09 / 420 sessions; E2 $7.22 / 240 sessions (~$0.03/session); E3 $3.67 / 720 sessions. These include the agent + judge, not the guard alone. Overhead <10 ms/action, excluding the judge.
- τ-bench / τ² / τ³: none. The seed note "used as a τ²-bench baseline by Soteria" is [not read], unverified.
- **Comparable to ours?** No. Different benchmark (own, synthetic), different harm notion (contract violations by an LLM judge vs our unexpected DB writes), no task success. The <10 ms figure excludes signal extraction, which is the expensive part we optimize.

## 6. Runnable as an arm in our paper?
- Code: yes, pip `agentassert-abc`, generic adapter + MCP guard. Licence AGPL-3.0: fine for running as a research baseline, but do not vendor it into our code.
- Domains: 12 example contracts incl. `ecommerce-customer-service`, `ecommerce-order-management`, `retail-shopping-assistant`, `customer-support`, `telecom-customer-support`. None is τ-bench airline/retail.
- Port effort: **medium-high**. The engine is trivial to call, but we would hand-write τ-bench contracts (or translate TGR's 98 rules to YAML) **and** supply every signal. If we supply signals with our own facts, it becomes our method in YAML. If we supply them with an LLM judge, it is TGR in YAML. An honest arm = "ABC + GPT judge per constraint", as in their §7.1.2.
- Verdict: low value as a separate arm; cite as "contract runtime that assumes facts are given". Port only if a reviewer asks.

## Sources read
- https://arxiv.org/html/2602.22302 (full text, 3 parts: 0-100k, 100k-200k, 200k-end; §7.3.6 cost subsection not seen)
- https://export.arxiv.org/api/query?id_list=2602.22302 (version/date)
- https://zenodo.org/api/records/18775393 (record: PDF only, CC BY-NC-ND 4.0)
- https://qualixar.com/products/agentassert (product page: AGPL, GitHub link)
- https://github.com/qualixar/agentassert-abc (README, API metadata, `contracts/examples` listing, `ecommerce-order-management.yaml`)
- https://pypi.org/pypi/agentassert/json (confirmed it is an unrelated package)
