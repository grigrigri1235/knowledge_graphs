# Retro part 9: part 8 concretizers over budget, `git commit -a` race, index line on every row

## Numbers
Brief: `RB/session_c/spec_audit/brief_concretize.md` ("Under 100k tokens"). Transcripts: `~/.claude/projects/-home-azureuser-code-projects--claude-worktrees-session-c-p5/4ffd2df6*/subagents/`, matched by "Your package: <PKG>". "Last ctx" is the context at the last call (input + cache + output so far).

| Pkg | Transcript | Calls | Last ctx | Output tokens total | Edits file |
|---|---|---|---|---|---|
| R1 | agent-ab0205ba... | 48 | 104k | 39k | 26 KB |
| CB | agent-a5bf82ea... | 48 | 118k | 33k | 52 KB |
| R3 | agent-a0e85e26... | 73 | 151k | 58k | 35 KB |
| LOG | agent-a97af374... | 43 | 148k | 40k | 34 KB |
| R2 | agent-abec01f3... | 60 | 176k | 67k | 47 KB |

Not over: ENV 61k, CR 53k, FMT 80k. SHEET (agent-a5c8c9d3...) 120k.

## 1. Over-budget concretizers

**The suspected cause is mostly wrong.** R2 owns `sec_3.tex` (17 KB), `sec_4.tex` (36 KB), `sec_5.tex` (6 KB). That is about 15k tokens for all three. Reading the owned files was not the cost. The cost was checking each fix against code, and writing a long edits file.

**R2 (176k): where the tokens went (call numbers).**
- **Calls 1-8 (to 59k):** brief, `fixes_general.md`, owned files. Calls 3 and 4 read the same 16 KB twice in parallel. Fixed cost, about 5k wasted.
- **Calls 9-36 (59k to 126k, +67k):** 28 calls checking fixes against `PC/v5/*` code, `contracts/*.md`, `git show` of commits. Examples: calls 12-17 `stage1` and `prompt.py`, 19 `draft_checks.md`, 25-26 `stage2.md` and `fact_eval.md`, 27-28 `git show` of 77c128e, `evaluate.py`. This is the truth-source check the brief asks for, step 2. It has no limit.
- **Call 33-37 (107k to 138k, +31k):** call 33 greps the three sec files for stale text (output 4.8k). The step to call 37 is 11.7k of output tokens: planning the edits in its head before writing.
- **Call 41 (Write, 47 KB, about 19k output):** the edits file. It holds full TikZ for 3 figures and a 150-line checks table (G2.13 alone is lines 440-594).
- **Calls 42-59 (163k to 176k, +13k):** it test-compiled its own TikZ in `/tmp/r2fig`. 6 PNG reads (calls 47, 48, 50, 52, 54) at about 1k each, plus rewrites.

**LOG (148k).** LOG owns `amendments.md` and logs. Its inputs are other concretizers' outputs.
- **Calls 1-8 (to 57k):** `fixes_general.md` (call 3, 16 KB), then the "for LOG" rows of `edits_FMT/CB/CR/ENV.md` (calls 5-7, 37 KB of output).
- **Calls 9-23 (57k to 98k, +41k):** `git show` of about 20 commits to date each row (calls 9-11, 22), `ar_rulings_part4.md` (13), grep of D2-D7 (14, 11 KB), D5 (15).
- **Calls 24-39 (98k to 130k, +32k):** code checks in `PC/v5` and tests for the rows (24-30, 36-39).
- **Call 40 (Write, 35 KB, 16k output):** the edits file. Calls 41-43 close out.
- LOG has no big file. It has about 70 rows to verify, each against git and code.

**Other four, numbers only.**
- R1: 48 calls, 104k. Just over. Output 39k.
- CB: 48 calls, 118k. Edits file 52 KB. Package spans 6 contract files (`build.md`, `envload.md`, `draft_checks.md`, `stage1.md`, `stage2.md`, `draft.md`, `ontology.md`).
- R3: 73 calls (most), 151k, output 58k. Package spans `sec_6`, `sec_7`, 3 figs.
- The three biggest edits files (CB 52 KB, R2 47 KB, LOG 34 KB, R3 35 KB) are also the three biggest context totals. Under-budget CR wrote 74 KB but used 53k, in 16 calls: it checked little against code.

**Root cause.**
- The brief asks for two jobs in one agent: verify each fix against code, and write the final text for every edit. Verification cost scales with the number of fixes. Writing cost scales with the number of figures and tables.
- "Under 100k" is a wish. The brief has no stop rule, no cap on how much to verify, and no cap on edits-file size.
- The brief itself says "Split into file groups" for the implementers. The concretizer was never split the same way.
- Big files per package: weak. Fix count and full-text figures per package: strong. The data fits this on LOG (no big files, 148k) and CR (74 KB written, 53k used).

**Fix candidates (best first).**
1. **Split the concretizer by group, not by package.** One concretizer per file group in `fixes_general.md` section 3 (R2 into sec_3, sec_4, sec_5; R3 into sec_6, sec_7; CB into 2-3 contract sets; LOG into amendments and logs). R2's sec_4 alone holds about 60% of its edits. Each agent verifies only its fixes. This cuts both the check cost and the write cost. Cost: shared facts need one line in each brief; cross-file edits (F6 spans sec_4 and sec_7) need an owner. Files: `fixes_general.md` section 3 gets a "Concretizer groups" line per package.
2. **Add a size rule to `brief_concretize.md`.** "Stop at 80k. Write the edits file in pieces (one `cat >>` per group) as you go, so a stop loses nothing. Verify against code only when the fix text says 'check'. Cap 25 code or git calls." This is cheap and works with 1. Weaker alone: this is the kind of line an agent skips when it is deep in work. "Write as you go" still helps, because the 19k-token Write at call 41 was held in the head from call 37.
3. **Move the figure test-compile out.** The concretizer gives the TikZ. A Sonnet implementer compiles it (the brief already has "compiles" in the done check). This removes R2 calls 42-59 (+13k). Small but free. File: `brief_concretize.md` step 3.
4. **Pre-verify once.** LOG-type rows need dates and commit ids. One script lists commit date and subject for every sha cited in the `edits_*.md` rows (`git log --format='%h %ad %s'`). Removes LOG calls 9-11 and 22 (about 20k). Only helps LOG.

## 2. (a) `git commit -a` while a Sonnet fixer edited the same worktree

**What happened.** The lead ran `git commit -a` for the handoff. A Sonnet fixer was editing `RR/report/full/sec_6.tex`, `sec_8.tex`, `sec_9.tex` in the same worktree. Commit c5b113e ("Session C part 9 handoff: P1 status") took the handoff file and the fixer's unfinished edits (sec_6, sec_8, sec_9). The message is wrong for them. A revert of the handoff would also undo the fixer's work.

**Root cause.** `-a` stages every tracked change in the worktree. The worktree is shared, so "my changes" and "all changes" differ.

**Fix candidates (best first).**
1. **Rule for the lead: always `git add <file> && git commit <file>`** (or `git commit -m ... -- <paths>`), never `-a` or `-A` in a shared worktree. Put it in the lead's handoff header and in `~/.claude/CLAUDE.md`. This retro brief already uses it.
2. **Hook.** A PreToolUse hook blocks `git commit -a`, `git commit -am`, `git add -A`, `git add .` while a background agent is running. Hard stop. There is a `git-guardrails-claude-code` skill for this. Cost: one config file.
3. **One worktree per fixer.** Fixers run in their own worktree and the lead merges. No race at all. Cost: merge work per fixer. Use it for long fixers only.

## 3. (b) Index line appended to every history line (fixed in 63313e5)

**Cause (found, cheap).** The agent for commit df5391a ("user decisions M1 defer, M2 a") was told to add a known-limit pointer to `wiki/index.md`. It ran, in one shell command:
`sed -i 's/(2026-12-19)\.$/(2026-12-19); known limits section: ... M2 a./' index.md`
The pattern has no line filter. Every History line that ends in `(2026-12-19).` matched. That was 5 of the 6 History lines (rebuild-session-a, p2-g3, p2-g1, p2-g2, agent-environment-fixes). The session-c line was meant. The agent also did not check the diff: `git add -A` came right after, and the commit went in. Transcript: `4ffd2df6*/subagents/agent-a571696e090986cd0.jsonl`.

**Fix candidates (best first).**
1. **Anchor the edit to the one line.** Brief says: "edit only the line that starts with `- [rebuild-session-c]`". Use an Edit call with the full old line, not `sed s///`. An Edit with an exact old string fails when it is not unique.
2. **Brief rule: after any multi-line-capable command (`sed -i`, loops), run `git diff --stat <file>` and state the lines changed.** The expected count goes in the brief ("1 line"). A 5-line diff would show up.
3. **Commit by path, not `-A`.** Here the same `git add -A` also hid the damage from review. See section 2.

## Summary
- Concretizers: big files were not the cost. Per package, about 60% of tokens went to code and git checks and to writing a long edits file. Split per file group (candidate 1), and add the size rule with write-as-you-go (candidate 2).
- `-a`: lead commits by path only. A hook is the hard fix.
- Index line: unanchored `sed`. Use Edit with the full old line and check the diff count.
- Not checked: whether R1, CB, R3 follow the R2 pattern in detail (numbers only). The 60% split for R2 is from ctx growth per call range, not from exact token counts.
