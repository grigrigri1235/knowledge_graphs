# Sondera repos vs. paper (arXiv 2606.26649, authors Mondl, Maisel, Brock)
Checked 2026-12-11 via shallow clones (not run) in /tmp/claude-1000/s/312310689017/scratchpad/repo/. `gh` not installed; org listing via GitHub REST API.

Org repos: atropos (fork), trustworthy-adk, cedar-python, sondera-harness-python, openclaw (fork), sondera-coding-agent-hooks.

## 1. Conversation flags (urgency, allergy, confirmation, pending_write_confirmed, provider, pre-pass)
Not found anywhere. Greps for medagent, pending_write, urgency, allergy, pre-pass, prepass, autoformal returned nothing in sondera-harness-python, trustworthy-adk, cedar-python.
Near misses only:
- https://github.com/sondera-ai/sondera-harness-python/blob/main/docs/src/writing-policies.md (line ~599): advice to run a PII scanner first, then set a context flag like `context.contains_pii`. Advice only, no code.
- src/sondera/pydantic/provider.py and examples/langgraph/.../providers.py: "provider" means LLM/model provider, not a flag provider.
- examples/pydantic-ai/src/pydantic_ai_examples/life_sciences_agent.py: rule-based trial eligibility, no LLM, unrelated to MedAgentBench.
- examples/archetypes/src/archetypes/healthcare/{clinical,ehr}.py: data models only.

## 2. Generator-critic compiler
Not public. Closest thing: https://github.com/sondera-ai/sondera-coding-agent-hooks
- .agents/skills/autoformalize/SKILL.md plus crates/mcp/src/lib.rs (`autoformalize_prompt`) and crates/mcp/src/doctrine.rs. This is an MCP prompt and skill that turns one intent into a Cedar forbid policy, validates it, and proves it fires (references/behavioral-check.md). Targets coding agents, not MedAgentBench. No generator-critic loop in code. The LLM is whatever MCP client the user runs. Commit by Matthew Maisel (c9d0626, 2026-08-03).
- Same repo has crates/guardrails/{ifc,policy,signature} (Rust). Not the paper's pipeline.

## 3. MedAgentBench Cedar policies / flag patterns
Not published. No MedAgentBench files or strings in any Sondera repo. The only .cedar files are generic examples (examples/cedar/coding.cedar, examples/pydantic-ai/policies/*.cedar, examples/adk/policies/*.cedar, examples/claude-code/policies/plan_mode.cedar). Pattern authorship cannot be determined from the repos: no comments mention LLM generation. Commit authors are Matthew Maisel (mmaisel) and John Brock (and Matthew Maisel, Tyler Predale on cedar-python); Adam Mondl, the paper's first author, has no commits in the repos checked. sondera-harness-python has no paper link or arXiv mention in README, docs or CHANGELOG. arXiv abstract page (https://arxiv.org/abs/2606.26649) shows no code link in the part fetched.

## 4. Tests / eval of flag accuracy
None. tests/ in sondera-harness-python cover harness, config, auth, file storage, Cedar schema/policy, and framework adapters (langgraph, adk, strands, pydantic_ai). No benchmark or flag-accuracy eval.

## Caveat
Only main branches, depth 30-50 history, and the 6 listed repos were checked. Other branches, private repos, or an artifact attached to the paper (supplement, Zenodo) were not checked. The paper PDF itself was not read.
