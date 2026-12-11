# AGT ACS generator: can it make policy-specific rules?
Root: R = .../scratchpad/agt_rules/policy-engine/generator (clone present; nothing run).

Verdict: PARTLY. The earlier note "generic keyword/tool rules" is too narrow for the LLM path, and right for the no-LLM `init` path.

## Plan schema (R/acs_generator/plan.py)
RulePlan = point, decision, reason, message, `conditions: tuple[str,...]`, effects.
Conditions are free-form strings, each one Rego body line. There is no typed condition enum.
Decisions: allow/warn/deny/escalate/transform (vocabulary.py). Effects: redact/replace only.

## Prompt (R/acs_generator/engine.py, SYSTEM_PROMPT)
"Rule conditions are Rego body lines that may read only input.intervention_point, input.annotations.<annotator>, input.policy_target.value, input.tool.name, input.tool.id, and constants."
Annotators: classifier, llm, endpoint. Prompt is only the user text plus a tool inventory.

## Rego builder (rego_builder.py)
No condition templates. It copies each condition line into one `else` chain per intervention point, ordered by severity. The only templates are the verdict wrapper and the transform/redact (regex.replace) body.

## Examples and tests (tests/test_generator.py)
valid_plan() is hand-written JSON fed through FakeLanguageModel. It has `input.policy_target.value.amount >= 10000` on tool wire_transfer, and an annotator risk_score >= 0.95. So argument conditions are expressible.
No test or doc maps a written business policy to generated rules. README says "compact threat statement".
`acs-generate init` (init_flow.py ~248-275) only makes keyword, tool-name and regex-redact rules (contains(lower(json.marshal(...))), tool id ==, regex.match).

## Validation (validation.py)
Checks OPA syntax, RE2 regex, banned keys input.stage/input.evidence, and eval on a synthetic input with `"snapshot": {}` and empty target. Rules never fire there. Nothing checks that a rule means what the policy said.

## Refund example
- Argument checks (amount, order id, tool = refund) work at pre_tool_call.
- "Delivered" is state or facts: the prompt bans reading input.snapshot. The code does not enforce this, so an LLM could write it. Not tested. The generated policy would not know the host snapshot shape.
- "Within 30 days" needs a clock and an order date. Neither is in the allowed inputs. Only an llm/endpoint annotator could supply it, and the host must provide it.
- Likely result: a tool or amount rule plus a classifier label. The facts check is not generated.
