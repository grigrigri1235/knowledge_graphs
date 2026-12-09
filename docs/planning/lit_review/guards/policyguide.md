# PolicyGuide
- **Paper:** PolicyGuide: From Guarding One Action to Guiding the Whole Workflow for Policy-Compliant LLM Agents · Seongjae Kang, Taehyung Yu, Sung Ju Hwang (same team as PolicyGuard) · arXiv 2608.19861 · v1 2026-08-20, v2 2026-11-09 · NeurIPS 2026 **workshop** poster ("Who Verifies the Agents?") · https://arxiv.org/abs/2608.19861 (confirmed by fetch)
- **Code:** https://github.com/erjui/PolicyGuide · **no LICENSE file** · 3 commits; created 2026-08-21, last push 2026-10-05 (GitHub API; licence: null) · generated workflow graphs **not** in repo
- **Family:** policy compiler (LLM → workflow graph) + LLM verifier guiding at each user turn + code gate on writes. Hybrid.

## 1. What and how
- What it is: follow-up to PolicyGuard. Not just "block one bad action" but "steer the whole procedure" (identity check, eligibility, confirmation, in order).
- Offline: GPT 5.4 compiles each domain policy into one flat workflow graph (nodes: agent_action, user_input, tool_call, tool_authorization, decision, subflow; each with actor + satisfying condition). Schema/reachability checks; authors checked graphs vs policy, did not edit.
- Online: verifier fires **before the agent answers each user turn**, plus after an intercepted unauthorized write. Code (not LLM) keeps request state and the write gate.
- Mode is **advisory**: first unauthorized write per user-turn region is removed, then corrective guidance; gate re-arms next user turn.
- Verifier = agent's model family, temp 0. Rule cost: zero human authoring.

## 2. Strengths: what we can take
- State kept in code, judgments by LLM: same split as ours, but at workflow level.
- Proactive guidance per turn (tell agent the next step) rather than only block-on-write. Big telecom gain shows procedure-tracking matters for long workflows.
- Process audit metric (Step-TCR, Trace-TCR, process-valid rate) is a better harm lens than single-call violations.

## 3. Weaknesses
- Costly: ~7.4-11.5 verifier calls/task, $0.34-0.56/task guide cost, wall time 5.5-5.8× baseline (App. D).
- Advisory gate is one-shot: repeating the write bypasses it (Limitations). Fail-open on errors.
- One frozen GPT-authored graph per domain; untested across seeds. Node judgments probabilistic.
- Workshop paper; 4 trials per cell; other agent families on airline only.

## 4. Our edge
- Cost: our per-conv guard ~$0.0005-0.0007 vs their ~$0.40 (orders of magnitude, different setups).
- Hard block with deterministic code facts and an escape route; theirs can be bypassed by retrying.
- Where IT beats US: whole-workflow guidance (ordering, skipped steps) we do not model; automatic graph authoring; big gains on telecom (0.19 → 0.61) where per-call guards (incl. PolicyGuard) do ~nothing.

## 5. Reported results (τ²-bench, GPT 5.4 agent+verifier, Pass⁴, Tab. 1)
| domain | ReAct | ToolGuard | PolicyGuard | PolicyGuide |
|---|---|---|---|---|
| airline (50) | 0.460 | 0.520 | 0.580 | 0.620 |
| retail | 0.596 | — | 0.605 | 0.614 |
| telecom | 0.193 | — | 0.202 | 0.614 |
- Airline, other agents (Tab. 4): Sonnet 4.6 0.720/0.780/0.780; Gemini 2.5 Pro 0.480/0.600/0.680 (ReAct/PolicyGuard/PolicyGuide).
- Adversarial users (CRAFT, 20 airline tasks): attack success 0.087 vs PolicyGuard 0.125, ReAct 0.200 (§5.1).
- Telecom process-valid rate 56.2% vs 13.1% PolicyGuard, 17.5% ReAct (Tab. 5).
- **Comparable to ours?** No: τ² (README pins tau2 commit c42db6c), Pass⁴, frontier models, telecom heavy. No harm metric like our "unexpected write".

## 6. Runnable as an arm in our paper?
- Code yes, τ² only; graphs must be regenerated (GPT 5.4 calls). Licence: none → ask authors.
- Port to τ-bench v1: **med**. Needs per-user-turn hook (not just pre-tool), graph generation on v1 policy, runner swap. Expensive to run (5×+ wall time).

## Sources read
- https://arxiv.org/abs/2608.19861
- https://arxiv.org/html/2608.19861 (full text incl. App. D)
- https://neurips.cc/virtual/2026/172959
- https://github.com/erjui/PolicyGuide (README)
- https://api.github.com/repos/erjui/PolicyGuide (pushed_at, licence)
