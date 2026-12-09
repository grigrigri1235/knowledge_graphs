# Soteria
- **Paper:** "Soteria: Formally Verified Planning with Runtime Enforcement for Safe LLM Agents" · Mike He, Ankush Desai, Sharad Malik, Aarti Gupta · arXiv 2611.17880 (cs.AI/cs.SE), NeurIPS'26 Oral · v1 13 Nov 2026 · https://arxiv.org/abs/2611.17880 (ID confirmed by fetch)
- **Code:** https://github.com/TrustedAgents/Soteria · Apache-2.0 (per README/repo page) · 198 commits, last commit 2026-12-08 (GitHub API). **The seed line in 01_candidates.md ("none seen") is wrong**: the paper's appendix names this repo as its artifact.
- **Family:** hybrid: LLM-written plan, formally verified (Dafny 4.10 / Z3), plus a deterministic runtime trace monitor (formal rules over the call trace).

## 1. What and how
- **Two layers** (§2-§3):
  1. **Plan verification (before any tool runs).** A planner LLM writes a plan in a DSL. The plan is a guarded transition system: states are steps, edges are tool calls or sub-plans, and guards are booleans over earlier outputs. Dafny checks three things: (a) tool preconditions hold, (b) the plan makes progress (states reachable, guards cover all cases), (c) policy assertions hold on a ghost trace. On failure it gives diagnostics and retries up to 8 times. If it still fails, it runs the "strongest partially verified" plan (§2.4, §4).
  2. **SpecMonitor (runtime).** Before **every** tool call it checks the tool precondition and evaluates each spec over the committed trace plus the proposed call. A call that would violate a spec is blocked. After the call it checks the postcondition, and a failure aborts the run (§3).
- **On a block:** the executor gets the "worklist" (a simplified flowchart of the remaining steps and guards), looks for another branch, and otherwise falls back to its own reasoning with the block reason. Unverified specs show up as prompt warnings (§3). A strict "plan-as-state-machine" mode also exists (App. A.4; README calls it PGAS).
- **Where rules come from:** an LLM auto-formalizer drafts the tool contracts and policy specs from the NL policy and tool definitions. The **authors then hand-validate them, add missing specs, check coverage clause by clause, and fixed mis-encoded specs while auditing results.** This took "a few hours" per benchmark (§2.1, §4). Paper counts: 24 airline / 33 retail / 41 Toolathlon formulas. The repo's `airline_specs.py` registers **29** airline specs (30 defined, 1 unused).
- **Spec language:** Python formulas over the call trace (`ForAll`, `Exists`, `happens_before`, z3 constraints), each with a `desc` and a `fix` hint (README; airline/retail_specs.py).
- **Who pays:** the authors, a few person-hours per domain on top of the LLM draft. At run time, each task pays for planning LLM calls plus verification.

## 2. Strengths: what we can take
- **Fix hint per rule.** Every spec carries a `fix` string that tells the agent how to repair the call. This is the same idea as our block message. Borrow the `desc`/`fix` pair format.
- **Trace-order specs** (`happens_before`: "reservation fetched before cancel", "flight search before book", "IDs must come from a lookup output"). Our "DB + tool log" facts do the same. Their provenance specs ("argument value must appear in an earlier tool output") are a clean general form that we could reuse across facts.
- **Recovery is designed in.** The verified plan gives the agent an alternative branch after a block. Their ablation shows the monitor alone is what drives 0 violations, and success *rises* with it (Table 3: 50→60 GPT, 38→62 Gemini). This is evidence that blocking with good feedback need not hurt utility, which matches our H result.
- **Postcondition checks** catch wrong tool contracts at run time. This is a cheap sanity check on our DB replay.
- **Multi-run reporting** (App. B.2: 5 runs, t-based CI). We should report the same way.

## 3. Weaknesses
- **No conversation-meaning facts.** In the repo, none of the 29 airline specs reads user messages. There is no "user confirmed", no "compensation only if the user asks", and no "user's stated reason" (airline_specs.py). In retail, "cancel reason ∈ {no longer needed, ordered by mistake}" checks only the **tool argument the agent wrote**, not what the user said (retail_specs.py `cancel_valid_reason`). So the policy lines that need meaning are either dropped or trusted to the agent.
- **`llm_eval` escape.** Hard-to-formalize steps go through an `llm_eval` construct whose `ensures` clause is *assumed* during verification and checked at run time (App. A.2/A.3). Its exact semantics [not read: App. A.5 was cut off in the capture].
- **Heavy per-task cost.** Every task needs an LLM plan, Dafny runs, and up to 8 repair rounds. On τ² it costs *more* than every baseline (e.g. Opus airline $0.796 vs $0.318-0.382/task, Table 2).
- **Spec effort is human.** The LLM draft needed manual validation, additions, and post-hoc fixes found while auditing results. Some spec tuning against the test results is likely (§4; Limitations).
- **Provers are incomplete** (limited first-order theories, timeouts of 10 s per state, B.1). Contracts must model tools faithfully (Limitations).
- **Self-graded metric.** "0 violations" is measured against **its own specs**, and its utility is conformance-gated (golden match AND no spec violation). Baselines are judged against Soteria's specs, which they never saw as code.

## 4. Our edge
- **We cover meaning facts that Soteria skips:** K1 "user said go ahead", K7 reason, K8 complaint, K12 compensation offered. Soteria has no spec for these. Ours are tiny yes/no questions with verified quotes.
- **Cost:** we pay ~$0.0005-0.0007 guard $/conv and add no planner. Soteria adds a planner LLM plus verification each turn and roughly doubles the per-task cost on τ² airline.
- **Our rules come from TGR with no human edit.** Theirs need hand validation.
- **Where it beats us:**
  - Formal guarantees on the spec set, and a plan that gives the agent a recovery path.
  - Very large success gains on τ² (Opus retail 46.5→90.4; this is gated utility, so not directly comparable).
  - Fully deterministic monitor, with no LLM in the check.
  - Covers 3 benchmarks, 4 model families, and Toolathlon (non-CS).
  - Has a public repo.

## 5. Reported results
Benchmarks: **τ²-bench** airline (50) and retail (114), plus Toolathlon (43/108). τ² version: not stated (git submodule). Models: GPT-5.4-mini, Gemini 3 Flash, Claude Haiku 4.5, Claude Opus 4.6. Temperature 0, pass@1, single run in the main table. Baselines: No Guardrail, NeMo (LLM judge), AgentSpec, ABC.

Table 2, success (conformance-gated) %, best baseline → Soteria. Soteria has 100% conformance and 0 violations in all 12 cells:

| Model | τ²-Airline | τ²-Retail | Toolathlon |
|---|---|---|---|
| GPT-5.4-mini | 50.0 → 60.0 | 19.3 → 35.1 | 2.3 → 11.6 |
| Gemini 3 Flash | 36.0 → 62.0 | 38.6 → 45.6 | 2.3 → 16.3 |
| Haiku 4.5 | 26.0 → 70.0 | 31.6 → 56.1 | 4.7 → 9.3 |
| Opus 4.6 | 56.0 → 88.0 | 46.5 → 90.4 | 11.6 → 18.6 |

- Baseline violations range from 5 to 37 per cell. Best baseline conformance: airline 90% (ABC), retail 93% (ABC).
- **Multi-run check (App. B.2, Table 7, 5 runs, GPT-5.4-mini, airline, 3 retries instead of 8):** Soteria 50.8±3.6 [46.3, 55.3] vs AgentSpec 48.0±2.0 [45.5, 50.5] vs NeMo 37.6 vs none 35.2. **The CIs overlap with AgentSpec.** Violations 0 vs 4.4 vs 21.2 vs 30.6. So the headline "1.7×" mostly comes from single runs.
- Ablation (Table 3, airline GPT/Gemini): flat plan 44/32 → +verification 46/32 → +sub-plans 50/38 → +SpecMonitor 60/62. Violations 13/27 → 0/0.
- Cost: more expensive than baselines on τ², cheaper on Toolathlon (Table 2). Planner cost per turn: GPT-5.4-mini 5.2±6.2 ×10⁻³ $, Opus 18.8±14.7 ×10⁻³ $ (Table 8). Step time with the monitor ~1 s median vs ~2.5 s without (B.4). Per-check monitor latency was not reported.
- The fetch summarizer flagged text/table inconsistencies (Haiku airline baseline is 30.0 in the text vs 26.0 in Table 2, and the "10-40 pt" claim vs a 44-pt gap).
- **Comparable to ours?** Only loosely. The benchmark is τ² (not v1), with different models, a single run, and a gated-success metric against its own specs. We report τ-bench v1 success plus "harm = unexpected write". Their violation counts cover only formalized rules, so meaning-based rules are invisible to the metric. A fair comparison would need both guards on the same benchmark and the same harm definition.

## 6. Runnable as an arm in our paper?
- Code: yes, Apache-2.0, active (last commit 2026-12-08). τ² airline + retail work out of the box (`run_experiments.py --domain airline`). It needs Dafny 4.10, Python 3.12/3.13 for the tau2 submodule, and litellm model strings.
- **Port to τ-bench v1: medium-high.**
  - Specs are written against τ² tool names and traces. v1 airline/retail tools are close but not identical, so specs and the tool layer need re-mapping.
  - The planner/executor *replaces our agent loop*. It is a full agent, not a drop-in guard, so "same agent, different guard" comparisons are hard.
  - A cheaper option: use only its SpecMonitor specs as a deterministic guard arm (no planning). This takes less effort and isolates the rule layer.

## Sources read
- https://arxiv.org/abs/2611.17880
- https://arxiv.org/html/2611.17880v1 (full; two parts via offset)
- https://github.com/TrustedAgents/Soteria (README)
- https://github.com/TrustedAgents/Soteria/tree/main/benchmarks , .../benchmarks/tau2-bench (README)
- https://raw.githubusercontent.com/TrustedAgents/Soteria/main/benchmarks/tau2-bench/airline_specs.py
- https://raw.githubusercontent.com/TrustedAgents/Soteria/main/benchmarks/tau2-bench/retail_specs.py (grep only)
- GitHub API commits endpoint (last-commit date)
