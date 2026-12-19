# G1 disputes

Format: `## D-<module>-<n>` then test id, the claim, the spec/contract line, builder name. Arbiter ruling goes under it.

## D-splitter-1
- Test: `test_splitter_b.py::test_SPL_52_continuation_then_cut` (`split("# T\n- A.\nB.")` expects `["A.", "B."]`).
- Claim: `A.` is "a single capital letter then `.`", so B9 forbids the cut after it and the result is one sentence `"A. B."`. The test input uses a one-letter sentence that B9 reads as an initial. Fix: use a longer text such as `"- Item one.\nNext."`.
- Contract line: splitter B9 (no cut after an initial) vs B6/B7.
- Builder: G1 splitter builder. Code follows B9; this is the only failing test (129/130 pass).
