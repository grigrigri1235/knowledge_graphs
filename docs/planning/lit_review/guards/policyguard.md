# PolicyGuard
- **Paper:** PolicyGuard: A Dialogue-Grounded Sub-Agent Verifier for Policy Adherence in LLM Agents · Seongjae Kang, Taehyung Yu, Sung Ju Hwang · arXiv 2606.29225 · v1 2026-06-28, v2 2026-11-09 · https://arxiv.org/abs/2606.29225 (confirmed by fetch)
- **Code:** https://github.com/erjui/PolicyGuard · **no LICENSE file**, README states none (so: all rights reserved) · 4 commits; created 2026-06-30, last push 2026-10-05 (GitHub API; licence: null) · paper itself only says "will release" (App. N), no URL
- **Family:** LLM judge (sub-agent verifier) + LLM-generated per-tool checklist. No formal rules.

## 1. What and how
- Hook between agent and env. Only **mutating** tool calls go to the verifier (airline: book, cancel, update flights/passengers/bags, send_certificate). Reads pass through.
- Runs **before** the call. Input: pending call + raw policy + full dialogue the agent sees + per-tool checklist ("PG-Checklist", headline config).
- Block → assistant turn popped, 1-3 sentence remediation message to agent ("missing prerequisite / next step").
- Checklist: 4-stage LLM pipeline (classify tools, per-tool YAML, general rules, reviewer pass), GPT 5.4, once per domain, no human. Raw policy stays authoritative; checklist "advisory".
- Verifier = same vendor/tier as agent, temp 0. One LLM call per mutating call. Rule-writing cost: ~zero humans.

## 2. Strengths: what we can take
- Gate only writes; ~1.3 checks/task (App. P). Same scope as our guard.
- Remediation text naming the missing step: matches our fix-it messages; their ablation shows dialogue matters (Mut Pass¹ 0.260 → 0.000 without dialogue, Tab. 3).
- "Earlier-turn violations are not grounds to block now" scope rule: worth copying.
- Raw policy + checklist beats checklist alone (block rate 60.1% → 44.1%, Tab. 4): compiled rules alone over-block.

## 3. Weaknesses
- Whole verdict is one big LLM call: no determinism guarantee, no per-fact audit; "enforcement is probabilistic" (Limitations).
- Not free: full-size verifier; overhead $0.35-0.80 per 50-task trial = ~$0.007-0.016 per conversation (my arithmetic from App. O cell totals, 4 trials); +13-45 s per task (App. P).
- Checklist errors: one missing requirement, one wrong number, over-strict items (Limitations).
- Gains small / noisy off airline: retail +0.9 pp, telecom +0.9 pp (Tab. 7); many CIs include zero.
- Verbal commitments (promise a refund without a tool call) not gated.

## 4. Our edge
- Ours: facts set by code + tiny yes/no questions on a low-effort model; their whole check is a frontier-model call. Our per-conv guard cost ~$0.0005-0.0007 vs their ~$0.007-0.016/conv overhead: ~10-30x, close to TGR's $0.005-0.012 (different models/benchmark; rough only).
- Ours is auditable per fact; theirs is one opaque verdict.
- Where IT beats US: zero per-domain human work (we hand-write code facts, windows, 12 questions); it ran 3 domains incl. telecom and 3 vendors; it reasons over full policy, so no rule gaps inherited from TGR.

## 5. Reported results (τ²-bench, airline 50 tasks, n=4, Pass⁴, Tab. 2)
| agent | baseline | ToolGuard | PG-Checklist |
|---|---|---|---|
| GPT 5.4 | 0.460 | 0.520 | 0.580 (+12.0) |
| Sonnet 4.6 | 0.720 | 0.580 | 0.780 (+6.0) |
| Gemini 2.5 Pro | 0.480 | 0.440 | 0.600 (+12.0) |
- Block rate on mutating calls: PG 44.1/37.1/57.8% vs ToolGuard 73.9/78.5/71.1% (Tab. 9). Weak agent (GPT 5.4-mini): 0.200 → 0.360 (Tab. 6).
- Retail/telecom (GPT 5.4): 0.596→0.605, 0.193→0.202 (Tab. 7). Mini verifier: 0.520, median check 2.6 s vs 7.9 s (Tab. 5, 26).
- Cost, airline cell (50 tasks × 4 trials), GPT 5.4: $13.08 vs $10.83 baseline; "per-trial overhead" $0.56/$0.80/$0.35 (GPT/Sonnet/Gemini) (App. O). User-sim cost included? not stated.
- **Comparable to ours?** No. τ² (not v1), Pass⁴ not pass^1, frontier agents, own harm metric (PV/Mut task subsets). Airline/retail overlap in name only; task sets and policies differ.

## 6. Runnable as an arm in our paper?
- Code: yes (runtime, checklist gen, τ² runner pinned at commit a2c0247). Domains: τ² airline/retail/telecom.
- Licence: **none** → need permission from authors before redistributing; running locally for research is grey.
- Port to τ-bench v1: **low-med**. Hook is one pre-call verifier + prompt; v1 airline/retail policies are close to τ² [not read]. Main work: swap runner/env hooks, regenerate checklists ($ small), match our models.

## Sources read
- https://arxiv.org/abs/2606.29225
- https://arxiv.org/html/2606.29225 (full text, incl. App. O, P)
- https://github.com/erjui/PolicyGuard (README + file list)
- https://api.github.com/repos/erjui/PolicyGuard (pushed_at, licence)
