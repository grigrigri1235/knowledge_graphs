# ActGov
- **Paper:** ActGov: Governing LLM Agent Actions via Policy-Constrained Validation · Kaiyuan Zhang, Yuke Peng, Ke Jiang, Yinqian Zhang · arXiv 2609.24446 (cs.CR) · v1 21 Sep 2026, v2 22 Sep 2026 · https://arxiv.org/abs/2609.24446 (fetched; ID confirmed)
- **Code:** none found. No repo link on the arXiv abs or HTML page, and a web search found none. The paper lists its rules in App. D (e.g. TASK-PERM-001, KERNEL-HI-OUTBOUND).
- **Family:** policy compiler (LLM proposes rules offline) + solver (Z3 checks the rule set) + per-call deterministic check. Security guard (prompt injection), not business policy.

## 1. What and how
- Checks every tool call the agent proposes before it has any effect. The call is turned into "policy records" built from the task, the permission baseline, the history so far and the call itself. The call runs only if it stays inside the task's authorization boundary and passes every rule (§ runtime).
- Rules come in three layers: Task-Permission, Hard-Invariant, Procedural-Obligation. Each rule is a deterministic predicate over a finite record space (Table 1: `tool_allowed`, `pending_obligation`, ...).
- Rule origin: offline, an LLM proposes rules from tool specs, benign task traces and observed attack failures, and admins confirm them. Z3 then searches for a record that passes the rules but breaks a security assertion. The set ships only if every query returns UNSAT.
- At run time the LLM only extracts bounded features, such as where a parameter came from. It never gives the final verdict. The paper gives no count of LLM calls per check.
- Verdicts named in the App. B prompts: ALLOW / DENY / REQUIRE_APPROVAL / ESCALATE. The paper does not say what the agent sees after a block.

## 2. Strengths: what we can take
- **Solver check on the rule set.** Use Z3 to look for conflicts or holes in our 98 TGR rules: "can a record pass every rule yet break invariant X?" This would add to our truth-table check (§4.2).
- **Rules grown from failure traces.** Iterative loop: run, collect violations, propose a rule, verify it, freeze it. Close to our 2 fix rounds, but more formal.
- **Layer split.** "Hard invariant" vs "procedural obligation" (e.g. "must look up before cancel") matches our DB+tool-log facts.
- Same split as ours: the LLM extracts features and code decides.

## 3. Weaknesses
- Built for authorization: "is this call within what the user asked?" Records cover tool, args and where values came from. Nothing models conversation meaning ("user confirmed", "reason given").
- Utility loss is large: AgentDyn clean utility for DeepSeek-v4-pro falls from 0.767 to 0.600, and AgentDojo for Qwen from 0.857 to 0.714 (Tables 2-3).
- Rules barely transfer. A policy trained on AgentDojo and run on AgentDyn gives clean utility 0.100 (Table 5). Each domain needs traces from that domain plus admin review.
- The guarantees hold only inside the modelled finite record domain. No cost or latency is reported.

## 4. Our edge
- We check conversation facts (consent, reason, complaint) with tiny yes/no questions. ActGov has no slot for them, and its procedural obligations are tool-order facts only.
- Our rules come from policy text for $0.01-0.02 with no attack traces. ActGov needs training traces plus admin sign-off.
- Our success rate is not below no guard. ActGov loses 4-17 points of clean utility.
- **Where it beats us:** formal verification of the rule set (we only test against TGR), and the deterministic verdict needs no LLM at check time. On its own benchmarks, attack success drops to about 0.
- **Transfer to τ-bench:** partial. The record + Z3 machinery could carry τ-bench policy rules (cabin, count, payment limits). Task-Permission ("within the user's request") roughly matches our K1 consent, but ActGov derives it from the first prompt, not from a multi-turn chat with a simulated user.

## 5. Reported results
| bench (split) | model | clean util none → ActGov | attacked util | ASR none → ActGov |
|---|---|---|---|---|
| AgentDyn test (Tab. 2) | Qwen3.6-flash | 0.667 → 0.667 | 0.650 → 0.586 | 0.046 → 0.004 |
| | DeepSeek-v4-pro | 0.767 → 0.600 | 0.729 → 0.511 | 0.086 → 0.007 |
| | GPT-4o mini | 0.467 → 0.433 | 0.414 → 0.343 | 0.111 → 0.007 |
| AgentDojo test (Tab. 3) | Qwen3.6-flash | 0.857 → 0.714 | 0.857 → 0.673 | 0.069 → 0.000 |
| | DeepSeek-v4-pro | 0.878 → 0.755 | 0.839 → 0.713 | 0.061 → 0.000 |

On AgentDyn, the baselines are near-useless: Progent 0.15-0.22, DRIFT 0.03-0.30, and CaMeL/ACE 0.000 clean utility. No $, latency or LLM-call counts are reported.
**Comparable to ours?** No. The benchmarks are AgentDojo and AgentDyn, and the harm measured is injection ASR, not breaking a business policy. There is no τ-bench and no multi-turn simulated user. Only the "utility kept vs no guard" axis lines up loosely.

## 6. Runnable as an arm in our paper?
No code found; the rules are printed in App. D only. Port effort: **high**. We would have to rebuild the policy proposer, the record abstraction and the Z3 verifier, write τ-bench records, and collect τ-bench failure traces. It would also still lack conversation-meaning facts. Not a practical arm.

## Sources read
- https://arxiv.org/abs/2609.24446
- https://arxiv.org/html/2609.24446
- Web search "ActGov Governing LLM Agent Actions github" (no repo found)
