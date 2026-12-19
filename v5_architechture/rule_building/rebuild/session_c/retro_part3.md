# Retro: Session C part 2 subagents (written 2026-12-19, part 3)

Source: coordinator session `8368e95f-...`, transcripts in
`~/.claude/projects/-home-azureuser-code-projects/8368e95f-3198-479f-ab3c-868110328753/subagents/`.
Token numbers are context size from the `usage` field (input + cache). Base cost of any agent before its first call is about 21k.

| agent | file | model | final ctx | problem |
|---|---|---|---|---|
| FX-PG builder | agent-ab95fc3ad81e8b9df | opus | 123k | over budget |
| Ruler 1 (R1-R5) | agent-a3b8375fa7523fe78 | opus | 108k | over budget |
| FX-ON builder | agent-a8defcce237c21c05 | sonnet | 52k | stubbed pytest, skipped O3 in round 1 |
| FX-CW test writer | agent-a2b2dadeff954daa3 | sonnet | 32k | "no pytest", test never run under pytest |

## 1. FX-PG builder (123k)

Where the tokens went (context deltas):

| bucket | tokens |
|---|---|
| base | 21k |
| docs: brief, fix_batch, F5.md + F6.md (18.6k chars), rulings, contract, disputes | 30k |
| whole `v5/paid_gate.py` read in one Read (38.5k chars) | 13k |
| one planning thinking turn (output 18.6k tokens) | 19k |
| 5 edit scripts via python heredocs | 15k |
| 8 full `tests/v5` runs + e2e_015 chase (git worktree, 2 pytest plugins, replay out dir, conftest) | 23k |

What went wrong: about 23k went to e2e_015. That test is order dependent and not in any row's file. The Done rule says "tests/v5 passes except failures in other rows' files". e2e_015 fits neither case. So the builder had to prove its change did not cause it. It did, with a worktree at HEAD. The lead later launched a separate 015 diagnoser for the same thing.

Root cause: brief wording plus missing data. The Done rule has no case for failures in shared files, and there is no known-failures baseline to compare against. Second cause: row size. F5 + F6 is two reviews and 16 tests on a 38k-char file, so one agent had to hold the whole file plus a huge plan.

## 2. Ruler 1 (108k, 8% over)

| bucket | tokens |
|---|---|
| base | 21k |
| phase2_common sec 2, fix_batch, 5 review files (F4, O4, O10, O13, O14) | 21k |
| contract greps over 5 contracts | 18k |
| spec: pdftotext to /tmp, then about 8 greps and sed windows | 14k |
| code reads to confirm reviews (fact_eval.py, state.py, vendor episode.py) | 9k |
| writing: contract edits, rulings file (14k chars), amendments | 21k |

What went wrong: nothing in the output. It is five rulings across five contracts and the spec in one agent. Each item costs about 15-17k. So 5 items cannot fit in 100k on a 21k base.

Root cause: scope. Minor: the spec has no persistent text copy or section index. So each ruler re-runs pdftotext and searches by keyword, which pulls in noise.

## 3. FX-ON builder (52k, stubbed pytest)

What went wrong:
- First call: `grep -n "FX-ON" -A25 brief_fix.md`. The row is in `fix_batch.md`, so that grep matched nothing. The builder never read lines 1-8 of the brief, which hold the venv line (present since b9163b8).
- Then it tried `python -m pytest`, `python3 -m pytest` and `/usr/bin/python3 -m pytest`. All are miniconda or system Python, and none has pytest.
- Then it built a fake `pytest` module in `sys.modules` and called the test functions by hand. Old ontology tests "failed" on `pytest.raises` missing. That is noise from the stub.
- Round 1 fixed O4 only and committed nothing. The task prompt named only "R1 (O4-1, O4-3)", so it likely read O4 as its scope, even though the fix_batch row says O3, O4. Lead sent it back. Round 2 used the venv, fixed O3, and committed 51efed9.

Root cause: environment plus brief layout. pytest exists only in `~/.venvs/v5`, and nothing on PATH points there. The run line sits in the brief header, and the agent read only the part it grepped for.

## 4. FX-CW test writer (32k, "no pytest")

What went wrong:
- First call: `grep -n -A25 "Test writer" brief_fix.md`. That shows the section only. The venv line is line 6, above the section, so it was never seen.
- It searched for `.venv*` under `code_projects` and found `../.venv_tau3`. That venv has no pytest, so it is a decoy. It never looked in `~/.venvs`.
- It said "no environment here has pytest". It checked `has_id` by a direct call instead. That is a fair fallback, but the test file was never run under pytest.

Root cause: same as FX-ON. The task prompt said "Follow brief_fix.md (Test writer section)". Sonnet took that literally and grepped the section. The 17:17 fix (bold line at the top of the brief) is still in the header. So an agent that greps its section will still miss it.

## Cross findings

- 2 of the 3 pytest misses read a slice of the brief with `grep -A`, not the whole file. A rule kept in a shared header gets skipped.
- Agents cannot see their own token count (not checked, likely). So "stay under 100k" in a brief does nothing. Budget is set by row size at launch.
- The opus over-runs come from scope (two reviews on one big file; five rulings). They are not wasted reads.

## Candidate fixes (none applied)

| rank | fix | expected gain | cost |
|---|---|---|---|
| 1 | Make pytest findable without reading anything. Option a: a PreToolUse Bash hook that blocks `python[3] -m pytest` / bare `pytest` not under `~/.venvs/v5` and prints the right command. Option b: a `pytest` wrapper on PATH (project settings env), or `~/.venvs/v5/bin` first on PATH. | Removes the whole class: 3 hits in part 2 (FX-CW, FX-ON, earlier writer) and one send-back round. | Hook: a ~15-line script plus a settings edit. PATH change: also swaps `python` for every tool call, so the hook is safer. |
| 2 | Brief layout: repeat the run line and the commit rule inside each role section. Task prompts say "Read all of brief_fix.md, then your section". Task prompt lists the full row scope ("O3 and O4"), not just the ruling ids. | Fixes header skipping and FX-ON's O3 miss. | Minutes of editing. |
| 3 | Known-failures baseline plus a `suite_diff.sh` helper. It runs `tests/v5` and prints only failures not in `session_c/known_failures.txt`. Done rule becomes "no new failures vs baseline". | About 20k tokens per builder that hits a shared flaky test (FX-PG: 23k). Also removes duplicate diagnosis. | About 30 lines of script. Lead refreshes the baseline after each merge. |
| 4 | Sizing rule at launch. One builder per review file when the code file is over about 25k chars or findings are over 8. Rulers take 2-3 items. Builders grep `def` lines and read ranges, never a whole file over 20k chars. | Keeps opus rows under 100k (FX-PG about 70-80k each half, ruler about 60k). | More agents and lead time. Two builders on one file must run in sequence. |
| 5 | Persistent spec text: `RB/spec/report_full.txt` plus a section index with line numbers. Rulers `sed -n` the section. | About 5-8k per ruler or reviewer that cites the spec. | One-time job of about 10 minutes. The index must be redone if the PDF changes. |
