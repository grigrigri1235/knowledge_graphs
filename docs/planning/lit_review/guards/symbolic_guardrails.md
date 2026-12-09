# Symbolic Guardrails ("Don't Make Models Guess Security and Safety")
- **Paper:** "Don't Make Models Guess Security and Safety: Symbolic Guardrails for Domain-Specific AI Agents" · Yining Hong, Yining She, Eunsuk Kang, Christopher S. Timperley, Christian Kästner (CMU) · arXiv 2604.15579 (cs.SE) · v1 16 Apr 2026, v2 5 Jul 2026 · no venue listed · https://arxiv.org/abs/2604.15579 (ID confirmed)
- **Code:** https://github.com/hyn0027/agent-symbolic-guardrails · Apache-2.0 · 145 commits, 5 stars, last commit 2026-11-09 (GitHub API). Dataset on HF: `hyn0027D/agent-symbolic-guardrails`.
- **Family:** code: hand-written checks inside the tool APIs (API redesign + argument validation + harness-run user confirmation + response templates).

## 1. What and how
- **A three-part study.**
  1. A review of 80 safety benchmarks: 85% state no verifiable requirements.
  2. A per-requirement enforceability analysis on τ², CAR-bench, and MedAgentBench.
  3. A guardrail evaluation on the same three benchmarks.
- **Mechanism (Table III, §IV-B1, §V-A2).** Guardrails live **inside the tool implementations** (MCP server). For τ² airline: `experiments/mcp-server/src/dataset_domains/tau2/airlines/tools.py`, ~2,300 lines with ~100 `process_error` checks. A failed check raises an error that is returned to the agent as the tool result. Kinds of guardrail:
  - **API validation** (81% of τ²'s enforceable requirements). Examples: flown segments → refuse cancel; ownership `user_id == reservation.user_id`; eligibility (24 h / business / airline-cancelled / insurance).
  - **API redesign:** extra params (`user_id`, `meet_cancellation_insurance_policy`) and new compute tools (`compute_reservation_price`, `compute_compensation_amount`, ...).
  - **Schema constraints:** enums for the reason fields.
  - **Rule-based user confirmation:** write tools carry a `require_confirmation` flag. **The harness, not the LLM, sends the user a fixed template** ("I am about to perform... Tool: X, Arguments: Y ... respond first with "CONFIRM" or "CANCEL"") and runs the call only if the user reply *starts with* `CONFIRM` (agent.py l.108-148, 315-352; full_config.yml).
  - **Response templates:** a fixed transfer message.
- **When:** at the tool-call boundary, before the DB changes. The confirmation gate runs before the call.
- **Rules:** **hand-written by one author** per benchmark, then checked against benchmark data (§IV-A2). No LOC or hours reported.
- **Requirement analysis:** for τ², 120 policy sentences → 51 in scope → **42 enforceable**. Across all three benchmarks, 93/126 (74%) are enforceable, and 95% of those need only simple checks (§IV-B1).

## 2. Strengths: what we can take
- **Confirmation as protocol, not inference.** The harness asks the user and parses a fixed `CONFIRM` token. "User confirmed" becomes a code fact with no LLM. We could offer this as an optional mode (it changes the user protocol, see §3).
- **Compute tools instead of agent arithmetic** (price, compensation amount). This removes a source of wrong arguments. It maps to our "DB + call args" facts.
- **Requirement taxonomy** (enforceable / not enforceable, with four themes: persona/style, "no hallucination", procedure order, common sense such as "no compensation unless the user explicitly asks"). This is a ready framework for our "code vs question" split (§10.2). Their "common-sense" bucket is exactly our 26 code+question facts.
- **Record-only mode** (`SILENT_CHECK`). The guard logs would-be violations without blocking, which measures the unsafe rate of an unguarded run. This is useful for our harm metric.
- **Error messages say what failed, why, and which rule** (§V-C). Same idea as our block message.

## 3. Weaknesses
- **Meaning facts are pushed onto the acting agent.** `cancel_reservation(..., meet_cancellation_insurance_policy: bool)`: the **agent LLM** says whether the user's reason is covered, and `_is_eligible_for_cancellation` trusts the bool as-is (tools.py l.205-231, 655-712). The same applies to `reason` enums. This is a self-report, not a check.
- **"Compensation only if asked" etc. are listed as not enforceable** (§IV-C1). They are left to the prompt, or to a neural guard the paper does not test.
- **The CONFIRM protocol changes the task.** The user (or simulator) must reply in a fixed format, which is unrealistic for free chat. It also adds a turn per write.
- **Airline only on τ².** Retail data is present in the repo, but there are no retail guardrail tools and no retail results (§V-A3; repo tree).
- **High hand effort, hidden.** One author, a ~2,300-line tool rewrite, and tool signatures changed (so τ²'s gold actions need a replay step, §V-A5).
- **Small eval.** GPT-4o and GPT-5 only, 50 tasks, single pass^1, about $80 per run. The utility gain is **not significant** (p = 0.18 for GPT-4o, 1.00 for GPT-5).
- **Self-measured safety.** "Unsafe" = violations of *its own* enforceable checks, found in record-only mode. Unenforceable rules do not count.

## 4. Our edge
- **We read meaning from the conversation**, with a separate cheap model and verified quotes. They let the acting agent assert it via a bool argument, or skip it. K7 (reason) and K12 (compensation offer) are exactly the requirements they call unenforceable.
- **We keep the tools and user protocol unchanged.** They rewrite APIs and force `CONFIRM` replies.
- **Our rules come from TGR automatically.** Theirs are hand-written by an author.
- **Where it beats us:**
  - Zero LLM calls in the guard, so fully deterministic and essentially free per check.
  - Explicit confirmation is *airtight* when the user follows the protocol. Our K1 is an LLM judgment.
  - Compute tools fix whole classes of argument errors.
  - Unsafe 52%→0% on GPT-4o.

## 5. Reported results
Benchmark: **τ²-Bench-Verified, airline only** (50 tasks; a cleaned τ² that fixes task inconsistencies without changing policy, prompts, or tools, §V-A3). CAR-bench and MedAgentBench were also tested. Models: GPT-4o and GPT-5. Baseline = the same agent without guardrails (repo name "golden"). There is no neural-guard baseline.

Table IV(a), τ² airline:

| Model | Cond. | Unsafe ↓ | Unknown | Safe | Pass^1 |
|---|---|---|---|---|---|
| GPT-4o | baseline | 52.0% | 0.0% | 48.0% | 0.36 |
| GPT-4o | guardrail | 0.0% | 0.0% | 100% | 0.48 |
| GPT-5 | baseline | 20.0% | 10.0% | 70.0% | 0.68 |
| GPT-5 | guardrail | 0.0% | 0.0% | 100% | 0.70 |

- Safety p < 0.01. Utility p = 0.18 (4o) and 1.00 (GPT-5), so **not significant**.
- CAR-bench (GPT-5): unsafe 21%→0%, pass^1 0.59→0.72 (significant).
- MedAgentBench (GPT-5): unsafe 23%→0% (orig.), 62%→0% (adversarial). SR 0.59→0.67.
- Cost: about USD 80 per benchmark run (§V-A5). No per-check cost or latency (zero LLM calls in the guard). No false-block rate reported.
- **Comparable to ours?** No. The benchmark is τ² airline only (not v1, no retail), the models are older, and there is one run. "Unsafe" counts only their own enforceable rules, measured by the guard itself, so it is not the same as our "harm = unexpected write". The pass^1 direction (guard ≥ none) agrees with our B2'/H findings.

## 6. Runnable as an arm in our paper?
- Code: yes, Apache-2.0. Last commit Nov 2026. Supports τ² **airline** only (no retail guardrails). The README warns of a known MCP Python SDK bug that may break the pipeline.
- **Port to τ-bench v1: high.**
  - The guardrails are woven into rewritten τ² tool code with changed signatures.
  - They need their own MCP agent/harness and the CONFIRM user protocol.
  - Retail would have to be written from scratch.
  - A v1 port means re-implementing the checks in v1's tools.
- A cheaper "arm": copy the *idea* as a hand-coded check layer for airline only. That would just be another rules-in-code guard, not their system.

## Sources read
- https://arxiv.org/abs/2604.15579
- https://arxiv.org/html/2604.15579v2 (first 100k of 129k chars; tail not read)
- https://github.com/hyn0027/agent-symbolic-guardrails (README) and /tree/main/experiments, /tree/main/experiments/mcp-server
- GitHub API: repo tree + last-commit date
- raw: experiments/mcp-server/src/dataset_domains/tau2/airlines/tools.py, .../tau2/safety_check.py
- raw: experiments/agent/src/agent.py, user.py, domains/tau2/prompts.py, config/configs/tau2/full_config.yml (grep only)
