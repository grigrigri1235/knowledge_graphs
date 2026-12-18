# Decision: the model writes its own helpers

Category: Decisions. Related: [arithmetic](dec-arithmetic.md), [sub: helpers](sub-helpers.md), [no fix loop](dec-no-fix-loop.md).

- On 2026-12-18 (Q4), the user said: no hand-added helpers. When the Stage 1 model needs a function the expression language lacks, it writes it as a small pure Python function with a docstring. It is stored in O as a `helper` item and later chunks may reuse it (`decisions.md`, "User decisions 2026-12-18").
- The user ruled out example-based checks: documentation is enough, since functions are designed to be straightforward.
- Kept: a static safety check. Only `datetime` and `math` imports. No IO, no eval/exec, no dunders.
- Rules built in F1a: no helper calls another helper. A helper name may not equal a v4 helper. Helpers do not appear in `derived_from`.
- Fixes after the P11a review (2026-12-18): load errors become `HelperError`; frame attributes are denied; clock and random names are denied (time is passed as an argument); results are fully evaluated and must be plain data; `**` and int literals over 10**6 are rejected. A run-time step limit was skipped on purpose (it cannot stop one long C call).
- Not closed: no time limit (`"a"*n` style cases are partly covered by the static check only).
