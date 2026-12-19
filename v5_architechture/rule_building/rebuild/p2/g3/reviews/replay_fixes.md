# replay fixes (review 1)
1. forbid_reads: `_FORBID_READS` (replay.py:162); passed in `main` (:320) and in `replay()` when it installs the gate (:192).
2. gate_refused = end - start: `main` takes `gate_start` (:321), passes it (:353); `replay()` param `gate_start` (:183, default 0 for direct callers), used at :250.
3. set_answers fail-open removed: bad questions shape raises `ReplayError` -> exit 2 (:346-351).
Also: RP-097/101 now fail (static FakeGate count; see disputes.md).
