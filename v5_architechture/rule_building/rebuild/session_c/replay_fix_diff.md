# Run 4 replay after 19#7 fix

Build: v5_rebuild_standin_p5/airline_build (not rebuilt). Old: replay/ (168 checks, 157 allow, 11 block). New: replay_fix/ (168 checks, 158 allow, 10 block, 0 errors, 0 new keys).

| conv | step | call | old→new | blocking rule (old) |
|---|---|---|---|---|
| luna_val/airline/none/19#7 | 26 | book_reservation | block→allow | 12 (bags; by_rule 12: 2→0) |

Changed checks: 1.
Expected change happened: 19#7 s26 block→allow.
