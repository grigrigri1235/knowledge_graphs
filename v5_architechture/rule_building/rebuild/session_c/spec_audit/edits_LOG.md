# Edits LOG: logs (2026-12-19)

Package LOG from `fixes_general.md` section 3. Issues: SA-23, 24, 25 (seam), 32 (S54 note), 40, 54, 58.
Inputs: amendment rows of `edits_FMT.md` (4), `edits_CB.md` (17), `edits_CR.md` (31), `edits_ENV.md` (3 rows, the line-3 edit, the stub choice, commit c30f2b0).
Paths: RB = `v5_architechture/rule_building/rebuild/`, PC = `predicate_correctness/`. Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`.

| group | files | issues | edits |
|---|---|---|---|
| L1 | `RB/amendments.md` | SA-23, 24, 58; rows of FMT, CB, CR, ENV | 7 |
| L2 | `RB/seam_decisions.md`, `RB/disputes.md`, `RB/module_map.md`, `RB/session_c/ar_rulings_c2.md` | SA-24, 25, 32, 40, 54 | 13 |

Rules for implementers.
- Copy new text as written. Do not reword. Do not add rows not listed here.
- Match anchors on the quoted old text, not on line numbers. Line numbers are at f59df5d.
- Text only. No code, no tests.
- Commit only your group's files by name: `Spec fix LOG: <group> <one line>`. Never `git add -A`. If `.git/index.lock` exists, wait 10 s and retry.

## Checks done for this file
- Code-first shas in the fix direction: each one already has a row from CB or CR. 77c128e: SC-CR-G1-1, SC-CR-G2-2. 69e288d: CB-1, CB-2, CB-3, CB-5. 83b25f9: CB-4, SC-CR-G2-5. efcf007: SC-CR-G3-12. f5dea36: SC-CR-G2-1. 743ba54: SC-CR-G3-13 to 15. f3fd904: SC-CR-G3-2. 3526fde: SC-CR-G2-7. a3d7f59: S2-SA34a to d. So LOG adds no separate row for them.
- Part 4 rows: each row below was read from the contract diff of its commit (`git show <sha> -- RB/contracts/`) and the ruling in `ar_rulings_part4.md`.
- Duplicate merged: the CB note "s1-3 4aaba14 (FX-S1, O5 lines)" is the same change as CB-6. CB-6 gets the version step. No extra row.
- SA-40: all 12 open dispute rows have a commit. Found with `git log --all --grep` on the id or the test name, then `git show --stat` to see the test file.
- D-G2-X3 deviates from the fix direction. The fix direction says "ruled, not applied, owner open". Git says applied: 968c079 adds `PC/tests/fixtures/v5_smoke/airline/` (tags.json, C1.json). `session_c/log.md` at that commit says "This also settles D-G2-X3". `tests/v5/test_build_cli.py`:115 uses the folder. Truth order item 3 (code at HEAD) wins over the fix-direction text.
- SC-O13-2 cites `state` B17. The fix commit 9006f30 changes `questions.py` for "set_answer allow -> unclear_allow (B17)". `state.md` B17 is about `ReadUnknown`. So the row names the wrong module. Fixed in E-A5 (source: D5 finding, G3-A1 row, 9006f30).
- Call edges (E-M2): `ast` read of every `import` in `PC/v5/**/*.py` at HEAD. Imports under `if TYPE_CHECKING:` were split out (marked "passed in").

## Group L1: `RB/amendments.md` (one Sonnet)

Apply E-A1 to E-A7 in order. E-A6 and E-A7 append at the end of the file.

### E-A1. Line 3, who edits the file (SA-57 via ENV)
Old:
```
Only the lead edits this file. Every change to contracts after freeze goes here with its reason. Pre-freeze format deviations are logged here too.
```
New:
```
Every change to contracts after freeze goes here with its reason and source. A builder adds the row for its own behavior change in the same commit as the code (session_c/brief_fix.md). Pre-freeze format deviations are logged here too.
```
Source: `edits_ENV.md` "For LOG"; SA-57; commit c30f2b0 (brief_fix rule).

### E-A2. A1 and A2 closed (FMT)
Old (end of line 6):
```
Reason: spec fact F3.58 wins over the format doc (plan "Sources, in order of precedence").
```
New:
```
Reason: spec fact F3.58 wins over the format doc (plan "Sources, in order of precedence"). Closed: see row A1-closed.
```
Old (end of line 7):
```
No `cleared_skip_value` key. Reason: F4.151 says the value stays on the item.
```
New:
```
No `cleared_skip_value` key. Reason: F4.151 says the value stays on the item. Closed: see row A2-closed.
```
Source: `edits_FMT.md` rows A1-closed, A2-closed; commit 317604d.

### E-A3. Row AR-C2-R5 superseded in part (SA-24)
Old (inside line 56):
```
seam refuses a message with 2+ calls (`several_calls`). User answer Q4 = C.
```
New:
```
seam refuses a message with 2+ calls (`several_calls`). Superseded in part by row R5-loop: that refusal is removed. User answer Q4 = C.
```
Source: row R5-loop (`amendments.md`:73); plan_multicall D6; commit 837a927.

### E-A4. Row SC-F2-3: T44 → T47 (CR note)
Old (line 66):
```
- SC-F2-3 (2026-12-19): `formula` T44: formula `sum` uses Python `sum` (T44 names Python as reference). Source: lead, session_c/log.md part 2 start; FX-FM 647e154.
```
New:
```
- SC-F2-3 (2026-12-19): `formula` T47: formula `sum` uses Python `sum` (T47 names Python as reference). The row first cited T44, which is `round`. Source: lead, session_c/log.md part 2 start; FX-FM 647e154; id fixed per SC-CR-G1-5.
```
Source: `edits_CR.md` G1 open note and row SC-CR-G1-5; `contracts/formula.md` T47 at HEAD.

### E-A5. Row SC-O13-2: wrong module (SA-23)
Old (line 69):
```
- SC-O13-2 (2026-12-19): `state` B17: follow B17 as amended by G3-A1 (set_answer allow → unclear_allow); test added. Source: lead, session_c/log.md; FX-ST 5011603, 9006f30.
```
New:
```
- SC-O13-2 (2026-12-19): `questions` B17: follow B17 as amended by G3-A1 (set_answer allow → unclear_allow); test added. The row first said `state` B17; the fix is in `questions.py`. Source: lead, session_c/log.md; FX-ST 5011603, 9006f30.
```
Source: D5 finding (SC-O13-2 "B17 ref is stale"); row G3-A1 (questions B17); commit 9006f30 touches `questions.py`.

### E-A6. New section: Session C parts 4-6 (SA-23, SA-58)
Append at the end of the file, after the R5-loop row, one blank line first:
```

## Session C parts 4-6 (2026-12-19)
- P4-A (2026-12-19): `formula, ontology` formula B5, T58, new T58a, T58b; ontology B14: built-in `hours_since(x)`, one argument, gives the hours from the stored time `x` to `today` as a float. Forms `YYYY-MM-DD`, `YYYY-MM-DD HH:MM:SS`, `YYYY-MM-DDTHH:MM:SS`, naive. `today` None or `x` not in a form → `bad_operand`. T58 stays: no arithmetic on date-times. The name is reserved. Source: ar_rulings_part4 R1; commit fac7e42.
- P4-C (2026-12-19): `window, questions, guard` window Interface (`Windows.pool`, `Windows.wide`, new `widen(ws, quote_from)`), constant `WIDE_CHARS = 12000`, new B50w, B50x; questions B41; guard log example: W2 gives a record-free write every user/agent message after the floor, newest first, within the cap. W1 (`widen`) adds agent messages for an agent-quoted question. `window_type` is `generic_v5`, `wide_chat` or `wide_agent`. No tool output. Source: ar_rulings_part4 R4; commit 267c9c6. Later text: SC-CR-G2-5, SC-CR-G2-6.
- P4-D (2026-12-19): `stage1` P3, P7, P8, P10, and `RR/specs/question_style.md` section 2: prompt `s1-3` → `s1-4`. P3: a sentence that adds a case to an action an earlier rule limits is an exception of that rule; a record-free action sets `exception_subtype` null. P7: `date()` does not read the `T` form; `hours_since` does; a time window is code, `hours_since(x) <= N`. P8: a fact about a record the call does not name reads `shown_all('type')`. P10: the scope lesson ("no tool of O can carry out") and the free-text `key_args` lesson; the window text matches P4-C. Source: ar_rulings_part4 R1, R2, R3; commit 53cdbbf.
- P4-B (2026-12-19): `draft, draft_checks, stage2` draft B21; draft_checks closure words, B42; stage2 B9, B10: an exception may have `exception_subtype` null only when its action is record-free (no argument with `refers_to`; `respond` counts). `record_free(o, action)` is public. The fold is `(parent) OR (exc)`. Any other null subtype gives `exception_pair` (draft) or `broken exception` (stage2). Source: ar_rulings_part4 R2; commit e4d725e.
- P4-D2 (2026-12-19): `stage1` P3, P10, and `RR/specs/question_style.md` rule 1: prompt `s1-4` → `s1-5`. P3: `exception_subtype` is set unless the action names no record. The exception line becomes a three-case choice: no rule on the action, write a rule; the sentence adds an allowed case, write an exception; the sentence limits further, write a new rule. P10 rule 1 gets the `hours_since(x) <= N` line. Source: ar_rulings_part4 R7 (7a-7d); commit bb07690.
- P4-R8 (2026-12-19): `draft` new B43b, B35: a bare `key_args` name of a question item is resolved. If exactly one O `call_arg` item of a rule action that names the question has that path, the name is replaced and `key_arg_resolved` is logged. Any other count leaves it, and B29 gives `key_args_kind`. B43b runs before B42. Source: ar_rulings_part4 R8; commit 34cbbc2 (tag `[AR-P4-R8]`).
- P4-R9 (2026-12-19): `stage1` P3: prompt `s1-5` → `s1-6`. One sentence can speak about two actions. Then write a part for each action. The second part's condition is the stated case and the user asking for the first action. Source: ar_rulings_part4 R9 (9a, 9b); commit 22984c1. User decision M2 (a): s1-6 stays.
```

### E-A7. New section: spec audit fix pass (rows of FMT, CB, CR, ENV)
Append at the end of the file, after E-A6, one blank line first. The rows are the handed-over tables, put into this file's row form. Same ids. CB-6 carries the s1-3 step (merged CB note).
```

## Spec audit fix pass (2026-12-19)
Rows handed over by the concretizers in `session_c/spec_audit/edits_<pkg>.md`. Each row is one contract or format edit that changes or closes meaning.

### Formats (FMT)
- A1-closed (2026-12-19): `RR/specs/O_format.md` tool table, new "Unknown-effect form" paragraph, validation rule 3: the format doc now allows the all-null effect form; partly null stays a problem. Deviation A1 is closed. Source: seam S9; ontology B44-B46; commit 317604d.
- A2-closed (2026-12-19): `RR/specs/O_format.md` Item `non_code` keys and rule 5; `RR/specs/draft_format.md` `skip_value` row and rule 5: the format docs now allow a bool `skip_value` with null `skip` (cleared skip). Deviation A2 is closed. Source: seam S10; ontology B54; draft B29, B55; commit 317604d.
- FMT-1 (2026-12-19): `RR/specs/draft_format.md` `exception_subtype` row, "Exception link": a null subtype is allowed for a record-free action; fold `(parent) OR (exc)`. The format doc now matches draft B21, stage2 B9, B10. Source: ar_rulings_part4 R2, R7a; commit e4d725e; commit 317604d.
- FMT-2 (2026-12-19): `RR/specs/O_format.md`, `RR/specs/draft_format.md` key_args text, DF validation rule 5: key_args are item names; a bare arg path is fixed up first (draft B43b). Source: draft B43b [AR-P4-R8]; commit 34cbbc2; commit 317604d.

### Contracts, build side (CB)
- CB-1 (2026-12-19): `build` B1: the env root check runs after `paid_gate.install`, before old files are cleared. Source: 69e288d.
- CB-2 (2026-12-19): `build` new B11a: `TAU_BENCH_DIR` unset and no `--env-root` → exit 2 before the clear; nothing is written. Source: 69e288d.
- CB-3 (2026-12-19): `build` exit table row 2, reason table, errors table: env missing is listed under exit 2. Source: 69e288d.
- CB-4 (2026-12-19): `build` stdout line: on exit 2 each reason is also printed to stderr as `build: <reason>`. Source: 83b25f9 (P4-R2).
- CB-5 (2026-12-19): `envload` B4: in the build, the unset variable is caught first by build B11a. Source: 69e288d.
- CB-6 (2026-12-19): `stage1` P2, P3: O5 prompt lines: skip and `skip_value`, subtype test, parent ids, Stage 2 rewrite. Prompt `s1-2` → `s1-3`. Source: 4aaba14 (FX-S1).
- CB-7 (2026-12-19): `stage1` P10, Doubts: one source path for the lessons (`RR/specs/question_style.md`), copied as a constant; example ≤ 600 chars; Silence token kept. Source: ruling r5; 4aaba14; dadb8f8.
- CB-8 (2026-12-19): `stage1` B23: `PROMPT_VERSION` at HEAD is `s1-6`; bumps are logged in this file (CB-6, P4-D, P4-D2, P4-R9). Source: 22984c1.
- CB-9 (2026-12-19): `draft_checks` new B42a: `alive_conditions` and the closure skip a null subtype. Source: ar_rulings_part4 R2; e4d725e (P4-B).
- CB-10 (2026-12-19): `draft, draft_checks` B29: a bare `key_args` name is resolved first by draft B43b. Source: AR-P4-R8; 34cbbc2.
- CB-11 (2026-12-19): `draft_checks` B45: an `events()` name that is not an O action is caught by `formula`; a wrong O action is not caught. Source: ruling r9; F6; `PC/v5/formula/check.py`:326-334.
- S2-SA34a (2026-12-19): `stage2` Interface `Stub.reason`: adds the fixed kinds `reaches stub <n>` and `reaches several questions`. Source: a3d7f59; AR-C2-R2.
- S2-SA34b (2026-12-19): `stage2` new B33a: a stub spreads to every atom that reaches it (`reaches stub <n>`); each atom gets one reason, in a fixed order. Source: a3d7f59.
- S2-SA34c (2026-12-19): `stage2` new B53a, errors table `CompiledFormatError`: `load` also fails on an unreadable file, and on a `policy.txt` that cannot be read or is not UTF-8. Source: a3d7f59.
- S2-SA34d (2026-12-19): `stage2` new B54a: `check` tests (m)-(s): rule list fields, `actions == [action]`, table row matches rule, polarity agrees with blocking value, `sources` without repeats, skip combine matches `skip_value`. Source: a3d7f59 (O9-2, O9-3).
- S2-SA36 (2026-12-19): `stage2` B29: the `both_polarity` warning `detail` gets its exact text. Source: S2-1/S2-3; `PC/v5/stage2/__init__.py`:194.
- S2-F1 (2026-12-19): `stage2` B9: `respond` counts as a record-free action. Source: ar_rulings_part4 R2.

### Contracts, run side (CR)
- SC-CR-G1-1 (2026-12-19): `formula` Interface `evaluate`, `EvalResult.value`, public call rule, B17a, T38a: `evaluate(expr, env, *, allow_value=False)`. With True a final int, float or text value is returned. Only `fact_eval` passes it, for a code item read as a bare name. Source: 77c128e; ruling r2.
- SC-CR-G1-2 (2026-12-19): `formula` Interface, B37, B37a: `check.ACCEPTED_FORMS` (label → samples) is named; the section prints its labels; every sample passes `check_expr`. Source: SC-F1-4; 647e154.
- SC-CR-G1-3 (2026-12-19): `formula` T39a, T60a: a NaN or ±inf into a helper (helper not run), or into a `.get` key, `db`/`shown` id, `date`, `exists`, blocks as `non_finite`; the None check runs first. Source: 647e154.
- SC-CR-G1-4 (2026-12-19): `formula` B29a: condition depth cap 50 (each `(` and `NOT` is a level) → `syntax`; an expression at Python's recursion limit → `syntax` ("expression nests too deep"). Source: 647e154.
- SC-CR-G1-5 (2026-12-19): `formula` T47: `sum` is Python's built-in `sum`. SC-F2-3 cited T44 (`round`); the right row is T47. Source: SC-F2-3; 647e154.
- SC-CR-G1-6 (2026-12-19): `formula` Interface: the dead `# rewrite_events_tools: deleted [A2-X36]` line is removed. Source: A2-X36; SA-25.
- SC-CR-G1-7 (2026-12-19): `helpers` B20, B20a, error table: load uses the marker `__name__ = "<v5 helper>"` and serves `datetime`, `math`. After load the marker is `"<v5 helper loaded>"`, and only `_RUNTIME_STDLIB` (`datetime math time _strptime locale _locale calendar`) passes. Source: 52cabdf, 8319260, c64230c; ruling r2.
- SC-CR-G2-1 (2026-12-19): `fact_eval` B30, fault row 11: `call_arg` / `target_id` bare names bind to `pending.args` (pending tool only); another tool, or an absent or None arg → `unbound_name`. Source: f5dea36.
- SC-CR-G2-2 (2026-12-19): `fact_eval` B30: a code item with no own fact runs with `evaluate(allow_value=True)`: bool, int, float or str; None or self-reach → `internal`. Source: 77c128e.
- SC-CR-G2-3 (2026-12-19): `fact_eval` B30: `db_field` with the bound arg absent from `pending.args` → `unbound_source` (before: only 0 or 2+ binds). Source: 8c2e5c3 (code at HEAD).
- SC-CR-G2-4 (2026-12-19): `fact_eval` Question parts, B19, B19a: one merged question-part section; `ask` gets the `Windows` value; `FactResult.question` is None on the skip and set-answer paths. Source: F7; 3b82584 (code at HEAD).
- SC-CR-G2-5 (2026-12-19): `window` B50w, Window cases: W2 covers every record-free write (update, create, unknown; `writes` true; no `refers_to` arg), on the fallback path only. Source: 83b25f9 (P4-R2).
- SC-CR-G2-6 (2026-12-19): `window` B50x, Files: W1 final text: agent quote only, mention and fallback windows, own cap per window, never after W2; `window_type` values named. Source: 267c9c6.
- SC-CR-G2-7 (2026-12-19): `window` new B17a: `has_id` tries overlapping occurrences. Source: 3526fde.
- SC-CR-G2-8 (2026-12-19): `questions` B17, B18a: set answers merged into the final text; `allow` → `unclear_allow` with no `allow`-map check. Source: G3-A1; 1e:19.
- SC-CR-G2-9 (2026-12-19): `questions` B27: a repeated JSON key makes the reply invalid. Source: bf5c5cf.
- SC-CR-G3-1 (2026-12-19): `guard` Interface: the `EpisodeGuard.check` signature gets `pos=0, replies=()`, as built. Source: 837a927 (R5-loop).
- SC-CR-G3-2 (2026-12-19): `guard` new B2a: load checks every circuit key against `compiled.o.tools`; the old skip for an O without `tools` is removed. Source: f3fd904.
- SC-CR-G3-3 (2026-12-19): `guard` B24, new B24b, B24c, B24d: B24 split into check args (B24), return keys (B24b), reply step (B24c), loop rules (B24d). No rule changed. The episode table gets one Source column. Source: SA-49; R4.
- SC-CR-G3-4 (2026-12-19): `guard` B24 history: plan D3 said `cap`/`consecutive` count per call. Review A3 F2 superseded that: they count per message. The "D3 superseded" note is removed from B24. Source: plan_multicall D3; review A3 F2 (0a16c46).
- SC-CR-G3-5 (2026-12-19): `guard` B24 history: the `several_calls` block (AR-C2-R5, 080250e) was removed by R5-loop D6. B24b states only the live rule. Source: plan_multicall D6; 837a927.
- SC-CR-G3-6 (2026-12-19): `guard` B27: the cap counts per assistant message; a bad-args message with no guard block leaves the count; after an override the count restarts at 0; default cap 3. Source: plan_multicall D3; review A3 F2 (0a16c46).
- SC-CR-G3-7 (2026-12-19): `guard` new episode loop table (under B24d): loop cases with exact reply texts (`not run: call k was blocked`, `not run: episode ended`, `not run: step limit reached`, `invalid arguments: ...`, `unknown tool <name>`), a blocked reply step as a system note, and the log values. Source: plan_multicall D1, D4; review A3 F1, F2; vendor `episode.py` at HEAD (0a16c46).
- SC-CR-G3-8 (2026-12-19): `guard` B25: the pending `feedback_text` is given as the exact code text. Source: `PC/v5/guard.py` `_PENDING_TEXT`.
- SC-CR-G3-9 (2026-12-19): `guard` B24b: `record["step"]` is the `index` argument (episode message index). Source: `PC/v5/guard.py` `EpisodeGuard.check` (LEAD-7).
- SC-CR-G3-10 (2026-12-19): `guard` Not in scope: the online runner is built: `run_episode` in `vendor/tgr/repro_online/episode.py`, rules in B24d, B27. Source: 837a927; 0a16c46.
- SC-CR-G3-11 (2026-12-19): `paid_gate` B11, new B11a, B11b: B11 split; the class binding moves to B11a; the `TypeError` clause and the `F5-6` test tag are removed. Source: AR-C4-R11; SA-27.
- SC-CR-G3-12 (2026-12-19): `paid_gate` new Side routes (under B11b): what the F5/F6 hardening blocks, by class: trap bodies, module keys, source and pyc reads, linecache allowed, relative reads, forkserver stop, shell tokenizer, hook depth, fragment normpath. Source: efcf007.
- SC-CR-G3-13 (2026-12-19): `replay` new B7a: no domain and an arm folder as root → `ReplayError`. Source: 743ba54.
- SC-CR-G3-14 (2026-12-19): `replay` new B19a: the answers folder is `--answers` or `<out>/answers`; an existing path that is not a folder → `ReplayError`, exit 2. Source: 743ba54.
- SC-CR-G3-15 (2026-12-19): `replay` new B33a, Files `--compiled`: `main` passes the parent of `--compiled` (the build run folder) to `Guard.load`. Source: 743ba54.

### Environment (ENV)
- ENV-1 (2026-12-19): `RB/contracts.md`, `RB/interfaces_digest.md` whole file: each is replaced by a superseded stub. The old text is at 3d0a670. Truth is `contracts/<module>.md` plus this file. Source: ruling r1; SA-21, SA-22; commit c30f2b0.
- ENV-2 (2026-12-19): new `RB/contracts/README.md`: the truth rule and the tag legend in one place. Source: ruling r8; SA-53; commit c30f2b0.
- ENV-3 (2026-12-19): process: a behavior commit carries its contract edit and its row in this file. `PC/scripts/contract_drift.sh` lists commits that do not. No git hook (U1, pending the user). Source: SA-57; commit c30f2b0.
```

### Done check L1
- `grep -c "hours_since" RB/amendments.md` > 0; same for `P4-`, `s1-5`, `s1-6`, `B50w`.
- `grep -c "^- \(A1-closed\|A2-closed\|FMT-[12]\) " RB/amendments.md` = 4.
- `grep -cE "^- (CB-[0-9]+|S2-SA34[a-d]|S2-SA36|S2-F1) " RB/amendments.md` = 17.
- `grep -cE "^- SC-CR-G[123]-[0-9]+ " RB/amendments.md` = 31.
- `grep -cE "^- ENV-[123] " RB/amendments.md` = 3.
- `grep -cE "^- P4-(A|B|C|D|D2|R8|R9) " RB/amendments.md` = 7.
- `grep -c "Only the lead edits" RB/amendments.md` = 0.
- `grep -c "SC-F2-3 (2026-12-19): \`formula\` T47" RB/amendments.md` = 1.
- `grep -c "Superseded in part by row R5-loop" RB/amendments.md` = 1.
- No id appears twice as a row start: `grep -oE "^- [A-Za-z0-9/ -]+ \(2026" RB/amendments.md | sort | uniq -d` is empty.
- Commit: `git add v5_architechture/rule_building/rebuild/amendments.md && git commit -m "Spec fix LOG: L1 amendments rows (part 4-6, FMT, CB, CR, ENV)"`.

## Group L2: seam_decisions, disputes, module_map, ar_rulings_c2 (one Sonnet)

### E-S1. `RB/seam_decisions.md` line 3, digest pointer (fixes_general LOG; ENV stub choice)
Old:
```
Inputs: `seam_log.md`, `interfaces_digest.md`, `module_map.md`, single contract sections, data folders (files only).
```
New:
```
Inputs: `seam_log.md`, `interfaces_digest.md` (now a stub; old text at 3d0a670), `module_map.md`, single contract sections, data folders (files only).
```
Source: ENV E5 stub (commit c30f2b0); ruling r1. The list stays history (ENV "For LOG"). Only the stub note is added.

### E-S2. `RB/seam_decisions.md` S21 superseded (SA-25)
Old:
```
- S21. Add `formula.rewrite_events_tools(expr, rename: Mapping[str, str]) -> str`: rewrites only constant `tool=` arguments of `events(...)`. Owner formula (it owns the parser); user stage2 B20.
```
New:
```
- S21. Superseded: `rewrite_events_tools` was deleted (A2-X36, formula B47; stage2 B20 deleted, A2-X52). `events(tool=)` keeps the O action name. Old text: add `formula.rewrite_events_tools(expr, rename: Mapping[str, str]) -> str`: rewrites only constant `tool=` arguments of `events(...)`. Owner formula (it owns the parser); user stage2 B20.
```
Source: `council/fixes_A2.md`:46 (A2-X36 "Delete `formula.rewrite_events_tools` (and its S21 note)"); `contracts/formula.md` B47; `contracts/stage2.md` B20.

### E-S3. `RB/seam_decisions.md` formula.md edit 5 (SA-25)
Old:
```
5. Interface: add `rewrite_events_tools(expr, rename) -> str`. S21
```
New:
```
5. Interface: add `rewrite_events_tools(expr, rename) -> str`. S21. Superseded: deleted by A2-X36.
```
Source: as E-S2.

### E-S4. `RB/seam_decisions.md` S54 asset path dropped (SA-32)
Old:
```
- S54. user: Stage 1 prompt block P10 needs `lessons/question_style.md`, deleted in sweep 1722bfb (kept at `v5-old`). Recommend: restore it as an asset at `predicate_correctness/v5/stage1/assets/question_style.md`, because the spec names it as Stage 1 prompt input.
```
New:
```
- S54. user: Stage 1 prompt block P10 needs `lessons/question_style.md`, deleted in sweep 1722bfb (kept at `v5-old`). Recommend: restore it as an asset at `predicate_correctness/v5/stage1/assets/question_style.md`, because the spec names it as Stage 1 prompt input. Dropped: the asset folder was never made. The one source path is `v5_architechture/rule_building/specs/question_style.md`; the prompt holds a copy as a constant (stage1 P10).
```
Source: ruling r5 (`fixes_general.md` section 5); row CB-7; `contracts/stage1.md`:112, :177 at HEAD.

### E-D1. `RB/disputes.md` line 6, legend (SA-40)
Old:
```
"applied in": a commit if one was found in `git log`; "not verified" means the commit was not found.
```
New:
```
"applied in": the commit that applied the ruling. Found with `git log --all --grep` on the id or test name, then checked with `git show --stat` (spec audit, 2026-12-19).
```
Source: SA-40; the git checks listed in E-D2.

### E-D2. `RB/disputes.md` "applied in" cells (SA-40)
In each row below, replace the "applied in" cell. Match on the row's first cell. Nothing else in the row changes.

| row (first cell) | old cell | new cell | git evidence |
|---|---|---|---|
| D-splitter-1 | `not verified` | `1ff1b2f` | "SPL-52 per D-splitter-1 ruling"; touches `test_splitter_b.py` |
| D-ontology-1 | `not verified` | `4901f9b` | "ONT-190 per D-ontology-1 ruling"; touches `test_ontology_d.py` |
| D-G2-1 | `not verified` | `e5a0f5e` | "apply rulings D-G2-1..3 (build)"; diff names BLD-36 |
| D-G2-2 | `not verified` | `e5a0f5e, 683bb53` | e5a0f5e touches `g2_build_fakes.py`; 683bb53 "BLD-14 call order includes save (D-G2-2)" |
| D-G2-3 | `not verified` | `e5a0f5e` | diff names BLD-100, BLD-101, BLD_109 |
| D-G2-F1 | `not verified` | `ee61266` | "apply stage2 and FORMULA-424 rulings" |
| STG2-facts | `not verified` | `ee61266` | diff names STG2_3, 4, 5, 30, 47 |
| STG2-146 | `not verified` | `ee61266` | diff names STG2_146 |
| STG2-208 | `not verified` | `ee61266` | diff names STG2_208 |
| D-HELPERS-73 | `not verified` | `e5a0f5e` | "and D-HELPERS-73"; touches `test_helpers_check_body.py` |
| D-G2-X3 | `NOT applied` | `968c079` | adds `tests/fixtures/v5_smoke/airline/` (tags.json, C1.json); `session_c/log.md` at that commit: "This also settles D-G2-X3" |
| FE-049 | `not verified` | `5d443f4` | "FE-049 test fixed per arbiter"; touches `test_fact_eval_b.py` |

Example, row D-G2-3. Old:
```
| D-G2-3 | G2 | build | BLD_100/101/109 | test wrong | not verified | p2/g2/disputes.md |
```
New:
```
| D-G2-3 | G2 | build | BLD_100/101/109 | test wrong | e5a0f5e | p2/g2/disputes.md |
```
Source: the git evidence column (read with `git log --all --oneline --grep` and `git show --stat` at f59df5d).

### E-D3. `RB/disputes.md` "Open" section (SA-40)
Old (lines 35-39, whole section):
```
## Open

- D-G2-X3: ruled, not applied. Needs new fixture dir `tests/fixtures/v5_smoke/airline/` (tags.json for 14 tools plus chunk drafts). Lead to assign.
- Contract fixes owed to Session C merge: D-G2-1 (build CLI `--tags` row), D-G2-2 (build "Calls used" / Files `O.json`).
- "not verified" rows: no commit found by message in `git log`; check the tests carry the ruled change.
```
New:
```
## Open

None (spec audit, 2026-12-19).
- D-G2-X3 was applied in 968c079. The fixture folder `tests/fixtures/v5_smoke/airline/` exists; `tests/v5/test_build_cli.py` uses it.
- The contract fixes for D-G2-1 and D-G2-2 are in `contracts/build.md` (`--tags` row; `ontology.save` in "Calls used" and Files `O.json`). They are logged in `amendments.md` rows D-G2-1 and S2-9 / D-G2-2.
- Every row now names its commit.
```
Source: 968c079; `contracts/build.md`:39, :49, :123 at HEAD; `amendments.md`:34, :36.

### E-R1. `RB/session_c/ar_rulings_c2.md` row R5 (SA-24)
Old (start of line 13):
```
| R5 (Q4 = C, user 2026-12-19: per-call check on the live DB) | ADOPT (user answer). No effect model.
```
New:
```
| R5 (Q4 = C, user 2026-12-19: per-call check on the live DB) | Superseded in part by R5-loop (`amendments.md` row R5-loop, 837a927): the `several_calls` refusal below is removed; the live loop checks every call of a message. ADOPT (user answer). No effect model.
```
Source: `amendments.md` row R5-loop; plan_multicall D6; commit 837a927.

### E-M1. `RB/module_map.md` line 3, recheck note (SA-54)
Old:
```
Design lead, 2026-12-19. Gap ids (G, C, X, U) are settled in `gaps_resolved.md`. Drafter briefs: `drafter_briefs.md`.
```
New:
```
Design lead, 2026-12-19. Gap ids (G, C, X, U) are settled in `gaps_resolved.md`. Drafter briefs: `drafter_briefs.md`.
Spec audit, 2026-12-19: interface cells of rows 3, 8, 17, 20, 21 rechecked against code at HEAD; the other rows were not rechecked. Call edges are in section 2a. The truth for an interface is the "Interface" section of `contracts/<module>.md`.
```
Source: SA-54; ENV stub choice (commit c30f2b0).

### E-M2. `RB/module_map.md` new section 2a, call edges (SA-54)
Insert after the line "- `guard` (with `fact_eval`, same builder): allow/block, blocking-value twins and the polarity of question answers decide every fail-open case." and before "## 3. Fact ownership". One blank line before and after.
```
## 2a. Call edges (code at HEAD)

One edge per line. `A -> B` means module A uses module B.
Plain edge: A imports B at run time. Edge marked `(passed in)`: A imports B only under `if TYPE_CHECKING:`, and gets the B object as an argument.
Source: the `import` lines of `predicate_correctness/v5/` at HEAD (2026-12-19), read with Python `ast`. These edges win over the "depends on" column of section 2.
No v5 import: `paid_gate`, `envload`, `ontology`, `helpers`, `splitter`, `conversation`.

Base:
backends -> paid_gate
tagger -> backends (passed in)
formula -> helpers
formula -> ontology

Build chain (stage0 -> stage1 -> stage2, driven by build):
stage0 -> ontology
stage0 -> envload (passed in)
stage0 -> tagger (passed in)
draft -> formula
draft -> helpers
draft -> ontology
draft -> splitter (passed in)
draft_checks -> draft
draft_checks -> formula
draft_checks -> ontology
draft_checks -> splitter (passed in)
stage1 -> backends
stage1 -> draft
stage1 -> draft_checks
stage1 -> formula
stage1 -> ontology
stage1 -> splitter
stage2 -> formula
stage2 -> ontology
stage2 -> splitter
stage2 -> draft (passed in)
build -> paid_gate
build -> envload
build -> backends
build -> tagger
build -> stage0
build -> splitter
build -> stage1
build -> stage2
build -> formula
build -> ontology

Run side (into guard):
state -> formula
state -> conversation (passed in)
state -> envload (passed in)
state -> ontology (passed in)
window -> conversation (passed in)
window -> ontology (passed in)
questions -> backends
questions -> paid_gate
questions -> window
fact_eval -> formula
fact_eval -> helpers
fact_eval -> questions
fact_eval -> stage2
fact_eval -> backends
fact_eval -> paid_gate
fact_eval -> ontology (passed in)
fact_eval -> state (passed in)
fact_eval -> window (passed in)
guard -> conversation
guard -> fact_eval
guard -> formula
guard -> helpers
guard -> stage2
guard -> window
guard -> paid_gate
guard -> backends (passed in)
guard -> questions (passed in)
guard -> state (passed in)

Top:
replay -> guard
replay -> state
replay -> conversation
replay -> envload
replay -> ontology
replay -> backends
replay -> paid_gate
```
Source: `ast` read of `PC/v5/**/*.py` at f59df5d (no `PC/v5/` change since d9b21f6 in this pass); fixes_general LOG readability aim.

### E-M3. `RB/module_map.md` row 3 interface (SA-54)
Old (in the `ontology` row):
```
`O.load/save/validate/from_dict`;
```
New:
```
`ontology.load(path)`, `ontology.save(o, path)`, `ontology.validate(o, *, content_check)`, `ontology.from_dict(d)`;
```
Source: amendments S2-9 / D-G2-2 (O.save becomes ontology.save(o, path)); code `PC/v5/ontology/__init__.py`:360, :519, :531, :860.

### E-M4. `RB/module_map.md` row 8 interface (SA-54)
Old (in the `formula` row):
```
`evaluate(expr, env)`;
```
New:
```
`evaluate(expr, env, *, allow_value=False)`;
```
Source: row SC-CR-G1-1; commit 77c128e; code `PC/v5/formula/evaluate.py`:505.

### E-M5. `RB/module_map.md` row 17 interface (SA-54)
Old (in the `window` row):
```
`windows(conv, i, pending, o, *, words=None) -> Windows`
```
New:
```
`windows(conv, step, pending, o, *, words=None) -> Windows`; `widen(ws, quote_from) -> Windows`
```
Source: row P4-C; commit 267c9c6; code `PC/v5/window.py`:244, :253.

### E-M6. `RB/module_map.md` row 20 interface, `check` args after R5-loop (SA-54)
Old (in the `guard` row):
```
`Guard.load(dir, *, backend, state_source, words=None)`; `.check(conv, i) -> CheckRecord`; `EpisodeGuard.new_episode/check/commit`; `GuardLoadError`
```
New:
```
`Guard.load(dir, *, backend, state_source, words=None)`; `.check(conv, step, set_answers={}) -> CheckRecord`; `EpisodeGuard.new_episode()`, `.check(state, executed, msg, index, pos=0, replies=()) -> dict`, `.commit(state, rec)`; `online_guard(guard, *, make_conversation=None)`; `GuardLoadError`
```
Source: `contracts/guard.md` Interface (:38, :45), B24, B28a; rows R5-loop, SC-CR-G3-1; commit 837a927; code `PC/v5/guard.py`:160, :308, :534, :577, :595.

### E-M7. `RB/module_map.md` row 21 interface (SA-54)
Old (in the `replay` row):
```
`replay(convs, guard, *, out_dir) -> ReplayResult`; `load_saved(path, *, select=None)`; `bind_live(env)`
```
New:
```
`replay(convs, guard, *, out_dir, expect=None, set_answers=None, backend_name="file", gate=None, gate_start=None) -> ReplayResult`; `load_saved(path, *, select=None, domain=None)`; `bind_live(inputs, o, env)`
```
Source: rows G3-A4 (`domain=`), G3-A5 (`set_answers`), replay B5 (gate); code `PC/v5/replay.py`:94, :186, :275.

### Done check L2
- `grep -c "Superseded: \`rewrite_events_tools\` was deleted" RB/seam_decisions.md` = 1; `grep -c "Superseded: deleted by A2-X36" RB/seam_decisions.md` = 1.
- `grep -c "Dropped: the asset folder was never made" RB/seam_decisions.md` = 1.
- `grep -c "now a stub; old text at 3d0a670" RB/seam_decisions.md` = 1.
- `grep -c "not verified" RB/disputes.md` = 0; `grep -c "NOT applied" RB/disputes.md` = 0.
- `grep -c "Superseded in part by R5-loop" RB/session_c/ar_rulings_c2.md` = 1.
- `grep -c "^## 2a. Call edges" RB/module_map.md` = 1; `grep -cE "^[a-z_0-9]+ -> [a-z_0-9]+( \(passed in\))?$" RB/module_map.md` = 70.
- `grep -c "replies=()" RB/module_map.md` = 1; `grep -c "O.load/save" RB/module_map.md` = 0; `grep -c "bind_live(env)" RB/module_map.md` = 0.
- Commit: `git add v5_architechture/rule_building/rebuild/seam_decisions.md v5_architechture/rule_building/rebuild/disputes.md v5_architechture/rule_building/rebuild/module_map.md v5_architechture/rule_building/rebuild/session_c/ar_rulings_c2.md && git commit -m "Spec fix LOG: L2 seam, disputes, module map, c2 R5"`.

## No source
None.

## Not known
- Module map rows other than 3, 8, 17, 20, 21: interface cells not rechecked. The "depends on" column is left as designed; section 2a is the code truth.
- Edges from duck typing with no import at all (for example a module that calls a method on an object it never names) are not in section 2a. Not checked.
- SA-40 counts: the summary says 15 rows, the fix direction 13. The file has 11 "not verified" plus 1 "NOT applied". All 12 are filled.
- Whether every builder will keep to the new line 3 rule (E-A1) is checked only by `contract_drift.sh`, run by the lead.
