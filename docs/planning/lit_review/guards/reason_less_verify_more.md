# Reason Less, Verify More (RLVM)
- **Paper:** Reason Less, Verify More: Deterministic Gates Recover a Silent Policy-Violation Failure Mode in Tool-Using LLM Agents · Vikas Reddy, Sumanth Reddy Challaram, Abhishek Basu · arXiv:2607.07405 (cs.AI, cs.CR), no venue listed · v1 2026-07-08, v2 2026-07-11 · https://arxiv.org/abs/2607.07405 (confirmed by fetch)
- **Code:** none found. The footnote says "Code and gate predicates will be released upon publication", with no URL. A web search found no repo. The paper itself is CC BY 4.0.
- **Family:** code. A few hand-coded, deterministic, read-only pre-execution gates over tool args plus DB state.

## 1. What and how
- **Checks:** each mutating tool call, before it runs. Gate signature `g(tool_name, args, db_state) → allow | reject`. No LLM calls, no writes, and no access to the evaluator's ground truth (§3).
- **Four gates (Table 1), τ² airline only:**

| gate | write | checks |
|---|---|---|
| cancellation_eligibility | cancel_reservation | fare, timing, insurance and flown-segment rules allow the cancel |
| baggage_allowance | update_reservation_baggages | free-bag pricing, no removal against policy |
| passenger_count | update_reservation_passengers | passenger count is immutable |
| must_read_before_write | any write | record was read earlier this session |

- A 5th candidate, basic_economy, was tested but kept out of the headline suite.
- **Reject:** the call is short-circuited and the agent gets a structured rejection with a reason in place of the tool result. The format is not specified. Recovery is left to the agent, with no escape mechanism (§5.7).
- **Fail-open:** if a gate throws, the call is allowed.
- **Rule origin:** the authors wrote the gates "from the policy" (hand-coded, implied rather than stated outright). There is no compiler and no automation. The authors carry all the cost, and they give no hours.
- **Conversation facts: none.** No gate uses user confirmation or anything the user says. The authors make this a feature: the deceptive task #48 is solved because the gate trusts DB state, not user claims.
- Core finding behind it: on gpt-4o-mini, 78% of failures are *silent wrong-state* writes. The tool accepts them, no error is raised, and the agent believes it succeeded (§1.1). τ² airline tools are "policy-permissive", meaning they don't enforce the policy themselves.

## 2. Strengths: what we can take
- **Framing:** "silent wrong-state failure" and "policy-permissive vs self-enforcing tools". This is a clear way to say *where* a write guard helps. We could tag our harm cases the same way and report the guard's lift per stratum.
- **Firing-stratified analysis (Table 3):** success on tasks where the gate fired vs tasks where it never fired. Cheap, and it isolates the guard effect. We could split B2'/B3'/H by "guard blocked at least once".
- **Per-gate precision + leave-one-out ablation (Table 6):** fires, true/false blocks, and Δpass1 when a gate is removed. A direct template for auditing our 98 rules or 12 questions.
- **pass^k reporting:** a gated agent becomes much more *consistent* (pass^5 8.0 → 26.0%).
- **Negative controls** (retail self-enforcing, BFCL) show where gates do nothing. That is honest scoping.
- must_read_before_write is a generic and cheap rule. We have something close ("reservation looked up" facts).

## 3. Weaknesses
- **Tiny coverage:** 4 gates, one domain. Consent, reason to cancel, complaint and compensation-offer rules are all out of scope ("only state-decidable policies", §7).
- **Hand-written, no method:** nothing carries over to a new domain except the idea. Possible task overfitting: gates were written from the policy and tested on the same 50 tasks, and the replication changes seeds, not tasks (§7).
- **Uneven gate quality:** baggage_allowance has 5% precision (40 of 42 fires are false blocks). must_read_before_write has 78%. One gate carries most of the lift.
- **Fail-open** on exceptions. No escape from block loops, and recovery depends on the model.
- **Weak baselines:** no LLM-judge guard, no "put the rules in the prompt", no reflection baseline (§7). So it says nothing about cost vs an LLM guard.
- Retail negative control dropped 4.7 pp, which the authors put down to an encoding bug. The frontier result is n=5 and unreplicated.

## 4. Our edge
- **Ours:** handles conversation-meaning facts (K1 go-ahead, K7 reason, K8 complaint, K12 compensation) with tiny questions. RLVM has none and says so.
- **Ours:** full rule coverage (98 rules, auto-written from policy text for $0.01-0.02) vs 4 hand gates. Ours covers airline + retail. RLVM's retail gates were a negative control.
- **Ours:** compared against an LLM-judge guard (TGR) on success, harm and $. RLVM never compares against any other guard.
- **Ours:** fail-closed on unclear answers, plus an escape (human transfer after 2 blocks). RLVM is fail-open with no escape.
- **RLVM beats us:** 0 LLM calls, so $0 and deterministic. Our 26 question facts still cost money and add noise.
- **RLVM beats us:** much larger seed replication (15 disjoint seeds, 750 runs per arm) and significance tests. Our B3'/H are single-trial.
- **RLVM beats us:** large relative lift on a *weak* agent (+12.4 pp, pass^5 ×3). That matches our H story, and it's a good citation for "guards help weak agents most".

## 5. Reported results
Benchmark: **τ²-bench airline** (corrected 50-task set), run as a library. Agent gpt-4o-mini, user sim gpt-4.1, both temp 0. Success = reward > 0 on the final-state evaluator (§4).

| run | vanilla | 4 gates | Δ (95% CI), P |
|---|---|---|---|
| primary, 50 tasks ×5 (Table 2) | 74/250 = 29.6% | 105/250 = 42.0% | +12.4 (+4.0, +21.2), 0.0012 |
| replication, 15 disjoint seeds (Table 2) | 231/750 = 30.8% | 323/750 = 43.1% | +12.3 (+4.1, +21.3), 0.0008 |
| gpt-5.2, n=5, suggestive (§5.3) | 153/250 = 61.2% | 179/250 = 71.6% | +10.4 (+0.4, +20.8), 0.020 |

- pass^k (Table 5), vanilla → gated: k=1 29.6 → 42.0, k=2 16.8 → 33.2, k=3 11.6 → 29.4, k=4 9.2 → 27.2, k=5 8.0 → 26.0.
- Firing stratum (Table 3): 26 tasks went 13.8 → 33.1% (+19.2*), and these carry +25 of the +31 net wins. The 24 non-firing tasks gained +5.0 (ns). There were 132 rejections, and 83/250 trials had at least one.
- Precision (Table 6), fires / false blocks / precision: cancellation 161 / 0 / 100%; must_read 90 / 20 / 78%; baggage 42 / 40 / 5%; passenger_count 9 / 0 / 100%; basic_economy (candidate) 18 / 3 / 83%.
- Deceptive task #48: 16/16 solved when gated vs ≤1/16 when not (§5.6).
- Negative controls (§6): retail (8 tasks) 62.5 → 57.8% (ns, encoding bug). BFCL v4 multi_turn_base had 0 firings, 52.5 vs 51.0%.
- Violations caught: no separate harm or violation rate is reported. Success is the only outcome, and "silent wrong-state" is reported as a share of failures (78%).
- Cost and latency: not reported. The paper only says the gates add no model calls.

**Comparable to ours?** Weakly. They use τ²-bench airline (50 corrected tasks), not τ-bench v1 airline + retail, and a different agent and user sim (gpt-4o-mini / gpt-4.1 vs our gpt-6-luna). Their metric is task success only. They have no harm metric like our "unexpected write", and no guard cost because they have no LLM guard to compare. Their weak-agent lift (+12.4 pp) is similar in spirit to our H result (+6.1 pp vs none, +14.2 pp vs TGR; 00 §5 table). A very different benchmark and model, though, so state it only as "consistent with".

## 6. Runnable as an arm in our paper?
- **Code:** not released ("upon publication"). No repo found.
- **Domains:** τ² airline only. The retail gates exist, but the authors say they are buggy.
- **Licence:** none for code. The paper is CC BY 4.0.
- **Port effort to τ-bench v1: low-med.** The 4 gates are fully described and small. They are code over args + DB, and v1 airline has the same tools (cancel_reservation, update_reservation_baggages, update_reservation_passengers). We could re-implement them from Table 1 in about a day as a "4 hand gates" arm. Retail has no usable gates. Caveat: we would be re-implementing from text, not running their code. In practice their gates are close to a subset of our pure-code facts, so the arm mostly answers "how much do our 98 rules + questions add over 4 hand gates?"

## Sources read
- https://arxiv.org/abs/2607.07405
- https://arxiv.org/html/2607.07405 (v2 full text)
- Web search for a code repo ("Reason Less, Verify More" github): none found
- https://huggingface.co/papers/2607.07405: seen in search results only [not read]
