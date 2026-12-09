# Microsoft Agent Governance Toolkit (AGT)
Basis: blog and repo README/LIMITATIONS read via a page summarizer. Source code not read.

## 1. Deterministic? Partly-to-yes
- Policy engine is described as deterministic, stateless, fail-closed. Verdicts: allow / deny / require_approval. https://github.com/microsoft/agent-governance-toolkit ; https://opensource.microsoft.com/blog/2026/04/02/introducing-the-agent-governance-toolkit-open-source-runtime-security-for-ai-agents/
- LLM use: LIMITATIONS says "probabilistic guardrails" are out of scope (use Llama Guard, Azure Content Safety). https://github.com/microsoft/agent-governance-toolkit/blob/main/docs/LIMITATIONS.md
- Not clear: the blog names a "semantic intent classifier" for goal hijacking and a "CMVK majority voting" for memory poisoning, with no detail on whether a model is involved. Prompt-injection detector is shown as regex patterns with a fixed confidence (tutorial: https://microsoft.github.io/agent-governance-toolkit/tutorials/09-prompt-injection-detection/). Unresolved.

## 2. How it works
- Rules: YAML (condition expression + action). Blog and diagram also list OPA Rego and Cedar; README shows no Rego/Cedar examples. https://github.com/microsoft/agent-governance-toolkit
- Core: Agent Control Spec engine (Rust core), evaluated at intervention points (e.g. input) against a manifest. Same repo.
- Hooks: in-process middleware/adapters before every tool call, message, delegation (LangChain, CrewAI, ADK, Agent Framework etc.), plus an MCP gateway and AKS sidecar option. Blog URL above.
- Checks: action type/args, identity (DID, trust score 0-1000), rings/resource limits, regex PII in args, approval quorum, kill switch, audit log.

## 3. Weaknesses (source type)
- No check of hallucinated content, indirect injection that corrupts reasoning, or chains of individually allowed actions (docs, LIMITATIONS).
- No retrieval provenance, no outcome verification, no per-stream checks (docs, LIMITATIONS).
- Default is allow with no policies; permissive mode allows all; dashboards can look "governed" (docs, LIMITATIONS).
- Runs in the agent's process, not OS-level (docs, README). "Structurally impossible" denial holds only if every call is routed through the hook (README claim; my inference on the caveat).
- Rules see action fields, not conversation meaning. Docs say semantic content is not checked; the exact input to the rule engine was not verified (inference).
- "<0.1 ms" covers the engine only; mesh adds 5-50 ms (docs, LIMITATIONS).
- OWASP "10/10" vs badge "7 full, 3 partial" (docs, README).
- No independent validation of the classifier found (third-party write-up, unverified).

## 4. Big innovation?
No: it packages known pieces (policy-as-code, interception, identity, audit) into one open-source stack; the new part is breadth, not a new decision method.
