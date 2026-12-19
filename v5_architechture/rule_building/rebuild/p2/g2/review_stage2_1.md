# Review stage2 #1 (Opus medium, 2026-12-19)

Scope: `git diff fcfaef6 HEAD -- predicate_correctness/v5/stage2/` (HEAD 21c154f) against `RB/contracts/stage2.md`, `ar_rulings.md` S2-1..S2-10, AR-G2-1.
Tests: 233/233 pass (`test_stage2_rules/facts/stubs/files`). The 7 disputed tests now pass too.
Probe: a scratch test in `/tmp` (outside the repo, now deleted) confirmed items 1 and 3.

Verdict: **FIX** (3 main fixes, 7 small ones).

## Fixes

1. **`__init__.py:117-118`, `_analyze` `:65-101`. Stage 2 stubs are not monotone.** S2-6, S2-4, B35, B41.
   `s2` is rebuilt from scratch every round. So a stub vanishes when the rule that caused it drops.
   - Probe 1: rules `renew_loan: loan__active` and `respond: loan__active`. Round 1: `loan__active` is unbound (respond binds nothing), so it is stubbed and the respond rule drops. Round 2: it binds at `renew_loan`. End: `stubs == []` and the fact has `stub: null`. S2-6 says it stays a stub.
   - Probe 2: `respond: zzz_unknown`. The rule drops and `zzz_unknown` leaves `needs`. End: `stubs == []`. S2-4 says the `Stub` stays in `Compiled.stubs`.
   - Fix: keep an accumulated `s2_all` (union over rounds, first reason wins). Use it for the respond-drop test, for the fact `stub`, and for `Compiled.stubs`. `Compiled.stubs` includes names whose fact left `facts`.
   - Guard effect: none, because the drop gives exit 6. It is still a ruling break.

2. **Item kind keys are read only from `Item.extra`.** AR-G2-1 and the ontology Item table say they are attributes.
   Places: `facts.py:91, 122, 125, 151-154, 220-226, 282-294`; `__init__.py:90-100`; `questions_file.py:54-61`; `checker.py:217-219`.
   - Fail-open: if G1 lands kind keys as attributes, `extra` is empty. Then `is_broken()` returns False, so broken items compile as live facts (B32). Skip parts also vanish (B17), and `expr` becomes null.
   - Fix: one accessor, `getattr(it, key, None)` first, then `it.extra.get(key)`. Use it for every kind key (`expr`, `skip`, `skip_value`, `broken`, `broken_reason`, `question`, `second`, `quote_from`, `key_args`, `on_unclear`, `type`, `tool`, `arg`, `ok`).
   - Session C: add one XG test on the real G1 `Item` with `broken: true`.

3. **`__init__.py:90-92`. B18 is applied only to atoms.** B18, B34, B44.
   - Probe 3: `non_code q_skipq` has `skip = "user_confirmed"` (a skip that reads a question). Code atom `c_reads_q` has `expr = "q_skipq"`. Result: no stub. `questions.json` has `K2` for `q_skipq` with that skip, and `check` returns `[]`.
   - B18 is not limited to atoms: "the item is a Stage 2 stub". Fix: run the B18 test on every non_code item in the closure of kept-rule atoms. A stubbed item gets no K id and no entry.
   - Open point: should the atom that reaches it (`c_reads_q`) also become a stub, the way B33 works? File an amendment request. Fail-closed says yes.

4. **`checker.py:104-246`. B54(a): types and nested key sets are not checked.** B54(a); Files: "Unknown keys are a check problem in every file".
   Only top, rule, fact, part, question and row key sets are checked. Not checked:
   - `flags` value; `schema_version`/`version` == int 1; `domain` text.
   - key sets of `predicates` entries `{name, description, source}`, `sentences` entries `{id, text}`, `dispositions` entries (plus the disposition enum), table `facts` entries `{blocking_value, rules, sentences}`, `counts` `{rules, facts, twins, stubs}`, `stub` `{reason, by}`, `log_event` `{tool, arg, ok}`.
   - bool type of `blocking_value`, `if_nonexistent`, `allow` values and `skip_value`; the `K<n>` form of part `question`; the `kind`, `quote_from`, `on_unclear` and `by` enums.
   - Why it matters: the guard runs `check` on loaded files. `"if_nonexistent": "false"` (a truthy string) passes today.

5. **`checker.py:191-193`. B54(e) and B48 are partial.**
   Table `facts[n].rules` and `.sentences` are not compared with facts.json `rules` and `policy`. The table `facts` key set is not compared with the `facts` keys.

6. **`__init__.py:301`. `load` strips the trailing newline of `policy.txt`.** B51, B53; splitter B19.
   splitter B19 says `numbered()` ends with `\n`. So `load(write(c)).policy_text != c.policy_text`, and the round trip breaks. Tests pass only because `fake_numbered` has no newline. Fix: keep the text as read.

7. **`__init__.py:72, 160`, `rule_table.py:78`. Stray exceptions.** Errors table: "Raises Stage2Error on an internal fault".
   A `FormulaSyntaxError` from `parse_condition`, or a `KeyError` on a leftover `"both"`, escapes as some other exception. Fix: wrap them in `Stage2Error`.

8. **`__init__.py:117`. Fixpoint cap is off by one.** B41, STG2-130.
   `range(cap + 1)` runs cap+1 rounds. The contract says cap rounds. Use `range(cap)`.
   Checked by reading: every repeat round removes at least one kept respond rule. So the loop ends within (number of respond rules + 1) rounds, which is below the cap. The `Stage2Error` branch cannot be reached, so no test can hit it. That stays true after fix 1.

9. **`__init__.py:121` vs `facts.py:77`. Respond is found two ways.**
   Respond is found by the name `"respond"` in the drop loop, and by `tool.kind == "respond"` in `bind_rows`. Use the tool kind in both places.

10. **`__init__.py:142-146`. Question entries nothing uses.** B44, B34.
    `reach_names` includes the closures of stub atoms. So a non_code item reached only through a stub fact gets a K id and an entry with `facts: []`. That asks a question for nothing. Fix: build `reach_names` from non-stub atoms only.

## Recommended (not in B54; amendment request if wanted)
- R1. `check` should test B21: every part's `if_nonexistent` equals the fact's `blocking_value`, except skip part `b` (which must be false).
- R2. `check` should test B31: `allow[f] == not blocking_value`.
- Both catch fail-open values in a loaded file. Today `check` accepts them.

## Judged OK
- **`check.py` → `checker.py`: correct.** Importing submodule `v5.stage2.check` binds the package attribute `check` to the module, which hides `stage2.check()`. The contract's file list names no check file. Session C: add `checker.py` to the stage2 file list. The `monkeypatch "v5.stage2.check"` in `g2_build_fakes.py:312` still targets the function.
- **STG2-208 / B53: OK.** `__init__.py:273-278` turns `FileNotFoundError` (missing dir or missing `O.json`), `OSError`, `ValueError` and `OntologyFormatError` into `CompiledFormatError` with `.problems`. Optional: an own `is_file()` check first, so it does not depend on G1's error type.
- **Polarity and twins (B26-B30): OK by reading.**
  - `needs` maps neg→True and pos→False. `both` gives {F, T}, so a twin.
  - `rename_negated` runs for every twin atom. The row polarity and blocking values are recomputed on the renamed logic.
  - `both_polarity` gives one warning per (rule, atom), per S2-3.
  - `no_allow` covers the base and the twin (B31).
- **Folding and drops (B8-B13, S2-5, S2-8): OK.** This covers the fold text, nesting, sentence union, `folded`, exception-of-exception, a dropped parent, the disposition reason from the first citing rule, and exceptions of a respond-dropped parent taking the parent's reason.
- **Calls into other modules match their contracts.**
  - formula: `parse_condition`, `atoms`, `polarity`, `blocking_direction`, `rename_negated`, `names_used`, `Scope.from_o`, `FormulaSyntaxError`.
  - ontology: module `save`/`load` (S2-9), `wording_warnings`, `OProblem.record`/`.text`, `OntologyFormatError`.
  - splitter: `numbered`. draft: `Rule` fields.
  - Calls go through module attributes, per the seam rule.
- **Files:** `write` writes six files with sorted keys, indent 2, a trailing newline and `ensure_ascii=False`. The key sets of rule_set, facts, questions and rule_table match the Files section. `text_sha256` follows B46.
