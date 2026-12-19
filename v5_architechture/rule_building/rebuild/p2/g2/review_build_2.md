# Review build, round 2 (Opus medium, 2026-12-19)

Code: `predicate_correctness/v5/build.py`, diff 32b16f7~1..8280212 (commits 32b16f7, 8280212). Tests: the 5 named files pass (494 with helpers). Rulings: D-G2-1..3, AR-G2-B1..B4.

Verdict: **FIX** (1 minor, new in 8280212). Fixes 1-7 of round 1 are done right.

## Fix

1. **Minor. build.py:318-340 (after 8280212). `O.json` is lost when the build stops between Stage 0 and the end of Stage 1 without a `partial`.**
   8280212 removed the save after Stage 0, so the only saves are at lines 328, 334 (from `.partial`) and 340 (after Stage 1). A crash in `splitter.split`, `o.unknown_effect_tools()`, `_stage1_backend` or inside `run_stage1` (B10 `internal error`), or a `Stage1Interrupted` with `partial=None` (build guards for it), now leaves no `O.json`. B9 says "writes the files so far". B12 says "A failed build still writes every file it has". Before 8280212 the Stage 0 O was on disk in these cases.
   Fix that keeps BLD-14 (`save` once): keep the last O on the run (`run.o = o` after Stage 0, `run.o = s1.o` / `e.partial.o` after Stage 1). Save it once at the end of `run_build`, only when `run.cleared` and Stage 0 finished. Or save in each exit path, but only if no save was done yet.
   Contract: build B9, B12, Files row `O.json` ("from Stage 0, as grown by Stage 1").

## Round-1 fixes checked
1. `--tags` (D-G2-1): line 295 calls `tagger.get_tags(cfg.domain, inputs.tool_schemas, table=table, backend=None)`. Matches the ruling. `backend` is not pinned, None is fine (tagger B1).
2. `ontology.save` (D-G2-2): line 197 `ontology.save(o, run.out / "O.json")`. No `o.save` left.
3. `rules_reaching_stub` (D-G2-3, AR-G2-B4): lines 227-230. Numerator counts `rule_set["rules"]` entries whose `rule_id` or any `folded` id is in the Stage 1 list. Denominator `len(rules)`. 0 rules → `0.0`. Not reached → default `0.0` (line 62). Always float. Stage 2 stubs not added. Matches the ruling. `folded` is a required list key (stage2 contract), so `.get("folded", [])` is safe.
4. Refused out dir (AR-G2-B1): `run.cleared` is set only after the B3 check passes (line 112). `write_logs`, `write_summary`, `build_ok.json` are gated on it (lines 395-398). A crash before `_clear` (e.g. `paid_gate.install`) also writes nothing. The summary is still in `BuildResult`, and stdout still comes from `_report`.
5. Stage 2 stub `kind`: `_kind(c.o, st.name)` uses `O.kind` (ontology contract line 27). It falls back to None on error, which fails soft in a report-only field.
6. Unbindable-stub lines: the substring filter is gone. Every `unbound name` stub gives a `stub: <name>: <reason>` line (B29).
7. `allow_abbrev=False` on the parser.

## Open items, code follows the rulings
- AR-G2-B2: unchanged, fits the ruling (`aborted at tagger`, plus `paid call refused` when the gate count rose).
- AR-G2-B3: unchanged, validate problems go to `problems` as `str(p)` and fire exit 1.
