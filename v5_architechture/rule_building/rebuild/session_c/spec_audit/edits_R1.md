# Edits R1: report front + results (2026-12-19)

Package R1 of `fixes_general.md` section 3. Concretizer: Opus. Implementers: 2 Sonnets, one per group.
Paths: RR = `v5_architechture/rule_building/`, RB = `RR/rebuild/`, PC = `predicate_correctness/`. Report dir = `RR/report/`.
Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`.

All new text below was test-compiled together (pdflatex, two passes, 0 errors, 0 overfull boxes) on a copy of the report. Pages were checked by eye.
So copy each block exactly. Do not reword.

## Rules for the implementer
1. Edit only the files of your group. Use exact string replace. Each `old` block appears once in its file.
2. Test compile: `cd RR/report && mkdir -p /tmp/specfix_r1_<group> && pdflatex -interaction=nonstopmode -halt-on-error -output-directory=/tmp/specfix_r1_<group> report_full.tex` (run twice). Do not write `report_full.pdf` in the repo.
   - Group A alone compiles. Group B adds `\input{full/terms}`, so B must create `full/terms.tex` before compiling.
3. Commit only your files by name: `git add <files> && git commit -m "Spec fix R1: <group line>"`. Never `git add -A`. If `.git/index.lock` exists, wait 10 s and retry.

## Sources used
- Run facts: `RB/session_c/final_report.tex` lines 23-31 (summary, acceptance), 70-74 (tests), 89-133 (runs, fix), 137-150 (limits), 152-158 (open items).
- Code sha `69e288d`: the last commit under `PC/v5` and `PC/tests/v5` (`git log -- predicate_correctness/v5 predicate_correctness/tests/v5`). `final_report.tex` (b606fb8) was written after it, so its 4782 count is at this code.
- Check kinds at HEAD: `PC/tests/v5/` unit files; `test_e2e_a.py` (library, E2E-001..017), `test_e2e_bc.py` (airline, retail, canned drafts, E2E-018..032), `test_e2e_d.py` (guard polarity, E2E-033..051); `conftest.py` (installs paid gate, `forbid_reads` = v4 `data/facts`, `data/rules`, ..., prints `refused paid/network calls`); `test_zero_cost_guard.py`, `test_paid_gate_*.py`; `test_stage1_c.py` S1-111/114 (language section). No smoke script exists (`PC/scripts/` has no `v5_smoke.py`). No validator code in `PC/v5` (`grep -ri validator predicate_correctness/v5` is empty).
- Open item "tool list in scope questions": `RB/session_c/ar_rulings_part4.md`:410.
- Glossary: `RR/report/design_sheet.md` term list (lines 24-75), changed where section 2 facts F1, F2, F3, F4, F10 or ruling r3 say so. "proof gate" row dropped (r3).

## Group A: results and front (sec_8, sec_9, sec_0)
Files: `RR/report/full/sec_8.tex`, `RR/report/full/sec_9.tex`, `RR/report/full/sec_0.tex`. Commit line: `Spec fix R1: sec_8 rewrite, status line, gate cleanup`.

### A1. `full/sec_8.tex`: replace the whole file
Issues SA-03, SA-04, SA-05, SA-46, SA-47 (sec_8 part). Sources: F8, F9, r3, U3, the list above.
Old: the whole file (25 lines, from `\dochead{8. What has run}` to the end of the check table). It holds the stale "In the test ... stood in" text, the proof-gate row and the smoke-test row. There is no `% CHECK` comment in sec_8 at HEAD; the rewrite leaves none.
New (whole file):
```latex
\dochead{8. What has run}

% block 8.1 [S] source: RB/session_c/final_report.tex:23-24, 70-74, 89; git log (69e288d = last commit under PC/v5). Issues SA-03, SA-14.
v5 is built from this spec, not from older code.
The code is at commit \code{69e288d}.
It is the package \code{predicate\_correctness/\allowbreak v5/}.
The test suite gives 4782 passed, 4 skipped and 0 failed.
Every run used stand-in answers, not the paid models.
A \emph{stand-in} is a Claude subagent that writes a model's answers into files.
Claude Sonnet stood in for the build model.
Claude Haiku answered the run-time questions.
The paid gate counted 0 refused calls, so the cost so far is \$0.
A paid run needs a new explicit OK from the user.

% block 8.2 [S] source: final_report.tex:25-31. Issue SA-03.
The rebuild had three done conditions.

\begin{tabularx}{\linewidth}{@{}L{0.5cm}Y L{2.7cm}@{}}
\toprule
\hd{\#} & \hd{Condition and evidence} & \hd{Status} \\
\midrule
1 & The test suite passes at \$0. 4782 passed, 4 skipped, 0 failed. & met \\
2 & A spec-gap review finds 0 blocker gaps. It found 17 blockers. All 17 were fixed. The plan asked for a second review of the fixes. None ran, by the user's cost rule. & met by count only \\
3 & One airline stand-in run goes end to end. Runs 3 and 4: build exit 0, replay 0 errors. & met \\
\bottomrule
\end{tabularx}

% block 8.3 [S] source: final_report.tex:89-101, 110-133. Issue SA-03.
\textbf{The stand-in runs.}
Setup: the airline policy, rows 0 to 14, 15 saved chats.
Each stand-in answered once.
Replay runs the guard offline over the saved chats.
Those chats ran with no guard, so recovery after a block is not measured.
A \emph{false block} is a block the policy does not call for.
A \emph{wrong allow} is a step the policy forbids and the guard allows.

\begin{xltabular}{\linewidth}{@{}L{1.8cm}L{1.3cm}Y C{1.2cm}C{1.2cm}C{1.5cm}C{1.4cm}C{1.4cm}@{}}
\toprule
\hd{Run} & \hd{Prompt} & \hd{Build exit} & \hd{Rules} & \hd{Stubs} & \hd{Replay errors} & \hd{False blocks} & \hd{Wrong allows} \\
\midrule
\endhead
part 3 & s1-3 & not known & 25 & 0 & 0 & 6 & 1 \\
1 & s1-4 & 3: answer pending at C3 & 0 & 0 & no replay & -- & -- \\
2 & s1-5 & 5: stub rate 21.7\%, above 10\% & 24 & 5 & no replay & -- & -- \\
3 & s1-5 & 0 & 22 & 0 & 0 & 2 & 0 \\
4 & s1-6 & 0 & 25 & 0 & 0 & 2 & 1 \\
4 after fix & s1-6 & no new build & 25 & 0 & 0 & 1 & 1 \\
\bottomrule
\end{xltabular}

Each replay made 168 checks.
Every block also got a verdict against the policy: true, false or unclear.

\begin{tabularx}{\linewidth}{@{}L{2.2cm}*{5}{>{\centering\arraybackslash}X}@{}}
\toprule
\hd{Run} & \hd{Allow} & \hd{Block} & \hd{True blocks} & \hd{False blocks} & \hd{Unclear blocks} \\
\midrule
part 3 & 153 & 15 & 8 & 6 & 1 \\
3 & 156 & 12 & 9 & 2 & 1 \\
4 & 157 & 11 & 8 & 2 & 1 \\
4 after fix & 158 & 10 & 8 & 1 & 1 \\
\bottomrule
\end{tabularx}

Run 1 stopped after the C2 answer.
The C3 request was written but never answered.
So the build exited 3, with 0 rules.
Run 2 stubbed 5 items, all for bad \code{key\_args}.
Its stub rate was above the 10\% limit, so the build exited 5.

The fix after run 4: case 19\#7 s26 (\code{book\_reservation}) was a false block from a formula bug.
The integer helper \code{free\_baggage\_allowance} was refused as not a boolean (\code{77c128e}).
The runtime was fixed, and replay ran again (\code{a0705d1}).
One check changed, from block to allow.
There was no new build.

The wrong allows: part 3 had 21\#2, a transfer, likely a Haiku error.
Run 4 had 29\#5, a transfer, before and after the fix (see the limits below).

% block 8.4 [F] source: tests/v5 at 69e288d (unit files, test_e2e_a/bc/d.py, conftest.py, test_zero_cost_guard.py, test_paid_gate_*.py); ruling r3. Issues SA-03, SA-46.
\textbf{The checks.}
Four kinds of check exist at commit \code{69e288d}.
Only the stand-in runs say anything about rule quality.
They cover one domain, with one answer per chunk.

\begin{xltabular}{\linewidth}{@{}L{2.5cm}>{\hsize=1.2\hsize}Y>{\hsize=0.8\hsize}Y@{}}
\toprule
\hd{Check} & \hd{What it runs} & \hd{It fails when} \\
\midrule
\endhead
Unit tests & Each piece of code on small fixed inputs: the splitter, the tagger, Stage~0, the draft checks, the helper checks, Stage~1, Stage~2, the window rule, the question flow, the formula language, fact evaluation, the guard, replay, and the prompt's language section against the formula checker's tables. & A piece of code gives a result other than the one the test expects. \\
End-to-end tests & Slice A: a made-up library domain, from Stage~0 to the guard. Slices B and C: the airline and retail domains with ready-made drafts. Slice D: allow and block with the real fact evaluation, questions and formula code. Only the LLM is faked, at the backend. & A case gives a result other than the one its case file expects. \\
\$0 gate & Every test run installs the paid gate first. It refuses network use, paid API clients, LLM disk caches and reads of v4 per-domain files. Its own tests make each bad call on purpose. & A bad call made on purpose is not refused. The run summary prints the refusal count. It must be 0. \\
Stand-in runs & A full airline build with stand-in answers, then offline replay of 15 saved chats. & Not a pass or fail check. It gives the counts in the tables above. \\
\bottomrule
\end{xltabular}

The v4 proof gates and v4 validators of the earlier draft are void, because v4 is deleted.

% block 8.5 [S] source: final_report.tex:137-150; ar_rulings_part4.md:412-415 (M1, M2 a). Issues SA-04, SA-05.
\textbf{Known limits.}

\begin{v5warn}
\textbf{Two-action sentences (S47).} Rule building is still not perfect.
S47 says a cancel is not allowed, and a transfer is needed if a segment was flown.
Stage~1 does not reliably split such a sentence into one rule per action.
Run 3 (prompt s1-5) had 2 false transfer blocks: 26\#4 and 26\#13.
In run 4 (prompt s1-6) the S47 branch fires.
But its fact reads \emph{any} shown record.
So 29\#5 got a wrong allow.
\textbf{User decision M2 = a:} left as is.
Prompt s1-6 stays.
No code change.
\end{v5warn}

\begin{v5box}
\textbf{Run-to-run variance (ruling R10).}
One Stage~1 answer per chunk moves about 3 of 25 rules between runs (part 3 against run 3).
A paid build is also one shot per chunk, so this is a risk.
Part 3 had 25 rules and run 3 had 22.
That drop is sampling variance, not a fix effect.
The reason: runs 2 and 3 used the same prompt and still differ.
Run 4 had 25 rules, but it used a new prompt (s1-6).
So the run 3 to run 4 change is not variance alone.

\smallskip
\textbf{Case 4\#8 s18: false block, open.}
The confirm question shows no call arguments.
Ruling: note only.

\smallskip
\textbf{M1 deferred.}
Tool output stays out of every question window.
The user's reason: a tool result is a fact, and facts read records.
\end{v5box}

Not known: whether the test conftest (\code{69e288d}, which sets \code{TAU\_BENCH\_DIR}) hides env bugs.
Not known: the run 4 status of the part 3 rule gaps (cancel confirm, S43, compensation, S33 and S34).

% block 8.6 [S] source: final_report.tex:152-158; ar_rulings_part4.md:410 (tool list). Fix-plan ruling U3.
\textbf{Open items.}

\begin{tabularx}{\linewidth}{@{}L{3.6cm}Y@{}}
\toprule
\hd{Item} & \hd{What is needed} \\
\midrule
O6-2 & A broken subtype skips \code{parent\_unknown}. No fix was found. The log says it is caught later. Whether it is caught is not known. \\
Coverage gate (R7, R10) & No build warning or gate on lost rule coverage against a baseline. It needs a design. A gate would be a design change, so it is the user's call. \\
Tool list in scope questions & Render the O tool list into scope questions. The part 4 rulings name this the real fix. Not done. \\
Paid run & A new explicit OK from the user. Nothing paid has run. \\
\bottomrule
\end{tabularx}
```

### A2. `full/sec_9.tex`: drop the proof-gate sentence
Issue SA-46. Source: ruling r3 (the replacement line is in A1, end of block 8.4).
Old:
```latex
The formula language is v4's, with the additions in the table and the run-time rules of section~4.
The proof gates of section~8 fail if these changes alter any v4 result.
```
New:
```latex
The formula language is v4's, with the additions in the table and the run-time rules of section~4.
```

### A3. `full/sec_0.tex`: status line
Issue SA-14. Sources: F8; `final_report.tex`:23-31; code sha above.
Old:
```latex
{18 December 2026. Full version. Status: this report describes the decided design. Some of the decided design is not yet in the code at commit \code{179957e}. The pipeline is built for gpt-5.3-codex. That model has not run it yet.}
```
New:
```latex
{19 December 2026. Full version. Status: v5 is built from this spec and tested at commit \code{69e288d}. 4782 tests pass. Stand-ins answered in four airline runs, and runs 3 and 4 went end to end. Paid calls: 0. The pipeline is built for gpt-5.3-codex. That model has not run it yet.}
```

### A4. `full/sec_0.tex`: point box gets a pointer to the limits
Issues SA-04, SA-05 (so the front names where the limits are). Source: F9.
Old:
```latex
Seven faults in LLM output still get past every code check (section 7).
```
New:
```latex
Seven faults in LLM output still get past every code check (section 7).
Section 8 says what has run and names the known limits.
```

### Group A done check
- `cd RR/report/full && grep -n "179957e\|not yet in the code\|Proof gates\|in the test\|Smoke test\|v4 result" sec_0.tex sec_8.tex sec_9.tex` prints nothing.
- `grep -c "S47" sec_8.tex` is at least 1. `grep -c "R10" sec_8.tex` is at least 1. `grep -c "69e288d" sec_0.tex sec_8.tex` is at least 1 each.
- `grep -n "4782\|168\|21.7" sec_8.tex` hits. Every number in sec_8 matches `final_report.tex` (A1 copies them; do not change any).
- `grep -n "proof gates and v4 validators of the earlier draft are void" sec_8.tex` hits once.
- Test compile: 0 errors. `grep -c Overfull /tmp/specfix_r1_A/report_full.log` is 0.

## Group B: problem, pipeline, glossary (sec_1, sec_2, terms, report_full)
Files: `RR/report/full/sec_1.tex`, `RR/report/full/sec_2.tex`, new `RR/report/full/terms.tex`, `RR/report/report_full.tex`. Commit line: `Spec fix R1: stage table, rule diagram, glossary`.

### B1. `full/sec_1.tex`: rule diagram
Issue SA-59. Source: ruling r7 (do the sec_1 diagram). Insert after the rule sentence in block 1.1.
Old:
```latex
If C does not hold, the guard blocks the step.
```
New:
```latex
If C does not hold, the guard blocks the step.
\begin{center}
\begin{tikzpicture}[node distance=5mm and 10mm,
  rbox/.style={draw=v5blue,rounded corners=3pt,fill=v5blue!12,align=center,minimum height=11mm,text width=4.2cm,font=\small},
  rdat/.style={draw=black!55,fill=black!6,align=center,minimum height=9mm,text width=3.4cm,font=\small},
  rarr/.style={-{Stealth[length=2.4mm]},thick,color=black!75}]
\node[rdat] (step) {\textbf{Pending step}\\ action A};
\node[rbox,right=of step] (chk) {\textbf{Guard}\\ Does condition C hold?};
\node[rdat,right=16mm of chk,yshift=8mm] (run) {The step runs};
\node[rdat,right=16mm of chk,yshift=-8mm] (blk) {The step is blocked};
\draw[rarr] (step)--(chk);
\draw[rarr] (chk.east) -- ++(5mm,0) |- node[pos=0.75,above,font=\small]{yes} (run.west);
\draw[rarr] (chk.east) -- ++(5mm,0) |- node[pos=0.75,below,font=\small]{no} (blk.west);
\end{tikzpicture}
\end{center}
```

### B2. `full/sec_2.tex`: one stage count, explained
Issue SA-42. Source: sec_2 itself (six named stages, four numbered); sheet term "stage".
Old:
```latex
The pipeline runs in six \emph{stages}: the tagger, Stage 0, the splitter, Stage 1, Stage 2 and the guard.
Four stages are numbered, 0 to 3.
The guard is Stage 3.
```
New:
```latex
The pipeline has six \emph{stages}: the tagger, Stage 0, the splitter, Stage 1, Stage 2 and the guard.
Four of them carry a number, 0 to 3.
The guard is Stage 3.
The tagger and the splitter have no number.
Each is a small step that feeds a numbered stage: the tagger feeds Stage 0, and the splitter feeds Stage 1.
```

### B3. `full/sec_2.tex`: block 2.2 paragraph becomes a stage table
Issues SA-42, SA-46. Sources: the old paragraph (same facts, as a table); ruling r3 and the code grep above for the dropped v4-validator sentence. The two lines after the old block (`The \emph{build summary} ...` and the run-time paragraph) stay as they are.
Old:
```latex
The figure shows the stages.
Every stage before the guard belongs to the build.
The \emph{tagger} is one LLM call.
It gives each tool a \emph{tag}: read, update, create or unclear.
Stage 0 is code.
It turns the database records, the tool schemas and the tags into the \emph{object map} O.
O lists the record types with their fields, and the tools with their arguments.
The \emph{splitter} is code.
It cuts the policy into \emph{chunks}, the passages the model reads one at a time.
It numbers every sentence.
Stage 1 makes one LLM call per chunk.
It reads the chunk and O.
It writes rules in O's terms.
It also adds to O what the chunk needs and O lacks.
Stage 2 is code.
It compiles what Stage 1 wrote into the rule files the guard reads.
The file validators carried over from v4, the version before this one, check them.
The build also writes a \emph{log}, with one line per notable step.
```
New:
```latex
Every stage before the guard belongs to the build.
The table gives each stage's input and output, and says whether code or an LLM does the work.

\begin{tabularx}{\linewidth}{@{}L{2.2cm}YYL{2.5cm}L{0.8cm}@{}}
\toprule
\hd{Stage} & \hd{Input} & \hd{Output} & \hd{Done by} & \hd{Sec.} \\
\midrule
Tagger & The tool schemas. & A \emph{tag} for each tool: read, update, create or unclear. & LLM, one call & 3 \\
Stage 0 & The database records, the tool schemas and the tags. & The \emph{object map} O: the record types with their fields, and the tools with their arguments. & code & 3 \\
Splitter & The policy text. & \emph{Chunks}, the passages the model reads one at a time. Every sentence gets a number. & code & 4 \\
Stage 1 & One chunk and O. & A draft: rules in O's terms, plus what the chunk needs and O lacks. & LLM, one call per chunk & 4 \\
Stage 2 & The drafts and O. & The rule files the guard reads. & code & 5 \\
Guard (Stage 3) & The pending step, the rule files and the live database. & Allow or block. & code, plus LLM yes/no questions & 6 \\
\bottomrule
\end{tabularx}

The build also writes a \emph{log}, with one line per notable step.
```

### B4. `full/sec_2.tex`: example source
Issue SA-03 (drop "a test of the pipeline" wording). Source: `final_report.tex`:89 (airline stand-in runs).
Old:
```latex
It comes from a test of the pipeline on an airline policy (section~8).
```
New:
```latex
It comes from the airline policy that the stand-in runs used (section~8).
```

### B5. new file `full/terms.tex`
Issue SA-44 (glossary). Source: ruling r12; sheet term list; F1 (exception rule), F2 (fallback window), F3 (lost chunk exit 6), F4 (quote check), F10 (splitter); r3 (no proof gate row); `final_report.tex`:98 (stub rate exit 5), :89 (stand-ins).
New (whole file):
```latex
\dochead{10. Terms}

% block 10.1 [S] source: design_sheet.md term list (lines 24-75), updated to fixes_general.md section 2 (F1, F2, F3, F4, F10) and ruling r3. Issue SA-44 (glossary), ruling r12.
Each term is defined where it first appears.
This table collects them in the order of the report.

\begin{xltabular}{\linewidth}{@{}L{4.2cm}Y@{}}
\toprule
\hd{Term} & \hd{Meaning} \\
\midrule
\endhead
domain & One policy with its database and tools, such as an airline's. \\
guard & Code that checks each agent step before it runs. It can block the step. \\
agent step, action & One tool call (read or write) or one reply to the user. The reply is the action \code{respond}. \\
pending step & The step the guard is checking now. \\
rule & ``Before action A, condition C must hold.'' Code compiles it to \code{A IMPLIES (C)}. \\
build & The run that makes the rule files from the policy, once per domain. \\
fail closed & A fault blocks the step or fails the build. It never lets the step through. \\
fail open & A fault lets through a step that a rule meant to block. \\
stage & One step of the pipeline. There are six: the tagger, Stage~0, the splitter, Stage~1, Stage~2 and the guard (Stage~3). \\
log & The build's file with one line per notable step. \\
build summary & The build's file with its counts, lists and result. \\
run time & Later, while the agent serves a customer. The guard checks each step then. \\
backend & The connection that sends an LLM call and returns the model's answer. \\
O, the object map & One JSON file of types, fields, tools, arguments and items. Code builds it from the database and the tool schemas. Stage~1 then adds to it. \\
item & One named thing in O that a rule can use, such as a database field or a call argument. \\
type & A kind of database record in O, such as user or reservation. \\
subtype & A type narrowed by a test, such as gold member under user. Rules on the parent reach it. \\
derived from & The link from an item to the O names its expression uses. Code computes it. \\
layer 0 & The items Stage~0 makes by code: fields, call arguments, target ids and log events. \\
tagger & One LLM call that labels each tool read, update, create or unclear. \\
effect & What a tool does to stored data: read, update, create or unknown. \\
target argument, target type & For an update: the argument that holds the changed row's id, and that row's type. \\
unknown effect & A write tool whose tag failed code's checks. It gets no target and the unknown-effect window. \\
splitter & Code that cuts the policy into chunks and numbers every sentence. It keeps numbered list items. \\
chunk & One part of the policy that the model reads at a time. \\
sentence id & The number code gives each policy sentence, such as S22. Rules cite these. \\
draft & What the model writes for one chunk: rules, new items, subtypes and helpers. \\
code item & A new item defined by one expression over O. Code checks it. \\
question item & A new item that is a yes/no question about the conversation. An LLM answers it at run time. \\
helper & A small pure Python function the model writes. A code item calls it. \\
skip, skip value & An optional code test on a question item. When the test is true, the item takes the skip value without asking. \\
bad skip & A skip whose expression fails code's check. \\
formula language & The small, whitelisted expression language of code items. It is not Python. \\
exception rule & A looser rule that names its parent rule. It names a subtype too, unless its action touches no record, such as \code{respond}. \\
fact & The compiled form of an item, as the guard evaluates it. \\
rule table & Code's table of each fact's blocking value, rules and sentences. \\
readable id, integer id & \code{C3.r5} (chunk and local rule id), and the digit id \code{"17"} that the guard files use. \\
live database & The database at the moment of the check. The guard reads it at run time. \\
window & The part of the conversation a question item is answered on. Code picks it by matching ids. \\
floor & The point the window never reaches back past: the last successful earlier call of the same tool on the same row. \\
fallback window & The window used when no id matches. Its base is the last agent message and the last 2 user turns. Two cases widen it (section~6). \\
key arguments & The 0 to 2 call arguments a question shows the judge. \\
quote check & A yes counts only with a word-for-word quote. The quote must sit inside one message of the right speaker in the window. \\
merged retry & At most one second question call, on a wider window or with shorter wording. \\
blocking value & The value of a fact that makes the guard stop the step. \\
stub & A placeholder item that replaces a broken one. It always takes the blocking value. \\
dropped rule & A rule that failed code's checks and was removed. Its action is then not checked by it. \\
lost chunk & A chunk whose draft has a fault tied to no single part. The whole chunk is dropped and its sentences are listed. The build exits 6. \\
allow polarity, allow map & For each question, the answer that makes its fact differ from the blocking value. Code stores it. \\
stub rate & Stubbed items over the items and subtypes the drafts added, in percent. Above 10\%, the build exits 5. \\
uncited sentence & A policy sentence that no kept rule cites. A person must sort it. \\
stand-in & A Claude subagent that wrote a model's answers into files. Sonnet stood in for the build model. Haiku answered the run-time questions. \\
fake backend & Code that gives set answers in place of a model. The tests use it. \\
paid gate & Code that refuses network use, paid API clients and reads of v4 per-domain files. Every test run installs it first. \\
false block & A block the policy does not call for. \\
wrong allow & A step the policy forbids and the guard allows. \\
\bottomrule
\end{xltabular}
```

### B6. `report_full.tex`: section list
Issue SA-44. Source: r12.
Old:
```latex
8 What has run $\cdot$ 9 Against v4.}\par
```
New:
```latex
8 What has run $\cdot$ 9 Against v4 $\cdot$ 10 Terms.}\par
```

### B7. `report_full.tex`: input the glossary
Old:
```latex
\input{full/sec_9}
```
New:
```latex
\input{full/sec_9}
\input{full/terms}
```

### Group B done check
- `grep -n "Four stages are numbered\|validators carried over from v4\|a test of the pipeline" RR/report/full/sec_2.tex` prints nothing.
- `grep -c "Done by" RR/report/full/sec_2.tex` is 1. `grep -c "Does condition C hold" RR/report/full/sec_1.tex` is 1.
- `grep -n "input{full/terms}\|10 Terms" RR/report/report_full.tex` gives 2 hits.
- `grep -c "proof gate" RR/report/full/terms.tex` is 0. `grep -c "exits 6" RR/report/full/terms.tex` is 1.
- Test compile: 0 errors, 0 overfull boxes. Page 1 shows the rule diagram with "yes" and "no" arrows. Page 3 shows the stage table.

## Notes for the lead (not R1 files)
- `sec_7.tex` exit table (R3) still has row "1: The validators carried over from v4 report a problem in the compiled files." No validator code is in `PC/v5`. R3 should check it against F3 and r3.
- `sec_0.tex` keeps "Seven faults in LLM output still get past every code check (section 7)." If R3 changes that count in sec_7 (SA-47 recheck), the number here must change too.
- SHEET: the glossary in B5 differs from the sheet term list in these rows: stage, exception rule, fallback window, quote check, lost chunk, stub rate, splitter, stand-in, fake backend, paid gate (new), proof gate (dropped), plus new rows domain, pending step, build, log, build summary, run time, backend, live database, false block, wrong allow.
- Part 3 build exit is "not known" in the run table: `final_report.tex` gives none.

## No-source list
None.

## Amendment rows
None. R1 edits no contract.
