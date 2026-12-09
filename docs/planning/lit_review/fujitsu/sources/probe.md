# Probe 2026-12-09: items not in the lit review

10 searches. Pages fetched and read as summaries, not full papers.

## Industry releases
| Item | Date | What it does | Rel. |
|---|---|---|---|
| [Microsoft Agent Governance Toolkit](https://opensource.microsoft.com/blog/2026/04/02/introducing-the-agent-governance-toolkit-open-source-runtime-security-for-ai-agents/) | 2026-04-02 | MIT runtime layer. YAML, Rego or Cedar rules. Claims p99 <0.1 ms. | high |
| [AgentCore Policy (AWS)](https://aws.amazon.com/about-aws/whats-new/2026/03/policy-amazon-bedrock-agentcore-generally-available) | 2026-03-03 | Gateway allows or blocks each tool call with Cedar. Rules can start as plain text. | high |
| [Agent Control Specification (Microsoft)](https://commandline.microsoft.com/agent-control-specification-runtime-governance/) | 2026-06-02 | Portable policy spec with pre/post tool-call hooks. Fails closed. Takes LLM-judge labels as input. No evaluation. | medium |
| [NVIDIA OpenShell](https://blogs.nvidia.com/blog/secure-autonomous-ai-agents-openshell) | 2026-03-23 | Sandbox with file, network and process policy. Not business rules. | low |

| [Obsidian Runtime Policy Decision Engine](https://www.obsidiansecurity.com/blog/runtime-policy-decision-engine) | 2026-11-10 | Allow, approve or block agent actions against company policy. Rule or LLM decision: not stated. | low |

## Papers
| Item | Date | What it does | Rel. |
|---|---|---|---|
| [Policy and Enforcement Layer for Tool Calls](https://arxiv.org/abs/2612.05202) | 2026-12-03 | Rules per tool-effect group; reject, approve or redact. Uses the conversation. Reports false-allow and false-deny rates (AgentDojo). Main results use deterministic rules, default reject; an LLM rule-picker is compared. | medium |
| [guardscope](https://arxiv.org/abs/2611.15223) | 2026-11-11 | Measures which agent actions a control actually sees, including Microsoft's toolkit. | medium |
| [Controlled Autonomy](https://arxiv.org/abs/2611.41714) | 2026-11-30 | External policy and identity checks; layer ablation; synthetic or replayed calls. | medium |
| [AgentPolicyForge](https://arxiv.org/abs/2610.28989) | 2026-10-20 | Policy benchmark (PolicyGym) with a trained guard. Not deterministic; benchmark or contrast only. | low |
| [VeriWeave Govern](https://arxiv.org/abs/2609.37457) | 2026-09-26 | Deny/review/allow engine over policies and evidence; own 60k-case benchmark. No LLM in the decision path. | medium |
| [Agenra (v1 title: AgentFlow)](https://arxiv.org/abs/2608.22868) | 2026-08-24, v2 10-15 | Stateful authorization language with Lean-verified core; checks policy revisions. | medium |
| [Governance by Construction (CUGA)](https://arxiv.org/abs/2605.20874) | 2026-05-20 | Policy-as-code at five checkpoints, including approval; healthcare demo only. | medium |
| [AgenticRei](https://arxiv.org/abs/2606.19464) | 2026-06-17 | Logic engine with obligations and waivers; examples only. | low |
| [Kairos](https://arxiv.org/abs/2610.18457) | 2026-10-13 | System-boundary monitor; defers unclear operations to an LLM or human. Security. | low |
| [Agentic Reference Monitor](https://arxiv.org/abs/2604.04035) | 2026-04-05 | Provenance graph; stops leaks through denial feedback. | low |
| [ActPlane](https://arxiv.org/abs/2606.25189) | 2026-06-23 | Kernel (eBPF) policy enforcement for agent harnesses. | low |
| [AEGIS](https://arxiv.org/abs/2603.12621) | 2026-03-13 | Pre-call firewall with audit log. Security demo. | low |
| [Agentao](https://arxiv.org/abs/2608.13574) | 2026-07-04 | Allow/prompt/deny runtime harness. | low |
| [Rel(AI)Build](https://arxiv.org/abs/2606.26924) | 2026-06-25 | Permissions and blocklists for coding agents. | low |

## Gaps
- None of the new summaries reports a τ-bench result.
- Google and Salesforce products: nothing found, not searched individually.
- NVIDIA's 2026-09-28 safety platform and AWS's 2026-06 Guardrails-in-policy update: seen in search only.
- agentgateway, CIRVIX AgentControl, SteerPlane: seen in search only.
