# Spec audit brief (2026-12-19)

Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`. RB = `v5_architechture/rule_building/rebuild/`. RR = `v5_architechture/rule_building/`. PC = `predicate_correctness/`.

READ-ONLY audit. Do not edit any spec, contract, code or ruling. Write only your own findings file `RB/session_c/spec_audit/<your id>.md`, then commit only that file (`git add <file> && git commit -m "Spec audit <id>"`). Never run `git add -A`.

## The specs (what must reflect decisions)
- S-report: `RR/report/report_full.tex` + `RR/report/full/sec_*.tex` (the spec, user-facing; PDF `RR/report/report_full.pdf`).
- S-sheet: `RR/report/design_sheet.md` (same facts as a list with status tags).
- S-formats: `RR/specs/O_format.md`, `RR/specs/draft_format.md` (if present).
- S-contracts: `RB/contracts/*.md` (per-module behavior, agent docs; changes after freeze must be logged in `RB/amendments.md`).
- S-prompt: Stage 1 prompt text and its doc `RB/contracts/stage1.md` / `PC/v5/stage1/prompt.py` (prompt edits are decisions too).

## Decision task (audit ids D*)
For each decision in your slice: find where it should show in the specs. Grade:
- `ok`: reflected where it should be (cite file:line).
- `partial`: some specs updated, others not (say which miss).
- `missing`: no spec reflects it.
- `conflict`: a spec says the opposite.
- `n/a`: a process decision with no spec home (say why in 5 words).
Most decisions land in contracts. Ask also: does the user-facing S-report (and S-sheet) still tell the truth after it? A report line that the decision made false is `conflict`.
Use grep first. Read only the lines you need.

## Readability task (audit ids R*)
For your sections: is it plain, short sentences, one idea each (see `~/.claude/CLAUDE.md` writing style)? Are there real diagrams/tables where a reader needs them? Missing diagram = say what it should show. Check the rendered PDF pages (`pdftoppm -r 60 -f N -l M RR/report/report_full.pdf /home/azureuser/.claude/jobs/4ffd2df6/tmp/<id>_p` then Read the PNGs) for layout faults. Rate each section 1-5 and give the top 3-5 concrete fixes. Also flag facts that are stale against the decisions you know of.

## Findings file format
```
# <id>: <slice>
Totals: ok N, partial N, missing N, conflict N, n/a N   (or ratings for R*)
| decision | source | grade | where it is / should be | note |
...
## Top issues (max 5)
```
Under 90k tokens. Final report to the coordinator at most 60 words: totals and commit sha.
