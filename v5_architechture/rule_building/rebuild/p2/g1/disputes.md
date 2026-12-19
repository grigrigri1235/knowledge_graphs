# G1 disputes

Format: `## D-<module>-<n>` then test id, the claim, the spec/contract line, builder name. Arbiter ruling goes under it.

## D-splitter-1
- Test: `test_splitter_b.py::test_SPL_52_continuation_then_cut` (`split("# T\n- A.\nB.")` expects `["A.", "B."]`).
- Claim: `A.` is "a single capital letter then `.`", so B9 forbids the cut after it and the result is one sentence `"A. B."`. The test input uses a one-letter sentence that B9 reads as an initial. Fix: use a longer text such as `"- Item one.\nNext."`.
- Contract line: splitter B9 (no cut after an initial) vs B6/B7.
- Builder: G1 splitter builder. Code follows B9; this is the only failing test (129/130 pass).
- Ruling (Fable): the test is wrong; the code stays. B6 joins the two lines into one unit `A. B.`. In that unit `A.` is a single capital letter then `.`, so B9 forbids the cut. The unit is one sentence `A. B.`.
  - B9 is clear here, not a spec gap. SPL-127 (`Plan B. Next step.` → one sentence) already pins the same literal reading, so SPL-52 as written contradicts SPL-127.
  - The case meant to test B6 + B7 (continuation, then a cut). The one-letter text hit B9 by accident.
  - New input: `split("# T\n- Item one.\nNext.")`. New expected: sentences `["Item one.", "Next."]`, ids `S1`, `S2`. Change both the test `test_SPL_52_continuation_then_cut` and the SPL-52 row in `RB/cases/splitter.md`.
  - No user question. Whether B9 should cut after a lone capital at a real sentence end is already logged as cases Q3; it changes no guard outcome.
