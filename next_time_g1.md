# Next time: G1 (Stage 0 + Stage 1). Handoff 2026-12-19 (lead context about 150k, new 120k rule)

Older version: `git log -- next_time_g1.md`.
Worktrees: W = /home/azureuser/wt/v5-p2-g1 (branch v5-p2-g1), T = /home/azureuser/wt/v5-p2-g1-tests (branch v5-p2-g1-tests). Both sparse (output/ and handbook/ left out after the disk filled; `git sparse-checkout disable` restores).
Read first: RB/briefs/phase2_common.md, RB/p2/g1/README.md, the role briefs in RB/p2/g1/. RB/p2/g1/log.md has the full history: grep it, do not read it whole.

## Cost rules (planning session, user OK, 2026-12-19). These override older briefs.
1. Hand off at 120k lead context (hard stop).
2. Subagent reports at most 100 words. Details go in RB/p2/g1 files. The lead reads reports and greps only.
3. Every brief names exact file slices, one module or file per agent, under 80k context.
4. Builders and writers: Sonnet low unless hard. Opus reviewers: low effort on diffs under 200 lines. Fable only for formula/paid_gate/guard (not G1), high, never xhigh. (G1 used Fable high as dispute arbiter; keep that rare.)
5. Launch agents in batches; wait for the whole batch.
The role briefs in RB/p2/g1/ still ask for 5-line replies: tell each agent "report at most 100 words".

## State (W at the commit of this file)
| module | cases | tests | build | review |
|---|---|---|---|---|
| envload | done | 123 | 123/123 | r2 ACCEPT |
| backends | done | 139 | 133/139 (6 wait on G3 paid_gate.refuse) | r2 ACCEPT |
| splitter | done | 130 | 130/130 | r1 ACCEPT |
| tagger | done | 129 | 129/129 | r1 ACCEPT + fix |
| ontology | done | 364 | 364/364 | r2 ACCEPT |
| stage0 | done | 160 | 160/160 | r1 ACCEPT + fix |
| draft | done | 314 | IN FLIGHT: a Sonnet builder was writing `v5/draft.py` (uncommitted) at handoff | not yet |
| draft_checks | done | 190 | not started | — |
| stage1 | done | 129 | not started | — |

## Next steps
1. Check W `git status`. If `v5/draft.py` is modified, run the draft tests. Count passes and failures that are only formula/helpers NotImplementedError. Commit with a named path, run the tests-path check, then send an Opus review (low or medium effort, diff slice).
2. draft, draft_checks and stage1 need G2's `formula` and `helpers`. On 2026-12-19, G2 had helpers green (v5-p2-g2 f99d60f) but formula not green. When G2 merges into v5-extract, merge v5-extract into W. Then finish draft, build draft_checks (Sonnet, split field_check.py and __init__.py across two agents), and build stage1 (Sonnet; stage1 must write chunk_id into the raw draft, see draft_checks DC-19).
3. Before merging into v5-extract, wait for G3 paid_gate to land (backends BAK-108..115).
4. Done when all G1 tests pass, every review accepts and no dispute is open. Then merge v5-p2-g1 into v5-extract with named paths. Add a wiki page `v5_architechture/wiki/rebuild-p2-g1.md` and an index line.

## Open items for the main session (do not rule in G1)
- RB/p2/g1/amendment_requests.md: AR-splitter-1 (B5; the builder's hybrid is a 1-2 line switch at splitter.py:74-80; SPL-48 held), AR-ontology-1..4, AR-stage0-1 (ST0-152 held), AR-stage0-2, AR-stage1-1/2, AR-draft-1.
- RB/p2/g1/user_questions.md: UQ-G1-1 (domain tool named `respond`).
- Seam note: the envload `_tools` private field gives other groups no way to build a runnable fake DomainInputs.
- tagger Q4: what `TagResult.answer` holds for a non-text backend answer (build writes answer.txt).
- Flake: the conftest `_llmcache` forbidden_read sometimes trips while several pytest runs go at once.
- Skipped shoulds: backends fake value types at construction; ontology setattr of another kind's key is dropped with no error.
- Disputes: D-splitter-1 and D-ontology-1 were both ruled "test wrong" and the tests were fixed. None open.

## Lessons
- Opus case reviewers on files over 400 lines passed 100k (stage1 132k, stage0 112k). Cut reviews by case range.
- Two wall slips happened (a /tmp delete and a third_party run outside pytest). The builder and reviewer briefs now forbid both.
- Six full worktrees filled the 61G disk. Use sparse checkout from the start.
