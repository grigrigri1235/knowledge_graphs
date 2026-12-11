# Next time: start here

## Where we stopped (2026-12-09)
Item 1 (lit review for Fujitsu) has a finished draft, pushed in commit `b9bbbce`:
`docs/planning/lit_review/fujitsu/main.pdf` (11 pages: ~8.5 main body, 1 appendix, refs).
- How it was made: `fujitsu/plan.md` (plan), `writer_brief.md` (rules for writers), `council/tally.md` (3-of-5 cut votes), `review_notes.md` (fact fixes + open doubts).
- The user read the PDF up to and including AgentSpec (section 3) and gave edits (all committed). Resume reading at RLVM. Ask for their notes before anything is sent to Fujitsu. Sending is the user's call.
- Open doubts (in `review_notes.md`): how NOMOS gets consent from user turns is our reading; LeanGuard's model/prompt is unpublished; PolicyGuard's dollar range is our own sum.

**Framing correction (important for the paper).** It is false that "no deterministic guard reads meaning facts". Several read consent narrowly: keywords, a fixed CONFIRM reply, the agent's own report, user-turn cues (NOMOS), or an LLM call outside the proof (LeanGuard). Reasons and complaints are mostly dropped, left to the agent, or sent to one broad LLM call. So our gap is narrower: reading consent, reasons and complaints with small, checked yes/no questions. `review.md` and `brief/` still carry the old claim.

## What to do next (user's order: 1, then 3, then 2, then 4)
1. **Lit review:** get the user's notes on `main.pdf`, fix them, recompile (`conda run -n graph_project_env tectonic main.tex` in `fujitsu/`).
2. **Task definition (item 3).** Brainstorm/grill with the user. Main open question: is the paper's main task (a) per-call violation detection or (b) task success given no violation? Earlier recommendation: (a) as main, (b) as the "does not hurt success" result.
   - Discussed in chat: the meeting's "F1" = precision/recall of a per-call violation detector against true labels. It is not circular: labels are made offline with the full trajectory (slow, costly), the guard decides live before the call. Label sources: people label a sample; violations built in on purpose (change one call in a clean trajectory); a strong LLM offline plus human spot checks. Labels must not come from our 98 rules (an LLM wrote them; they are not ground truth).
   - τ-bench grades only the final database state, so "succeeded but violated" is invisible to it (Mor's example). Per-call labels serve both (a) and (b).
   - arXiv 2612.05202 reports false-allow / false-deny rates per tool call: a usable model for (a). See `fujitsu/sources/arxiv_2612_05202.md`.
   - Not checked: whether a benchmark with per-call violation labels already exists. Worth one search agent.
3. **Contribution (item 2):** sharpen using the corrected gap above.
4. **Timeline to submission (item 4).** ICLR workshop deadline likely 1 Feb 2027 (Fujitsu finds the workshop).

## TODO
- **Learn more about Cedar** (AWS rule language). Idea to check: AWS's plain-English converter returns "not translatable" for rules it cannot express. Those may be exactly the rules our tiny yes/no questions handle. Pitch: a Cedar-like engine for exact fields, our questions for the rest. Notes: `docs/planning/lit_review/fujitsu/sources/aws_policy.md`, `aws_practice.md`, `cedar_paper_flags.md`.
- AWS also feeds ML scores into fixed rules as a number: the same shape as our guard. Useful to defend the design.

## Fujitsu's next-steps email (contact: Mor; meeting with Eran and Avi)
1. Renewed lit review on Deterministic Governance suites (Eran). Draft done.
2. Define the paper's contribution (Eran, then Fujitsu).
3. Task definition (Eran + Fujitsu): (a) given history + next tool call, is there a violation? (b) agent quality given no violation during execution. Mor says our experiments target (b), and attached a realistic example of a task completed while violating policy.
4. General timeline to submission (Eran).
5. Find an ICLR workshop (Fujitsu). Not announced yet.

## The project (short)
- Cheap policy guard for tool-using customer-service agents. It checks each write before it runs.
- Baseline TGR ("Rules + Judge"): 98 rules over 66 facts, one big LLM judge sets every fact. A Claude agent wrote the rules in one pass; not audited. Code: `predicate_correctness/vendor/tgr/`.
- Our guard ("tracker v4"): same rules; code sets 40 facts, the other 26 use code + 12 tiny yes/no questions with code-checked quotes.
- Dev results (τ-bench v1): far cheaper than TGR, success not worse. `docs/reports/tracker_v4_report.md`. These are (b)-type results.
- Paper: `docs/reports/paper/outline_method.tex`. Decision log: `docs/planning/paper/brainstorm.md` §15 (newest row wins).
- No measurement runs for now (no latency/cost/ablation), per the user.

## Sources
- `docs/planning/lit_review/review.md` (22 guards vs ours), `guards/*.md` (one note per guard), `00_our_method.md`.
- `docs/planning/lit_review/brief/brief.pdf`: INTERNAL, never send. The user read up to Direction 5. Directions 6-9 (measurement) are unread.
- `fujitsu/sources/`: scouting notes on Microsoft Agent Governance Toolkit, AWS AgentCore Policy, arXiv 2612.05202, plus the coverage audit and probe.

## Open
- Uncommitted: `next_time.md`, `docs/planning/lit_review/brief_overleaf.zip`, a deleted `Zone.Identifier` file. Ask before committing.
- Before any paid run: rerun B1v4 (2 conversations), then read `docs/planning/reorg_2026_12/findings/J_behaviour_changes.md`.
- Reply email to Omer not sent: `docs/planning/paper/email_omer_reply.txt`.

## How the user wants work done
- Grill first, then a plan (.md + compiled .tex with diagrams), then stop for approval before any edit or run. No paid call or push without asking.
- Very short chat messages. Writing style: user's CLAUDE.md (point first, one idea per sentence, plain words, flat tone).
- Delegate heavily. Pattern that worked: Sonnet 5.5 medium for reading/writing parts in parallel on disjoint files; Opus 5.5 medium for judging, merging and review; councils of 3 Opus + 2 Fable 5.2 (medium) with 3-of-5 majority for cut decisions.
- Search notes can attach wrong URLs: check against arXiv abstract pages.

## Env
- LaTeX: `conda run -n graph_project_env tectonic file.tex`.
- Code install: `~/venvs/tau-bench/bin/python -m pip install -e predicate_correctness --no-deps`. Proof checks: `predicate_correctness/scripts/proof_gates.sh light|full`. Maps: `codebase_structure.md`, `GLOSSARY.md`.
- Paid runs use Azure AI Foundry with a managed identity: this VM only.
- `git push` from a Claude shell worked this session; if it fails with a stale VS Code login link, the user pushes from a new terminal.

## Suggested skills
- `grilling`: task definition (item 3) and contribution (item 2).
- `research`: one bounded search for benchmarks with per-call violation labels.
- `workflow-authoring`: before any multi-agent run.
- `handoff`: at the end of the session.
