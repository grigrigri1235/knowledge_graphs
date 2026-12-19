# Edits ENV (concretizer, 2026-12-19)

Package ENV. Issues SA-21, SA-22, SA-53 (legend only), SA-57. Source of the fix direction: `fixes_general.md` section 3 ENV, rulings r1, r8, U1.
Paths: RB = `v5_architechture/rule_building/rebuild/`, PC = `predicate_correctness/`. Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`.
U1 (git hook): no hook, per the lead's pick, pending the user. This file plans the script only.

One group. One Sonnet. Owned files only: `RB/session_c/brief_fix.md`, `PC/scripts/contract_drift.sh` (new), `RB/contracts.md`, `RB/interfaces_digest.md`, `RB/contracts/README.md` (new).

## Checks done for this file

- The script below was test-run from `/tmp` against this worktree. `131fc7b..HEAD` gives 78 `MISSING`, 0 `DECLARED`, exit 1. Base `HEAD` prints nothing, exit 0. No base and no `drift_base.txt`: exit 2. Bad base: exit 2.
- The range has 40 merge commits. A merge shows no files in `git diff-tree` without `-m`, so it would be a false `MISSING`. The script skips merges (`--no-merges`).
- `git show 3d0a670:<path>` works for both old files. `contracts.md` was last changed at 3d0a670. `interfaces_digest.md` was last changed at 36a5f84 and is the same at 3d0a670.
- `assert_tgr_safe` also appears in `RB/amendments.md`:49. That is a history row ("assert_tgr_safe dropped"). It is correct and LOG owns the file. So the done check greps only the two stubs, not `RB/*.md`. This narrows the check in `fixes_general.md`.
- `RB/amendments.md`:3 says "Only the lead edits this file." The new builder rule (E2) has builders add rows. LOG must change that line. See "For LOG".
- Pointers to the old files stay valid with a stub: `PC/v5/__init__.py`:1, `RB/seam_decisions.md`:3, `RB/session_c/ar_rulings_c4.md`:17. None needs an edit.

## Group 1 (one Sonnet, about 15k tokens)

### E1. `RB/session_c/brief_fix.md`, Builder part, line 27 (SA-57)

Old:
```
- Edit only the code files of your row. Never edit anything under `predicate_correctness/tests/`.
```
New:
```
- Edit only the code files of your row, plus its contract file and its `RB/amendments.md` row (next rule). Never edit anything under `predicate_correctness/tests/`.
- A behavior change carries its contract edit (`RB/contracts/<module>.md`) and its `RB/amendments.md` row in the same commit. The text comes from the ruling or plan row. No ruling: stop and ask the lead. A commit that only brings code to the contract says `No-contract: <reason>` in its message.
```
Source: `fixes_general.md` ENV fix direction; SA-57.

### E2. `RB/session_c/brief_fix.md`, Builder part, line 29-30 (SA-57)

Old:
```
- Done: your test file passes. Run `predicate_correctness/scripts/new_failures.sh`. Done when it shows no new failure outside your row's files. Never debug a failure on `tests/v5/known_failures.txt` or in another row's file.
- Commit only your code files: `Session C fix FX-xx: <one line>`.
```
New:
```
- Done: your test file passes. Run `predicate_correctness/scripts/new_failures.sh`. Done when it shows no new failure outside your row's files. Never debug a failure on `tests/v5/known_failures.txt` or in another row's file.
- Commit only your code files, contract file and amendments row: `Session C fix FX-xx: <one line>`.
- Before the report, run `predicate_correctness/scripts/contract_drift.sh`. It lists code commits with no contract edit. A `MISSING` line for your own commit goes in your report. Ignore lines for other commits.
```
Source: `fixes_general.md` ENV fix direction ("Before the report, run ..."); SA-57.
Note: until the lead writes `drift_base.txt` (step 6), the script with no argument exits 2. That is expected.

### E3. New file `PC/scripts/contract_drift.sh` (SA-57)

Write exactly this. Then `chmod +x predicate_correctness/scripts/contract_drift.sh`.
```bash
#!/usr/bin/env bash
# Usage: predicate_correctness/scripts/contract_drift.sh [base]
# Checks each commit in base..HEAD that changes predicate_correctness/v5/.
# Silent if it also changes RB/contracts/ or RB/amendments.md.
# DECLARED <sha> <subject>: no contract change, message has "No-contract:".
# MISSING <sha> <subject>: no contract change, no declaration.
# Exit 1 if any MISSING. Exit 2 if the base is missing or bad.
# Default base: the sha in RB/session_c/spec_audit/drift_base.txt.
# Merges are skipped. Tests live in predicate_correctness/tests/, so they are out.
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2
RB=v5_architechture/rule_building/rebuild
base="${1:-$(head -n 1 "$RB/session_c/spec_audit/drift_base.txt" 2>/dev/null)}"
[ -n "$base" ] || { echo "no base: pass one or write $RB/session_c/spec_audit/drift_base.txt" >&2; exit 2; }
git rev-parse -q --verify "$base^{commit}" >/dev/null || { echo "bad base: $base" >&2; exit 2; }
miss=0
for sha in $(git rev-list --reverse --no-merges --full-history "$base..HEAD" -- predicate_correctness/v5/); do
  subj=$(git log -1 --format=%s "$sha")
  if git diff-tree --no-commit-id --name-only -r "$sha" -- "$RB/contracts/" "$RB/amendments.md" | grep -q .; then
    continue
  elif git log -1 --format=%B "$sha" | grep -q 'No-contract:'; then
    echo "DECLARED ${sha:0:7} $subj"
  else
    echo "MISSING ${sha:0:7} $subj"; miss=1
  fi
done
exit "$miss"
```
Source: `fixes_general.md` ENV fix direction; U1 pick (no hook).
Design note: a commit that changes a contract path is silent even with `No-contract:`. `DECLARED` shows only where the excuse is used.

### E4. Replace all of `RB/contracts.md` with this stub (SA-21, ruling r1)

```markdown
# contracts.md: superseded

Do not read this file for current rules. It is a stub.
The old joined text (v1, frozen 2026-12-19) is in git: `git show 3d0a670:v5_architechture/rule_building/rebuild/contracts.md`.
Current truth: `contracts/<module>.md` plus `amendments.md`. How to read them: `contracts/README.md`.
Interfaces: the "Interface" section of each module file.
```

### E5. Replace all of `RB/interfaces_digest.md` with this stub (SA-22, ruling r1)

```markdown
# interfaces_digest.md: superseded

Do not read this file for current interfaces. It is a stub. It was generated once and lagged behind the contracts.
The old text is in git: `git show 3d0a670:v5_architechture/rule_building/rebuild/interfaces_digest.md`.
Current interfaces: the "Interface" section of each `contracts/<module>.md`.
Current truth: `contracts/<module>.md` plus `amendments.md`. How to read them: `contracts/README.md`.
```
Ruling r1: not regenerated, it would lag again.

### E6. New file `RB/contracts/README.md` (SA-53 legend only, ruling r8)

Write exactly this.
```markdown
# contracts/: how to read these files

## Truth rule
1. Current truth for a module is its file here plus its rows in `../amendments.md`.
2. A ruling (`../session_c/ar_rulings_*.md`, `../seam_decisions.md`) or an amendments row newer than the file wins. Tell the lead, so the file gets fixed.
3. `../contracts.md` and `../interfaces_digest.md` are superseded stubs. Interfaces are the "Interface" section of each module file.

## Tags
A tag in square brackets names where a clause came from. Look it up only when you need the reason.

| tag | meaning | where to look |
|---|---|---|
| `[A1-Xn]`, `[A2-Xn]`, `[B-Xn]` | council fix row n of slice A1, A2 or B | `../council/fixes_A1.md`, `fixes_A2.md`, `fixes_B.md` |
| `[Ln]` | council lead ruling n. It beats the rows it names. | `../council/fixes.md` |
| `[1e:n]` | user batch 1e, item n (answer A) | `../user_batch/answers_1e.md` |
| `[Sn]` | seam decision n | `../seam_decisions.md` |
| `[Gn-An]`, `[AR-Gn-...]`, `[AR-<module>-n]` | build-group rulings (groups G1-G3) | `../session_c/ar_rulings_g1.md`, `ar_rulings_g23.md` |
| `[D-Gn-m]` | dispute m of build group Gn | `../disputes.md`, `../p2/g<n>/disputes.md` |
| `[AR-Cn-Rm]` | Session C ruling Rm | `../session_c/ar_rulings_c<n>.md` |
| `[SC-On-m]` | Session C lead ruling | `../session_c/log.md` |
| `[P4-x]` | part 4 fix item | `../session_c/ar_rulings_part4.md` |
| `[ref X]` | text taken from source X (a spec sheet section, or the v4 formats) | the named source |

## History
Old wording and why it changed live in `../amendments.md` and in git.
A note inside a row such as "was X" or "superseded" is history. Skip it. The rest of the row is current.
```
Sources: tag meanings checked in `council/fixes.md`:3-11, `contracts/guard.md`:6, `session_c/ar_rulings_c2.md`:5, `ar_rulings_c3.md`:12, `ar_rulings_g23.md`:13-30, `amendments.md`:13-14, 36, `disputes.md`:15, `seam_decisions.md`:9. Truth rule: `fixes_general.md` section 1 item 2, ruling r1.

### Done check, group 1
- `wc -l RB/contracts.md RB/interfaces_digest.md`: each under 10.
- `grep -n "assert_tgr_safe" RB/contracts.md RB/interfaces_digest.md`: empty.
- `grep -c "superseded" RB/contracts.md RB/interfaces_digest.md`: at least 1 each. `grep -c "3d0a670"` on both: 1 each.
- `grep -n "No-contract: <reason>" RB/session_c/brief_fix.md`: 1 hit. `grep -n "contract_drift.sh" RB/session_c/brief_fix.md`: 1 hit. `grep -n "Commit only your code files:" RB/session_c/brief_fix.md`: empty.
- `test -x predicate_correctness/scripts/contract_drift.sh`.
- `bash predicate_correctness/scripts/contract_drift.sh 131fc7b; echo $?`: about 78 `MISSING` lines (more if new code commits land without contract edits), exit 1.
- `bash predicate_correctness/scripts/contract_drift.sh HEAD; echo $?`: no output, exit 0.
- `grep -c "^| \`\[" RB/contracts/README.md`: 10.
- Commit by name only: `git add v5_architechture/rule_building/rebuild/session_c/brief_fix.md predicate_correctness/scripts/contract_drift.sh v5_architechture/rule_building/rebuild/contracts.md v5_architechture/rule_building/rebuild/interfaces_digest.md v5_architechture/rule_building/rebuild/contracts/README.md && git commit -m "Spec fix ENV: drift script, builder rule, trap stubs, contracts README"`. The message has no `No-contract:` because the commit touches no `PC/v5/` file.

## For LOG

Digest pointer choice: both stubs point to the "Interface" section of each `contracts/<module>.md`. No new digest. The input-list mention in `RB/seam_decisions.md`:3 is history. Leave it.

Edit LOG must make in `RB/amendments.md` (else E1 contradicts it):
- Line 3, old: `Only the lead edits this file. Every change to contracts after freeze goes here with its reason. Pre-freeze format deviations are logged here too.`
- New: `Every change to contracts after freeze goes here with its reason and source. A builder adds the row for its own behavior change in the same commit as the code (session_c/brief_fix.md). Pre-freeze format deviations are logged here too.`
- Source: SA-57; `fixes_general.md` ENV fix direction.

## Amendment rows

| id | file | row | change | source |
|---|---|---|---|---|
| ENV-1 | `RB/contracts.md`, `RB/interfaces_digest.md` | whole file | replaced by a superseded stub. Old text at 3d0a670. Truth is `contracts/<module>.md` plus this file. | ruling r1; SA-21, SA-22 |
| ENV-2 | `RB/contracts/README.md` | new | truth rule and tag legend in one place | ruling r8; SA-53 |
| ENV-3 | process | n/a | a behavior commit carries its contract edit and amendments row. `PC/scripts/contract_drift.sh` lists commits that do not. No git hook (U1, pending the user). | SA-57 |

## No source list
None.
