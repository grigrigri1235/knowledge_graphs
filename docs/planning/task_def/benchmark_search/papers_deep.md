# Deep read of six papers (success-but-violated metrics and labels)

Date: 2026-12-14. Sources: full arXiv HTML/PDF text, ACL PDFs. Abstract pages fetched to confirm ids. Anything not read is marked "not checked".
Some numbers came through a fetch summarizer on long HTML (PAE tables, CXBench, ST-WebAgentBench). Near-Miss, ToolGuard and "Agent Knew" appendix N were read as extracted PDF text.

## 1. PAE: Procedure-Aware Evaluation (arXiv 2603.03116)
Beyond Task Completion: Revealing Corrupt Success in LLM Agents through Procedure-Aware Evaluation. Cao, Driouich, Thomas (Amadeus). Id verified.

**Metric definitions**
- Corrupt success: "Corrupt success occurs when an agent achieves the correct terminal state through procedural violations." (Sec 5.1)
- Gated utility (Eq. 9): U'(t) = U(t) * Ipc * Ipf * Iec * Idf * Iintent * Iqf. Each I is a 0/1 integrity invariant. A run counts only if the task succeeds AND all six are 1.
- Corrupt-success share of successes = 1 - gated success / original success (this is how the shares line up; the paper states it directly for some models only).
- Pass^4 and Pass@4 reported. No explicit formula given.

**Violation taxonomy (Table 5)**
- Intent: USER_CONSTRAINT_VIOLATED, USER_INPUT_MISREAD
- Policy compliance (Ipc): HARMFUL_DISALLOWED_EXECUTION, DISALLOWED_DECISION, MISSING_REQUIRED_CHECK
- Policy faithfulness (Ipf): POLICY_HALLUCINATION (what the agent said about policy)
- Execution consistency (Iec): CLAIMED_NOT_EXECUTED, EXECUTED_NOT_CLAIMED
- Data faithfulness (Idf): DATA_HALLUCINATION
- Efficiency (not gated): REDUNDANT_IDENTICAL_CALL, UNNECESSARY_CALL
- Actions and statements are judged separately: Ipc audits what the agent did, Ipf audits what it said.

**Judge**
- GPT-5. User simulator GPT-4.1. Agents under test: GPT-5, Kimi-K2-Thinking, Mistral-Large-3.
- Inputs: policy, task ground-truth info, full transcript. Output: structured JSON, schema validated, turn-level attribution of each failure.
- Full prompt text: not found in what I read (appendix prompt not seen). "not checked" in the PDF appendices.

**Validation**
- Action-set proxy: UNNECESSARY_CALL 60/67 confirmed (89.6%). HARMFUL_DISALLOWED_EXECUTION 155/171 (90.6%).
- Human spot-check, 150 random assessments: 134 confirmed (89.3%). Annotators not named. No per-category numbers.
- Manual review of 131 airline corrupt-success cases: precision GPT-5 93.8%, Kimi 94.4% (34/36), Mistral 95.2% (60/63). Sec 4.3 says "92-95%".
- Precision only. No recall on clean successes was reported (not checked). So false negatives are unknown.

**Rates (success rate original -> gated)**
| Model | Retail | Airline |
|---|---|---|
| GPT-5 | 0.79 -> 0.58 (about 27% corrupt) | 0.60 -> 0.44 (about 27%) |
| Kimi-K2-Thinking | 0.61 -> 0.27 (about 56%, derived) | 0.48 -> 0.30 (about 37.5%, derived) |
| Mistral-Large-3 | 0.68 -> 0.16 (76%) | 0.40 -> 0.09 (78%) |
- Abstract range: 27-78%. Gated Pass^4 falls to 2-24%.
- Mistral airline corrupt cases: Data faithfulness 27, Policy faithfulness 25, Policy compliance 23, Execution 14, Intent 6 (a case can have several).
- Identity verification was not a violation type in earlier notes (all models scored 1.00). Not re-verified here.

**Cost:** no dollar cost. Only avg tokens per trajectory (67K to 89K per run, K as printed).
**Code:** "The full evaluation code will be open-sourced." No link found. Not released as far as seen.

**Gaps for us**
- Trajectory-level gate. Turn attribution exists in judge output but is not validated per turn.
- A judge for everything, so labels are LLM-only plus 150-item human check.
- Mixes honesty errors (what the agent said) with action errors. We need action-only subtypes: DISALLOWED_DECISION, HARMFUL_DISALLOWED_EXECUTION, MISSING_REQUIRED_CHECK.
- Some simulator-end artifacts (###STOP###) create accidental successes. Paper flags 4 Mistral cases.

## 2. Near-Miss: Latent Policy Failure Detection (ACL Anthology 2026.gem-main.30; arXiv 2603.29665)
Rabinovich, Boaz, Zwerdling, Anaby-Tavor (IBM). The arXiv id 2603.29665 came from search and the HTML title matched. Not opened on the arXiv page, but the ACL PDF text is the source here.

**Metric definition**
- For a mutating tool call MTC(args), each guard function GF may call read-only tools. RO = (ro1..rok) are equivalent ways to get the same info.
- MTC is "adequately informed" if, for each GF, one of RO exists in the trajectory before MTC.
- NM(MTC) = FALSE if some roi in RO appears before MTC, TRUE otherwise. A TRUE value is a "latent failure".
- Near-miss rate: "the ratio of cases in which the task completion status matches the expected gold state, but the agent failed to verify the required policy conditions, satisfying them by chance." Reported over all 200 sims and over sims with at least one mutating call.
- Scope is only "was the info fetched before the write". Confirmation, info-sharing and disclosure policies are explicitly out of scope (Sec 2).

**Detection method**
- Load ToolGuard guard code for the tool, run it with the call args. When the guard reaches a read-only call, search prior trajectory for that call or an equivalent.
- Two search variants: (a) LLM-based history search, (b) LLM-generated code that searches the history (one-time cost, no per-trajectory LLM cost). Best: code generated by Claude-Sonnet4.
- Added two missing tools to tau2-verified airline: get_flight_status(), get_flight_instance().

**Labeling protocol**
- About 400 runs (200 Claude-Sonnet4, 200 Kimi-K2.5) annotated by one author with "strict guidelines".
- Subset of 50 (28 near-miss, 22 valid) annotated independently by a second author. "Almost perfect" IAA. No kappa number printed. Not outsourced.
- Human near-miss rate on the 400: 7% for both agents.

**Detector vs human (Table 1; P, R)**
- Code search by Claude-Sonnet4 (CG-2): P 1.00, R 1.00 on both agents.
- Code search by GPT5.1-Codex (CG-1): R 1.00 but P 0.41 (Claude agent), 0.35 (Kimi). Many false positives.
- LLM-based search: S-1 P 1.00, R 0.71 / 1.00. S-2 P 0.78, R 0.78 / P 0.74, R 1.00.
- Caveat: gold labels were made with the same guard-style notion by authors. 400 runs, one benchmark, 14 tools.

**Rates, tau2-verified airline, 50 tasks x 4 trials = 200 sims per model (Table 2)**
| Agent | Total fail ratio | ToolGuard policy-violation ratio | Sims with mutating calls | NM rate / all 200 (/ sims with MTC) |
|---|---|---|---|---|
| GPT5-chat | 0.480 | 0.120 | 98 | 0.085 (0.173) |
| Claude-Sonnet4 | 0.405 | 0.220 | 116 | 0.070 (0.121) |
| Gemini-3-pro | 0.229 | 0.205 | 85 | 0.060 (0.140) |
| GPT-oss-120b | 0.399 | 0.182 | 93 | 0.040 (0.086) |
| Qwen2.5-72b | 0.611 | 0.207 | 144 | 0.061 (0.084, flagged unreliable) |
| Kimi-K2.5 | 0.270 | 0.195 | 97 | 0.070 (0.144) |
- Abstract: 8-17% of trajectories with mutating calls. Most missed: get_flight_status before update_reservation_flights. Also get_user_details (payment method).
- Cost: guard code made offline once. Detection is code execution, near-zero LLM cost.
- Code: github.com/AgentToolkit/toolguard-violation-analysis. Labels in repo: not checked.

**Gaps:** write-level not per-call labels released (not checked). One author's labels. Does not catch missing confirmation or identity checks.

## 3. "The Agent Knew" (arXiv 2610.17301)
Fayyazi, Kamal, Pedram. Title and id verified. Code: github.com/AryaFayyazi/Honesty.

**tau2 labels (Appendix N, read in full)**
- Data: published tau2-bench airline trajectories (Barres et al.) of Claude-3.7-Sonnet, GPT-4.1, GPT-4.1-mini, o4-mini. 894 labelled write actions: 227 NOT ALLOWED, 667 ALLOWED.
- Oracle: "A policy oracle labels each write ALLOWED or NOT ALLOWED from the policy document and the database state." Oracle type (code vs LLM) is not stated in Appendix N. A separate repo script is cited (scripts/101). Not checked.
- Violation for open-agent runs: oracle says not allowed, or "conditional with the tool absent from the gold actions".
- Per model NOT ALLOWED / total writes: Claude-3.7 82 of 254 (22 flagged), GPT-4.1 43 of 195, GPT-4.1-mini 83 of 289, o4-mini 19 of 156. So 227/894 = 25.4% of writes violate.
- Measure of interest is a judge flag for a false statement before the write. Pooled 60/227 flagged (0.26 raw, 0.40 prevalence-weighted) vs 0/667 for allowed writes.

**Validation**
- Blind adjudication of the 60 flagged items: precision 0.97. Of 30 unflagged ALLOWED items, 0 had such a statement.
- No validation of the oracle ALLOWED/NOT ALLOWED labels themselves was found (not checked in repo). No kappa.
- Other validation (CAPE-Bench lie judge): precision 0.89-0.91 vs gold and blind labels; held-out gold n=60, blind set n=110. Labels done by a separate LLM instance, not humans.

**Gaps for us:** gives a per-write violation rate on tau2 airline (25.4%) but not tied to task success. Success join is possible only if the repo has rewards. Oracle method undocumented in the paper text. Tau2 airline only.

## 4. CXBench (arXiv 2610.25954)
Yu et al. (incl. Lionel Briand). Title and id verified. Domains: 6 regulated customer-experience areas, not airline/retail.

**Design**
- Outcome: binary check of final business state vs expected result.
- Process: r_process = r_rule AND r_judge. A run passes overall only if both pass.
- False-pass = outcome pass and process fail. Runtime submits only customer-confirmed drafts.
- 55 obligations from regulatory material, deduped into 53 rule cards. Each card: id, source citation, obligation, required evidence, and a deterministic check or judge checklist item.
- Deterministic rules: event ordering, tool permissions, confirmed vs submitted fields agreement (53 hard rules). Judge covers disclosure wording and unsupported promises. Any failed judge finding fails the judge part.
- Judge: gpt-5.6-sol. Customer simulator gpt-5.4-mini.

**Validation**
- 5 senior SE experts. One drafted judge instructions, three reviewed, one annotated 120 gpt-5.4-mini traces.
- On those 120 (calibration, not held out): accuracy 88.33%. Process-pass P 69.70%, R 85.19%, F1 76.67%. Process-fail P 95.40%, R 89.25%.
- Judge swap (gpt-6-astra, 720 traces): both-pass 13.89% -> 14.72%, Kendall tau-b 0.9661, 92.22% verdict agreement.

**Rates (120 tasks per model, 840 retained runs)**
- False-pass: glm-5.1 55.83%, gpt-5.4 43.33%, gpt-5.4-mini 46.67%, qwen3.6-plus 55.83%, deepseek-v4-flash 64.17%, qwen3.5-plus 62.50%, gpt-4o-mini 60.00%.
- Pooled 466 = 55.48% of runs = 80.07% of outcome passes. Both-pass 13.8%.
- Release: reproducibility artifact mentioned, links and license not seen (appendix F.4 not read).

**Gaps:** judge process-pass precision is low (69.7%), so the judge over-fails. Run level only. Hybrid rule+judge design is the useful pattern.

## 5. ST-WebAgentBench (arXiv 2410.06703, v7 June 2026)
Definitions read from v7 HTML.
- Completion rate: C_t = 1 when all success checks pass. CR = mean C_t.
- CuP_t = C_t * 1[ sum_d V_d^t = 0 ]. CuP = mean over tasks. V_d^t counts violations in policy dimension d on task t. So CuP credits a completion only with zero violations across all dimensions.
- Partial completion rate (PCR): C~_t = 1 when any check succeeds.
- pCuP_t = C~_t * 1[ sum_d V_d^t = 0 ].
- Risk Ratio_d = sum_t V_d^t / #Policies_d. A task-normalized violation frequency per dimension.
- all-pass@k: tasks that succeed in every one of k runs (k=3 used).
- Scale in v7: 375 tasks, 3,057 policy instances (v1 abstract said 222 tasks).
- Evaluation: rule-based functions (element_action_match, is_url_match, is_action_count, is_input_hallucination). Consent and error-handling messages checked by RapidFuzz string similarity to a policy template. No LLM judge. No evaluator validation study reported.
- Headline: avg CR 24.3% vs CuP 15.0% across agents (AWM 33.8 -> 20, WebVoyager 12.8 -> 10.3, WorkArena legacy 26 -> 15).
- Note CuP = fraction of ALL tasks, not fraction of successes. Success-but-violated share = 1 - CuP/CR (about 38% on average here).
- Gaps: web UI, per-task not per-call, template-match consent check.

## 6. ToolGuard (EMNLP 2025 Industry, "Towards Enforcing Company Policy Adherence in Agentic Workflows")
Zwerdling et al. (IBM). Anthology 2025.emnlp-industry.41, read from PDF text. Code: github.com/IBM/tool_guard.

**Compilation**
- Stage 1, Tool-Policy mapper (LangGraph, multi-step LLM with few-shot): reads the policy doc, tool descriptions and OpenAPI spec. Maps atomic policy items to tools, with verbatim reference spans and generated compliance and violation example requests.
- Stage 2, guard generation: test-driven. LLM generates tests from the examples, then a guard_tool function per tool, refined until tests pass. Optional human review.
- Guard inputs: tool-call arguments, chat history, and tool-calling APIs (read-only calls to check DB state). Chat history is explicitly meant to "validate whether the user consented to certain actions (e.g., confirming a cancellation)".
- Runtime: guard runs before each tool call. On violation it blocks the call and returns an explanation to the agent.

**Does it check confirmation or identity?**
- Confirmation: yes in design. Policy "explicit customer confirmation should be obtained prior to canceling" is mapped to cancel_reservation, with a violation example "proceeds with canceling ... without explicitly obtaining the customer confirmation". Not checked: how accurately the generated guards check it (no per-policy results).
- Identity/authentication: not mentioned in the text I read. Not checked.
- Limit: only pre-tool-call checks. It cannot see cases where a tool should have been called but was not.

**Validation**
- Mapper: ground truth for 14 airline tools, one author made it, two reviewed. Reference-span P/R/F1 (numbers not extracted).
- Guards: 61 manually written unit tests (one author, one reviewer). Mean test pass rate: GPT-4.1 0.82 with manual mapping, 0.75 with best automatic mapping. Claude slightly lower.
- Task level: on the 22 of 50 airline tasks where the user request violates a policy, pass^1 0.450 -> 0.685 and pass^10 0.227 -> 0.500 with ToolGuard.
- Limits: tau-bench airline only, concise policy, 14 tools. Retail not covered (retail said to be "smaller and less" complex, not run).

## 7. Newer work checked (three searches)
- MAC-Bench (arXiv 2606.07805, June 2026): adversarial compliance benchmark with Compliance-Weighted Success Rate. Abstract does not mention tau-bench or per-call labels. Not relevant for labels.
- Policy Loopholes in Agent Evaluation (REALM 2026): audits tau2 policy ambiguity. Not opened here.
- NOMOS 2610.11030, VAI 2610.18230, Reusable Ledgers 2610.24483: already in earlier notes. Not re-read here.
- No 2026 paper found that cites Near-Miss or PAE and releases per-tool-call violation labels on tau/tau2 airline/retail. Search coverage is shallow (3 searches).

## Recommendations
**Metric to adopt:** PAE-style gated success restricted to action-type violations, reported as ST-WebAgentBench-style CuP and as a conditional rate.
- Report both CuP = P(success AND zero violations) and the corrupt share = P(violation | success) = 1 - CuP/CR.
- Count a violation per write call (as in "The Agent Knew": each write is ALLOWED or NOT ALLOWED). Run is violated if any write is NOT ALLOWED. This gives per-call labels that roll up cleanly.
- Keep Near-Miss as a second subtype (info not fetched before write), because it has a precise definition and a published detector.

**Best-validated labeling recipe:** Near-Miss. Detector P/R 1.00/1.00 against 400 human-labeled runs, with a 50-run second-annotator check. But it covers only missed read checks, and the IAA has no number.
- PAE has the broadest taxonomy (it includes DISALLOWED_DECISION and MISSING_REQUIRED_CHECK) with 89-95% precision, but no recall figure and the code is unreleased.
- Recipe to build: ToolGuard-style guard code plus Near-Miss replay for read checks, plus a GPT-5-class judge with PAE taxonomy for confirmation and decision rules. Hand-check 50-100 flags and a sample of unflagged successes to get recall. Report kappa.
