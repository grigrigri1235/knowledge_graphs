# Retro part 6: C6 stand-in (Sonnet), B1 run-4 blocks analyst

## Numbers
| | C6 stand-in | B1 (blocks analyst) |
|---|---|---|
| Transcript | agent-a1cf70fc..., 10 tool calls | agent-a4ecf5ea..., 792 KB, 39 calls |
| Last context | not measured | about 85k tokens |
| Result | final build call lost the env, wiped compiled/ | analysis_p6_blocks.md, correct but costly |

Transcripts: `~/.claude/projects/-home-azureuser-code-projects--claude-worktrees-session-c-p5/3cd99de4*/subagents/`, matched by prompt text ("CHUNK = C6", "brief_analysis_p6.md").

## 1. C6 stand-in

**What went wrong.** Its last call (call 10) was `python -m v5.build --domain airline --out ...p5/airline_build 2>&1 | grep -i pending | tail -2`. No `export TAU_BENCH_DIR`. Each Bash call is a fresh shell, so an earlier export does not carry. The build exited 2 and deleted `compiled/`. The grep hid the exit code and the error, so the stand-in reported success ("Bash completed with no output"). The lead found the damage later and re-ran the build from cached answers.

**Root cause.**
- `build.py` `_execute` calls `_clear(run)` (line 282, removes `compiled/`) before `envload.load_domain` (line 288). A missing env is only noticed after the wipe.
- The brief step 4 is a code block with `export` and `echo exit=$?`. The stand-in rewrote it and dropped both.
- The override text in `sonnet_s1_prompt.md` said "Build command step 4 uses --out ...". It did not repeat the export.

**Is the added line enough?** No. "Run it exactly once, with the export in the same shell command" (5e49d90) covers only the case where the agent reads and obeys it. This agent already skipped the same block. It also leaves the hidden exit code unfixed: the line does not say "do not pipe to grep". The damage is real because the tool deletes before it validates.

**Fix candidates (best first).**
1. **Build validates before it clears.** In `predicate_correctness/v5/build.py` `_execute`, move `envload.load_domain` ahead of `_clear` (or check `TAU_BENCH_DIR` in `parse_args`). A missing env then exits 2 with `compiled/` intact. Add a test: build with env unset keeps an existing `compiled/`. This holds for every future agent.
2. **Wrapper script.** `PC/scripts/standin_build.sh <out>` that exports `TAU_BENCH_DIR`, runs the build, prints `exit=$?` and the last PENDING line. Brief step 4 becomes "run the script". The stand-in has nothing to rewrite. File: `session_c/standin_brief_p4.md` step 4.
3. **Brief wording.** Add to the existing line: "Do not pipe the build into grep or tail; the exit code must show." Weakest, since this is the kind of rule that was already skipped.

## 2. B1 blocks analyst

**What went wrong.** 39 calls and about 85k tokens for 11 blocks, with the brief already pointing to `block_view.py` and `rule_map.py`. It finished under 100k but with little room.

**Where the tokens went (call numbers from the transcript).**
- **Calls 5-8, 13, 15-17 (8 calls):** it opened `compiled/` files to learn the shape (`rule_set.json` keys, `.sentences` as list vs map, `facts.json`). Call 16 guessed the wrong type, call 17 corrected it.
- **Calls 9-11 (3 calls):** it called `block_view.py` with a wrong argument form (empty output), then read the script source to learn the usage. The brief gave no usage line.
- **Calls 21-27 (7 calls):** it went into `v5/fact_eval.py` and `formula/evaluate.py` to explain why `free_baggage_allowance` produced a block (`not_bool`). This is a code bug hunt, not block analysis. The brief did not say to stop and report such cases.
- **Calls 29-37 (9 calls):** it decoded `replay/answers/*.request.json` by grep on a phrase, then compared run 3 and run 4 answers for the same step by hand (three scripts, one is `/tmp/b1_keys.py`). Run 3 and run 4 have different question keys for the same check.
- **Calls 2-3:** it read `brief_analysis_p5.md` and the full `analysis_p5_blocks.md` (to match the format). Fine, but that is about 10k in context for the rest of the run.

**Root cause.** No single view that joins run 3 and run 4 per step, no usage line for `block_view.py`, and no schema line for `compiled/`. The task also mixed three jobs: judging blocks, comparing to run 3, and diagnosing one engine bug.

**Fix candidates (best first).**
1. **Add a diff mode to `block_view.py`:** `block_view.py <run4_replay> --vs <run3_replay> <conv#step>...` prints both decisions, rule text, question keys, answers, and the rule ids side by side (using `rule_map.py` for ids). It removes calls 29-37 and part of 5-8. File: `PC/scripts/block_view.py`.
2. **Brief lines in `brief_analysis_p6.md`:** (a) the exact `block_view.py` call, e.g. `block_view.py <replay_dir> 29#5:22 26#4:12`; (b) `rule_set.json` shape in one line (`.rules[]`, `.sentences[]` is a list with `.id`); (c) "If a block looks like an engine bug, name the step and stop. Do not read v5/*.py." This removes calls 5-11, 21-27 (about 15 calls).
3. **Split.** One agent for the 11 blocks against run 3, a second one (or the lead) for engine-bug triage. The brief already shows a part-5 precedent (log.md: "split block analysis from rule listing"). Splitting costs a second fixed overhead, so do it only if 1 and 2 are not done.

## Summary
- C6: the tool deletes before it checks. Fix the order in `build.py` (candidate 1). The brief line is not enough.
- B1: about half the calls were re-learning shapes and code spelunking. A `--vs` mode and three brief lines would cut it by roughly a third. This is a guess; not measured.
