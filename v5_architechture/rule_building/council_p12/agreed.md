# Council p12 result, 2026-12-18 (Fable, Sonnet, Opus)

## Decisions
- Q1, 3-0: A plus the runtime belt. Stage 2 stubs every question site whose allowing answer is not a known "yes": under NOT, blocking value True (with `__bv_true` twins), unknown sign (XOR included). Per site: with opposite signs in two rules, only the NOT side is stubbed. Cost: silence now blocks.
- Q2(c), 3-0: yes. Drop and list respond rules only. Read and write rules keep the stub.
- Q3, 3-0: C. Refuse the whole `try` statement, `finally` included. Prompt line: do not catch errors or return a default for unreadable input.
- Q4, 3-0: block. After a "no" on call 1, any call 2 that is not a quoted "yes" gives the blocking value. That includes a failed quote check. If call 1 itself is unclear, on_unclear applies as before.
- Q5, 3-0: A, in two batches. Never recompile the saved folders in place.
- Split, 2-1: Fable and Sonnet name 179957e in the report where run output is shown. Opus would put it only in report/notes.md (notes: no build history).

## Actions
- W2-B (Q1, Q4): items 1-3 as written, with the scope above. Test each case above.
- W2-A (Q1): proceed. window.py:32 "over-blocks only" now holds: every question left allows on "yes". Same for plan.tex (R09-1, R12-1).
- W2-D (Q2): item 3 is "drop and list". Reason "respond rule names a Stage 2 stub", written to dropped_rules, so exit 6 fires. Q1 stubs on respond rules take this path too.
- W2-E (Q3): deliverable 1 as written. Add a `finally: return 0` test.
- Batch 1: every wave-2 ticket except W2-G, W2-H and W2-J. Then recompile a scratchpad copy of run 2c and rerun the D-check. STALE means a ticket changed a request: stop and report.
- Batch 2: W2-G, W2-H, W2-J. W2-J adds the Q1 line (word it so "yes" allows, plain atom, silence blocks) and the Q3 line.
- Report: re-check quoted prompt text after batch 2, or label it "as run". Redraw an example if batch 1 changes how it compiles.
