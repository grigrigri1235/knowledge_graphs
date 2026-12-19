# Retro part 5: A1 blocks analyst (Opus), A3 rule diff analyst (Sonnet)

## Numbers
| | A1 (Opus) | A3 (Sonnet) |
|---|---|---|
| Transcript | 660 KB, 122 rows | 522 KB, 89 rows |
| Tool calls | 24 Bash, 1 Read, 1 Write | 17 Bash, 1 Read |
| Last context | about 76k tokens | about 60k tokens |
| Output | analysis_p5_blocks.md | analysis_p5_rules.md (heredoc, one call) |
| Errors | none | 1 noisy grep |

Both stayed under the 100k target. Neither failed a command.

## Where they lost tokens
- **A1, calls 6-10 and 19:** it opened rule_set.json three times to learn the schema (keys, then rules, then diffs). No schema line was in the brief.
- **A1, calls 14, 15, 20, 24, 25:** five separate passes over episodes.jsonl rows 0-14, each with a new filter. One transcript view per row would have covered them. Call 13 hit a 10 KB result.
- **A1, calls 12, 13, 16, 18, 21, 23:** it decoded request/answer files by hand to match question keys. Part 3 and run 3 use different window keys, so it also did this twice.
- **A3, call 13:** `grep -rniE "widen"` over the whole worktree. It hit the handbook tree and returned noise. A3 said "Oops, noisy" and went to plan_part4.md.
- **A3, calls 11-17 (7 calls):** it looked for how the window is chosen. Compiled output does not store it, so only checks.jsonl `window_type` answers it. The brief did not say that.
- **A3, calls 6-10:** five diff passes (sentences, rules, questions, facts, uncited). One script would do it.

## What was missing
- No script that maps part 3 rule ids to run 3 rule ids. The brief says "map by meaning", so both agents did it by hand.
- No per-block view: check + rule text + question key + window_type + answer + transcript lines in one place.
- No pointer to `window_type` in checks.jsonl. A3 found it late.
- The brief gave no `rule_set.json` shape.
- The brief said "Do not run build or replay" but gave no stand-in cost note. See the Haiku item below.

## Claims to check
- A1: "the window is still empty, so Haiku was never asked" (6#10 s22). Not verified here. It needs the request file for that check.
- A1: "all 4 part 3 blocks that run 3 allows were false blocks". It matches the brief's list and the part 3 table. Not re-derived.
- A1 correctly caught that recon_part4_fix2 §0 swapped keys (3b7f7ba0 is 26#13). The brief repeated the old claim about row 4, so the brief itself carried a wrong lead.
- A3: "K2 got wide_chat, widen applies to K3 only". It is backed by checks.jsonl `window_type`. This is consistent with plan_part4 (fix 2c vs fix 3).
- A3 "Rules 25→22, 0 stubs" came from summary.json. Not re-derived.

## Haiku stand-ins
7 stand-ins used about 37k tokens each for 1-4 keys. Most of that is fixed overhead (prompt, tools, policy). So batching 8-10 keys per stand-in would cut cost by about 4x. This is a guess from the figures given. It was not measured.

## Fixes (ranked, max 4)
1. Script: `predicate_correctness/tools/block_view.py <run_dir> <conv#step>`. It prints the check, the rule text, each question key with window_type, the request window text, the answer, and the episode lines around the step. File: `session_c/brief_analysis_p5.md` gets one line: "use block_view.py; do not hand-decode answers/". This removes A1's calls 11-25 pattern.
2. Script: `session_c/rule_map.py <build_a> <build_b>`. It prints rules matched by cited sentence ids and by question keys, plus added, dropped and uncited sentences. File: `session_c/brief_analysis_p5.md`, line under "Rule numbers differ".
3. Brief line: "Window type per check is `window_type` in checks.jsonl. It is not in compiled/. Do not grep the whole repo; the handbook tree adds noise." File: `session_c/brief_analysis_p5.md`, Inputs section.
4. Runbook line: "Batch 8-10 keys per Haiku stand-in. A stand-in costs about 37k fixed." File: `session_c/standin_runbook.md`, replay section.

## Summary
- Both agents finished cleanly under 100k, but about half their calls were rediscovering file shapes.
- The big waste is hand-matching blocks and rule ids across builds.
- Fixes 1 and 2 are scripts. Fixes 3 and 4 are one line each.
