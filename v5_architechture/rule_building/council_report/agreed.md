# Council result: report questions and drop gate. 2026-12-18.

## Decisions
- Q23, 3-0: A. C1.r6 as a second rule on the same bag-update call. Show the question and window, no answer (a fake gave it).
- Q23 short version, 2-1: one box line plus one run-time sentence (Sonnet: one sentence). Past 6 pages, use B there.
- Q23 check, 2-1: confirm K2 was asked at check 11 and its window holds the user's yes. If not, label the window hand-built (Sonnet: B).
- Q24, 3-0: A, mechanics only. Keep the cabin-change request visible. One caveat sentence.
- Q25, 3-0: A, one paragraph, full version only. Say when each check fails, never that it passes.
- Q13a, 3-0: any dropped rule fails the run (exit 6). Files are still written.
- Q13b, 3-0: a lost chunk fails the run.
- Q13c, 3-0: on-purpose respond drops count, under their own reason.
- If a real model drops often: a per-rule accept list signed by a person, never a count limit.

## Actions: report
- 4.3: the C1.r6 question item beside the C3.r5 code item.
- 6.2, 6.3: the question path on the same call. 6.4 (full): window figure on it.
- 6.2: remove "under-charge" (also in example_c3r5.md). Show the tool result and a fresh read both say basic economy.
- 8.2: "a gate fails if any v4 result changes".
- 7.4: "the one open door code can see". A rule never written raises no drop.
- 7.2, 7.4, 7.6: check against the code once the gate is built.

## Actions: code (gate ticket, Q13d)
- Exit 6 on: any dropped rule, lost sentence, rule-drop count above 0, status != "complete", or 0 rules (R14 F1, F5).
- `failed` matches the exit code. summary.json lists `exit_code` and every reason (F3). 6 wins over 5, 5 over 1.
- Delete old summary.json and compiled/ at run start (F2).
- Uncited sentences only warn (F4).
- Tests: flip `code == 0` in test_forced_drop. Add lost-chunk and rerun-into-PENDING tests.
- Check that e2e refuses a failed folder (not checked).
