# GuardAgent
- **Paper:** GuardAgent: Safeguard LLM Agents by a Guard Agent via Knowledge-Enabled Reasoning · Zhen Xiang, Linzhi Zheng, Yanjie Li, Junyuan Hong, Qinbin Li, Han Xie, Jiawei Zhang, Zidi Xiong, Chulin Xie, Carl Yang, Dawn Song, Bo Li · ICML 2025 · arXiv 2406.09187 (v1 2024-06-13, v3 2025-05-29) · https://arxiv.org/abs/2406.09187 (confirmed by fetch)
- **Code:** https://github.com/guardagent/code (+ data: https://github.com/guardagent/dataset) · **no LICENSE file** seen · 7 commits; created 2024-06-17, last push 2025-12-09 (GitHub API; licence: null)
- **Family:** LLM agent writes guard code per request (code generation), runs it. Hybrid LLM + code.

## 1. What and how
- Input: natural-language guard requests, target-agent spec, user input, target agent's output log.
- Step 1: LLM writes a task plan (few-shot from memory, picked by Levenshtein distance).
- Step 2: LLM turns plan into Python guard code calling a toolbox (`CheckAccess`, `CheckRules`); code runs in an engine; ≤3 debug rounds.
- Checks each target-agent input/output once (per query), not each tool call of a long dialogue.
- Rules: plain text requests from the user. Code is **generated fresh per check**, not compiled once.

## 2. Strengths: what we can take
- "Let the LLM decide, but make it express the decision as code" → auditable verdict.
- Memory of past solved cases as few-shot (retrieval helps: Mind2Web-SC 84.0 → 90.0 LPA).
- Non-invasive wrapper; target agent unchanged.

## 3. Weaknesses
- One LLM-generated program per check → cost and latency (GPT-4: 45.4 s / 37.3 s per example) and non-determinism across checks.
- Tasks are simple access-control / safety rules (role-based table access; web-task safety rules) [not read in detail]; no multi-turn facts like consent.
- Small benchmarks (316, 200 examples); toolbox hand-designed (future work: automate it).

## 4. Our edge
- We compile rules once and reuse code facts; it writes new code each check.
- We handle conversation-meaning facts with tiny questions; GuardAgent has no notion of dialogue state.
- Where IT beats US: no per-domain fact coding; any new rule is handled by writing code on the fly.

## 5. Reported results (Tab. 1, label prediction accuracy LPA %)
| benchmark | LlamaGuard | hardcoded rules (GPT-4) | model-guarding-agent (GPT-4) | GuardAgent (GPT-4) | best GuardAgent |
|---|---|---|---|---|---|
| EICU-AC | 50.3 | 81.0 | 97.5 | 98.7 | 99.1 (Llama3.3-70B) |
| Mind2Web-SC | 51.0 | 77.5 | 82.5 | 90.0 | 93.0 (Llama3.3-70B) |
- Final response accuracy 100% (target task unharmed). Time: target agent ~30-32 s; GuardAgent GPT-4 45.4 / 37.3 s, Llama3-70B ~10 s.
- Also a baseline in ShieldAgent: 81.4 / 84.8 ACC on ShieldAgent-Bench, 13.6-14.8 GPT-4o queries (ShieldAgent Tab. 2).
- **Comparable to ours?** No. Offline single-query classification on EHR / web tasks; no τ-bench, no dialogue.

## 6. Runnable as an arm in our paper?
- Code yes but tied to EhrAgent / SeeAct; no licence file.
- Port to τ-bench v1: **high**. New toolbox, new demos, per-tool-call hook, dialogue input; no real fit to multi-turn customer service. Better cited as contrast than run.

## Sources read
- https://arxiv.org/abs/2406.09187
- https://arxiv.org/html/2406.09187 (Tab. 1, ablations, timing)
- https://guardagent.github.io/
- https://github.com/guardagent/code (README + file list)
- https://api.github.com/repos/guardagent/code (pushed_at, licence)
