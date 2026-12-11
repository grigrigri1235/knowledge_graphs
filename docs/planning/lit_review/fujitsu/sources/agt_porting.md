# AGT: LLM annotators and porting (clone read, nothing run)
R = /tmp/claude-1000/s/312310689017/scratchpad/agt_rules/policy-engine

## 1. What an "llm" annotator does
- Spec s.10 (R/spec/SPECIFICATION.md:233-243): ACS "defines no built in classifier or judge engine". Execution is host supplied. A bundled `llm` dispatcher is optional.
- Dispatcher code is NOT in this repo. R/integrations/annotators/src/lib.rs is a 9-line re-export of the external crate `agent_control_spec::dispatchers`. So the exact request body was not seen.
- Documented (R/docs/llm-annotator-providers.md): manifest gives `provider`, `model`, `system_prompt`, optional `prompt`, `label_field`. The model must return a JSON object. Dispatcher reads `label` and returns `{"label","raw"}`. Bad JSON, missing label, errors -> fail closed.
- Prompt is whatever the author writes. Example (R/sdk/python/examples/real_packages/foundry_governance.acs.yaml:28): "decide whether it is destructive ... or safe ... {"label":"destructive"} or {"label":"safe"}". Input is the text at the `from` path.
- So: one label per call, free-chosen label set. No built-in per-fact yes/no format.
- Evidence: none required or checked. No quote, no span, no code check that text appears in the conversation. Only `raw` is kept. Spec s.490 says annotations are untrusted signal.
- Support example (R/examples/support_agent/app/run_demo.py:47-82): annotators are hand-written keyword/amount functions, not LLMs.

## 2. Porting to a new policy
Nothing is derived from policy text automatically, except the optional generator.
By hand: (a) Rego/Cedar rules; (b) manifest: intervention points, `from` paths, annotator declarations; (c) the annotator itself (prompt, or classifier code); (d) a host snapshot that carries facts (order date, status).
Generator (R/generator/acs_generator, see agt_generator.md): LLM turns a short threat statement into a JSON plan, code builds and syntax-checks Rego. Its own report (R/examples/support_agent/report.md) says "Policy intent fully captures the natural-language prompt" is "Not statically verified", and it omitted the refund tools for lack of an inventory.
Airline refunds/cancellations: auto-covered is roughly the tool-name and amount-threshold rules. Fare class, 24h window, schedule change, delivered/booked dates, and wording are hand work. Share covered: small, not measured.

## 3. Domain packs
- Closest: R/examples/support_agent (refund fraud deny, high-value escalate, external email warn, PII). Thresholds are hardcoded demo code (amount >= 100).
- Templates (R/../examples/policy-templates/): healthcare, financial-services, edu-k12, general-saas. No airline, retail, or refund-policy pack.
- docs/case-studies/sample-ecommerce-customer-service.md is hypothetical prose.
