# AgentCore Policy (AWS), checked 2026-12-09

Base: https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html
GA: https://aws.amazon.com/about-aws/whats-new/2026/03/policy-amazon-bedrock-agentcore-generally-available

## 1. Deterministic?  Partly (core yes)
- Core decision: yes. Docs say "deterministic enforcement"; default deny, forbid wins. (policy.html; .../policy-core-concepts.html)
- LLM 1, authoring only: natural language is turned into Cedar by an "authoring service", then validated against the tool schema and checked by automated reasoning. The LLM is not in the per-call path. (.../policy-natural-language.html, policy-core-concepts.html). That it is an LLM is inference; docs say "inference requests" and "interprets what the user intends".
- LLM/ML 2, runtime: optional Guardrails scores (content filter, prompt attack, PII) are fed into a rule as a number. Docs: "Guardrails are non-deterministic ... Policies are deterministic." (.../policy-guardrails-in-policies.html)

## 2. How it works
- Cedar (and a Cedar superset, Dogwood). permit/forbid over principal, action (= tool), resource (= gateway). (policy-core-concepts.html)
- Hook: the AgentCore Gateway intercepts each tool call, outside agent code, before the tool runs. (policy.html)
- Checks: caller identity (OAuth claims or IAM), which tool, and the tool's input arguments, e.g. `context.input.amount < 500`. (policy-natural-language.html)
- Extras: session-history rules ("approval within 1h", counts, sums) (.../policy-temporal.html); Guardrail score thresholds; fails closed if a guardrail check errors.

## 3. Weaknesses
- Sees only structured fields: identity, tool name, args. Docs tell authors to avoid "reasonable" or "small"; only precise comparisons work. (policy-natural-language.html) Docs-based. Facts needing the conversation's meaning (did the user really ask for this?) cannot be written; that is my inference from the context model.
- Session history is only what the engine recorded: tool calls and their fields. It is not the dialogue. (policy-temporal.html) Docs-based; the "not the dialogue" part is inference.
- Session ID is caller-supplied, so a new session resets counts. Docs say so. (policy-temporal.html)
- Temporal: max 3 operators per policy, 20 per engine, 24h window; same account and region only. (policy-temporal.html)
- NL-to-Cedar can mistranslate. Docs stress "precision is essential"; validation checks syntax/schema and over/under-permissive, not intent. Gap to intent is my inference. NL tool lacks date/time comparison and limits decimals to 4 places (search snippet of docs; not re-verified on the page).
- Guardrail scores take only 6 values and are non-deterministic near a threshold; no regex. Docs. (policy-guardrails-in-policies.html)
- Only covers calls through Gateway; calls that bypass it are unchecked (inference).
- No accuracy or false-allow numbers found in the docs (not found).

## 4. Big innovation?
No new method. Its novelty is shipping per-tool-call Cedar enforcement at the gateway, with NL authoring and session-history rules, as a managed service.
