# Concretizer brief (Opus, 2026-12-19)

Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`. RB = `v5_architechture/rule_building/rebuild/`, RR = `v5_architechture/rule_building/`, PC = `predicate_correctness/`.

1. Read `RB/session_c/spec_audit/fixes_general.md` sections 1, 2, 5, 6 and your package in section 3. Read the issue rows it cites in `summary.md`, and the D*/R* findings only where needed.
2. Check each fix against the truth source named there (code at HEAD, ruling, user decision). Open code only for the lines you need.
3. Write `RB/session_c/spec_audit/edits_<PKG>.md`. Do not edit any spec yourself.
   - Split into file groups. Each group is one Sonnet implementer's job (under ~70k tokens). Owned files only.
   - Per edit: file, anchor (exact old text or line range + heading), new text written out in full (plain short sentences, `~/.claude/CLAUDE.md` style), issue ids. For a new table/diagram: give the full LaTeX (TikZ/tabular) or md, not a description.
   - Per group: done check (grep strings that must / must not appear; for tex: compiles).
   - Any amendment rows a contract edit needs: list them in a section "for LOG" (LOG owns `RB/amendments.md`).
4. Commit only that file (`git add <file> && git commit -m "Spec fix: edits <PKG>"`). Never `git add -A`.
5. Budget (retro_part9.md, 2026-12-19). One concretizer per file group, not per package: the lead names your group. Check against code or git only where the fix says to, at most 25 such calls. Write the edits file as you go, one append per group, so a stop loses nothing. Stop at 80k and report what is left.
Under 100k tokens. Final report at most 50 words: groups count, edits count, anything you could not settle, commit sha.
