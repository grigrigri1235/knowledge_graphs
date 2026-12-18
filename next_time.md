# Next time: start here

## 2026-12-18 (session 2): v5 hardened and run end to end with a Sonnet stand-in ($0, no paid calls)
- Branch `v5-extract`, local commits a3e01fb .. (7 commits, see git log). NOT pushed (the remote has only the 13:56 "sync" commit).
- Read first: `v5_architechture/wiki/index.md`, then `v5_architechture/rule_building/run_plan_finish.md` (session-2 plan) and the end of `decisions.md`.
- Done: no v4 hand-made domain data on the v5 path (acceptance test), LLM tool tagger (read/update/create, councils in `council_effect/`), second review p11b + fixes, formula language council (`formula/formula_and_council.pdf`), stand-in runs 1 / 2 / 2c (`study/5a`..`5e`): run 2c has 0 stubs, 0 dropped rules, one real catch v4 missed (airline baggage, C3.r5).
- Open, ask the user first: (1) should a dropped rule fail the stand-in run (coordinator: yes); (2) fail-open review of the code after a3e01fb (p11b reviewed a3e01fb; the wave-4 fixes in 9365db7 and everything later are unreviewed) before any paid run, 5-6 reviewers at 3-4 modules each (coordinator: yes); (3) report via /write-claude-leads on stand-in results now, or after the paid gpt-5.3-codex run; (4) the paid run itself (check the tagger's gated real-backend path and Azure strict-schema fit at $0 first).
- Known gaps: rule quality not measured (fake question backend decides most blocks); many uncited policy sentences not sorted (description vs real miss); O has no product field on retail variants; airline run 2 wrote no transfer rule.

## 2026-12-18: v5 pipeline built ($0), committed on branch `v5-extract` (27540c7, not pushed)
- Handoff: `/tmp/handoff_2026-12-18_v5.md` (may be wiped by reboot; the wiki has the same knowledge).
- Memory: `v5_architechture/wiki/index.md`. Decisions: `v5_architechture/rule_building/decisions.md`.
- Next: end-to-end $0 run with the tracker_v5 arm, leftover review findings, second review, refresh plan PDF; then ASK before the first paid Stage 1 run; then report via /write-claude-leads.

## 2026-12-15: two active directions (work on both at once)
1. **Close the paper with v4** (current guard: tracker v4).
2. **v5 architecture**, in `/home/azureuser/code_projects/v5_architechture/`. This is an active work item.
   - Rule building workflow (brainstorm stage): `v5_architechture/rule_building/workflow.md`.

## 2026-12-15: NEXT TASK = analyze the paper in `docs/online_material/`
- File: `docs/online_material/Neuro_Symbolic_Ai_For_Context-Aware_Decision_Making_In_Real_Time_Systems.pdf` (not read yet).
- Goal: understand it, then judge how well it fits our pipeline (guard = code facts + tiny yes/no questions). Output for the user: .tex compiled to PDF with visuals (user's CLAUDE.md rule 6).
- Handoff doc: `/tmp/handoff_2026-12-15.md`.

## 2026-12-15: meeting done
- Lit review findings and the governance-metric brainstorm were presented. No pushback.
- Reports live in `~/reports` (one git repo, Overleaf remote; folders `lit_rev/`, `governance_score/`). Overleaf main = `1651bb7` on 2026-12-14.
- Governance metric result: consent violations too rare on τ-bench (2/316 guard-off successes). Eligibility is the likely metric: 31 of 35 τ-bench rules checkable by code; labeler = Fable/Opus offline, guard code by Codex 5.3. Notes: `docs/planning/task_def/` (`metric_feasibility.md`, `eligibility_feasibility.md`, `benchmark_search/`).
- Lit review extra finding: `docs/planning/lit_review/rule_building_check.md` (11/15 guards hand-written rules, median 1.5 benchmarks, 0 held-out splits).

## Later (not next session)
- Fill the paper outline (`docs/reports/paper/outline_method.tex`), run benchmarks, prepare for submission.
- Find relevant workshops (ICLR 2027 workshop deadline likely 1 Feb 2027).

## TOP PRIORITY: make the lit review readable for the advisors (2026-12-11)
- **2026-12-14: repo root moved to `~/reports`** (folders `lit_rev/`, `governance_score/`; same Overleaf project; set Overleaf main document per folder). Older line below is superseded on the path.
- **Live copy is now `~/reports/lit_rev`** (its own git repo, branch `main`, remote `overleaf` = Overleaf project `6b1c23d1acd8efa3aebd40a0`). Edit there, not in `docs/planning/lit_review/fujitsu/` (that folder is the frozen sent version).
  - Layout: `main.tex`, `references.tex`, `sections/1_summary.tex` .. `7_ideas_to_take.tex`, `figures/*.tex`. Compile: `conda run -n graph_project_env tectonic main.tex`.
  - Sync: `git pull` before any local edit; commit, then `git push` (ask the user before pushing). Overleaf auth: credential file `~/.config/git/overleaf-credentials` (token inside; never print it, never commit it). The user rotated the token.
  - Overleaf comments and tracked changes do NOT come through git. Ask the user to paste the advisor's comments.
- **Advisor feedback:** "A great start, but it needs work to become readable." They will comment in Overleaf. The user must share the project with them (Share button).
- **Opus readability review:** `docs/planning/lit_review/fujitsu/readability_review.md`. Top fixes it suggests: an introduction, define our terms once, cut repeated weakness sentences, a closing synthesis. It conflicts with three user choices (no big table, the superscript markers, no ranking text): ask before changing those.
- **The user's view:** they read it all and found it fine. Recommendation given: wait for the advisor's comments; do intro + terms + repetition + synthesis first only if the user wants a head start.
- Next step: ask the user which fixes to do, or whether to wait for the advisor's comments. Plan first, then edit, per the user's rules.

## Governance score brainstorm (2026-12-14)
- Doc: `~/reports/governance_score/main.tex` (2 pages, pushed to Overleaf `cfe7a69`). Metric: CuP + share of successes with a violation. Recommends rule checks + judge (option C), email PAE / Near-Miss authors.
- Search notes: `docs/planning/task_def/benchmark_search/` (papers_deep.md, repos_check.md are the refined ones).
- 2026-12-14 feasibility check (no paid calls): real consent violations 2/316 guard-off successes, 0 with any guard; guards cannot be separated (need ~1,000-7,000 runs/arm). Verdict: not feasible on current data for consent. Notes: `docs/planning/task_def/consent_probe.md`, `metric_feasibility.md`. Pushed `1b50112`. Not checked: eligibility violations, regex recall.
- Open decisions from the Fable proofread: example is a cancel (not refund); τ²-bench gloss; page 1 is full.

## Where we stopped (2026-12-11)
**Item 1 is done: the lit review was sent to Fujitsu** (`docs/planning/lit_review/fujitsu/main.pdf`, 11 pages, last commit `931447c`).
- Structure: Answer, Our guard, 4 method groups (fixed rules on the call; order and obligations; consent and commitments; data flow and injection), then a ranked "Ideas to take" list. No appendix.
- How it was made: `fujitsu/plan.md`, `writer_brief.md`, councils in `council/`, `council2/`, `council3/` (`council3/reasons.md` has each voter's reasons for the idea ranking), fact notes in `fujitsu/sources/`.
- Source markers in the PDF: superscript 1-5 (paper / results / docs / code / our inference), legend in the page footer.

**Lit review files (all in `docs/planning/lit_review/fujitsu/`):**
- `main.pdf` (sent), built from `main.tex` + `s_answer.tex`, `s_ours.tex`, `s_g1.tex`..`s_g4.tex`, `s_ideas.tex`, `fig_*.tex`, `refs_*.tex`. Compile: `conda run -n graph_project_env tectonic main.tex`.
- `plan.md` / `plan.pdf`: the approved plan. `writer_brief.md`: rules the writers followed.
- `council/`, `council2/`: cut votes and tallies. `council3/`: idea ranking (`tally.md`, `reasons.md`).
- `sources/`: fact notes behind the claims (Microsoft `agt_*.md`, AWS `aws_*.md`, Cedar `cedar_*.md`, NOMOS, 3 Dec paper, our own porting `our_porting.md`).
- Older research the review drew on: `docs/planning/lit_review/review.md`, `guards/*.md`, `00_our_method.md`.

**Framing (important for the paper).** Several deterministic guards read consent narrowly (keywords, a fixed CONFIRM reply, the agent's own report). Reasons and complaints are mostly dropped, left to the agent, or sent to one broad LLM call. Our gap: reading consent, reasons and complaints with small yes/no questions whose quote code checks.

**Main threat found: Microsoft Agent Governance Toolkit** (open source, deterministic engine, plug-in LLM classifiers). A reviewer may ask "why not that toolkit plus one LLM classifier per fact?". We beat one big judge (TGR) on cost; we have NOT compared against a plain per-fact LLM classifier on accuracy or stability. Plan that comparison when measurement is allowed. Notes: `fujitsu/sources/agt_*.md`.

**Correction recorded:** no person checked our code facts, our 12 questions, or the code-vs-question split; LLM agents wrote them. Docs were fixed (commit `b8197f0`).

## What to do next (user's order: 3, then 2, then 4)
1. **Wait for Fujitsu's feedback on the review**, and fix if they ask.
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
1. Renewed lit review on Deterministic Governance suites (Eran). Sent 2026-12-11.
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
