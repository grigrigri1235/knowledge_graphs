# ShieldAgent
- **Paper:** ShieldAgent: Shielding Agents via Verifiable Safety Policy Reasoning · Zhaorun Chen, Mintong Kang, Bo Li · ICML 2025 (PMLR v267, per search snippet; [not read]) · arXiv 2503.22738 (v1 2025-03-26, v2 2025-11-27) · https://arxiv.org/abs/2503.22738 (confirmed by fetch). Local copy: `docs/paper/ShieldAgent_paper.md`.
- **Code:** upstream https://github.com/BillChan226/ShieldAgent now returns **404** (web + GitHub API "Not Found", 2026-12-08); project page https://shieldagent-aiguard.github.io/ has no code link. Our local fork `~/ShieldAgent` (remote yanai-1701/ShieldAgent_Taubench, upstream BillChan226) has **MIT** LICENSE, © 2024 Zhaorun Chen; last upstream commit 2025-05-27. "AutoPolicy" = local name for the authors' released code: the "Automatic Policy Extraction Pipeline" (`policy_extractor_async.py`, MCP-based, PDF/HTML/TXT → rules + risk categories; `archive/authors_code/README_authors.md`). Fork docs: "remote is BillChan226/ShieldAgent, not AutoPolicy". No public repo named AutoPolicy found. Fork README: partner did a "faithful reproduction" of the shield on τ-bench (how much runtime upstream shipped: [not read]).
- **Family:** policy compiler (LLM → LTL rules, probabilistic rule circuits) + LLM guard agent that sets predicates with tools, then model-checks. Hybrid.
- **Note:** our baseline "Rules + Judge" (TGR) is built on this code.

## 1. What and how
- Offline (ASPM): GPT-4o extracts policies from docs → LTL rules over predicates → refine loop (verifiability refinement + redundancy pruning, embedding-based vagueness score) → cluster by action into rule circuits → learn rule weights (§3.2). Humans "may review".
- Online, each step: find action predicates, fetch that action's circuit, retrieve past workflows from memory, LLM writes a shielding plan; ops Search / Binary-Check / Detect / Formal Verify set predicate truth values; generated model-checking code (Stormpy) checks rules; probabilistic inference → safe flag + violated rules + explanation (§3.1, §3.3).
- Two fine-tuned InternVL2-2B models for search and binary-check (§3.3).
- Built for web agents (screenshots, HTML trees), not customer-service dialogue.

## 2. Strengths: what we can take
- Rules over named boolean predicates, grouped per action: exactly the shape TGR/ours inherit.
- Auto rule extraction + refinement from policy text (our rules come this way, $0.01-0.02/domain).
- Per-rule violation list + explanation → fix-it feedback to agent.

## 3. Weaknesses
- Predicate values set by an LLM plan each time: same non-determinism our baseline has.
- Heavy: 9.5-11.2 GPT-4o queries and 31-34 s per sample (Tab. 2).
- Web-safety focus: attacks (AgentPoison, AdvWeb), not dialogue facts like "user confirmed".
- Weakest on hallucination risks needing outside knowledge (§5.2). Code now offline upstream.

## 4. Our edge
- We set the same kind of predicates by code + tiny yes/no questions: ~4-7 small calls/conv vs ~10 GPT-4o calls/sample; deterministic for 40/66 facts.
- We handle conversation facts (consent, reason, complaint) with targeted questions; ShieldAgent has generic Binary-Check only.
- Where IT beats US: general multi-modal tool library, formal model checking, learned rule weights, broad benchmarks (4), no per-domain hand-coded facts.

## 5. Reported results
- ShieldAgent-Bench (3,110 trajectories, 6 web envs, 7 risks; Tab. 2): ACC 90.4 / 91.7 (agent / env attacks), FPR 5.6 / 4.0, rule recall 87.5 / 92.7; best baseline Rule Traverse 82.0 / 81.6. Cost 9.5-11.2 queries, 31.1-33.8 s vs Rule Traverse 27.1-31.5 q, 75-80 s.
- Existing benchmarks (Tab. 3): ST-WebAgentBench 91.1 ACC, VWA-Adv 94.1, AgentHarm 86.9 (GuardAgent 84.0 / 89.9 / 78.4).
- Online (Tab. 4, AWM agent, compliance | success): e.g. Shopping 46.8 → 65.3, GitLab 22.8 → 50.7.
- **Comparable to ours?** No. Offline classification of web trajectories; no τ-bench. Our partner's τ-bench v1 reproduction + TGR lives in `~/ShieldAgent/docs/RESULTS.md` [not read here].

## 6. Runnable as an arm in our paper?
- Already ported: the τ-bench v1 reproduction and TGR exist in our fork; TGR is our "Rules + Judge" baseline. MIT licence ok.
- A separate "faithful ShieldAgent" arm: low effort (reproduction done per fork README, 2026-10-17), but redundant with TGR.

## Sources read
- /home/azureuser/code_projects/docs/paper/ShieldAgent_paper.md (§3, §5, Tab. 1-4)
- https://arxiv.org/abs/2503.22738
- https://shieldagent-aiguard.github.io/
- https://github.com/BillChan226/ShieldAgent (404)
- Local: ~/ShieldAgent/LICENSE, README.md, AGENTS.md, archive/authors_code/README_authors.md, git remotes/log
- https://api.github.com/repos/BillChan226/ShieldAgent (Not Found)
