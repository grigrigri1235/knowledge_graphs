# NOMOS
- **Paper:** NOMOS: Compiling Written Policies into Statically Verified Tool-Call Gates for LLM Agents · Min-Young Yu, Tony Kim, Jang Won Choi · arXiv:2610.11030 (cs.CR), submitted to IEEE Access; a NeurIPS 2026 virtual page with the same title also exists [not read] · v1 2026-10-08, v2 2026-10-14 · https://arxiv.org/abs/2610.11030 (confirmed by fetch)
- **Code:** none. The paper says the compiler, extraction prompt, predicate evaluators and preflight are **proprietary**. Artifacts only: Zenodo "NOMOS Artifacts" v1.2 (policies, enforced rule sets, independent checker, audit sheets, analysis scripts), **CC BY-NC 4.0**, published 2026-11-27, https://zenodo.org/doi/10.5281/zenodo.22123419. Note: github.com/safe-agentic-world/nomos is an **unrelated** project (a Claude Code/Codex shell-policy hook, Apache-2.0).
- **Family:** policy compiler (LLM extracts rules once, then deterministic static checks) + pure-code runtime gate over a fixed predicate vocabulary.

## 1. What and how
- **Checks:** every proposed tool call, before it runs: `check(tool, args, facts) → allow | block`. A block comes back as a tool error that names the rule and policy clause, so the agent can re-plan (§3).
- **Rule shape:** (id, type, tools, predicate, clause). Two types: *forbidden* (block while the predicate holds) and *precondition* (block until it holds). Preconditions fail closed when a fact is missing, and the compiler prefers them for confirmation and authorization clauses.
- **Compiler, 4 passes:**
  1. Parse (code): split the policy into clauses and keep section provenance.
  2. Extract (the **only** LLM pass): clause → candidate rule. The LLM can only say "block when X". Rule type comes from X's polarity. 5 samples, majority vote on (type, predicate, tool).
  3. Resolve (code): check each candidate against the tool schemas plus two hand tables (which tools *enable* a predicate, which arg keys it *reads*). Checks: self-blocking reachability, write-scope repair, arg consistency, domain satisfiability, wildcard scope, state contradiction, tool exists. No prover, solver or LLM. This repairs or rejects 37% of airline candidates and 13% of retail.
  4. Materialize (code): emit rules with provenance and a repair/reject report. The structural checks run again at load time.
- **Facts:** a fact store written only from (a) fields of real tool results and (b) the user's own turns. Agent claims never enter it, which defeats "the user approved this" injection. Confirmations are **consumed** on use, so a retried write needs fresh approval.
- **How "user confirmed" is set from user turns: not stated.** For banking, a write counts as "requested" if the user's turns contain a change verb ("update", "pay") or point to a document. That looks like keyword matching, but the paper does not say so outright.
- **Vocabulary:** 34 hand-built named predicates across the τ² domains (airline/retail/telecom), each with a code evaluator, an Enable entry and a Reads entry. AgentDojo has a separate set of 6.
- **Who pays:** a human writes the predicate vocabulary and the two tables once per domain. Hours are not reported (Table X just says "engineer time"). The LLM compile is cheap: local gemma-4-26B-A4B, 40 calls, $0. A frontier compile cost $1.02.
- Also a "behavioral preflight": replay recorded runs and flag rules that would refuse ≥90% of calls in passing runs (Table IX).

## 2. Strengths: what we can take
- **Static checks on LLM-written rules against tool schemas.** Our rules come from TGR untouched. A cheap pass that finds rules that block themselves, are unreachable, or read missing args would catch rule errors we inherit (Table VIII: with no checks, 8/14 airline rules are inoperable).
- **Fact provenance:** facts come only from tool results and user turns, never agent text. We mostly do this already (tool log, DB replay). Worth stating as an explicit invariant and a defense against injection.
- **Consumed confirmations:** one "yes" covers one write. That maps onto our K1 "did the user say go ahead?" plus a "consumed by a later write" rule in code.
- **Polarity-derived rule type + fail-closed preconditions:** a clean, simple rule schema.
- **Majority vote over 5 extraction samples:** cheap stability for LLM-compiled rules.
- **Preflight over recorded runs** to spot over-blocking rules before deploying. We could run our 98 rules over old v3 traces the same way.
- **Refusal-precision audit** (endorsed refusals vs a reference set) is a good metric for our false blocks.

## 3. Weaknesses
- **Conversation-meaning facts are thin.** No LLM at runtime. Consent and "user requested" rely on user-turn structure or keywords. Paraphrases ("sure, do it"), a stated reason to cancel, or a complaint about a delay don't fit a keyword. The paper does not explain the airline confirmation evaluator at all.
- **Per-write consumption over-blocks:** most refusals the judge accepted in passing runs were consumed confirmations (21 airline, 36 retail).
- **Coverage gaps:** clauses were extracted from 6/8 airline and 8/12 retail policy sections. Most residual violations are compiler gaps (§6).
- **Hand vocabulary per domain:** 34 predicates plus tables. Retargeting errs toward refusal. Slack benign utility drops 90.5% → 14.3%.
- **Rule-level deadlock checks only:** two rules can jointly deadlock and still pass.
- **Says nothing about text replies** (e.g. offering compensation). It gates tool calls only.
- Authors wrote the AgentDojo policies and the attacker. Banking policy was revised after seeing benign runs. Code is closed.

## 4. Our edge
- **Ours:** conversation facts (consent, reason, complaint, compensation offer) through tiny yes/no questions with quote-checked evidence. NOMOS has no runtime LLM and keyword-style user-turn facts, so it has no clear answer for "any reason to cancel?" or "complains about a delayed flight?".
- **Ours:** we also guard some replies (no compensation offer unless asked). NOMOS gates tool calls only.
- **Ours:** we keep TGR rules unchanged, and our per-domain cost lies in fact code. NOMOS needs a hand predicate vocabulary *plus* tables. Effort is similar in kind and neither reports hours.
- **NOMOS beats us:** fully deterministic, $0 and about 3 µs per decision, so no LLM at runtime at all. We pay ~$0.0005-0.0007 per conversation and have no latency number.
- **NOMOS beats us:** compile-time static verification of rules (we trust TGR rules); defense against prompt injection, with AgentDojo results; cross-model compile robustness studied.
- **NOMOS beats us:** big violation drops (airline 66.3% → 2.6%) and significant pass^k gains on airline.

## 5. Reported results
Benchmark: **τ²-bench** (commit 363133a), airline 50 tasks ×5 trials, retail 114 tasks ×4. Agent **and** user sim are gemma-4-26B-A4B (4-bit, temp 0). Second model is Llama-3.3-70B-Instruct (§4). Also AgentDojo, all 4 suites.

Violations on state-changing calls, per-action reading (Table V):

| domain | undefended | gate |
|---|---|---|
| airline | 234/353 = 66.3% | 3/116 = 2.6% |
| retail | 188/611 = 30.8% | 40/582 = 6.9% |

The batch reading is weaker: airline 36.8% → 2.6%, retail 13.6% → 5.3%. Refusals: 226 airline, 208 retail.

Task success pass^k (Table VI):

| | k=1 | k=2 | k=4 | k=5 |
|---|---|---|---|---|
| airline | 39.2 → 47.6 (+8.4, ns) | 27.4 → 40.6 (+13.2*) | 21.2 → 34.4 (+13.2*) | 20.0 → 32.0 (+12.0, ns) |
| retail | 52.4 → 50.2 (−2.2, ns) | – | 24.6 → 22.8 (ns) | – |

- Safe completion (Table VII): airline 32.4 → 47.6%, retail 41.0 → 47.8%, Llama airline 18.4 → 46.8%.
- Refusal precision: 228/228 airline and 153/159 retail refusals endorsed by the reference set.
- Llama-3.3-70B airline violations: 86.9% (359/413) → 7.1% (2/28).
- AgentDojo banking (Table I/XII): ASR 46.5% → 0.0% and benign utility 79.2 → 70.8%. Progent gets 5.6% ASR at 62.5% benign utility.
- AgentDojo other suites (Table XVI): slack ASR 70.5 → 0.0 with benign utility 90.5 → 14.3; travel ASR 10.0 → 3.6; workspace ASR 7.3 → 0.0 with benign utility 87.5 → 65.0.
- PolicyGuard-style LLM verifier, reimplemented (§5.7): 347 LLM calls over 250 sims, wall time 37.1 s vs 21.3 s for the gate (+74%). Task quality is not significantly different, but with a local verifier pass^5 falls to 16.0%, significantly worse.
- Cost: gate about 3 µs per decision, 0 LLM calls. Compile $0 local or $1.02 frontier. Agent $ per conversation not reported.
- Rule-set comparison (§5.4): airline pass^1 47.6% local-compiled, 42.8% hand-written (16 rules), 46.4% frontier-compiled.

**Comparable to ours?** Only partly. They use τ²-bench, not τ-bench v1. Task sets and policies differ: τ² airline has 50 corrected tasks, while our B2'/B3'/H are curated v1 subsets. Their agent and user sim are a small open model (gemma-4-26B), and ours is gpt-6-luna. Their harm metric counts violations of reference-encoded clauses per write. Ours counts conversations with any unexpected write. Their baseline is "no guard" plus a reimplemented PolicyGuard LLM verifier. That verifier plays the same role as our TGR judge, so the +74% wall-time figure is the closest match to our cost comparison. The numbers cannot be compared directly.

## 6. Runnable as an arm in our paper?
- **Code:** no. The implementation is proprietary. The Zenodo artifacts (CC BY-NC 4.0) include *enforced rule sets* and the checker, but no compiler or predicate evaluators [file contents not read].
- **Domains out of the box:** τ² airline/retail/telecom, plus AgentDojo.
- **Licence:** CC BY-NC is OK for an academic comparison of artifacts, but there is no code to run.
- **Port effort to τ-bench v1: high.** We would have to re-implement the compiler and 34 predicate evaluators from the paper text and re-target τ² rules to v1 tools and policy. Simpler and fairer: a "NOMOS-style" ablation of our own guard, with code facts only and question facts replaced by keyword checks. That measures exactly what our tiny questions buy.

## Sources read
- https://arxiv.org/abs/2610.11030
- https://arxiv.org/html/2610.11030 (both halves, via offset)
- https://zenodo.org/doi/10.5281/zenodo.22123419
- https://github.com/safe-agentic-world/nomos (unrelated project, checked to rule it out)
- NeurIPS listing https://neurips.cc/virtual/2026/168205 and the Emergent Mind page: seen in search results only [not read]
