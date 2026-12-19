# Edits FMT (formats), 2026-12-19

Package FMT owns two files: `RR/specs/O_format.md` (OF) and `RR/specs/draft_format.md` (DF). RR = `v5_architechture/rule_building/`. Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`.
Issues: SA-01 (format part), SA-20, SA-37, SA-38. Shared fact F1 (section 2 of `fixes_general.md`).
One group. One Sonnet. Both files are small (254 and 328 lines).

Rules for the implementer:
- Apply each edit with an exact-text replace. The anchors are quoted from HEAD `d9b21f6`.
- Do not touch any fenced ```json block. `PC/tests/v5/test_draft_f.py` reads the tagged JSON blocks of DF.
- Do not edit any other file. Commit both files by name: `git add v5_architechture/rule_building/specs/O_format.md v5_architechture/rule_building/specs/draft_format.md && git commit -m "Spec fix FMT: formats follow contracts (SA-01, 20, 37, 38)"`. If `.git/index.lock` exists, wait 10 s and retry.

Truth checked against code at HEAD:
- All-null effect: `PC/v5/ontology/__init__.py` (`unknown_effect_tools`, line 236), contract `ontology.md` B44-B46, B67; seam S9; amendment A1.
- Cleared skip: `PC/v5/ontology/__init__.py`:824-828 and `PC/v5/draft.py`:472-477; `ontology.md` B54, `draft.md` B29 [A2-X8], `draft.md` B55; seam S10; amendment A2.
- `subtype_test` edge: `PC/v5/ontology/__init__.py`:191; `ontology.md` B59 [AR-ontology-4].
- Real names and respond exemption: `PC/v5/ontology/__init__.py`:587-606; `ontology.md` B16 [AR-C2-R1], B20, B22 [AR-ontology-2].
- Null subtype: `PC/v5/draft.py`:250-253, 404-406 (commit e4d725e); `PC/v5/stage2/rules.py`:66-68; `draft.md` B21; `stage2.md` B9, B10; `ar_rulings_part4.md` R2, R7a.
- Bare key_args: `PC/v5/draft.py`:561-592 (commit 34cbbc2); `draft.md` B43b [AR-P4-R8], B35.
- `D.exception_rewrite` does not exist in v5. The fold lives in `PC/v5/stage2/rules.py`:66-68 (stage2 B10).

---

## Group G1: O_format.md and draft_format.md (one Sonnet)

### OF-1. Edge kinds in the API list (SA-37)
File: `RR/specs/O_format.md`, line 12, code block under the title.
Old:
```
o.edges()                   # [(edge kind, from, to)]
```
New:
```
o.edges()                   # [(edge kind, from, to)]; kind: subtype_of, derived_from, subtype_test
```
Source: `ontology.md` B59 [AR-ontology-4]; code `ontology/__init__.py`:191.

### OF-2. Write-tool table rows (SA-20)
File: `RR/specs/O_format.md`, section "## Tool", lines 59-62.
Old (line 59):
```
| `effect` | `create` / `update` | write tools only. Cancel and delete count as `update`. |
```
New:
```
| `effect` | `create` / `update` or null | write tools only. Cancel and delete count as `update`. Null only in the unknown-effect form (below). |
```
Old (line 60):
```
| `target_type` | type name | write tools only: the type of the row written |
```
New:
```
| `target_type` | type name or null | write tools only: the type of the row written. Null only in the unknown-effect form. |
```
Lines 61-62 stay as they are.
Source: seam S9; amendment A1; `ontology.md` B44, B46.

### OF-3. New paragraph: unknown-effect form (SA-20)
File: `RR/specs/O_format.md`, section "## Tool". Insert after line 65 (`Read tools and \`respond\` have no \`effect\`, \`target_*\` keys (save leaves them out).`), before line 66.
New text:
```
Unknown-effect form: a write tool may have `effect`, `target_type`, `target_arg` and `target_source` all null.
This is valid. Stage 0 writes it when the effect tag fails its checks (stage0 B33). Such a tool gets no `target_id` item.
Partly null is a problem: the four are null together, or they follow the create and update rules.
`o.unknown_effect_tools()` lists the real names of these tools, in `tools` order.
`save` keeps the four keys, as nulls. (ontology B44, B46, B67; seam S9; amendment A1)
```
Source: seam S9; amendment A1; `ontology.md` B44, B46, B67, line 159; `stage0.md` B33.

### OF-4. Clash rule for tool names (SA-37)
File: `RR/specs/O_format.md`, section "### Safe names", line 78.
Old:
```
are then made singular as before. A clash gets `_2`, `_3`; a reserved word gets `_tool` (tools) or a prefix (types).
```
New:
```
are then made singular as before. Every real tool name is reserved before any safe name is given out.
So a safe name never equals the real name of another tool (ontology B20).
A clash after that gets `_2`, `_3`. The tool earlier in schema order keeps the plain name (ontology B22).
A reserved word gets `_tool` (tools) or a prefix (types).
```
Source: `ontology.md` B20, B22 [AR-ontology-2].

### OF-5. Subtype test row names the edge (SA-37)
File: `RR/specs/O_format.md`, section "## Subtype", line 89.
Old:
```
| `test` | `{"expr": code}` or `{"item": name}` | exactly one. `item` names a `non_code` item. |
```
New:
```
| `test` | `{"expr": code}` or `{"item": name}` | exactly one. `item` names a `non_code` item. That link is the edge `subtype_test` (subtype to item). |
```
Source: `ontology.md` B59.

### OF-6. key_args are item names; skip_value may stay (SA-38, SA-20)
File: `RR/specs/O_format.md`, section "## Item", lines 113-115.
Old (exact substring of lines 113-115):
```
`key_args`
(default []): 0-2 names of `call_arg` / `target_id` items, all of one action: the arguments the question names. They
do not need to be in `derived_from` (P6 put them there; F1b decides if it keeps doing so). `skip` (code expression or null): when it is true, the question is not asked and the item takes `skip_value` (bool; required when `skip` is set, null otherwise). `on_unclear`: `block` (default when missing) or `allow`. The question window is not stored: it comes from the general window rule.
```
New:
```
`key_args`
(default []): 0-2 item names of `call_arg` / `target_id` items, all of one action: the arguments the question names.
They are item names (`renew_loan__new_due_date`), not arg paths (`new_due_date`).
A bare arg path from the Stage 1 model is mapped to its item name before O sees it (draft B43b). O does no such fix-up.
They do not need to be in `derived_from`.
`skip` (code expression or null): when it is true, the question is not asked and the item takes `skip_value`.
`skip_value` is a bool or null. It is required when `skip` is set.
`skip` null with a bool `skip_value` is valid. It means "cleared skip": the kept value stays on the item. There is no `cleared_skip_value` key.
`skip` null with `skip_value` null is valid too. (ontology B54; seam S10; amendment A2)
`on_unclear`: `block` (default when missing) or `allow`. The question window is not stored: it comes from the general window rule.
```
Note: the old parenthesis "(P6 put them there; F1b decides if it keeps doing so)" is dropped. It is a history note in a row this pass rewrites (ruling r8). `apply_draft` does not put key args in `derived_from` (DF line 96).
Source: `ontology.md` B54 [S10]; amendment A2; `draft.md` B43b [AR-P4-R8]; code `draft.py`:561-592, `ontology/__init__.py`:824-828.

### OF-7. Validation rule 3: unknown effect, real names, respond exemption (SA-20, SA-37)
File: `RR/specs/O_format.md`, section "## Validation rules (`validate`)", line 182.
Old (whole line):
```
3. Tools: `kind` in {read, write, respond} and `writes` true exactly for `write`; at most one `respond`, with args exactly `[text: string]`; tool names lower case. Arg paths valid and unique; `refers_to` is a type; `owner` needs `refers_to`; at most one owner. Read tool: no `effect`/`target_*`. Write tool: `effect` in {create, update}; `target_type` is a type. Update: `target_arg` is an arg that `refers_to` the `target_type`; `target_source` set. Create: `target_arg` and `target_source` null.
```
New:
```
3. Tools: `kind` in {read, write, respond} and `writes` true exactly for `write`; at most one `respond`, with args exactly `[text: string]`; tool names lower case. Arg paths valid and unique; `refers_to` is a type; `owner` needs `refers_to`; at most one owner. Read tool: no `effect`/`target_*`. Write tool: `effect` in {create, update}; `target_type` is a type. Update: `target_arg` is an arg that `refers_to` the `target_type`; `target_source` set. Create: `target_arg` and `target_source` null.
   - Unknown effect: a write tool with `effect`, `target_type`, `target_arg`, `target_source` all null is valid. Partly null is a problem. (ontology B44-B46; amendment A1)
   - Real names: the real name is `original`, else `name`. Real names are unique among tools. A repeat is a problem ("real name 'X' used by tools a and b"). A tool `name` equal to another tool's `original` is a problem. (ontology B16)
   - The generic `respond` tool (kind `respond`, `original` null) is exempt from both real-name checks. A tool named `respond` of another kind, or with an `original`, is checked like any other tool. (ontology B16)
```
Source: `ontology.md` B16 [AR-C2-R1], B44-B46 [S9]; code `ontology/__init__.py`:587-606.

### OF-8. Validation rule 5: skip_value (SA-20)
File: `RR/specs/O_format.md`, line 184 (rule 5). Exact substring inside the line.
Old:
```
`skip` passes and its names are in `derived_from`; `skip_value` bool iff `skip` set.
```
New:
```
`skip` passes and its names are in `derived_from`; `skip` set needs a bool `skip_value`; `skip` null allows a bool `skip_value` (cleared skip) or null.
```
Source: `ontology.md` B54 [S10]; amendment A2.

### OF-9. Validation rule 6: edge names (SA-37)
File: `RR/specs/O_format.md`, line 185.
Old:
```
6. No cycles over `subtype_of`, `derived_from` and subtype-test references.
```
New:
```
6. No cycles over the three edge kinds: `subtype_of`, `derived_from` and `subtype_test` (subtype-test references).
```
Source: `ontology.md` B58, B59.

### DF-1. exception_subtype row (SA-01, F1)
File: `RR/specs/draft_format.md`, section "## Rule", line 40.
Old:
```
| `exception_subtype` | text or null | The subtype the exception is for. Set if and only if `exception_of` is set. |
```
New:
```
| `exception_subtype` | text or null | The subtype the exception is for. Null when `exception_of` is null. Set when `exception_of` is set, with one case: it may be null when the action is record-free (no argument has `refers_to`; `respond` counts). See the table under "Exception link". |
```
Source: F1; `draft.md` B21; `ar_rulings_part4.md` R2, R7a; code `draft.py`:404-406.

### DF-2. Exception rewrite, both forms (SA-01, F1)
File: `RR/specs/draft_format.md`, section "### Exception link", lines 53-54.
Old:
```
An exception rule is not a rule of its own. The compiler rewrites the parent:
`parent_cond` -> `(parent_cond) OR (exception_subtype AND (exception_cond))` (`D.exception_rewrite`). The exception rule is then dropped. A rule with no link stays a plain rule. That is the safe side: the guard blocks.
```
New:
```
An exception rule is not a rule of its own. Stage 2 rewrites the parent (contract stage2 B10):
- With a subtype: `parent_cond` -> `(parent_cond) OR (exception_subtype AND (exception_cond))`.
- With a null subtype (record-free action only): `parent_cond` -> `(parent_cond) OR (exception_cond)`.

The exception rule is then dropped. A rule with no link stays a plain rule. That is the safe side: the guard blocks.

| `exception_of` | `exception_subtype` | action | result |
|---|---|---|---|
| null | null | any | plain rule, valid |
| null | set | any | `exception_pair` |
| set | set | any | valid exception; the checks below still run |
| set | null | record-free (no arg has `refers_to`; `respond` counts) | valid exception; fold `(parent_cond) OR (exception_cond)` |
| set | null | names a record, or not a tool of O | `exception_pair` |

`D.record_free(o, action)` is the public test for the "record-free" column (draft B21).
```
Source: F1; `draft.md` B21; `stage2.md` B9, B10; code `draft.py`:250-253, 401-406, `stage2/rules.py`:66-68. `D.exception_rewrite` is not in v5 code (grep empty), so the name is dropped.

### DF-3. Exception check list: subtype line (SA-01, F1)
File: `RR/specs/draft_format.md`, line 60.
Old:
```
- The subtype exists in O or in this draft.
```
New:
```
- The subtype exists in O or in this draft. Or it is null, and the action is record-free (table above).
```
Source: `draft.md` B21; `stage2.md` B9.

### DF-4. QuestionItem key_args row (SA-38)
File: `RR/specs/draft_format.md`, section "## QuestionItem (non-code)", line 87.
Old:
```
| `key_args` | list, 0-2 | `call_arg` or `target_id` item names of one action. The question names only these (user decision). A real field of the O item (`key_args`), not part of `derived_from`. A question with key_args is tied to that action. A question shared by several actions uses `key_args: []`. |
```
New:
```
| `key_args` | list, 0-2 | `call_arg` or `target_id` item names of one action (`renew_loan__new_due_date`, not `new_due_date`). The question names only these (user decision). A real field of the O item (`key_args`), not part of `derived_from`. A question with key_args is tied to that action. A question shared by several actions uses `key_args: []`. A bare arg path is fixed up before the check: see validation rule 5. |
```
Source: `draft.md` B43b [AR-P4-R8].

### DF-5. QuestionItem skip_value row (SA-20 done check)
File: `RR/specs/draft_format.md`, line 89.
Old:
```
| `skip_value` | bool or null | The item's value when skipped. Null if and only if `skip` is null. |
```
New:
```
| `skip_value` | bool or null | The item's value when skipped. Required (a bool) when `skip` is set. With `skip` null it may be a bool: a "cleared skip", the kept value stays on the item. Or it is null. |
```
Source: `draft.md` B29 [A2-X8], B55 [S10]; amendment A2; code `draft.py`:472-477.

### DF-6. Validation rule 5: key_args and skip_value (SA-38, SA-20)
File: `RR/specs/draft_format.md`, section "## Validation rules (`validate_draft`)", lines 125 and 127.
Old (line 125):
```
   - `key_args` has at most 2 entries, no repeats, and each is a `call_arg`/`target_id` item of one tool.
```
New:
```
   - `key_args` has at most 2 entries, no repeats, and each is a `call_arg`/`target_id` item of one tool.
   - Before this check, `normalize_draft` fixes a bare arg path in `key_args` (draft B43b). Take the actions of the draft's rules whose condition names the question. If exactly one `call_arg` item of those actions has that path, the entry becomes that item's name. The warning is `key_arg_resolved` (`<path> -> <item>`). Any other count leaves the entry, and this check gives `key_args_kind`.
```
Old (line 127):
```
   - `skip_value` is set if and only if `skip` is set.
```
New:
```
   - `skip` set needs a bool `skip_value`. `skip` null allows a bool `skip_value` (cleared skip) or null. Anything else is `skip_pair`.
```
Source: `draft.md` B29, B35, B43b; code `draft.py`:472-477, 561-592.

### Done check (G1)
Run from the worktree root.
- Must appear:
  - `grep -n "subtype_test" v5_architechture/rule_building/specs/O_format.md` → at least 3 hits (OF-1, OF-5, OF-9).
  - `grep -n "Unknown-effect form" v5_architechture/rule_building/specs/O_format.md` → 1 hit.
  - `grep -n "cleared skip" v5_architechture/rule_building/specs/O_format.md` → at least 2 hits.
  - `grep -n "real name" v5_architechture/rule_building/specs/O_format.md` → hits in "Safe names" and rule 3.
  - `grep -n "B43b" v5_architechture/rule_building/specs/O_format.md v5_architechture/rule_building/specs/draft_format.md` → hits in both files.
  - `grep -n "(parent_cond) OR (exception_cond)" v5_architechture/rule_building/specs/draft_format.md` → 2 hits (rewrite list, table).
  - `grep -n "exception_pair" v5_architechture/rule_building/specs/draft_format.md` → 2 hits (table rows).
- Must not appear:
  - `grep -n "Set if and only if" v5_architechture/rule_building/specs/draft_format.md` → empty.
  - `grep -n "if and only if \`skip\`" v5_architechture/rule_building/specs/draft_format.md` → empty.
  - `grep -n "Null if and only if" v5_architechture/rule_building/specs/draft_format.md` → empty.
  - `grep -n "required when \`skip\` is set, null otherwise" v5_architechture/rule_building/specs/O_format.md` → empty. (Line 96 "null otherwise" for `broken_reason` stays.)
  - `grep -n "skip_value\` bool iff" v5_architechture/rule_building/specs/O_format.md` → empty.
  - `grep -n "exception_rewrite" v5_architechture/rule_building/specs/draft_format.md` → empty.
  - `grep -n "F1b decides" v5_architechture/rule_building/specs/O_format.md` → empty.
- The table in DF-2 matches `draft.md` B21: null subtype with a parent is valid only for a record-free action.
- The JSON blocks of DF are unchanged: `git diff -U0 v5_architechture/rule_building/specs/draft_format.md | grep '^[-+]' | grep -c '"exception_of"'` → 0. Then `cd predicate_correctness && python -m pytest -q tests/v5/test_draft_f.py` passes.

---

## Seen, not edited (no issue cites them; for the lead)
- OF lines 3-4 and DF lines 5-7 name old code paths (`predicate_correctness/tracker/extract/...`, `tests/test_extract_*.py`). The v5 code is `PC/v5/ontology/`, `PC/v5/draft.py`. No SA issue covers this. Not fixed here.
- OF lines 7-20 (API block) use `from tracker.extract import ...`. Same cause.
- CB owns `contracts/ontology.md`. Its B44 and B54 say "This is a deliberate deviation from `specs/O_format.md` (amendment A1 / A2)". After this package that deviation is gone. CB or LOG may want to reword those two sentences. Not my file.

## Amendment rows
Copy into `RB/amendments.md` (package LOG). No contract row changes in this package. These rows close the open lead follow-up on A1 and A2.

| id | file | row | one-line change | source |
|---|---|---|---|---|
| A1-closed | `RR/specs/O_format.md` | Tool table, new "Unknown-effect form" paragraph, validation rule 3 | Format doc now allows the all-null effect form; partly null stays a problem. Deviation A1 is closed. | seam S9; ontology B44-B46; Spec fix FMT commit |
| A2-closed | `RR/specs/O_format.md`, `RR/specs/draft_format.md` | OF Item `non_code` keys + rule 5; DF `skip_value` row + rule 5 | Format docs now allow a bool `skip_value` with null `skip` (cleared skip). Deviation A2 is closed. | seam S10; ontology B54; draft B29, B55; Spec fix FMT commit |
| FMT-1 | `RR/specs/draft_format.md` | `exception_subtype` row, "Exception link" | Null subtype allowed for a record-free action; fold `(parent) OR (exc)`. Spec now matches draft B21, stage2 B9/B10. | ar_rulings_part4 R2, R7a; commit e4d725e |
| FMT-2 | `RR/specs/O_format.md`, `RR/specs/draft_format.md` | key_args text, DF validation rule 5 | key_args are item names; bare arg path fixed up first (B43b). | draft B43b [AR-P4-R8]; commit 34cbbc2 |
