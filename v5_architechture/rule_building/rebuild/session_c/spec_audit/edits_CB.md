# Edits CB: contracts, build side (2026-12-19)

Package CB of `fixes_general.md` section 3. Concretized at HEAD d9b21f6.
Paths: RR = `v5_architechture/rule_building/`, RB = `RR/rebuild/`, PC = `predicate_correctness/`. Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`.

Rules for every implementer:
- Edit only the files of your group. Never `git add -A`. Commit your files by name.
- Use exact string replace. Check each anchor with `grep -cF` first. It must be 1. If it is not, stop and report the edit id.
- Do not renumber or remove a row id. New ids are listed per edit.
- Do not edit `RB/amendments.md`. Package LOG copies the rows at the end of this file.
- Write new text exactly as given. Do not reword it.

| group | owned files | edits | issues |
|---|---|---|---|
| A | `RB/contracts/build.md`, `envload.md`, `stage1.md` | E-A1 to E-A12 | SA-17, 32, 33, 58; F3 |
| B | `RB/contracts/stage2.md`, `draft.md`, `draft_checks.md` | E-S2-1 to E-S2-12, E-B1 to E-B5 | SA-30, 34, 35, 36, 50 (stage2), 55; F1, F6, F7 |
| C | `RB/contracts/ontology.md`, `stage0.md`, `tagger.md` | E-ON-1 to E-ON-6, H-ON-*, H-S0-*, H-TG-* | SA-51, 52 (stage0, tagger); FMT follow-up (B44, B54) |

The groups share no file. All three can run at once.

## Group A: build.md, envload.md, stage1.md (one Sonnet)

Owned files: `RB/contracts/build.md`, `RB/contracts/envload.md`, `RB/contracts/stage1.md`. Touch nothing else.
Apply each edit with an exact string replace. Every anchor below is unique in its file (checked with `grep -cF` at d9b21f6).

### E-A1 (SA-17, F3) build.md B1: order of work
- file: `RB/contracts/build.md`
- anchor (replace this exact text):
```
| B1 | Order of work: install `paid_gate`, clear old files, `load_domain`, tags,
```
- new text:
```
| B1 | Order of work: install `paid_gate`, check the env root (B11a), clear old files, `load_domain`, tags,
```
- also in the same row, replace `as the last step. [A1-X3] Each stage` with `as the last step. [A1-X3] [69e288d] Each stage`.
- source: code `PC/v5/build.py`:281-296 (`_execute`: env check at :283, `_clear` at :285, `load_domain` at :291); commit 69e288d.

### E-A2 (SA-17) build.md: new row B11a after B11
- file: `RB/contracts/build.md`
- anchor: the full row that starts `| B11 | An envload error (`EnvLoadError`) stops the build before any stage.` Insert a new line right after that row.
- new text:
```
| B11a | `--env-root` not given and `TAU_BENCH_DIR` unset → exit 2, reason `env load: TAU_BENCH_DIR not set`. Build checks this right after `paid_gate.install`, before B3 clears anything. So `compiled/` and every other file in `--out` stay as they were. No `summary.json` and no `build.log` is written on this exit. [69e288d] (retro C6) |
```
- source: `PC/v5/build.py`:283-284 (`raise _Stop(2, ...)` with comment "before _clear: keep compiled/"); :405-407 (logs and summary written only when `run.cleared`); test `test_missing_env_keeps_compiled` (69e288d).

### E-A3 (SA-17, F3) build.md exit table, row 2
- file: `RB/contracts/build.md`
- anchor (replace the whole row):
```
| 2 | aborted (backend or network error, `PaidCallRefused`, internal error) or bad arguments | true | false | yes, except for bad arguments and `out dir is not a build dir` (nothing touched) |
```
- new text:
```
| 2 | aborted (backend or network error, `PaidCallRefused`, internal error), bad arguments, or env missing (B11, B11a) | true | false | yes, except for bad arguments, `out dir is not a build dir` and `env load: TAU_BENCH_DIR not set` (nothing touched) |
```
- source: 69e288d; `PC/v5/build.py`:283-284.

### E-A4 (SA-17) build.md reason table: new row
- file: `RB/contracts/build.md`
- anchor: the row `| `env load: <message>` | 2 |`. Insert a new line right after it.
- new text:
```
| `env load: TAU_BENCH_DIR not set` | 2, nothing written (B11a) [69e288d] |
```
- source: `PC/v5/build.py`:284.

### E-A5 (SA-17) build.md stdout line: exit-2 reasons on stderr
- file: `RB/contracts/build.md`
- anchor (replace):
```
then last line `build: exit <n>`. Argument errors go to stderr.
```
- new text:
```
then last line `build: exit <n>`. Argument errors go to stderr. On exit 2, `main` also prints each reason to stderr as `build: <reason>`, before the last stdout line. [83b25f9]
```
- source: commit 83b25f9 ("exit-2 reason"), `PC/v5/build.py` `main`: `if run_result.exit_code == 2: for r in reasons: print(f"build: {r}", file=sys.stderr)`.

### E-A6 (SA-17) build.md errors table, EnvLoadError row
- file: `RB/contracts/build.md`
- anchor (replace):
```
| `EnvLoadError` | `envload` | B11, exit 2 |
```
- new text:
```
| `EnvLoadError` | `envload` | B11, exit 2. Unset `TAU_BENCH_DIR` is caught by build first (B11a) [69e288d] |
```
- source: 69e288d.

### E-A7 (SA-17) envload.md B4
- file: `RB/contracts/envload.md`
- anchor (replace):
```
Tests always pass `env_root`. [A1-X20] [1e:3]
```
- new text:
```
Tests always pass `env_root`. [A1-X20] [1e:3] In the build this case never reaches `load_domain`. Build B11a checks it first, before it clears `compiled/`. [69e288d]
```
- source: `PC/v5/build.py`:283-285; commit 69e288d.

### E-A8 (SA-33) stage1.md P2: O5 output lines
- file: `RB/contracts/stage1.md`
- anchor (replace):
```
Do not write `chunk_id`. `no_rule_reason` only when `rules` is empty.
```
- new text:
```
Do not write `chunk_id`. `no_rule_reason` only when `rules` is empty. [4aaba14] When `skip` is true, the question is not asked and the item takes `skip_value`. `skip_value: true` lets the action through without asking. Use it only where the policy waives the question. A subtype's `parent` is a type or subtype of O. Exactly one of `test_expr` and `test_item` is set. The other is null.
```
- source: commit 4aaba14 (FX-S1, O5 prompt lines); text at HEAD `PC/v5/stage1/prompt.py`:35-36.

### E-A9 (SA-33) stage1.md P3: O5 parent-id and rewrite lines
- file: `RB/contracts/stage1.md`
- anchor (replace):
```
parent has the same action; no chains.
```
- new text:
```
parent has the same action; no chains. [4aaba14] A parent in this chunk is named by its local id (`r1`). A parent from an earlier chunk is named by its global id from "Rules from earlier chunks" (`C1.r2`). A bare id always means this chunk. Stage 2 rewrites the parent to `(parent) OR (exception_subtype AND exception condition)`. An exception only allows more. An extra restriction is its own rule, never an exception.
```
- source: commit 4aaba14; text at HEAD `PC/v5/stage1/prompt.py`:52-53.

### E-A10 (SA-32, SA-33) stage1.md P10: one path for the lessons, example limits
- file: `RB/contracts/stage1.md`
- anchor (replace):
```
The question lessons (from `lessons/question_style.md`, section 2, copied in as a static text constant) [1e:10] Prompt asset path: `v5_architechture/rule_building/specs/question_style.md`; P10 reads the lessons from that file and one made-up question item as the only example.
```
- new text:
```
The question lessons, held as a static text constant in `PC/v5/stage1/prompt.py` [1e:10]. Their one source text is `v5_architechture/rule_building/specs/question_style.md` (ruling r5). Its part "For builders (not in the prompt)" stays out. No code reads that file. So a lesson edit is copied into the constant by hand and bumps `PROMPT_VERSION` (B23). One made-up question item is the only example. Its rendered question is at most 600 characters [4aaba14] (test `test_O5_4_example_question_within_600_chars`). Its `default` ends with `Silence is not agreement.` [dadb8f8]
```
- source: ruling r5 (`fixes_general.md` section 5); `grep question_style PC/v5/stage1/` is empty; commits 4aaba14, dadb8f8; `PC/v5/stage1/prompt.py`:159; `PC/tests/v5/test_stage1_sc_review.py`:38-42.

### E-A11 (SA-58) stage1.md B23: version at HEAD
- file: `RB/contracts/stage1.md`
- anchor (replace):
```
All edits for one release go in one batch. (F7.66) |
```
- new text:
```
All edits for one release go in one batch. At HEAD the version is `s1-6` [22984c1]. Bumps are logged in `RB/amendments.md`. (F7.66) |
```
- check first: `grep -cF 'All edits for one release go in one batch. (F7.66) |' stage1.md` must be 1.
- source: `PC/v5/stage1/prompt.py`:15 (`PROMPT_VERSION: str = "s1-6"`); commit 22984c1.

### E-A12 (SA-32) stage1.md Doubts: drop the stale "builder must find it" line
- file: `RB/contracts/stage1.md`
- anchor (replace the whole line):
```
- The question lessons file (`lessons/question_style.md`) is not in `RB/`. The builder must find it (it exists in a worktree copy) and place it under `v5/stage1/` as a constant; otherwise P10 cannot be written. Not checked.
```
- new text:
```
- Resolved (ruling r5): the question lessons have one source path, `v5_architechture/rule_building/specs/question_style.md`. The built prompt holds a copy as a constant (P10). The S54 asset folder `PC/v5/stage1/assets/` was never made and is not used.
```
- source: ruling r5; summary SA-32.

### Group A done check
Run in `RB/contracts/`.
- must appear (`grep -cF` ≥ 1):
  - build.md: `check the env root (B11a)`, `| B11a |`, `env load: TAU_BENCH_DIR not set`, `or env missing (B11, B11a)`, `build: <reason>`, `[69e288d]`, `[83b25f9]`
  - envload.md: `Build B11a checks it first`
  - stage1.md: `[4aaba14]`, `[dadb8f8]`, `[22984c1]`, `ruling r5`, `at most 600 characters`, `Silence is not agreement.`, `Exactly one of \`test_expr\` and \`test_item\``, `A bare id always means this chunk.`
- must not appear (`grep -cF` = 0):
  - build.md: `| B1 | Order of work: install \`paid_gate\`, clear old files`
  - stage1.md: `lessons/question_style.md`, `The builder must find it`, `P10 reads the lessons from that file`
- row ids: for each of the three files, `diff <(git show HEAD:<path> | grep -o "B[0-9]\+[a-z]*" | sort -u) <(grep -o "B[0-9]\+[a-z]*" <path> | sort -u)` shows only `>` lines (build.md: `B11a`; the others: none).
- B1 order matches `PC/v5/build.py` `_execute` (:281-296) and `run_build` (:372).
- Commit: `git add RB/contracts/build.md RB/contracts/envload.md RB/contracts/stage1.md && git commit -m "Spec fix CB: group A (build, envload, stage1)"`.

## Group B: stage2.md, draft.md, draft_checks.md (one Sonnet)

Owned files: `RB/contracts/stage2.md`, `RB/contracts/draft.md`, `RB/contracts/draft_checks.md`. Touch nothing else.

### stage2.md part

All paths are relative to `v5_architechture/rule_building/rebuild/` (RB). Code paths are under `predicate_correctness/v5/` (PC/v5). Every anchor was checked with `grep -cF` on the file at HEAD of `v5-extract-p5`: each one gives 1.
Edits E-S2-8 to E-S2-10 replace one whole row line. The anchor is the row prefix. It starts the line and is unique (`grep -c '^- B16\. '` = 1, the same for B19 and B31).

### E-S2-1 (SA-34, SA-50/F7)
- file: RB/contracts/stage2.md
- anchor: `reason: str        # free text, first words are a fixed kind: "unbound name", "reaches broken <n>", "skip reads a question", "kept skip value is blocking", "unknown name"` (Interface code block, line 18)
- action: replace
- new text:
```
reason: str        # free text, first words are a fixed kind: "unbound name", "reaches broken <n>", "skip reads a question", "kept skip value is blocking", "unknown name", "reaches stub <n>", "reaches several questions"
```
- source: a3d7f59 (`stage2/__init__.py`: adds `reaches several questions` at :100 and the spread with `reaches stub <n>` at :112-120). `reaches stub <n>` is also set at :98 at HEAD. AR-C2-R2 names `reaches several questions`.

### E-S2-2 (SA-34)
- file: RB/contracts/stage2.md
- anchor: `(F5.33, F5.34, F7.13)` (end of row B33, line 100)
- action: insert after (new line after the B33 line)
- new text:
```
- B33a. A stub spreads. Once the other reasons are set, any atom whose closure reaches a Stage 2 stub (any reason) is itself a Stage 2 stub, reason `reaches stub <n>`. `<n>` is the first such name in sorted order. This repeats until no atom changes. An atom that already has a reason keeps it. An unknown name or an O-broken name is not stubbed again. Each atom gets one reason, the first that applies, in this order: `unknown name` (B37); `reaches broken <n>` (B33); `skip reads a question` (B18); `reaches stub <n>` for an atom that reaches a non_code item whose skip reads a question; `reaches several questions` (B19); `unbound name` (B35); `kept skip value is blocking` (B38); then the spread. The B41 fixpoint runs all of this again each round. (a3d7f59)
```
- source: a3d7f59 (`stage2/__init__.py`, `_analyze`, :85-120 at HEAD).

### E-S2-3 (SA-34)
- file: RB/contracts/stage2.md
- anchor: `` - B53. `load` reads `O.json` first, then the other files. A missing file, bad JSON, or a wrong top-level shape raises `CompiledFormatError`. `load` does not run `check`. (G6.14) `` (line 124)
- action: insert after
- new text:
```
- B53a. `load` also raises `CompiledFormatError` in three more cases. A JSON file that exists but cannot be read (for example, a folder with that name) gives the problem `cannot read <name>: <error>`. A `policy.txt` that cannot be read or is not UTF-8 gives `bad policy.txt: <error>`. A `policy.txt` that is not a plain file gives `missing file policy.txt`. `.problems` holds that one message. (a3d7f59)
```
- source: a3d7f59 (`stage2/__init__.py`, `load`, `rd` :319-330 and `policy.txt` read :337-344 at HEAD).

### E-S2-4 (SA-34)
- file: RB/contracts/stage2.md
- anchor: ``| `CompiledFormatError(Exception)` | `load` | missing file, bad JSON, wrong top shape. `.problems: list[str]` |`` (Errors table, line 246)
- action: replace (only this cell text; the last cell stays)
- new text:
```
| `CompiledFormatError(Exception)` | `load` | missing file, bad JSON, wrong top shape, a file that cannot be read, `policy.txt` not UTF-8 (B53, B53a). `.problems: list[str]` |
```
- source: a3d7f59.

### E-S2-5 (SA-34)
- file: RB/contracts/stage2.md
- anchor: `- B55. ` (line 126; B54a goes between B54 and B55)
- action: insert before
- new text:
```
- B54a. `check` also tests these (O9-2, O9-3; a3d7f59). (m) A rule's `sentences`, `folded` and `actions` are lists of text. A rule that fails (m) skips the (g) sentence test and the table-row tests (o). (n) A rule's `actions` equals `[action]`. (o) Each rule-table row has the same `rule_id`, `action` and `cited_sentences` as its rule. `cited_sentences` must equal the rule's `sentences`. (p) A row's `facts` is sorted. Its `polarity` and `blocking_values` keys equal its `facts`. (q) A row's `blocking_values` agree with its `polarity`: `[true]` for `negative`, `[false]` for `positive`. (r) A fact's `sources` has no repeats. (s) A non_code fact with a skip has `combine` `b OR a` when `skip_value` is true, and `NOT b AND a` when it is false (B17).
```
- source: a3d7f59 (`stage2/checker.py`, `run_check`); O9-2, O9-3 in `RB/session_c/final_notes_gaps.md`:69-70.

### E-S2-6 (SA-36)
- file: RB/contracts/stage2.md
- anchor: `` `detail` names the atom. Warn only. `` (row B29, line 94)
- action: replace
- new text:
```
`detail` = `atom <a> is used both plain and under NOT in rule <readable id>`. Warn only.
```
- source: amendments S2-1/S2-3 (`RB/amendments.md`:33, ar_rulings_g23 G2); code `PC/v5/stage2/__init__.py`:193-195.
- note: B29 already has the warning line (stage, chunk, part, kind, one line per (rule, atom)). D2 said it was missing. That is wrong at HEAD. This edit only adds the exact `detail` text from code.

### E-S2-7 (F1)
- file: RB/contracts/stage2.md
- anchor: `` or null when the action is record-free (no tool argument has `refers_to`; ar_rulings_part4 R2) `` (row B9, line 70)
- action: replace
- new text:
```
or null when the action is record-free (no tool argument has `refers_to`; `respond` counts; ar_rulings_part4 R2)
```
- source: ar_rulings_part4 R2 (`RB/session_c/ar_rulings_part4.md`:37). Code: `PC/v5/stage2/rules.py`:19-22.
- note: B10 already has the fold `(parent) OR (exc)` for a null subtype. B9 already limits null to record-free actions. Only "`respond` counts" was missing.

### E-S2-8 (SA-50)
- file: RB/contracts/stage2.md
- anchor: the whole line that starts with `- B16. A code item's part holds the item's` (line 79)
- action: replace (whole line)
- new text:
```
- B16. A code item's part holds the item's `expr`. A subtype with a `test.expr` holds that text. A subtype with a `test.item` holds the item's bare name as `expr`. Its source and `question` come from B15 and B19 like any other part. A `test.item` always names a `non_code` item (ontology B49), so that part gets the K id of that item. A subtype whose parent is another subtype adds part `p` (`expr` = parent subtype name, source by B15) and `combine = "p AND a"`. When `p` is the question part (B19), `combine = "a AND p"`, because a question part is the last atom (fact_eval B21). A subtype of a type has only `a`. All question-part rules in one place: B31a. (F5.18, F5.41, F4.151 context; A2-X51, S2-10, AR-C2-R2)
```
- source: AR-C2-R2 (`RB/session_c/ar_rulings_c2.md`:10), S2-10 (`RB/amendments.md`:35). Code: `PC/v5/stage2/facts.py` `build_fact` (subtype branch, `combine = "a AND p"` when `p` has source `question`). Same meaning. The garbled "(so `question` and the K id …)" clause is rewritten. The inline tags move into the source list.

### E-S2-9 (SA-50)
- file: RB/contracts/stage2.md
- anchor: the whole line that starts with `- B19. Each code or subtype part gets its source` (line 82)
- action: replace (whole line)
- new text:
```
- B19. Each code or subtype part gets its source and `question` from the closure of its own `expr` only (B15 reach: names in that `expr`, through code items, subtypes, parent subtypes and `test.item`). Part `a` of a subtype uses `test.expr` or `test.item`. Part `p` uses the parent subtype. A part that reaches exactly one non_code item gets that item's K id in `question`. A part that reaches none has a source other than `question` and `question: null`. A part that reaches two or more non_code items makes the whole fact a Stage 2 stub (`reaches several questions`). A fact where two parts each reach a non_code item is the same stub. Such a fact is compiled as B32 with `by: "stage2"` (B34, B39). So every part with source `question` has a K id. A fact has at most one question part. At run time such a part runs its own `expr`, with the non_code item's name read as its answer (fact_eval B19a). All question-part rules in one place: B31a. (F5.40, G5.15; AR-C2-R2, AR-C3-R6)
```
- source: AR-C2-R2 (`ar_rulings_c2.md`:10), AR-C3-R6 (`ar_rulings_c3.md`:9). Code: `PC/v5/stage2/facts.py` `part_questions`, `several_questions`, `_qid` (a3d7f59). Same meaning. Sentences split, tags moved into the source list.

### E-S2-10 (SA-50)
- file: RB/contracts/stage2.md
- anchor: the whole line that starts with `- B31. Each question entry stores` (line 96)
- action: replace (whole line)
- new text:
```
- B31. Each question entry stores `allow: {fact: bool}` = `not blocking_value` for every non-stub fact of that item. A fact of that item is a fact whose `item` is that item. The exception is a fact (base or twin) from an atom that a rule uses both ways (B29): it gets no entry. A code or subtype fact that reaches the item is not a fact of that item. It gets no `allow` entry, so an unclear answer blocks it (fact_eval B19a). A fact with unknown polarity gets no entry. A question item that no rule atom names gets no entry. All question-part rules in one place: B31a. (F5.39, G5.13, C6.6; AR-C3-R6)
```
- source: AR-C3-R6 (`ar_rulings_c3.md`:9). Code: `PC/v5/stage2/questions_file.py`:15-16 (`f["item"] == name`), `PC/v5/stage2/__init__.py`:239 (`no_allow`). Same meaning.

### E-S2-11 (SA-50)
- file: RB/contracts/stage2.md
- anchor: `it is the last atom of its combine [AR-C2-R2], and every question entry` (row B54, line 125)
- action: replace
- new text:
```
it is the last atom of its combine (B31a; AR-C2-R2), and every question entry
```
- source: AR-C2-R2. Code: `PC/v5/stage2/checker.py` (question part tests added in a3d7f59). Same meaning. Adds a pointer.

### E-S2-12 (SA-50, F7)
- file: RB/contracts/stage2.md
- anchor: `### Stubs` (line 98)
- action: insert before (new section between B31 and `### Stubs`)
- new text:
````
### Question parts

- B31a. Question parts are one merged rule set (base + R2 + R6 + R12). This row gives the final rules in one place. B15-B19, B31, B45 and B54(i) give the detail. A question part is a part with source `question`. It always has a K id in `question`. A fact has at most one question part. It is the last atom of the fact's `combine` (fact_eval B21). Stub causes include "part reaches several questions" (reason `reaches several questions`). A code part runs its own expression with q. It is not "read from the database". Here q is the one non_code item the part reaches. Its value inside the expression is q's answer (fact_eval B19a). Only facts whose `item` is q get an `allow` entry in q's question entry (B31). So an unclear answer always blocks a code or subtype fact. `key_args` in `questions.json` stay O item names. fact_eval maps them to arg paths before it asks (fact_eval B19b). (AR-C2-R2, AR-C3-R6, AR-C4-R12, a3d7f59)

| part kind | how it is evaluated | when it stubs |
|---|---|---|
| non_code item, part `a` (B17): source `question`, `expr: null`, `question` = its K id | The question is asked (fact_eval B16-B20). The item's own facts get an `allow` entry (B31). | O record broken (B32, `by: "stage1"`). Kept skip value is blocking (B38). |
| non_code item, skip part `b` (B17): source by B15, `question: null`, `if_nonexistent: false` | Runs first. `combine` is `b OR a` when `skip_value` is true, `NOT b AND a` when false. | The skip reaches a non_code item: the whole item stubs, `skip reads a question` (B18). |
| code item, part `a` that reaches one non_code item q: source `question`, `expr` = the item's `expr`, `question` = q's K id | Runs its own `expr` with q read as its answer (fact_eval B19a). No `allow` entry, so unclear blocks. | The part reaches two or more non_code items: `reaches several questions` (B19). |
| subtype, part `a` (`test.expr` or `test.item`) that reaches one q | Same as the code part. With `test.item`, `expr` is q's bare name. | The part reaches two or more non_code items: `reaches several questions`. |
| subtype, part `p` (parent subtype) that reaches one q | Same as the code part. `combine = "a AND p"`, so `p` runs last (B16). | `a` and `p` each reach a non_code item: `reaches several questions`. |
| code or subtype part that reaches no non_code item | Not a question part. Source by B15, `question: null`. Runs as code. | Not a question-part cause. |

Every row also stubs when its fact reaches a broken name (`reaches broken <n>`, B33) or another Stage 2 stub (`reaches stub <n>`, B33a).
````
- source: AR-C2-R2 (`ar_rulings_c2.md`:10), AR-C3-R6 (`ar_rulings_c3.md`:9), AR-C4-R12 (`ar_rulings_c4.md`:10), a3d7f59. Code at HEAD: `PC/v5/stage2/facts.py` (`part_questions`, `source_of`, `_src_expr`, `build_fact`), `PC/v5/stage2/questions_file.py`:15-16, `PC/v5/fact_eval.py`:526-534 (`_run_part` sends a `question` part with non-null `expr` to `_question_code_part`). Shared fact F7 wording (`RB/session_c/spec_audit/fixes_general.md` section 2) is copied word for word in the first sentences of B31a.

### stage2.md done check

Run in `RB/contracts/`.

Must appear (each `grep -cF` ≥ 1, unless a count is given):
- `### Question parts`
- `- B31a. Question parts are one merged rule set (base + R2 + R6 + R12).`
- `Stub causes include "part reaches several questions"`
- `A code part runs its own expression with q. It is not "read from the database".`
- `| part kind | how it is evaluated | when it stubs |`
- `reaches several questions` (count of lines ≥ 4: Interface, B19, B31a, B33a, table)
- `"reaches stub <n>", "reaches several questions"`
- `- B33a. A stub spreads.`
- `- B53a. `
- `cannot read <name>: <error>`
- `` `policy.txt` not UTF-8 (B53, B53a) ``
- `- B54a. `
- `(O9-2, O9-3; a3d7f59)`
- `` `respond` counts; ar_rulings_part4 R2 ``
- `atom <a> is used both plain and under NOT in rule <readable id>`
- `All question-part rules in one place: B31a.` (count 3: B16, B19, B31)
- `(B31a; AR-C2-R2)`

Must not appear (`grep -cF` = 0):
- `[AR-C2-R2]`
- `[AR-C3-R6]`
- `` `detail` names the atom ``
- `(so `question` and the K id`
- `missing file, bad JSON, wrong top shape. `

Id preservation (only additions, no line starting with `<`):
```
diff <(git show HEAD:v5_architechture/rule_building/rebuild/contracts/stage2.md | grep -o "B[0-9]\+[a-z]*" | sort -u) \
     <(grep -o "B[0-9]\+[a-z]*" v5_architechture/rule_building/rebuild/contracts/stage2.md | sort -u)
```
Expected output: exactly `> B31a`, `> B33a`, `> B53a`, `> B54a` (with diff hunk headers). Also `grep -c '^- B[0-9]' stage2.md` goes from 55 to 59.


### draft.md and draft_checks.md part

### E-B1 (SA-30, F1) draft_checks.md: new row B42a after B42
- file: `RB/contracts/draft_checks.md`
- anchor: the full row that starts `| B42 | [S20] Polarity comes from `formula.polarity(tree)``. Insert a new line right after that row.
- new text:
```
| B42a | A null subtype is skipped. `alive_conditions` lists each rule's condition. For an exception with a subtype it also lists `<subtype> AND (<condition>)`. For an exception with a null subtype it adds nothing more, so no `None AND (...)` text is ever built. The closure of such a rule starts from its condition atoms only. Only a record-free action may have a null subtype (draft B21). [ar_rulings_part4 R2] [e4d725e] | F4.108 |
```
- source: `ar_rulings_part4.md` R2 ("draft_checks: `alive_conditions` and the closure skip a null subtype"); code `PC/v5/draft_checks/__init__.py`:423-435 (`if r.exception_of and r.exception_subtype`) and :482-489 (`if r.get("exception_subtype")`); commit e4d725e (P4-B).

### E-B2 (SA-35) draft_checks.md B29: bare name resolved first
- file: `RB/contracts/draft_checks.md`
- anchor (replace):
```
a name not in O, or items of more than one action. |
```
- new text:
```
a name not in O, or items of more than one action. A bare argument name is resolved first by `draft.normalize_draft` (draft B43b) [AR-P4-R8]. Only a name that stays unresolved gets this stub. |
```
- source: `ar_rulings_part4.md` R8 (asks for the B29 note "bare name resolved first, B43b"); commit 34cbbc2.

### E-B3 (F6, r9) draft_checks.md B45: `events` names
- file: `RB/contracts/draft_checks.md`
- anchor (replace the whole row):
```
| B45 | No build check for the two held rows (argument element keys, `events` names) and no code half of P12-6. | F7.65 |
```
- new text:
```
| B45 | This module adds no build check for the two held rows (argument element keys, `events` names) and no code half of P12-6. `formula` checks one case. An `events()` tool name that is not an O action is a problem (`events_argument`), so the item becomes a stub. An `events()` name that is an O action but the wrong one is not caught. The list is then about the wrong tool. [r9, F6] | F7.65 |
```
- source: ruling r9 and shared fact F6 (`fixes_general.md`); code `PC/v5/formula/check.py`:326-334 (`events tool ... is not an action`).
- note: no issue id names this row. It is in an owned file and states F6, so it is in scope.

### E-B4 (SA-35) draft.md B29: bare name resolved first
- file: `RB/contracts/draft.md`
- anchor (replace):
```
`key_args_kind` (an entry is not a `call_arg` or `target_id` item of O);
```
- new text:
```
`key_args_kind` (an entry is not a `call_arg` or `target_id` item of O; a bare argument name is resolved first by B43b [AR-P4-R8]);
```
- source: `ar_rulings_part4.md` R8; commit 34cbbc2; code `PC/v5/draft.py`:561-592.

### E-B5 (SA-55) draft.md B1: six keys, grouping only
- file: `RB/contracts/draft.md`
- anchor: the full row that starts `| B1 | A draft has six top keys, in this order:`. Inside it, replace:
```
then `chunk_id` last when it is set |
```
- new text:
```
then `chunk_id` last when it is set. The report counts four part kinds (rules, new items, subtypes, helpers). New items sit in two keys, `code_items` and `question_items`. The count differs by grouping only, not by behavior. [C4.5, `RB/gaps_resolved.md`:91] |
```
- check first: `grep -cF 'then \`chunk_id\` last when it is set |' draft.md` must be 1.
- source: `RB/gaps_resolved.md`:91 ("C4.5 resolved: six keys; grouping only"); `RB/facts/sec_4.md`:210; code `PC/v5/draft.py`:17 (`TOP_KEYS`, six entries).
- SA-55 result: the rule exists. B1 already lists the six keys. Only the grouping note was missing.

### Group B done check (draft.md, draft_checks.md part)
Run in `RB/contracts/`.
- must appear: draft_checks.md `| B42a |`, `[e4d725e]`, `resolved first by \`draft.normalize_draft\` (draft B43b)`, `[r9, F6]`, `events_argument`; draft.md `resolved first by B43b [AR-P4-R8]`, `grouping only, not by behavior`.
- must not appear: draft_checks.md `| B45 | No build check for the two held rows`.
- row ids: draft_checks.md diff shows only `> B42a`; draft.md diff is empty (B43b is cited, already present).
- Also run the stage2.md done check above.
- Commit: `git add RB/contracts/stage2.md RB/contracts/draft.md RB/contracts/draft_checks.md && git commit -m "Spec fix CB: group B (stage2, draft, draft_checks)"`.

## Group C: ontology.md, stage0.md, tagger.md

Paths: `RB/contracts/ontology.md`, `RB/contracts/stage0.md`, `RB/contracts/tagger.md` (RB = `/home/azureuser/code_projects/.claude/worktrees/session-c-p5/v5_architechture/rule_building/rebuild`).
Code facts are from HEAD d9b21f6: `PC/v5/ontology/names.py`:7-10, 56-72; `PC/v5/ontology/__init__.py`:176-229 (`kind`, `value_type`), 565-606 (`_names_checks`).
Apply the B-row edits (E-ON-1 to E-ON-6) first, then the headings. All anchors were checked with `grep -cF` (or `grep -cxF` for whole lines): count 1 each.

### E-ON-1 (SA-51): B14 final text
- file: `RB/contracts/ontology.md`
- anchor: line 73, the whole line (exact text below):
```
B14. Reserved names are `args today db db_all shown shown_all events date hours_since len sum any all min max abs round exists item get self this`, every Python keyword, and `AND OR NOT`. A type, subtype or item with a reserved name → problem. So every formula FUNCTIONS name (formula B5) is reserved. [AR-C3-R8] (F3.23)
```
- action: replace
- new text:
```
B14. Reserved names are `args today db db_all shown shown_all events date hours_since len sum any all min max abs round exists item get self this`, every Python keyword, and `AND OR NOT`. This set is `names.RESERVED`. A type, subtype or item with a reserved name → problem. So every formula FUNCTIONS name (formula B5) is reserved, `hours_since` included. [AR-C3-R8, part 4 R1] (F3.23)
```
- source: AR-C3-R8 (`amendments.md`:59; commit 647e154); part 4 ruling R1 (`ar_rulings_part4.md`:21, `hours_since` built-in; commit fac7e42); code `names.py`:7-10 at d9b21f6 (same word set). Meaning unchanged: the word list is identical. Only the `hours_since` source is added.

### E-ON-2 (SA-51): B16 final text
- file: `RB/contracts/ontology.md`
- anchor: line 75, the whole line (exact text below):
```
B16. Tool names are unique among tools and lower case. A tool is not checked against the item namespace and is not usable in expressions. A tool `name` equal to another tool's `original` → problem. [A1-X26] Real names (`original`, else `name`) are unique among tools; a repeat → problem ("real name 'X' used by tools a and b"). [AR-C2-R1, O4-3 lead] Only the generic `respond` tool (`kind == "respond"` and `original` is None) is exempt from both checks. A tool named `respond` of any other kind, or with an `original`, is checked like any other tool. [AR-stage0-1, UQ-G1-1, AR-C2-R1] (F3.9, F3.7)
```
- action: replace
- new text:
```
B16. Tools are not in the item namespace and are not usable in expressions. Four name checks apply to tools. (1) Each tool `name` is lower case. (2) Each tool `name` is unique among tools. (3) Real names (`original`, else `name`) are unique among tools; a repeat → problem ("real name 'X' used by tools a and b"). (4) A tool `name` equal to another tool's `original` → problem. The generic `respond` tool (`kind == "respond"` and `original` is None) is exempt from checks 3 and 4 only. A tool named `respond` of any other kind, or with an `original`, gets all four checks. [A1-X26, AR-stage0-1, UQ-G1-1, AR-C2-R1, O4-3] (F3.9, F3.7)
```
- source: E6 in `ar_rulings_g1.md`:57 (AR-stage0-1, UQ-G1-1); AR-C2-R1 (`amendments.md`:52); O4-3 (`final_notes_gaps.md`:49, commit 51efed9); code `__init__.py`:579-606 at d9b21f6. Code check: lower case and repeat tests (:579-585) run on every tool, the generic `respond` included. `_generic` skips only the real-name test (:590-592) and the name = `original` test (:601). So "checks 3 and 4 only" states the old "both checks" exactly. Meaning unchanged. History notes merged into one tag list.

### E-ON-3 (SA-51): naming-rules table
- file: `RB/contracts/ontology.md`
- anchor: line 88, the whole line (exact text below):
```
B29. Field and arg `path`s are never changed by any naming function: they are the real keys. (F3.36)
```
- action: insert after (the new text starts with an empty line; the existing empty line before `**Types and fields**` stays)
- new text:
````

### Naming rules at a glance

Summary of B13–B29. The rows above are the rule; this table only collects them.

| function (`names.py`) | rule | example | rows |
|---|---|---|---|
| `is_name(s)` | matches `^[a-z][a-z0-9_]*$` and is not in `RESERVED` | `booking` passes; `Booking` and `sum` fail | B13, B14, B28 |
| `safe_name(s)` | every non-alphanumeric character → `_`; split camelCase (lower or digit before upper; upper run before upper + lower); lower case; `n_` in front when the result does not start with a letter; ASCII only | `getUserDetails` → `get_user_details`; `getURLNow` → `get_url_now`; `2fa` → `n_2fa` | B17, B18 |
| `singular(s)` | `ies` → `y`; `sses` → `ss`; `xes`, `ches`, `shes` drop `es`; ends `ss`, `us`, `is` unchanged; else drop one trailing `s` | `reservations` → `reservation`; `status` unchanged | B24 |
| `tool_names(real_names)` | every real name is taken first; then `safe_name`; a reserved word or `respond` gets `_tool`; a clash gets `_2`, then `_3`; the earlier tool in schema order keeps the plain name | domain tool `respond` → `respond_tool` | B19–B22 |
| `type_name(raw, taken, parent=None)` | `safe_name`, then `singular`; reserved or taken → `<parent>_<name>` when nested, `t_<name>` when top-level; still taken → `_2`, then `_3` | `reservations` → `reservation`; top-level `sums` → `t_sum` | B23, B25 |
| `item_name(prefix, path, taken)` | `<prefix>__<parts>`; each part through `safe_name`; `.` → `__`; `[]` dropped; taken → `_2`, then `_3` | `("reservation", "passengers[].first_name")` → `reservation__passengers__first_name` | B26, B27 |
| none | field and arg `path`s are never renamed | `dueDate` stays the arg path | B29 |
````
- source: rows B13–B29 of this file; code `names.py`:7-91 at d9b21f6. Examples `2fa` → `n_2fa` and `getURLNow` from stage0 B7. `sums` → `t_sum` computed from `type_name` code (`singular` gives `sum`, reserved, top-level). SA-51 asks for this table (`R4.md`:32). Ruling r8 allows a summary table beside the prose.

### E-ON-4 (SA-51): table of the 9 kinds
- file: `RB/contracts/ontology.md`
- anchor: line 132, the whole line (exact text below):
```
B61. `wording_warnings(o)` returns one `OProblem` (`field="second"`) per `non_code` item whose `second` equals `question` (case and spacing ignored) or is not shorter. These are warnings only; `validate` does not list them. [S11] (F3.1)
```
- action: insert after (the new text starts with an empty line; the existing empty line before `**Broken records**` stays)
- new text:
````

### The 9 kinds at a glance

`O.kind(name)` returns one of 9 kinds. All 9 share one namespace (B15). Tools are not a kind and are not in the namespace (B16). The rows below are the rule; this table only collects them.

| kind | made by | provenance | own keys | `value_type(name)` | layer-0 name | may be broken |
|---|---|---|---|---|---|---|
| `type` | stage0 | no key | Type keys (Files) | None (B60 does not list types; the code returns None) | stage0 `names.type_name` | no |
| `subtype` | Stage 1 | `layer0` or `added` (B50) | Subtype keys (Files) | `boolean` | not made by stage0 | yes (B62) |
| `db_field` | stage0 | `layer0` | `type`, `path` | the field's `value_type` | `{type}__{path}` | no (B64) |
| `call_arg` | stage0 | `layer0` | `tool`, `path` | the arg's `value_type` | `{tool}__{path}` | no (B64) |
| `target_id` | stage0 | `layer0` | `tool` | the `value_type` of the tool's `target_arg` | `{tool}__target` | no (B64) |
| `log_event` | stage0 | `layer0` | `tool`, `arg`, `ok` | `boolean` | `{tool}__ok_call` or `{tool}__{arg}_ok_call` | no (B64) |
| `code` | Stage 1 | `added` | `expr`, `value_type`, `broken`, `broken_reason` | its own `value_type` | none | yes (B62) |
| `non_code` | Stage 1 | `added` | `question`, `second`, `quote_from`, `key_args`, `skip`, `skip_value`, `on_unclear`, `broken`, `broken_reason` | `boolean` | none | yes (B62) |
| `helper` | Stage 1 | `added` | `params`, `docstring`, `python` | None | none | no (B64) |
````
- source: `O.kind` docstring (Interface line 27; code `__init__.py`:176-183); B15, B50, B52, B60, B62, B64; Item table and layer-0 name line (Files, line 178); stage0 B5 (stage0 makes no subtype, `code`, `non_code` or `helper`). `type` → None from code `__init__.py`:197-229 at d9b21f6. SA-51 asks for this table (`R4.md`:32 says "9 kinds (B64)"; B64 covers the 7 item kinds; `O.kind` adds `type` and `subtype`, so 9). Ruling r8 allows a summary table beside the prose.

### E-ON-5 (SA-51 follow-up, lead request): B44 drops the O_format deviation note
- file: `RB/contracts/ontology.md`
- anchor: line 112, the whole line (exact text below):
```
B44. A write tool has `effect` in `create`, `update`; cancel and delete count as `update`. `target_type` is a type. Exception [S9]: the unknown-effect form, where `effect`, `target_type`, `target_arg`, `target_source` are all null, is valid; partly null is a problem. This is a deliberate deviation from `specs/O_format.md` :59/:182 (amendment A1). [S9] (F3.61)
```
- action: replace
- new text:
```
B44. A write tool has `effect` in `create`, `update`; cancel and delete count as `update`. `target_type` is a type. Exception: the unknown-effect form, where `effect`, `target_type`, `target_arg`, `target_source` are all null, is valid. Partly null is a problem. `specs/O_format.md` allows the same form (its "Unknown-effect form" paragraph and validation rule 3). [S9, A1; edits_FMT OF-3, OF-7] (F3.61)
```
- source: seam S9 and amendment A1 (`amendments.md`:6); edits `RB/session_c/spec_audit/edits_FMT.md` OF-3 (:58-68) and OF-7 (:121-134), edits file commit 66e4308, applied to `RR/specs/O_format.md` in commit 317604d (ancestor of HEAD; `O_format.md`:66 has the paragraph). The rule is unchanged. Only the "deviation" sentence goes, because the format doc now agrees. The duplicate `[S9]` tags merge into one list.

### E-ON-6 (SA-51 follow-up, lead request): B54 drops the O_format deviation note
- file: `RB/contracts/ontology.md`
- anchor: line 125, the whole line (exact text below):
```
B54. `non_code` items: `question` and `second` non-empty, `quote_from` in `user agent either`, `key_args` has at most 2 distinct names, each a `call_arg` or `target_id` item, all of one action, `on_unclear` in `block allow` (a missing one reads as `block`). `skip` set → `skip_value` is a bool. `skip` null with `skip_value` a bool is valid and means "cleared skip" (the value stays on the item); there is no `cleared_skip_value` key. `skip` null and `skip_value` null is valid. `skip` set with `skip_value` null → problem. [S10] This deviates from `specs/O_format.md` (amendment A2). (F3.1, F4.151)
```
- action: replace
- new text:
```
B54. `non_code` items: `question` and `second` non-empty, `quote_from` in `user agent either`, `key_args` has at most 2 distinct names, each a `call_arg` or `target_id` item, all of one action, `on_unclear` in `block allow` (a missing one reads as `block`). `skip` set → `skip_value` is a bool. `skip` null with `skip_value` a bool is valid and means "cleared skip" (the value stays on the item); there is no `cleared_skip_value` key. `skip` null and `skip_value` null is valid. `skip` set with `skip_value` null → problem. `specs/O_format.md` states the same skip rule (its `non_code` keys and validation rule 5). [S10, A2; edits_FMT OF-6, OF-8] (F3.1, F4.151)
```
- source: seam S10 and amendment A2 (`amendments.md`:7); edits `edits_FMT.md` OF-6 (:97-119) and OF-8 (:136-146), commit 66e4308, applied in 317604d (`O_format.md`:128 has the cleared-skip text). The rule is unchanged. Only the "deviates" sentence goes.

### Headings (SA-51, SA-52): ruling r8

Rules for the implementer:
- "replace label": swap the whole label line for the heading line. No other change.
- "insert before": put an empty line, the heading line, and an empty line before the anchor. In Edit terms: old = anchor prefix, new = `\n### <heading>\n\n` + anchor prefix.
- Anchors marked "line" are whole lines (`grep -cxF` = 1). Anchors marked "prefix" are the start of a B row (`grep -cF` = 1).

#### ontology.md (SA-51)

| edit id | anchor (exact, unique) | action | heading text | rows under it |
|---|---|---|---|---|
| H-ON-1 | line 55: `**Shape and load/save**` | replace label | `### Shape and load` | B1–B6 |
| H-ON-2 | prefix line 63: ``B7. `save` writes keys`` | insert before | `### Save` | B7–B9 |
| H-ON-3 | prefix line 66: ``B10. `validate` returns`` | insert before | `### Validate results` | B10–B12 |
| H-ON-4 | line 70: `**Names**` | replace label | `### Name checks` | B13–B16 |
| H-ON-5 | prefix line 76: ``B17. `safe_name(s)`:`` | insert before | `### Making names` | B17–B29 (then E-ON-3 table) |
| H-ON-6 | line 90: `**Types and fields**` | replace label | `### Types and fields` | B30–B35 |
| H-ON-7 | line 99: `**Tools**` | replace label | `### Tool kinds and real names` | B36–B39 |
| H-ON-8 | prefix line 105: ``B67. `unknown_effect_tools()` returns`` | insert before | `### O methods and the naming seam` | B67–B69 |
| H-ON-9 | prefix line 108: ``B40. `tool(name)` matches`` | insert before | `### Tool lookup, args and effects` | B40–B47 |
| H-ON-10 | line 117: `**Subtypes, items, references**` | replace label | `### Subtypes and items` | B48–B55 |
| H-ON-11 | prefix line 127: ``B56. `derived_from` of a `code` item`` | insert before | `### Content check seam` | B56–B57 |
| H-ON-12 | prefix line 129: `B58. A reference cycle` | insert before | `### References and lookups` | B58–B61 (then E-ON-4 table) |
| H-ON-13 | line 134: `**Broken records**` | replace label | `### Broken records` | B62–B65 |
| H-ON-14 | prefix line 140: `B70. [A1-X23]` | insert before | `### Problem codes` | B70 |
| H-ON-15 | prefix line 141: ``B66. `broken` is false`` | insert before | `### Broken records: defaults on save` | B66 |

Line numbers are before any edit. Rows keep their place and ids. No row moves.

#### stage0.md (SA-52)

| edit id | anchor (exact whole line, unique) | action | new text |
|---|---|---|---|
| H-S0-1 | line 24: `Order and purity` | replace label | `### Order and purity` |
| H-S0-2 | line 32: ``Names (all naming rules are in `ontology.names`; stage0 has no `safe_name` or `singular` of its own, and calls `names.safe_name`, `names.singular`, `names.type_name`, `names.item_name`, and `names.tool_names` once with the whole list) [S15]`` | replace label | see block H-S0-2 below |
| H-S0-3 | line 42: `Types and fields` | replace label | `### Types and fields` |
| H-S0-4 | line 51: `Tools and args` | replace label | `### Tools and args` |
| H-S0-5 | line 60: ``Tag to effect (`tag` is `tags.tags[<real name>]`; a missing entry counts as no tag)`` | replace label | see block H-S0-5 below |
| H-S0-6 | line 70: ``Layer-0 items (all: `provenance` `layer0`, `sentences` `[]`, `derived_from` `[]`)`` | replace label | see block H-S0-6 below |
| H-S0-7 | line 80: ``Log (lines appended after `tags.log`)`` | replace label | see block H-S0-7 below |

H-S0-2 new text:
```
### Names

All naming rules are in `ontology.names`. stage0 has no `safe_name` or `singular` of its own. It calls `names.safe_name`, `names.singular`, `names.type_name`, `names.item_name`, and `names.tool_names` once with the whole list. [S15]
```
H-S0-5 new text:
```
### Tag to effect

`tag` is `tags.tags[<real name>]`. A missing entry counts as no tag.
```
H-S0-6 new text:
```
### Layer-0 items

Every layer-0 item has `provenance` `layer0`, `sentences` `[]` and `derived_from` `[]`.
```
H-S0-7 new text:
```
### Log

These lines are appended after `tags.log`.
```
Source for all H-S0 edits: ruling r8 (`fixes_general.md`:189). The long labels are split into a heading and one plain line. The words and tags are the same; only sentence breaks change.

#### tagger.md (SA-52)

| edit id | anchor (exact whole line, unique) | action | new text |
|---|---|---|---|
| H-TG-1 | line 45: `Source choice` | replace label | `### Source choice` |
| H-TG-2 | line 53: `Table path` | replace label | `### Table path` |
| H-TG-3 | line 60: `Prompt` | replace label | `### Prompt` |
| H-TG-4 | line 66: ``Answer parse (`parse_answer`)`` | replace label | ``### Answer parse (`parse_answer`)`` |
| H-TG-5 | line 79: `Backend errors` | replace label | `### Backend errors` |
| H-TG-6 | line 83: `Log and counts` | replace label | `### Log and counts` |

`Prompt` occurs often as a substring. Match the whole line only (`grep -cxF 'Prompt' tagger.md` = 1). Source for all H-TG edits: ruling r8.

### Done check strings

Run in `RB/contracts/`.

Must appear (count shown):
- `grep -c '^### ' ontology.md` = 17 (15 H-ON + 2 table headings)
- `grep -c '^### ' stage0.md` = 7
- `grep -c '^### ' tagger.md` = 6
- `grep -cF '### Naming rules at a glance' ontology.md` = 1
- `grep -cF '### The 9 kinds at a glance' ontology.md` = 1
- `grep -cF 'exempt from checks 3 and 4 only' ontology.md` = 1
- `grep -cF '[A1-X26, AR-stage0-1, UQ-G1-1, AR-C2-R1, O4-3] (F3.9, F3.7)' ontology.md` = 1
- `grep -cF '[AR-C3-R8, part 4 R1] (F3.23)' ontology.md` = 1
- `grep -cF 'This set is `names.RESERVED`.' ontology.md` = 1
- `grep -cF '[S9, A1; edits_FMT OF-3, OF-7] (F3.61)' ontology.md` = 1
- `grep -cF '[S10, A2; edits_FMT OF-6, OF-8] (F3.1, F4.151)' ontology.md` = 1

Must not appear (count 0):
- `grep -cF '**Names**' ontology.md`, same for `**Tools**`, `**Shape and load/save**`, `**Types and fields**`, `**Subtypes, items, references**`, `**Broken records**`
- `grep -cF 'exempt from both checks' ontology.md`
- `grep -cF 'O4-3 lead]' ontology.md`
- `grep -cF 'deliberate deviation' ontology.md`
- `grep -cF 'This deviates from' ontology.md`
- `grep -cxF 'Order and purity' stage0.md`, `grep -c '^Names (all naming' stage0.md`, `grep -c '^Tag to effect (' stage0.md`, `grep -c '^Layer-0 items (all' stage0.md`, `grep -c '^Log (lines' stage0.md`
- `grep -cxF 'Source choice' tagger.md`, `grep -cxF 'Prompt' tagger.md`, `grep -cxF 'Backend errors' tagger.md`

Id check: `grep -o "B[0-9]\+[a-z]*" <file> | sort -u` before vs after.
- ontology.md: before 70 ids. After: the same 70 ids. The new tables cite only ids that exist already. So the diff is empty (additions only, here none).
- stage0.md, tagger.md: no id changes (diff empty).
- Also check every row line still starts with its id: `grep -c '^B[0-9]\+\. ' ontology.md` = 70 before and after; `grep -c '^- B[0-9]\+\. ' stage0.md` = 48; `grep -c '^- B[0-9]\+\. ' tagger.md` = 30.


- Commit (group C): `git add RB/contracts/ontology.md RB/contracts/stage0.md RB/contracts/tagger.md && git commit -m "Spec fix CB: group C (ontology, stage0, tagger)"`.

## Amendment rows

For LOG. Copy into `RB/amendments.md`. Format: id | file | row | one-line change | source.

| id | file | row | change | source |
|---|---|---|---|---|
| CB-1 | contracts/build.md | B1 | env root check runs after `paid_gate.install`, before old files are cleared | 69e288d |
| CB-2 | contracts/build.md | B11a (new) | `TAU_BENCH_DIR` unset and no `--env-root` → exit 2 before clear; nothing written | 69e288d |
| CB-3 | contracts/build.md | exit table row 2, reason table, errors table | env missing listed under exit 2 | 69e288d |
| CB-4 | contracts/build.md | stdout line | on exit 2 each reason is also printed to stderr as `build: <reason>` | 83b25f9 (P4-R2) |
| CB-5 | contracts/envload.md | B4 | in the build, the unset variable is caught by build B11a first | 69e288d |
| CB-6 | contracts/stage1.md | P2, P3 | O5 prompt lines: skip and `skip_value`, subtype test, parent ids, Stage 2 rewrite | 4aaba14 (FX-S1) |
| CB-7 | contracts/stage1.md | P10, Doubts | one source path for the lessons (`RR/specs/question_style.md`), copied as a constant; example ≤ 600 chars; Silence token | ruling r5, 4aaba14, dadb8f8 |
| CB-8 | contracts/stage1.md | B23 | `PROMPT_VERSION` at HEAD is `s1-6`; bumps are logged in amendments | 22984c1 |
| CB-9 | contracts/draft_checks.md | B42a (new) | `alive_conditions` and the closure skip a null subtype | ar_rulings_part4 R2, e4d725e (P4-B) |
| CB-10 | contracts/draft.md, draft_checks.md | B29 | a bare `key_args` name is resolved first by draft B43b | AR-P4-R8, 34cbbc2 |
| CB-11 | contracts/draft_checks.md | B45 | an `events()` name that is not an O action is caught by `formula`; a wrong O action is not | ruling r9, F6, `PC/v5/formula/check.py`:326-334 |
| S2-SA34a | contracts/stage2.md | Interface `Stub.reason` | adds the fixed kinds `reaches stub <n>` and `reaches several questions` | a3d7f59, AR-C2-R2 |
| S2-SA34b | contracts/stage2.md | B33a (new) | a stub spreads to every atom that reaches it (`reaches stub <n>`); each atom gets one reason, in a fixed order | a3d7f59 |
| S2-SA34c | contracts/stage2.md | B53a (new), errors table `CompiledFormatError` | `load` also fails on an unreadable file and on a `policy.txt` that cannot be read or is not UTF-8 | a3d7f59 |
| S2-SA34d | contracts/stage2.md | B54a (new) | `check` tests (m)-(s): rule list fields, `actions == [action]`, table row matches rule, polarity agrees with blocking value, `sources` without repeats, skip combine matches `skip_value` | a3d7f59 (O9-2, O9-3) |
| S2-SA36 | contracts/stage2.md | B29 | the `both_polarity` warning `detail` gets its exact text | S2-1/S2-3, `PC/v5/stage2/__init__.py`:194 |
| S2-F1 | contracts/stage2.md | B9 | `respond` counts as a record-free action | ar_rulings_part4 R2 |

No rows for group C. Its edits keep the meaning. The B44/B54 "deviation" notes go because FMT rows `A1-closed`, `A2-closed` (`edits_FMT.md`:289-290) already cover the change.

Also for LOG (SA-58, part of SA-23): the prompt bumps to log. s1-3 4aaba14 (FX-S1, O5 lines). s1-4 53cdbbf (P4-D). s1-5 bb07690 (P4-D2, R7). s1-6 22984c1 (part 6, R9). Draft B43b [AR-P4-R8] (34cbbc2) also has no amendments row yet.

## No source

None. Every edit cites a ruling, a user decision or a commit.

## Not known

- SA-55: settled. The six-keys rule is draft B1. Only the grouping note (C4.5) was missing. E-B5 adds it.
- SA-36: B29 at HEAD already has the both_polarity warning line. D2 likely read an older copy. E-S2-6 only adds the exact `detail` text. Which commit added the line: not checked.
- stage2: whether `closure_of` follows a non_code item's `skip` names when it counts reached questions. Not checked. B31a does not depend on it.
- stage2: `respond` counts as record-free only when it is in `o.tools` (`stage2/rules.py`:21). Not checked that every O builder adds it.
- stage2: B54a letters (m)-(s) are new. Not checked whether tests quote B54 letters beyond (l).
- ontology: no ruling id found for `item get self this` in `RESERVED`. They are in code (`names.py`:9) and old B14. Kept as they are.
- ontology E-ON-4: the 9-kinds table states `value_type(<type name>)` is None. This is code at HEAD, not a contract row. Drop the cell to "not listed" if no new facts are wanted in tables.
