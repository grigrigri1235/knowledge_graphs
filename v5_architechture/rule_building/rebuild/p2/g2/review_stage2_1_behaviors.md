# Stage 2 behaviors (blind-test input; public interface only: stage2.compile/write/load/check)

Numbering follows review_stage2_1.md. Contract rows are the B-numbers/S2 rulings named in each item.

## 1. Stubs are monotone (S2-6, S2-4, B35, B41)
- Input A: rules `renew_loan: loan__active` and `respond: loan__active`. In the first round `loan__active` is bound by no non-respond rule, so it is a stub and the respond rule drops. After the drop it does bind at `renew_loan`.
- Expect A: `compile` result stubs contain `loan__active`. Its fact has `stub` set (not null). It stays a stub.
- Input B: rule `respond: zzz_unknown` (name not in the ontology/needs).
- Expect B: rule drops, and the compiled stubs still list `zzz_unknown` with its reason, even though no fact remains for it.
- Also: the stub list may name items that are absent from the facts.

## 2. Item kind keys as attributes (AR-G2-1, B32, B17)
- Input: an ontology whose items carry kind keys (`expr`, `skip`, `skip_value`, `broken`, `broken_reason`, `question`, `second`, `quote_from`, `key_args`, `on_unclear`, `type`, `tool`, `arg`, `ok`) as attributes, with none in the extra map. One item has `broken: true`.
- Expect: same output as when the keys are in the extra map. The broken item is not compiled as a live fact (B32). Skip parts are kept (B17). `expr` is not null. Both ways of giving keys give identical files.

## 3. Stub rule applies to non-code items too (B18, B34, B44)
- Input: non_code item `q_skipq` has a skip that reads a question. A code atom reads `q_skipq` in its expression.
- Expect: `q_skipq` is a stub. It gets no K id and no entry in the questions file. `check` on the written files returns no false pass for a question about it (no K2-like entry for `q_skipq`).
- Open (amendment pending): whether the reading atom also becomes a stub. Do not assert it.

## 4. check validates types and nested key sets (B54a, Files)
For each input, `check` on loaded files must return at least one problem:
- Wrong `flags` value; `schema_version`/`version` not integer 1; `domain` not text.
- Extra or missing key in an entry of: predicates `{name, description, source}`; sentences `{id, text}`; dispositions (also bad disposition enum value); rule_table facts `{blocking_value, rules, sentences}`; counts `{rules, facts, twins, stubs}`; stub `{reason, by}`; log event `{tool, arg, ok}`.
- Non-bool `blocking_value`, `if_nonexistent`, `allow` values or `skip_value`, e.g. the string `"false"`.
- A part `question` not of the form `K<n>`.
- Bad enum for `kind`, `quote_from`, `on_unclear`, or `by`.
- A valid compiled set returns `[]`.

## 5. check compares table with facts (B54e, B48)
- Input: written files where a rule_table fact entry's `rules` or `sentences` differ from the facts file's `rules` and policy; or the table's fact key set differs from the facts keys.
- Expect: `check` reports a problem for each. Unaltered files give `[]`.

## 6. load keeps policy text exactly (B51, B53, splitter B19)
- Input: compile with a policy text ending in a newline; `write`, then `load`.
- Expect: loaded policy text equals the original byte for byte (trailing newline kept). Round trip `load(write(c))` gives equal policy text.

## 7. Internal faults raise Stage2Error (Errors table)
- Input: a rule condition that fails to parse; or a state with a leftover polarity value of both that cannot be mapped.
- Expect: `compile` raises `Stage2Error`, not another exception type.

## 8. Fixpoint cap (B41, STG2-130)
- Behavior: the loop runs exactly cap rounds, not cap+1. Not reachable by a black-box input (every repeat round drops a rule). No public test; at most a test that normal cases converge without error.

## 9. Respond found by tool kind (consistency)
- Input: a respond rule whose tool kind is respond but whose rule/tool name is not the string "respond"; also one named "respond" whose kind is not respond.
- Expect: drop and binding treat both the same way: a rule is a respond rule iff its tool kind is respond.

## 10. No question entries for stub-only reach (B44, B34)
- Input: a non_code item reachable only through a stub fact's atom.
- Expect: no K id and no entry in questions for it (no entry with empty `facts`). Items reached by a live, non-stub atom still get entries.

## R1. check tests B21 (recommended; needs amendment)
- Input: loaded files where a part's `if_nonexistent` differs from its fact's `blocking_value` (except skip part `b`, which must be false).
- Expect: `check` reports a problem. Skip part `b` true also reports.

## R2. check tests B31 (recommended; needs amendment)
- Input: loaded files where `allow[f]` is not equal to `not blocking_value`.
- Expect: `check` reports a problem.
