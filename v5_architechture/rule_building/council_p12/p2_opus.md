# Council p12, phase 2: Opus

## Q1. A, plus the runtime belt (unchanged; 3-0)
- Fable, both signs: accept XOR. It has unknown polarity, so it is already covered.
- Two rules with opposite signs: stub only the NOT side (its `__bv_true` twin). The plain-sign rule keeps its question.
- Fable, a respond rule hit by this stub follows Q2(c): accept.

## Q2(c). Yes, drop and list respond rules only (unchanged; 3-0)
- Fable, the drops go to the list the gate reads: accept.

## Q3. C, plus the prompt line (unchanged; 3-0 on C)
- Fable suggests a pre-check with `if`. That is where the risk moves: `if not ok: return 0` passes C. So keep the line: a failed check must raise, not return a default.
- The language section must say `try` is refused anyway.

## Q4. Yes, block (unchanged; 3-0)
- Fable's wording is clearer. I take it: after a call-1 "no", any call 2 that is not a quoted "yes" gives "no".
- Sonnet's "unclear" alone is too narrow. A failed quote check must count too.
- Fable, on_unclear still applies when call 1 is itself unclear: accept.

## Q5. A, edit now, in two batches (unchanged)
- Fable, prompt text quoted in the report: accept. Re-check it against the prompt after the edits. Use "as run" only for what the stand-in wrote, such as the example rule.
- Fable, name 179957e in the report: answer no. The notes say no build history, and a hash tells the reader nothing. Put it in report/notes.md, as Sonnet says.
- My two batches stay. The run folders do not need a recompile. The report's examples do: they must match the fixed Stage 2. A scratchpad recompile before the prompt edits is the only cheap check.
