# Next time: start here

**Focus:** brainstorm and improve our guard, using the literature review in `docs/planning/lit_review/`.

## The project
- **Goal:** a cheap policy guard for tool-using LLM agents (customer service). It checks each write against the policy before the write runs.
- **Baseline:** TGR ("Rules + Judge"), the partner's guard. It has 98 rules over 66 facts, and one big LLM judge sets every fact. A Claude agent wrote the rules and facts in one plain pass, with no method behind it, so they are not ground truth. Code: `predicate_correctness/vendor/tgr/`.
- **Our guard** ("tracker v4" in the code) uses the same rules. Code alone sets 40 of the facts; the other 26 use code plus one of 12 tiny yes/no LLM questions.
- **Dev results** (τ-bench v1, airline + retail): our guard costs 6-10% of what TGR costs, and task success is not worse. Report: `docs/reports/tracker_v4_report.md`.
- **Paper:** `docs/reports/paper/outline_method.tex`. Decision log: `docs/planning/paper/brainstorm.md` §15 (the newest row wins).

## Read first
- `docs/planning/lit_review/review.md`: 22 guards compared with ours. §6 has the "take into our guard" list and the arm ranking.
- `docs/planning/lit_review/guards/*.md`: one note per guard, with its sources. `00_our_method.md` is a one-page brief of our guard. `01_candidates.md`, `02_other_methods.md` and `03_citation_check.md` hold the open and unverified items.
- **Main finding:** no deterministic guard reads facts that need the conversation's meaning (consent, stated reason, complaint). Those guards beat ours on 0 LLM calls per check, measured latency, formal guarantees and prompt-injection defense.

## Candidate directions (agree them with the user first)
1. Commitment match: the executed call must equal what the user was shown (LedgerAgent).
2. A solver or static audit of the 98 rules (ActGov, NOMOS).
3. Provenance tags on write arguments, recording where each value came from (CaMeL, FIDES).
4. Required-action and obligation checks. Workflow-order checks (PolicyGuide).
5. Test whether text injected into tool outputs can sway the tiny questions.
6. **Measure latency and cost per check.** We have neither number, and it is our weakest point against every deterministic guard.
7. Cheap ablations: replace the 26 question facts with keyword lists, with nothing, or with the agent's own say-so.
8. Arms: FORGE and ToolGuard first. PolicyGuard has no licence, so ask its authors. Recheck whether Agent-C (the only other guard on τ-bench v1) and LedgerAgent have released code.
9. Paper fix: state which baseline each gain is measured against (TGR or no guard).

Related work: `docs/planning/rule_building/summary.pdf` (8 pages) covers how to build the rules automatically from the policy text. Its algorithm grill is pending, for later.

## Open
- `docs/planning/lit_review/`, `handbook/` and `predicate_correctness/output/refactor_baseline/` are uncommitted. Ask the user before committing them.
- Before any paid run: rerun B1v4 (2 conversations), then read `docs/planning/reorg_2026_12/findings/J_behaviour_changes.md`.
- The reply email to the company contact is not sent yet: `docs/planning/paper/`.

## How the user wants work done
- Grill first, then a plan (.md + .html), then **stop for approval** before any edit or run. No paid call or push without asking.
- **Writing:** follow `docs/planning/rule_building/latent_thinking.pdf`: the answer first, short plain prose in numbered parts, few bullets, diagrams, numbered citations [1]. Name methods, not papers or tools: the user wants to learn and get inspired. Keep it short.
- **Research agents:** Fable 5.2 (medium) leads write the search questions. Many Sonnet 5.5 (medium) searchers each write a short note with URLs, from at most 8 sources. Opus 5.5 (medium) filters. Writers come next (Opus if Sonnet is too weak), then an Opus review. Bound every task tightly and use low effort for mechanical work. Parallel agents must work on disjoint files.
- Search notes can attach the wrong URL to an idea. Have an agent check the links against the arXiv abstract pages.

## Env
- Code install: `~/venvs/tau-bench/bin/python -m pip install -e predicate_correctness --no-deps`. Proof checks: `predicate_correctness/scripts/proof_gates.sh light|full`. Maps: `codebase_structure.md`, `GLOSSARY.md`.
- Paid runs use Azure AI Foundry with a managed identity, so they only work on this VM.
- LaTeX: `conda run -n graph_project_env tectonic file.tex`.
- `git push` from a Claude shell may fail with a stale VS Code login link. The user then pushes from a new terminal.

## Suggested skills
- `grilling`: to start the brainstorm.
- `workflow-authoring`: before any multi-agent run.
- `deep-research` / `research`: for more lit work.
- `codebase-design`, `code-review`: if changes touch `tracker/`.
- `handoff`: at the end (it writes to this file).
