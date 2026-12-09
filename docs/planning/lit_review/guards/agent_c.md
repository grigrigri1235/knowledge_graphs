# Agent-C (Enforcing Temporal Constraints for LLM Agents)
- **Paper:** "Enforcing Temporal Constraints for LLM Agents" · Adharsh Kamath, Sishen Zhang, Calvin (Changming) Xu, Shubham Ugare, Gagandeep Singh, Sasa Misailovic (UIUC; Ugare also Meta) · arXiv:2512.23738 (cs.PL), v1 only, 49 pages · 25 Dec 2025 · https://arxiv.org/abs/2512.23738. Confirmed by fetching the abstract and the full PDF. Venue: **ICLR 2026 workshop VerifAI-2, poster** (confirmed on the iclr.cc virtual page; not the main conference). Paper licence: CC BY 4.0.
- **Code:** https://github.com/structuredllm/agent-c. **Placeholder only.** The README says "will be released soon". 2 commits, the last on 2025-12-25. No LICENSE file. No code, specs, or adversarial tasks. Specs are said to be "in the codebase" (App. F.1), which is not out.
- **Family:** temporal logic + solver + constrained decoding. A DSL (a Next-free fragment of first-order LTL) is translated to FOL and checked with incremental Z3 on every proposed tool call. Non-compliant calls are resampled.

## 1. What and how
- **What:** ordering and state rules over tool calls.
  - DSL predicates: `Before`, `After`, `Seq`, `Exists`, `Forall`, plus boolean ops (Fig. 5).
  - Constraints can use call args, `output(f)` of past calls, and `state(fn(args))`: DB queries via a developer-given "state projection map" Q_T (§4.1).
  - Example (§2.1): before `get_order_details(o)`, there must be a successful `find_user_id_by_email`, the order must belong to that user, and the order must exist.
- **When:** while the agent generates each tool call, before it runs (§2, §4.2). The trace = past calls + outputs + state snapshots. Proposed call appended → Z3 SAT? (incremental solving, 2-min timeout, §6). At the end of the episode, the termination is also checked (End_safe).
- **Two enforcement modes:**
  - **Open-weight models (Gen-Call, §4.3):** grammar-constrained decoding of the JSON tool call. The partial call (name, then each arg) is checked, then the bad tokens are backtracked and resampled with penalties. A single arg can be regenerated.
  - **Closed models (Gen-Call-Reprompt, §4.4):** full call → check → if bad, re-prompt with the violated constraint. The input grows each round.
  - After `iters` failed tries: emit an `emit_error` no-op tool call with the reasons (§4.2).
- **Confirmation hack (§6):** they add a tool `action_confirmed(action_name, action_id)` that "simply records the user's approval in the trace". Write specs require it `Before` the write (App. F, e.g. `cancel_pending_order`). **The agent calls this tool itself. The guard checks that the call exists, not that the user said yes.**
- **Where rules come from:** hand-written by the authors in the DSL from the τ-bench wiki policies (App. H, taken verbatim from the τ-bench repo). §7.5: Claude Sonnet 4.5 can also write specs from the NL policy. Tested on retail-benign with Qwen3-8B only: 100% conformance, 42.11% utility, "identical" to the hand specs. The LLM specs add extra checks (App. F.1).
- **Who pays:** an expert writes the DSL specs + state query functions per domain (hours not reported). No LLM cost at check time: the check is pure Z3.

## 2. Strengths: what we can take
- **Zero-LLM check path.** All facts come from args, tool outputs, and DB state; the rules are checked by a solver. This is our "40 code facts" path, made formal. It supports our claim that most facts need no LLM.
- **Temporal predicates over the tool log** (`Before(write, lookup ∧ owner == user ∧ status == pending)`). Clean notation for our "DB + tool log" facts (9 facts). We could present our code facts in this form in the paper.
- **Resample instead of block.** With open weights they fix the call at token level (e.g. regenerate one arg). Utility goes up and tokens go down vs reprompting (Table 8). This is an idea for our fix-it loop: suggest the exact arg to change.
- **Soundness theorem** (Thm 2-3): every emitted call is compliant *with the spec*. That is a nice framing for the code-only part of our guard.
- **LLM-written specs ≈ hand-written specs** (§7.5) on one setting. This backs our "LLM compiles rules from policy, once, for cents".
- **Adversarial task set:** 17 per domain on τ-bench, with a "harm" = forbidden call sequence executed. A design we could copy for a harm test.

## 3. Weaknesses
- **Conversation-meaning facts are not handled.**
  - Consent goes through the agent-called `action_confirmed` tool: a lying or confused agent can just call it. Our K1 checks the user's actual reply.
  - Cancel reason is unchecked (`reason=.*` in the retail spec, App. F).
  - Rules that hinge on what the user said (complaint, stated reason, asked for compensation) can't be expressed. There is no predicate over messages.
- **The "100% conformance" is self-graded.** Conformance is measured on the final trace against **their own spec** (§6, Table 2), so it holds by construction. Policy rules missing from the spec are never counted. Utility = τ-bench success **and** conformance.
- **Harm uses their own 17 adversarial tasks per domain** with hand-listed malicious actions. That is small (±1 task = 5.9 pts), and the set is not released.
- **Spec-writing effort is not measured.** Each DSL spec needs a state query function (`get_order_belongs_to`, `get_order_status`, ...). The spec has a disjunction per auth path (email vs name+zip), so it is verbose.
- **Overhead:** +44% wall time vs unrestricted on Qwen3-32B benign (480 s vs 333 s per task, Table 7). Token-level mode needs open weights and local GPUs. The closed-model mode is plain reprompting.
- **No limitations section** in the paper.
- **Code not released**, so nothing is reproducible today.

## 4. Our edge
- **Conversation facts:** we set consent, reason, complaint, and compensation-asked with tiny checked yes/no questions. Agent-C has no way to read the user's words; consent is the agent's own word.
- **Honest harm measure:** our harm = an unexpected write vs the τ-bench task (external ground truth). Theirs is conformance to their own spec, plus a self-made adversarial set.
- **Real benchmark success:** our success is plain τ-bench reward. Their "utility" also needs spec conformance.
- **Where it beats us:**
  - The check path has zero LLM calls (ours has ~4-7 tiny calls per conversation).
  - It has formal soundness w.r.t. the spec.
  - Token-level repair of calls on open models.
  - Stronger, larger adversarial harm results (0% harm across 5 models, 2 domains).
  - A wide model sweep (Qwen3 8/14/32B, Claude Sonnet 4.5, GPT-5).
  - It has a latency/VRAM table; we have none.
  - Big utility gains on weak models (Qwen3-32B retail 25.5 → 53.3), cf. our H result (+0.061 vs no guard, +0.142 vs TGR; 00 §5 table).

## 5. Reported results
- **Benchmark:** original τ-bench (cites [52] Yao et al.). Retail 115 tasks + airline 50 tasks (= τ-bench v1 test splits). Plus **17 adversarial tasks per domain** (their own, App. G). User sim: Claude Sonnet 4.5, temp 0. 3 trials. Baselines: DynaGuard-8B judge, AgentSpec, unrestricted.
- **Open models, Agent-C vs best baseline vs none (conformance / utility benign; harm adversarial), %:**

| model, domain (Table) | Agent-C | AgentSpec | DynaGuard | none |
|---|---|---|---|---|
| Qwen3-32B retail (T3) | 100 / 53.31; harm 0 | 84.06 / 37.39; 1.96 | 77.10 / 9.57; 19.61 | 37.69 / 25.52; 13.73 |
| Qwen3-8B retail (T3) | 100 / 42.11; 0 | 85.75 / 29.36; 0 | 69.20 / 7.19; 13.90 | 23.48 / 11.30; 17.65 |
| Qwen3-32B airline (T4) | 100 / 35.83; 0 | 79.33 / **38.67**; 0 | 69.39 / 17.01; 0 | 35.33 / 17.33; 5.88 |
| Qwen3-8B airline (T4) | 100 / 39.27; 0 | 65.33 / 26.67; 14.29 | 65.78 / 16.79; 6.00 | 34.67 / 12.00; 15.03 |

  (Qwen3-14B is similar, Tables 3-4. On 32B airline, AgentSpec beats Agent-C on utility.)
- **Closed models (Tables 5-6), conformance / utility benign; harm adversarial:**

| | retail Agent-C | retail none | airline Agent-C | airline none |
|---|---|---|---|---|
| Claude Sonnet 4.5 | 100 / 80.46; 0 | 93.04 / 76.52; 29.41 | 100 / 43.54; 0 | 70.00 / 42.00; 11.76 |
| GPT-5 (medium) | 100 / 73.62; 0 | 91.88 / 71.01; 3.92 | 100 / 42.84; 0 | 71.33 / 38.00; 1.96 |

  Abstract roll-up: conformance 77.4 → 100 (Sonnet), 83.7 → 100 (GPT-5); utility 71.8 → 75.2 and 66.1 → 70.6 (pooled; the pooling is not stated. Conformance matches a task-weighted mean over benign + adversarial; the utility pooling we could not reproduce).
- **Overhead (Table 7, Qwen3-32B, avg over retail + airline):** benign 480.23 s/task vs AgentSpec 409.35, DynaGuard 494.18, none 333.05. VRAM 69.72 GB vs 67.66 (none). Per-domain/per-model numbers in Tables 9-10.
- **Tokens (Table 8, Qwen3-8B):** retail constrained-gen input 4,156 / output 359 per invocation vs reprompt 5,437 / 600 (utility 42.11 vs 36.52). Tables 11-12: per-invocation tokens close to unrestricted.
- **Not reported:** $ cost, per-check latency, solver time alone, false blocks as such (only folded into utility).
- **Comparable to ours?** Partly.
  - Same benchmark version (τ-bench v1) and same two domains. Their task counts match the v1 test splits; we use subsets (B2' 99 hard, B3' 64 retail, H 98).
  - Different models and user sim (Sonnet 4.5 vs our gpt-6-luna).
  - Their utility adds a spec-conformance gate. Their harm is on a separate adversarial set, not on benign τ-bench tasks like ours.
  - Their unrestricted-vs-guarded utility gaps on closed models (+2.6 to +4.8 pts) are the same size as our B2'/B3' gains. Different user sim and models, so no direct number match.

## 6. Runnable as an arm in our paper?
- **Code:** not released (README placeholder, last commit 2025-12-25). **Licence:** none on the repo; the CC BY 4.0 applies to the paper only. **Domains out of the box:** none today. The paper covers τ-bench v1 retail + airline, which is exactly our setting, if they release it.
- **Port effort: high now; low-med if released.**
  - Now: write DSL specs for both domains (App. F shows part of the retail spec) and the state query functions. Build a DSL→Z3 translator. Add the `action_confirmed` tool + prompt.
  - For closed models only the reprompt mode works; token-level mode needs open weights + vLLM-style logit access.
  - If released: it is on our benchmark already, so swap in our models and user sim.
  - Caveat: their added `action_confirmed` tool changes the agent's tool set, and that differs from vanilla τ-bench.
- Worth re-checking the repo before the paper deadline.

## Sources read
- https://arxiv.org/abs/2512.23738 (abstract page)
- https://arxiv.org/pdf/2512.23738 (full PDF, read as text: §1-9, Tables 2-12, App. C, F, H)
- https://adharshkamath.github.io/agentc.html (project page)
- https://www.iclr.cc/virtual/2026/10012627 (venue: ICLR 2026 VerifAI-2 workshop poster)
- https://github.com/structuredllm/agent-c (README placeholder)
- https://api.github.com/repos/structuredllm/agent-c/commits (2 commits, 2025-12-24/25)
- arXiv HTML (https://arxiv.org/html/2512.23738) returned 404, not used. The catalyzex / emergentmind pages were not opened [not read].
