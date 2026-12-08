# Project state: start here

## What the project is
- **Goal:** a cheap policy guard for tool-using LLM agents (customer service: cancel an order, refund, change a
  flight). The guard checks each write the agent tries against the written policy, before it runs.
- **Starting point:** TGR, the partner's guard (built on ShieldAgent's code; copy in
  `predicate_correctness/vendor/tgr/`). 98 rules over 66 facts; one big LLM judge sets all facts at every check,
  with the whole policy and conversation in its prompt. In the paper it is the arm **"Rules + Judge"**.
- **Our method** (tracker v4 in the code; `[METHOD]` in the paper, name still open): same rules and facts, but each
  fact gets its value from its cheapest source. 40 facts are set by code (call arguments, database replay, tool log,
  message structure). 26 use code plus one tiny yes/no LLM question on 1-2 messages that code picks (12 questions).
- **Result so far** (development runs on τ-bench airline + retail, gpt-6-luna; `docs/reports/tracker_v4_report.md`):
  guard cost 6-10% of Rules + Judge; 24% vs 88% of checks need an LLM call; task success not worse
  (main test 0.673 vs 0.657).

## The paper (current work)
- **Outline:** `docs/reports/paper/outline_method.tex` / `.pdf` (9 pages). `XX` = planned run, red `[todo]` = open
  item. The body holds only method counts; development-run results are in Appendix F.
- **Claim:** the guard is far cheaper than LLM guards, and task success and illegal writes are not worse than under
  Rules + Judge.
- **Plan** (agreed with the academic advisor; Omer has not approved yet). Decision log: `docs/planning/paper/brainstorm.md` §15.

| Part | What |
|---|---|
| Models | gpt-6-luna for every agent, user and guard role and the rule builder. Agent S = medium effort, agent W = no reasoning (W tries more forbidden writes). Tiny questions at low effort. gpt-5.3-codex writes the code facts once per new domain (pilot on one domain first). Backup weak agent: gpt-5.4-nano. |
| Benchmarks | Dev: τ-bench airline + retail (rerun, 1 try; long retail tasks with agent S only). Tests: τ² telecom, τ³ banking, τ³ airline/retail, Thinkingbox-Bench (all 507 tasks, 1 try), CXBench. Tries: S 4, W 2. |
| Arms | No guard, LLM guard, PolicyGuard, LeanGuard, ToolGuard (airline only), FORGE (τ³ airline/retail only), Rules + Judge, [METHOD]. We run every guard ourselves, with gpt-6-luna inside. |
| Metrics | Guard $ per 1,000 conversations and its ratio to Rules + Judge; guard LLM calls and tokens; success; illegal writes (automatic, from gold actions); rule coverage. |
| "Not worse" | [METHOD] minus Rules + Judge, task bootstrap 95% CI, margins -0.10 (success) and +0.05 (illegal writes), pre-registered. Main claim: one test per agent, pooled over the 5 tests. |
| Only if a reviewer asks | Ablations A-C (design in `brainstorm.md` §9) and a gpt-6.2-sol check (`brainstorm.md` §15 row 14, ~$211 list). Not in the outline. |
| Cost | Luna runs ~$0.76k standard / ~$0.39k Flex / ~$0.28k Flex + caching; codex ~$840 for 14 domains (~$300 cached). Flex is a direct-OpenAI tier: not checked against Azure prices. The email says $1,000-2,000 in total. |

- **People:** Omer (company contact; approves models and money; already approved gpt-6-luna and gpt-5.4-nano), with
  Avi and Oren on the thread. The academic advisor agreed on the plan. The partner (Rules + Judge code) is a co-author.

## Where things are
| Path | What |
|---|---|
| `docs/reports/paper/outline_method.tex` / `.pdf` | the paper outline |
| `docs/reports/paper/method_figs/` | figure PDFs; `src/` = figure scripts (`f1`-`f4`), `check_tex.py`, `check_numbers.py`; `data/v1_extract.json` = dev-run numbers |
| `docs/planning/paper/brainstorm.md` | paper decisions: §14 open items, §15 decision log (newest row wins) |
| `docs/planning/paper/outline_number_check.md` | report written by `check_numbers.py` |
| `docs/planning/paper/email_omer_reply.txt`, `advisor_asked.md` | the reply to Omer (not sent yet) and his questions |
| `docs/reports/tracker_v4_report.md` | full report of the method and the development runs |
| `docs/planning/tracker_v4/` | v4 reference: plan, predicate table, pre-registration, reading guide, cases; `reading_notes/` (τ³ harness and diffs, port map: useful for the port) |
| `docs/planning/rules_determinism/brainstorm.md` | idea for later: a steadier rule build |
| `predicate_correctness/` | the code: package `tracker/` = the method, `data/`, `vendor/tgr/` (partner code), `tests/`, `scripts/`; see its `README.md`, `GLOSSARY.md` |
| `docs/planning/reorg_2026_12/` | the code reorg (branch `refactor/v4-deepening`, 2026-12): `progress.md` first, then `plan.md`; old-to-new names in `findings/H_move_map.md`, `I_rename_map.md` |
| `files_given/`, `docs/paper/ShieldAgent_paper.md` | τ-bench policy texts; the ShieldAgent paper |

## Build and check the outline
Run it from `docs/reports/paper` (figure paths are relative to that folder; elsewhere the figures show as big empty boxes):
```bash
cd docs/reports/paper
pdflatex -interaction=nonstopmode -output-directory=build outline_method.tex   # twice
cp build/outline_method.pdf .
cd ../../.. && python docs/reports/paper/method_figs/src/check_tex.py && python docs/reports/paper/method_figs/src/check_numbers.py
```
Expected: 9 pages, `no errors`, `rows=237 mismatches=0`. After a change, check that all body figures print before
References (layout comments in the tex say which float sits where on purpose).

## Next steps
1. **Send the email** (reply-all: Omer, Avi, Oren) with `outline_method.pdf` attached.
2. **Port + pilot on gpt-6-luna** (own plan, approval first): port the method to the new benchmarks, small pilots,
   the ~$3 check that agent W fails often enough, and check that Thinkingbox-Bench lets a guard see each tool call
   before it runs.
3. **After Omer replies:** update the "not approved yet" todo in the tex; codex pilot on one domain.

## Open items (red todos in the tex = `brainstorm.md` §14)
- 14.2 method name and title. 14.4 illegal writes of the development runs (raw run folders are on this VM, not in git).
- 14.5 which external baselines also run on Thinkingbox-Bench / CXBench; the claim against code-only guards has no
  clean benchmark unless FORGE or ToolGuard is ported.
- 14.6 builder model of the development runs; does agent W fail often enough. 14.7 pin τ² / τ³ versions.
- 14.9 latency (free from logs). 14.10 courtesy email to the PolicyGuard authors. 14.11 rule-coverage denominator.
- CXBench: its repo has no LICENSE yet (paper is CC BY 4.0); re-check before submission.
- Figures: F1 should show the code model writing the code facts; dev Figs. 5-7 still say "strong agent".

## Known problems
- The live run folders (`predicate_correctness/output/eval_v4/{B2v4,B3v4,Hv4}/`), `predicate_correctness/data/partner_runs/` and the τ-bench venv
  (`~/venvs/tau-bench`) are on this VM, not in git. Live and offline v4 runs need them. Paid runs call the model
  through Azure AI Foundry with managed identity; they only work on this VM.
- Code reorg (branch `refactor/v4-deepening`, plan: `docs/planning/reorg_2026_12/plan.md`): `base/`, `v3/`, `v4/` and
  `from_shieldagent/` became `tracker/`, `data/`, `vendor/tgr/`, with no `_v3`/`_v4` in code names. Freeze and code-hash
  checks are gone; only the eval_v2 data manifest stays. Install once: `pip install -e predicate_correctness --no-deps`
  into `~/venvs/tau-bench`. Old docs that cite `v4/...` paths are history (paths as of 2026-10).
  Done through P7, full gate green (703 tests; offline rows, metrics, message check, dry runs = baseline). Not pushed.
  Check: `predicate_correctness/scripts/proof_gates.sh light|full`. Agent log: `docs/planning/reorg_2026_12/progress.md`.
- **Before the next paid run:** rerun B1v4 (2 conversations) first. The runner's B1 gate refuses the old B1v4 run
  (it has the dropped arms `tgr_tracker_v3`, `direct_facts_v4`), so a paid B2v4 stays blocked until then.
  Read `docs/planning/reorg_2026_12/findings/J_behaviour_changes.md`: 15 runner/gate changes (resume needs the
  same plan, halfway mark 149/32, ...).
- **Reorg not done:** the v3 half of `tracker/questions/questions.py` (V3_STORE, ChainStore v3 fallback, v3 render
  path), the v3 facts/questions files in `data/`, and 5 helpers that keep `_v4` (a v3 twin is live). The offline
  dev check (`labels.world_values`, `meaning=tiny`) still uses them, so removing them changes its rows: needs its
  own small phase with a new G1 baseline.
- Backup of the partner runs (gitignored): `/home/azureuser/backups/from_shieldagent_runs_2026-12-07/`.
- Not verified: a guard hook in Thinkingbox-Bench; Flex pricing for gpt-5.3-codex; all Flex numbers, not checked against Azure prices.

## Working rules (user)
Plan (.md + .html) and approval before any edit or run. No paid call without explicit approval. Short, simple
language. No git commit.
