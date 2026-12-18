# P2 opus: votes and joint rule

## Votes
1. Field defaults: yes, with one exception. A bad `key_args` stays structural (the fact is stubbed). Setting it to `[]` would reuse one answer across all calls, and that fails open.
2. Stub: Fable's. It is an item that always raises `UseBlockingValue(kind="unbuilt")`. It uses the path that already exists, and each rule's blocking value handles polarity. My `broken` flag would need new code in fact_eval.
3. Read tools: stub. A blocked read is a contained cost. Dropping it loses privacy rules, and the user wants rules on any tool. `respond`: drop and list. A stub there blocks every answer, so every task fails.
4. Refusing conflicts with full automation, because a person must pass the flag. Mark the run `incomplete` and give counts, but do not stop. Stage 2 runs. The status goes into every later report.

## Joint rule
Wording faults warn and the part is kept. Field faults get a fixed code default, except `key_args`. Any other fault in an item or subtype makes it a stub that always raises `UseBlockingValue(unbuilt)`. Rules that name it stay and fail closed. An unknown or unparseable condition also becomes a stub. A rule is dropped only for an unknown action, a bad exception link, or a stubbed fact on `respond`. Every drop and stub is listed in summary.json with its sentences. Both "shorter" checks are relaxed (ontology.py, stage2_facts.py). A chunk drop marks the run `incomplete`, and the run continues. There is no repair call.
