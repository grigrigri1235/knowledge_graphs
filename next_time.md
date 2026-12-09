# Next time: start here

## Main focus: Fujitsu's next steps (contact: Mor; meeting with Eran and Avi)
1. **Renewed literature review** on papers that implemented a Deterministic Governance suite. Owner: Eran. **Current step.**
2. **Define the paper's contribution.** Fujitsu thinks it is not sharp enough yet. Owner: Eran, then Fujitsu.
3. **Task definition** (Eran + Fujitsu):
   - (a) Agentic tools enforcement: given the trajectory history plus the next tool call, is there a policy violation? (the classic enforcement definition).
   - (b) Agentic utility conditioned by policy: agent quality at completing tasks, given it violates no policy during execution.
   - Mor says our current experiments target (b). Mor attached an example from the data: a task completed while violating a policy. Realistic, possibly an interesting task.
4. **General timeline up to paper submission.** Owner: Eran.
5. **Find a relevant ICLR workshop.** Owner: Fujitsu. Not announced yet; deadline probably 1 Feb 2027.

**Order:** finish item 1 as a deliverable for Fujitsu, then 3, then 2, then 4.
- `docs/planning/lit_review/brief/brief.pdf` is an INTERNAL pre-brainstorm brief (improvement directions, our weak points). Do not send it to Fujitsu. An outward-facing lit review is still needed.
- **Open question for Eran (unanswered):** which task is the paper's main task, (a) or (b)? Recommendation given: (a) as main, with our results as the downstream "does not hurt success" effect. (a) needs per-call violation labels; our "unexpected write" signal is only a proxy.
- **No measurement now.** Eran does not want latency, cost or ablation runs for the moment.

## The project
- **Goal:** a cheap policy guard for tool-using LLM agents (customer service). It checks each write against the policy before the write runs.
- **Baseline:** TGR ("Rules + Judge"), the partner's guard. It has 98 rules over 66 facts, and one big LLM judge sets every fact. A Claude agent wrote the rules and facts in one plain pass, with no method behind it, so they are not ground truth. Code: `predicate_correctness/vendor/tgr/`.
- **Our guard** ("tracker v4" in the code) uses the same rules. Code alone sets 40 of the facts; the other 26 use code plus one of 12 tiny yes/no LLM questions.
- **Dev results** (τ-bench v1, airline + retail): our guard costs 6-10% of what TGR costs, and task success is not worse. Report: `docs/reports/tracker_v4_report.md`. These are the (b)-type results.
- **Paper:** `docs/reports/paper/outline_method.tex`. Decision log: `docs/planning/paper/brainstorm.md` §15 (the newest row wins).

## Read first
- `docs/planning/lit_review/review.md`: 22 guards compared with ours. §6 has the "take into our guard" list and the arm ranking.
- `docs/planning/lit_review/guards/*.md`: one note per guard, with its sources. `00_our_method.md` is a one-page brief of our guard. `01_candidates.md`, `02_other_methods.md` and `03_citation_check.md` hold the open and unverified items.
- **Main finding:** no deterministic guard reads facts that need the conversation's meaning (consent, stated reason, complaint). Those guards beat ours on 0 LLM calls per check, measured latency, formal guarantees and prompt-injection defense.

## Later ideas for improving the guard (not the agenda)
See `docs/planning/lit_review/review.md` §6 (commitment match, rule audit by solver, provenance tags, obligation checks, injection tests, arms such as FORGE and ToolGuard). Related: `docs/planning/rule_building/summary.pdf` (building rules from policy text; its algorithm grill is pending).

## Open
- `docs/planning/lit_review/`, `handbook/`, `predicate_correctness/output/refactor_baseline/` and `docs/planning/lit_review/brief_overleaf.zip` are uncommitted. Ask the user before committing.
- Before any paid run: rerun B1v4 (2 conversations), then read `docs/planning/reorg_2026_12/findings/J_behaviour_changes.md`.
- The reply email to Omer is not sent yet: `docs/planning/paper/email_omer_reply.txt`.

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
- `grilling`: to start the task-definition and contribution brainstorm.
- `deep-research` / `research`: for the outward-facing lit review.
- `workflow-authoring`: before any multi-agent run.
- `codebase-design`, `code-review`: if changes touch `tracker/`.
- `handoff`: at the end (it writes to this file).
