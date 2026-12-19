# Next time: G1 (Stage 0 + Stage 1). end state 2026-12-19: MERGED into v5-extract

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

## State at merge (2026-12-19)
- All 9 G1 modules built, reviewed, fixed. G1 tests: all pass except backends BAK-108..111, 113, 115 (wait on G3 paid_gate.refuse).
- 5 disputes, all ruled "test wrong", tests fixed. None open.
- UQ-G1-1 answered (generic respond exempt from ontology B16) and built.
- Full suite on the merged tree: 10 G2 build/stage2 tests fail. All are G2 test bugs, see RB/p2/g1/seam_g2.md. G2 was told.

## Left for G2, G3 and Session C
- G2: fix the 10 tests in seam_g2.md.
- G3: paid_gate lands, then BAK-108..115 and BLD-22/58/59/121 should pass.
- Session C: rule the open ARs in RB/p2/g1/amendment_requests.md (AR-splitter-1 decides SPL-48 and a 1-2 line switch at splitter.py:74-80; AR-ontology-1..4; AR-stage0-2; AR-stage1-1/2; AR-draft-1/2). AR-stage0-1 was ruled by UQ-G1-1.
- Seams: the envload `_tools` private field (fakes cannot run tools); tagger Q4 (non-text TagResult.answer); conftest `_llmcache` flake under parallel pytest.
- Skipped shoulds: backends fake value types; ontology setattr of a foreign kind key.
- G1 worktrees /home/azureuser/wt/v5-p2-g1 and -tests can be removed after Session C starts (`git worktree remove`).
