# Final report notes: build (phase 3)

Facts only. Written 2026-12-19. Branch `v5-extract-p5`. PC = `predicate_correctness/`, RB = `v5_architechture/rule_building/rebuild/`.

## 1. What was built
Package `PC/v5/`, 21 modules (RB/module_map.md), stdlib only. 11,541 lines in total (`wc -l`, all `.py` under `PC/v5/`).

| module | lines | purpose |
|---|---|---|
| paid_gate | 1026 | $0 guard: blocks sockets, API clients, v4-data reads; counts refusals |
| envload | 169 | reads DB tables, tool schemas, policy, tool code (no tau_bench import) |
| ontology (`__init__`, `names`) | 899 + 91 | the O model, load/save/validate, naming rules |
| backends | 212 | one LLM seam: file, fake, canned, refused-real |
| tagger | 205 | tool tags (table, tagger, none) |
| stage0 | 435 | builds O from DB and tools: types, ids, FKs, tools, args |
| splitter | 176 | policy into chunks with sentence ids |
| formula (`check`, `evaluate`, `condition`, `language_spec`, `__init__`) | 493 + 532 + 259 + 149 + 15 | expression checker, evaluator with blocking values, condition grammar |
| helpers | 343 | static check and safe run of helper code |
| draft | 747 | reads, checks and applies a rule draft to O |
| draft_checks (`__init__`, `field_check`) | 695 + 273 | check rounds, stub/drop to fixpoint |
| stage1 (`__init__`, `prompt`) | 150 + 225 | per-chunk rule drafting loop, prompt (`PROMPT_VERSION` s1-6) |
| stage2 (`__init__`, `checker`, `facts`, `rules`, `files`, `questions_file`, `rule_table`) | 356 + 293 + 280 + 73 + 41 + 23 + 22 | compiles rules, facts, questions; owns `compiled/` |
| build | 500 | `python -m v5.build` driver, run folder, gates, exit codes |
| conversation | 164 | parses tau-bench chats into steps |
| state | 368 | DB at the check (live, rebuilt, empty) |
| window | 306 | window rule for question context |
| questions | 278 | run-time question flow, quote check, cache |
| fact_eval | 765 | evaluates compiled facts |
| guard | 598 | picks rules, evaluates, allow/block, check log |
| replay | 379 | `python -m v5.replay` offline driver over saved chats |

Stages: Stage 0 = O from DB, tools, tags (no LLM except tagger). Stage 1 = LLM drafts rules per policy chunk. Stage 2 = compile rules, facts, questions to `compiled/`. Guard = run-time allow/block on each call. Replay = offline guard over saved conversations.

## 2. Tests
- Test files under `PC/tests/v5`: 143 entries (`ls | wc -l`; includes non-test files such as `known_failures.txt`, `conftest.py`).
- `bash PC/scripts/new_failures.sh`: **4782 passed, 4 skipped, 0 failed, 0 error. "no new failures".**
- Full v5 suite (`~/.venvs/v5/bin/python -m pytest tests/v5 -q`): 4782 passed, 4 skipped, in 27 s. Gate line: "refused paid/network calls: 0".
- Goal 1 (blind suite passes at $0): met by these counts.

## 3. Stand-in runs (airline, luna_val arm none, rows 0-14, 15 chats, $0)
Run labelled "part 3" is the first stand-in (before part 4 fixes). Dirs under `PC/output/`.

| run | dir | prompt | rules | stubs | replay checks / allow / block / errors | blocks true / false / unclear | wrong allows |
|---|---|---|---|---|---|---|---|
| part 3 (baseline) | `v5_rebuild_standin` | s1-3 | 25 | 0 | 168 / 153 / 15 / 0 | 8 / 6 / 1 (rule 5 gaps) | 1 (21#2 transfer, likely Haiku error) |
| 1 (aborted) | `v5_rebuild_standin_p4_abort1` (not in worktree) | s1-4 | not known (stopped after C2) | not known | none | none | none. C1 dropped the S8 transfer rule |
| 2 | `v5_rebuild_standin_p4_run2` (not in worktree) | s1-5 | not known | 5 (21.7%, all bad `key_args`) | none. Build exit 5 | none | none |
| 3 | `v5_rebuild_standin_p4` | s1-5 | 22 | 0 | 168 / 156 / 12 / 0 | 9 / 2 / 1 | 0 reported ("no forbidden write or transfer let through") |
| 4 | `v5_rebuild_standin_p5` | s1-6 | 25 | 0 | 168 / 157 / 11 / 0 | 8 / 2 / 1 | 1 (29#5 transfer, S47 fact reads any shown record) |
| 4 after fix | `v5_rebuild_standin_p5/replay_fix` | s1-6 (same build) | 25 | 0 | 168 / 158 / 10 / 0 | 8 / 1 / 1 | 1 (29#5) |

Notes:
- The fix: 19#7 s26 book_reservation, block to allow. Runtime formula bug, commit 77c128e, replay re-run a0705d1 (`replay_fix_diff.md`). 0 new keys, 1 changed check. No new build.
- Run 4 remaining false block: 4#8 s18 (confirm question shows no call args). Build/Haiku variance on an old gap.
- Run 4 true-block counts come from report_part6.tex (8 / 1 / 1 after fix; 8 / 2 / 1 before).
- Goal 3 (one airline stand-in run end to end): met by runs 3 and 4 (build exit 0, replay 0 errors). Stand-ins answer once, so runs 1-2 were not retried.
- Run 3 "paid" caveat: stand-in is Sonnet (rule builder) and Haiku (questions). Offline replay of unguarded transcripts, so recovery after a block is not measured.

## 4. Open items and known limits
- **Known limit (M2 a, user decision):** a sentence about two actions is not reliably split per action. Case S47 (cancel not allowed, transfer needed if a segment was flown). Run 3: 2 false transfer blocks (26#4, 26#13). Run 4: S47 reached transfer but its fact reads any shown record, so 29#5 got a wrong allow. Prompt s1-6 stays.
- **M1 (user decision: defer):** tool output in the judge window. A tool result is a fact; facts read records. No change.
- **4#8 s18 false block:** open, note only (Fable ruling). The confirm question shows no call args.
- **R7 open item:** no build warning or gate on lost coverage (uncited sentences) against a baseline. Needs a design; a gate would be a design change. Follow-up for the user (M2 option b).
- **R10:** run 3 had 22 rules, part 3 had 25. Ruled as sampling variance (same prompt, runs 2-3 differ). One Stage 1 answer per chunk moves about 3 rules of 25 between runs. A paid build is also one shot per chunk, so this is a risk. Not a fix effect.
- Report line "uncited sentences stay at 23" in report_part6.tex: not checked.
- Possible lint: the conftest autouse fixture (69e288d) sets `TAU_BENCH_DIR` for all tests. Not checked whether it hides env bugs.
- Rule gaps from the part 3 analysis not closed in these notes' sources: cancel has no confirm rule in part 3 (part 4/6 status not checked), loose S43 and compensation facts, no rule for S33/S34. Current status in run 4: not known.
- Spec-gap review (Goal 2): covered by another agent, not here.
- Merge pending: in main checkout on `v5-extract`, `git merge --ff-only v5-extract-p5`, then push. `v5-extract-p5` is not on origin. Untracked run outputs in `PC/output/v5_rebuild_standin{,_p4,_p5}/` exist only in this worktree.

## 5. Cost
Total paid spend: **$0**. Every run used the file backend with stand-in answers (Sonnet/Haiku sub-agent answers, no API key). The paid gate counted 0 refused paid or network calls in the last suite. `log.md` has no line recording any paid spend. Token use of coordination agents (usage limit hit once, 17 agents running) is not a paid-API cost.
