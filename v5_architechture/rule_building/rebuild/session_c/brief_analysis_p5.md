# Brief: part 5 replay analysis (2026-12-19)

Root `W=/home/azureuser/code_projects/.claude/worktrees/session-c-p5` (git worktree, branch `v5-extract-p5`). Work only inside W. RB = `W/v5_architechture/rule_building/rebuild`. PC = `W/predicate_correctness`.
Python: `~/.venvs/v5/bin/python`. $0. Never set an API key. Do not run build or replay. Do not change code. Read-only except your one output file.
Keep under 100k tokens: use `python3 -c` / `jq` / `grep` to pull only the lines you need. Never cat a whole episodes.jsonl or checks.jsonl.

## Inputs
- Part 3 (old): build `PC/output/v5_rebuild_standin/airline_build/compiled/`, replay `PC/output/v5_rebuild_standin/replay/`. Verdict table: `RB/session_c/standin_results.md` §1 (15 blocks: 8 true, 6 false, 1 unclear) and §2.
- Run 3 (new, part 4 fixes): build `PC/output/v5_rebuild_standin_p4/airline_build/` (compiled/, summary.json, stage1/ answers), replay `PC/output/v5_rebuild_standin_p4/replay/` (checks.jsonl, summary.json, answers/<sha>.{request,answer}.json).
- Transcripts: `PC/data/partner_runs/luna_val/airline/none/episodes.jsonl`, rows 0-14 (row = line index). Conv id `luna_val/airline/none/<task>#<row>`.
- Policy facts already checked (`RB/session_c/ar_rulings_part4.md` R5 head): K1NW8N created 2024-05-14T16:03:16; NQNU5R flights landed 05-13/05-14; policy time 2024-05-15 15:00.
- Part 4 fixes: 1 `hours_since` built-in (24 h cancel). 2 transfer exceptions S46/S47 (stand-in did NOT add an S47 branch on rule 5). 3 window widen (agent-quoted widen). See `RB/session_c/plan_part4.md`.
- Row 4 cause correction: `RB/session_c/recon_part4_fix2.md` §0.
- How a check is shown: each line in checks.jsonl has conv, step, tool, decision, reason, failing_rules, facts, questions. Question answers are in replay/answers (match by key in the check's questions).

Verdict key: true = policy text forbids this call here. false = policy allows it. unclear = say why.

## Run 3 replay result (from summary.json)
168 checks, 156 allow, 12 block, 0 errors, gate_refused 0. Blocks:
6#0 s22 transfer r5; 4#1 s22 transfer r5; 21#2 s20 transfer r5 (NEW); 26#4 s12 transfer r5; 29#5 s22 transfer r5; 4#8 s22 transfer r5; 8#9 s48 transfer r5; 6#10 s22 update_reservation_flights r3; 6#10 s24 transfer r5; 19#11 s12 transfer r5; 8#12 s24 book_reservation r12; 26#13 s14 transfer r5.
Part 3 blocks now allowed: 36#3 s8 transfer, 19#7 s26 book_reservation, 8#9 s26 cancel_reservation, 8#12 s22 cancel_reservation.
Rule numbers differ between builds. Map by meaning, not by number.

## Output
Write your file named in the task. Tables, short rows, one idea per sentence, plain words. Cite conv/step and question keys (first 8 hex chars). End with a 3-line summary. Report to the lead at most 100 words.

## Retro fixes (part 5)
- Window type per check is `window_type` in checks.jsonl. It is not in compiled/. Do not grep the whole repo; the handbook tree adds noise.
- Tools: `predicate_correctness/scripts/block_view.py <replay_dir> [conv#step]` (one line per block, or detail for one). `predicate_correctness/scripts/rule_map.py <compiledA> <compiledB>` (rule map, added, uncited). Do not hand-decode answers/.
