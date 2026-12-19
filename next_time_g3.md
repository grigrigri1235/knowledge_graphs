# Next time, G3 (paid gate + guard + runtime). End state, 2026-12-19.

G3 is DONE and merged into `v5-extract` (merge `6c3303a`, test fix `a804c61`).
Full suite on `v5-extract` at `a804c61`: 4441 passed, 4 failed, 4 skipped. The 4 failures are G2 build tests (BLD_22, BLD_58, BLD_59, BLD_121), not G3's.
History of the session: `v5_architechture/rule_building/rebuild/p2/g3/log.md` (dated). Reviews: `RB/p2/g3/reviews/`. Wiki: `v5_architechture/wiki/rebuild-p2-g3.md`.

## Lanes (all 8 done)
| module | review | notes |
|---|---|---|
| conversation | ACCEPT after 1 fix round | |
| questions | ACCEPT after 1 fix round | ```json fence added later (user Q3), not re-reviewed |
| window | ACCEPT after 1 fix round | key filter follows F6.48 |
| state | ACCEPT after 1 fix round | fix 4 (event args by Arg.path only) deferred |
| paid_gate | Fable FIX, 7 fixes applied | no re-review (user: continue). A Fable re-review can still run on `v5-extract` if wanted |
| fact_eval | Opus FIX, 5 fixes applied | no re-review (cut rule) |
| guard | Fable FIX, 6 fixes applied | no re-review (cut rule) |
| replay | Opus FIX, 3 fixes applied | no re-review (cut rule) |
Disputes: FE-049, RP-050/070/071, RP-097/101, GD-015. All ruled: the tests were wrong and were fixed on the tests side.

## Open for Session C (G3 does not rule these)
- `RB/p2/g3/amendment_requests.md`: G3-A1..A7. A2 (json fence), A5 and A6 are confirmed by the user (Q1-Q3 yes). A3 and A4 were adopted provisionally. Open: A1 (set-answer outcome; fact_eval and questions map "allow" differently), A7. Also the B5 `gate_refused` wording (count only this run's refusals) and the replay errors.jsonl `step` wording (= Step.index).
- `RB/p2/g3/user_questions.md` Q4: when one agent message holds two calls, should call 2 see call 1's DB effect in live runs? Not answered.
- Skeleton `ontology.Arg` has no `name`. G3 keys pending and event args by `Arg.path` (state falls back from `.name`). stage2 must compile `Bind.arg` as the same path.
- `module_map.md` drops `o` from `state.source_for` and lists `assert_tgr_safe`, which the contract lacks.
- No guard end-to-end polarity test with real fact_eval, questions and formula yet. Add one in the end-to-end lane.
- Merge the per-group files `RB/p2/g3/*` into the shared RB files. Also join the trace rows at the end of each `RB/cases/<module>.md` into `trace.md`.

## Worktrees
`/home/azureuser/wt/v5-p2-g3` and `/home/azureuser/wt/v5-p2-g3-tests` are no longer needed. Remove them with `git worktree remove`, after checking nothing is left uncommitted.
