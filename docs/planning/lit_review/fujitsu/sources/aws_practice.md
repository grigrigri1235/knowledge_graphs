# AgentCore Policy in practice (searched 2026-12-11, ~9 searches/fetches)

Bottom line: almost no independent practitioner material. No Reddit, HN, re:Post, Medium/dev.to, talk or comparison posts surfaced. Search engine returned only AWS docs/blogs. Independent signal is limited to GitHub issues (below). gh CLI not installed; issues found via GitHub search API.

## Independent (GitHub issues, user-filed)
- aws/aws-cdk #39530, 2026-10-28, open. CDK Policy construct always writes Cedar statement, so guardrail/temporal policies fail in CloudFormation ("unexpected token guardrails"). No enforcementMode prop, so LOG_ONLY rollout needs CfnPolicy. Maintainer confirmed on v2.273/2.275. https://github.com/aws/aws-cdk/issues/39530
- awslabs/agentcore-samples #2397, 2026-11-24, open. Decision logs in CloudWatch cannot prove to an auditor that a denied call never ran, or that session budgets are right (timeouts). https://github.com/awslabs/agentcore-samples/issues/2397
- aws/bedrock-agentcore-starter-toolkit #395, opened 2025-12-06, closed 2026-11-23 "not planned". NL policy-authoring notebook missing policy-generation APIs. https://github.com/aws/bedrock-agentcore-starter-toolkit/issues/395
- hashicorp/terraform-provider-aws #48648, 2026-06-26, open. Terraform lacks definition.policy support. https://github.com/hashicorp/terraform-provider-aws/issues/48648
- aws/agentcore-cli #3000 (2026-12-06, migrate fails on suffixed engine names) and #1581 (policy docs still unwritten, open). https://github.com/aws/agentcore-cli/issues/3000
- chrisbennight/tyk-plus-plugins #145, 2026-12-01: a third-party gateway project cites AgentCore as the model for exposing all tool arguments to Cedar. Adoption/imitation signal only. https://github.com/chrisbennight/tyk-plus-plugins/issues/145
- Tooling gaps (IaC, CLI) suggest early adoption, not heavy production use. Not proven.

## AWS-sourced (not independent)
- Limits: no regex (only `like` wildcards), no floats (Decimal, 4 places), schema under 200 KB, 1,000 policies per engine, no wildcard actions/resources, no date/time compare at GA. https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-limitations-section.html
- NL to Cedar: custom claims must be in the prompt; failure code NOT_TRANSLATABLE; ALLOW_ALL warning; Cedar Analysis rejects bad output. https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-generation-validation.html
- Gotchas in docs: two-phase deploy because policy needs the gateway ARN; action names use `Target___tool` (three underscores). https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-getting-started.html
- Temporal (stateful) policies and rate limiting added 2026-08-06, which fills the "single call judged in isolation" gap. https://aws.amazon.com/about-aws/whats-new/2026/08/temporal-policies-agentcore
- Cost: AWS pricing page bills per authorization request; NL authoring billed by input tokens. A third party (cloudburn.io, leanopstech.com; not verified against AWS) gives $0.000025 per request. https://aws.amazon.com/bedrock/agentcore/pricing/
- Latency: no published number, only a CloudWatch latency metric. Not measured by anyone found.

## Not found
Real-world NL-to-Cedar mistake reports, latency benchmarks, cost reports, HN/Reddit threads, comparisons with OPA/others.
