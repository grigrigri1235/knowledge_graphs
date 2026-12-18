# Run plan: finish v5 (session 2, 2026-12-18), revision 2

Status: DRAFT rev 2, waiting for user approval. Source: `/tmp/handoff_2026-12-18_v5.md` (steps 1-6).
Rev 2 adds the user's answers from 2026-12-18 (see "User decisions" at the end).
Code base: commit `27540c7` on branch `v5-extract` (not pushed, not merged).
Rules for every agent: `predicate_correctness/tracker/extract/AGENTS.md`. Each brief: at most 3 deliverables, 1-2 modules, the files to read, about 100k tokens.
Coordinator logs real token use from the harness numbers in `retro/usage_session2.md`.

## Waves

| Wave | What | Agents (model) | Parallel | Cost |
|---|---|---|---|---|
| 0 | Read-only studies: (0a) what the read/change tag is used for; (0b) audit of v4 hand-made domain files on the v5 path; (0c) how a stand-in answer enters Stage 1 | 3 (Sonnet medium) | yes, also with wave 1 | $0 |
| GATE A | Tag design: coordinator puts the options from 0a to the user | user | | |
| 1 | End-to-end run of the guard arm `tracker_v5` on saved v4 conversations (smoke rules) | 1 (Sonnet medium) | with wave 0 | $0 |
| 2 | Remove v4 domain dependencies, build the tool tagger, fix review findings and wave-1 bugs | 4-6 (Sonnet medium) | yes, disjoint files | $0 |
| 3 | Final check, then checkpoint commit | 1 named checker (Sonnet medium) | alone | $0 |
| 4 | Second review, split by module; fix round; checker; checkpoint commit | 3 reviewers (Opus medium), 1-3 fixers, 1 checker | reviewers yes | $0 |
| 5 | Stand-in run: Sonnet 5.5 plays the extraction model on the real policy (tags + Stage 1), then Stage 2 and the end-to-end run | 2 stand-ins (Sonnet), 1 runner | per domain | no API cost |
| 6 | Docs: refresh `plan.tex`/`plan.pdf`; wiki ingest | 2 (Sonnet medium) | yes | $0 |
| 7 | Report via `/write-claude-leads`, `next_time.md`, handoff | coordinator with user | no | $0 |

Order: {0, 1} -> GATE A -> 2 -> 3 -> 4 -> 5 -> 6 -> 7.
Wave 1 runs before wave 2, because wave 2 edits modules that the guard imports.
The real gpt-5.3-codex run is not in this session. It needs a separate OK.

## Wave 0: read-only studies
- 0a, the read/change tag. The guard checks every action, reads included. The tag does not decide what gets checked. A grep on `27540c7` found these uses:
  - the approval floor (`window.py:241-252`): a change resets where the guard looks for approval;
  - the target row and create vs update (`stage0.py:417-424`, `window.py:176-214`, `stage2_facts.py:140`);
  - one line in the Stage 1 prompt (`stage1.py:98`);
  - an event field (`live_db.py:101`).
  The agent makes a table, one row per use: what it needs, what breaks if every tool is treated the same, and whether it is needed before the call runs or only after.
  Uses needed only after the call could come from a live-DB diff around the executed call, with no LLM and no table.
  The agent also checks whether Stage 0's foreign-key target finding can run for every tool, not only tagged writes.
- 0b, v4 dependency audit. List every hand-made per-domain v4 file that is reachable from Stage 0 through the `tracker_v5` arm, not only `data/tool_table.json`. Known references: `tracker/state/state.py`, `facts/expr.py`, `facts/fact_file.py`, `facts/tool_check.py`, `guard/block_memory.py`. For each: on the v5 path or not, what it reads, what O already holds to replace it.
- 0c, stand-in entry. AGENTS.md names "standin" and "saved" backends. Check whether a subagent's answer can enter Stage 1 (and the tagger) as a saved file, checked by the real schema code. Say what is missing.

## GATE A: tag design (pipeline, goes to the user)
Options, to be made concrete by 0a:
- An LLM reads each tool's description and tags it read or change. If the answer is missing or unclear, the tool counts as a change (fail closed).
- A live-DB diff after each executed call, for the uses that need only the past.
- Both: the diff catches a change tagged as read, which would fail open.

## Wave 1: end-to-end run (plan part P10, not done before)
- Input: the smoke fixtures, compiled by `scripts/v5_smoke.py`, written to `predicate_correctness/output/v5_e2e/<domain>/`.
- Run: the offline runner with `--arms tracker_v5` on 2-3 saved v4 conversations per domain.
- Question backend: the fake backend. The v5 answers hook wraps v4's metered backend. So the agent must name the fake backend and show zero paid calls.
- Pass criteria: the arm loads the files; every action is checked (tools and `respond`); at least one rule fires; at least one question is asked through the window rule; zero paid calls.
- The agent also checks whether the offline replay reads the DB through `LiveState`. If not, the live-DB path is "not covered".
- Mode: run and report. Fixes only in its own new script.
- Deliverables: `scripts/v5_e2e.py` plus a short test; a result table per conversation; bugs with repro steps.

## Wave 2: fixes (failing test first, each agent runs only its own tests)
| Id | What | Files (final list after 0b) |
|---|---|---|
| 2a | Pass maps built from O on the v5 path for every v4 dependency 0b finds. Includes review #6 (DB kinds) and `changes_db` in `live_db.py`. v4 defaults untouched. One agent per module group. | `tracker/state/live_db.py`, `tracker/guard/arms.py` (v5 branch), others named by 0b |
| 2b | Tool tagger in Stage 0 per GATE A. No read of `tool_table.json`. Unclear means change. Fake and stand-in backends; the real backend is gated like Stage 1. | `tracker/extract/stage0.py`, a new tagger module |
| 2c | Review #12: the expression validator accepts `-True` | `tracker/facts/expr.py`, `tracker/facts/fact_eval.py` (v4, additive); proof gates light |
| 2d | Bugs from wave 1 | named after wave 1 |
| 2e | Review #10 (allow polarity under `not`) and #11 (empty window: keep "no", log `{"v5":"ask","branch":"empty_window"}`) | `tracker/extract/runtime_v5.py`, `tracker/extract/stage2_facts.py` |
| 2f | Stand-in backend for Stage 1 and the tagger, if 0c says it is missing | `tracker/extract/stage1.py` backend part |

Acceptance test for "no v4 domain dependency": a made-up domain runs from Stage 0 through the arm with the v4 table loader patched to raise. Airline and retail cannot show this, because their names match the v4 files.

## Wave 3: final checker, then commit
One named agent, while nothing else runs: `scripts/run_tests_parallel.sh`, `scripts/proof_gates.sh light` (OVERALL PASS, G1 = baseline), `scripts/v5_smoke.py`, `scripts/v5_e2e.py`. Reports only.
Then the coordinator commits locally with named paths (never `git add -A`). The 9 proof-gate run folders and `next_time.md` stay out. No push.

## Wave 4: second review
- Read-only. Each reviewer returns at most 12 findings. The coordinator merges them into `review/p11b_review.md`.
- R1: `stage0`, the tagger, `ontology`, `splitter`, `window`, `draft`.
- R2: `stage1` (prompt, runner, backends), `helpers`, `stage2_rules`, `stage2_facts`.
- R3: `runtime_v5`, `live_db`, `guard/arms.py`, `guard/tracker.py`, runner wiring (`bind_v5`, `live_db.bind`, the answers hook), v4 expression hooks. P11a skipped this group.
- Fix round: bugs and fail-open risks get fixed. Pipeline design items go to the user. Checker again, then a checkpoint commit.
- Retro on about 1 in 5 runs, the ones that went wrong.

## Wave 5: stand-in run (no API cost)
- A Sonnet 5.5 subagent plays the extraction model, one per domain. It tags the tools and answers each Stage 1 chunk.
- It sees only the rendered prompt the real model would get. It must not read `tool_table.json`, tool source code or v4 files. This is by instruction only, since a subagent has full tools.
- Its answers enter as saved files and pass the real schema checks. Then Stage 2 compiles them, and `scripts/v5_e2e.py` runs the guard on them.
- One-off measurement, outside the pipeline and the test suite: compare the stand-in tags with v4's table. Report the error direction (change tagged as read is the dangerous one).
- All output is labelled "stand-in". It does not test whether Azure accepts the strict schema.
- Not known: how close Sonnet 5.5 is to gpt-5.3-codex. No earlier Sonnet is offered; Haiku 5.5 is the weaker choice.

## Wave 6: docs
- 6a: rewrite `plan.tex` and compile `plan.pdf` to match `decisions.md` (newest line wins).
- 6b: wiki ingest with dated claims. Supersede "code uncommitted" with `27540c7`. Pages for the tag design, the v4 audit, the e2e result, the p11b review, the stand-in run. Update `index.md`.

## Wave 7: report
- Report via `/write-claude-leads` with the user (`.tex` and PDF).
- Update `next_time.md` (it has uncommitted edits, read first). Handoff via `/handoff`.

## User decisions, 2026-12-18 (session 2)
- Commits at checkpoints: yes, local, no push.
- No dependency on domain-specific work done in v4 (hand-made files such as `data/tool_table.json`).
- Tools get tagged read or change by an LLM reading their descriptions.
- For this session a Sonnet 5.5 subagent plays the extraction model. Open: does this also cover Stage 1 rule writing? Rev 2 assumes yes (wave 5).
- Review findings and other code matters: coordinator decides. Pipeline matters go to the user.
- Wiki-lint cron: dropped. One wiki lint at session end.

## Not covered
- The real gpt-5.3-codex run and Azure strict-schema acceptance.
- Task-success runs and the v4 rerun with the live DB.
- Possibly the live-DB path (see wave 1 check).
