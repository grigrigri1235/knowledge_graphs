# Implementer brief (Sonnet, 2026-12-19)

Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`. RB = `v5_architechture/rule_building/rebuild/`, RR = `v5_architechture/rule_building/`, PC = `predicate_correctness/`.

1. Read `RB/session_c/spec_audit/edits_<PKG>.md`. Do only your group's edits. Touch only that group's files. Other agents edit other files at the same time.
2. Apply each edit as written. If an anchor is not found or an edit is plainly wrong against the file, skip it and list it. Do not invent new content.
3. Run the group's done check. For `.tex` files: do not compile the full report (a later step does). Check only that braces and environments balance in your edits.
4. Commit only your files: `git add <files> && git commit -m "Spec fix: <PKG> <group>"`. Never `git add -A`. If the commit fails because the index is busy, wait 5 s and retry.
5. Code: never change code under `PC/v5/` unless your group says so (ENV only adds a script under `PC/scripts/`).
6. Prefer Edit with the full exact old line over `sed -i` (an unanchored sed hit 5 lines once, retro_part9.md). After any `sed -i` or loop, run `git diff --stat <file>` and check the line count is what you expect.
Under 80k tokens. Final report at most 40 words: edits done / skipped (with ids), done check result, commit sha.
