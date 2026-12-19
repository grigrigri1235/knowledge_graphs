# Retro part 4: F1-3 dispute (T1 test writer, Builder A)

## Cause
- T1 never opened `contracts/formula.md`. No Bash/Read call in its transcript touches it. It got the path in the prompt and skipped it.
- T1 copied the ruling table row R5 F1-3 ("between 22.9 and 23.0") as an `evaluate()` return value. The table gives values, not the call shape.
- The contract has the rule (B41b, "any final non-bool is blocked"), but it sits in a long line about `args and ...`. A reader grepping "evaluate" or "float" does not find it.
- Brief says "read the module contract" but T1's prompt named three contracts and one spec. It read the spec only.

## Tokens (approx)
- T1: 599 KB transcript, about 20 Bash calls. Spent on e2e_kit/test_e2e_bc reading, env fixtures, and debugging stub rate in /tmp/pytest dirs. Last 2 calls: dispute fix.
- Builder A: 429 KB, 14 calls. Read check.py/evaluate.py, then spent one pass on the disputed test, then filed the dispute. The dispute path was cheap (about 3 calls).
- Wasted: T1 debugging F1-3 and F1-1 through the full build; one read of the contract would have cut that.

## Fixes (ranked)
1. Brief: force a contract read with a quote. File: `session_c/brief_fix.md`, Test writer section. New line:
   `- Before writing any test, grep the contract for every function you call and paste one line per function into the test file docstring (e.g. "evaluate: returns bool only, B41b"). A test whose docstring lacks this is rejected.`
2. Ruling tables: say the call shape. File: `session_c/ar_rulings_part4.md` R5, row F1-3, column 3. New text:
   `value of hours_since is checked via comparison (evaluate returns bool only, formula B41b): > 22.9, < 23.0; ...`
3. Contract index: file `contracts/formula.md`, add after the title:
   `**Public call rule:** evaluate(expr, env) returns True/False or a block. Any final non-bool is blocked as not_bool (B41b, T54). Test values through comparisons.`
4. Runbook: file `session_c/standin_runbook.md` §2, before the `$PY -m v5.build` line:
   `mkdir -p $OUT && touch $OUT/build.log   # a fresh dir needs build.log or the build exits 2 with no reason`

## Not checked
- Whether the stand-in exit 2 has another cause than the missing build.log. Only the lead's note was used.
