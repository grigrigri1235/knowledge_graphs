# Edits R2: report build side (2026-12-19)

Package R2 of `fixes_general.md`. Owned files: `RR/report/full/sec_3.tex`, `sec_4.tex`, `sec_5.tex`, `fig/oslice.tex`.
RR = `v5_architechture/rule_building/`. RB = `RR/rebuild/`. PC = `predicate_correctness/`.
Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`.

Three groups, one Sonnet each. Each group owns one file. Groups run in parallel.
`fig/oslice.tex`: no edit. No issue points at it.

## Rules for the implementer

1. Edit only your group's file. Text only. Do not touch code or tests.
2. Anchors are exact text. Line numbers are from HEAD 05f020d, for orientation only. Apply edits in the order listed. Use the Edit tool with the exact old text.
3. New text is final. Copy it as written. Keep `%` comment lines: they carry the source.
4. Where an edit says "delete", remove the old text and leave no blank line pair behind.
5. Test compile: `mkdir -p /tmp/specfix_R2_<g> && cd /home/azureuser/code_projects/.claude/worktrees/session-c-p5/v5_architechture/rule_building/report && pdflatex -interaction=nonstopmode -halt-on-error -output-directory=/tmp/specfix_R2_<g> report_full.tex`, run twice. `<g>` is `g1`, `g2` or `g3`. Never write `report/report_full.pdf`. Other packages edit other `sec_*.tex` files at the same time. If the compile fails in a file you do not own, say so in your report and check your own file by the log lines that name it.
6. Look at your pages: `pdftoppm -r 60 -f <first> -l <last> -png /tmp/specfix_R2_<g>/report_full.pdf /tmp/specfix_R2_<g>/p` and read the PNGs of your section. Find the page range from the `.log` or the section heading. Fix overfull boxes over 5pt in your file (`grep -n "Overfull" /tmp/specfix_R2_<g>/report_full.log`). For a TikZ figure that runs past the margin, shrink `text width` or node spacing; do not change the words.
7. Commit only your file: `git add <file> && git commit -m "Spec fix R2: <one line>"`. Never `git add -A`. If `.git/index.lock` exists, wait 10 s and retry.

---

## Group G1: `RR/report/full/sec_3.tex`

Issues: SA-09 (F5), SA-41.

### G1.1 hours_since in the derived-from paragraph (SA-09, F5)
Source: `RB/contracts/formula.md` B5 (FUNCTIONS has `hours_since` 1); `ar_rulings_part4.md` R1.
Anchor (line 51), old:
```
Functions the expression calls are not in it.
```
New:
```
Functions the expression calls, such as \code{db} or \code{hours\_since}, are not in it.
```

### G1.2 Types: sub-heading and types table (SA-41)
Source: SA-41 (R1 findings); facts unchanged from the old text, which cites `stage0.py` (MAP_KEYS = 20, FK_OVERLAP = 0.9).
Anchor: lines 53-66, from `% block 3.4 [F]` through `A text field is a foreign key when at least 90\% of its distinct values are ids of one type.` Old text (exact):
```
% block 3.4 [F]
\textbf{What Stage 0 makes.}

% not-in-sheet: type rules (stage0.py docstring "types", "id field", "foreign key"; MAP_KEYS = 20, FK_OVERLAP = 0.9)
\textbf{Types.}
Each top-level data file gives one type.
Its name is the file name, made singular and safe: \code{reservations} gives \code{reservation}.
A map whose entries each carry their own key in one field gives a type of its own, nested in its parent: \code{payment\_methods} in \code{user} gives \code{payment\_method}.
A field path joins nested keys with a dot.
\code{[]} stands for each element of a list.
A map with more than 20 distinct keys, or with a key that is not a name, gets the path segment \code{[]} for its keys.
The id field is the field whose value equals the record's key in every record.
If no field does, code adds the field \code{<type>\_id}.
A text field is a foreign key when at least 90\% of its distinct values are ids of one type.
```
New:
```
% block 3.4 [F]
\textbf{What Stage 0 makes.}
Stage~0 reads the database files and the tool schemas.
It makes types, actions, arguments and items.
It gives each a safe name.
The parts below take them in turn.

\par\medskip\noindent{\bfseries\color{v5blue}Types}\par\nopagebreak
% not-in-sheet: type rules (stage0.py docstring "types", "id field", "foreign key"; MAP_KEYS = 20, FK_OVERLAP = 0.9)
The table gives each input shape and what Stage~0 makes of it.

\begin{xltabular}{\linewidth}{@{}L{4.8cm}L{4.4cm}Y@{}}
\toprule
\hd{Input shape} & \hd{Type name} & \hd{Id field} \\
\midrule
\endhead
A top-level data file, such as \code{reservations}. & The file name, made singular and safe: \code{reservation}. & The field whose value equals the record's key in every record. If no field does, code adds the field \code{<type>\_id}. \\
A map whose entries each carry their own key in one field, such as \code{payment\_methods} in \code{user}. & The map's name, made singular and safe: \code{payment\_method}. The type is nested in its parent. & Found by the same rule. \\
A map with more than 20 distinct keys, or with a key that is not a name. & No type. Its keys get the path segment \code{[]}. & None. \\
\bottomrule
\end{xltabular}

A field path joins nested keys with a dot.
\code{[]} stands for each element of a list.
A text field is a \emph{foreign key} when at least 90\% of its distinct values are ids of one type.
```

### G1.3 Actions sub-heading (SA-41)
Anchor (line 68), old:
```
\textbf{Actions.}
```
New:
```
\par\medskip\noindent{\bfseries\color{v5blue}Actions}\par\nopagebreak
```

### G1.4 Arguments sub-heading (SA-41)
Anchor (line 74), old:
```
\textbf{Arguments.}
```
New:
```
\par\medskip\noindent{\bfseries\color{v5blue}Arguments}\par\nopagebreak
```

### G1.5 Argument-to-type figure (SA-41)
Source: the try order in the old text, lines 83-89 (`stage0.py` `refers_to()`). The figure adds no new fact.
Anchor (line 89), old:
```
Only names are compared.
```
New:
```
Only names are compared.
The figure shows the order for \code{new\_item\_ids}.

% figure: how an argument finds its type (try order from the text above; stage0.py refers_to)
\begin{figure}[H]
\begin{center}
\begin{tikzpicture}[
  every node/.append style={execute at begin node={\hyphenpenalty=10000\exhyphenpenalty=10000}},
  atry/.style={draw=v5blue,rounded corners=3pt,fill=v5blue!12,align=center,minimum height=11mm,text width=2.55cm,font=\small},
  ares/.style={draw=black!60,fill=black!6,align=center,minimum height=9mm,font=\small,inner sep=4pt},
  albl/.style={font=\scriptsize,color=black!70,inner sep=1pt},
]
\node[atry] (n1) at (0,0) {1. last segment\\ \code{new\_item\_ids}};
\node[atry] (n2) at (3.4,0) {2. its singular\\ \code{new\_item\_id}};
\node[atry] (n3) at (6.8,0) {3. shorter ending\\ \code{item\_ids}};
\node[atry] (n4) at (10.2,0) {4. its singular\\ \code{item\_id}};
\node[ares,text width=2.0cm] (none) at (13.6,0) {no name left: no type};
\foreach \a/\b in {n1/n2,n2/n3,n3/n4,n4/none}
  \draw[arr] (\a.east)--(\b.west);
\node[ares,text width=12.2cm] (one) at (5.1,-2.2) {The name points to exactly one type: the argument refers to that type. Code stops.};
\foreach \a in {n1,n2,n3,n4}
  \draw[arr] (\a.south)--(\a.south |- one.north);
\node[albl,anchor=north,text width=15.4cm,align=left] at (6.7,-2.9) {A name points to a type when it is that type's id field name, or the name of a foreign-key field that holds ids of that type. An arrow to the right: the name points to no type, or to two or more.};
\end{tikzpicture}
\end{center}
\end{figure}
```

### G1.6 Names sub-heading (SA-41)
Anchor (line 92), old:
```
\textbf{Names.}
```
New:
```
\par\medskip\noindent{\bfseries\color{v5blue}Names}\par\nopagebreak
```

### G1.7 Items sub-heading (SA-41)
Anchor (line 108), old:
```
\textbf{Items.}
```
New:
```
\par\medskip\noindent{\bfseries\color{v5blue}Items}\par\nopagebreak
```

### G1.8 Tag-to-effect figure (SA-41)
Source: the "From tag to effect" table, lines 174-183, and the owner rule, lines 195-198. The figure adds no new fact.
Anchor: the two lines right after the table's minipage (lines 184-185), old:
```
\end{minipage}
\smallskip
```
New:
```
\end{minipage}
\smallskip

% figure: from tag to effect (the table above as a flow; tagger.py tag_effects, stage0.py build_tool)
\begin{figure}[H]
\begin{center}
\begin{tikzpicture}[
  every node/.append style={execute at begin node={\hyphenpenalty=10000\exhyphenpenalty=10000}},
  tsrc/.style={draw=black!60,fill=black!6,align=center,text width=2.6cm,font=\small,inner sep=4pt},
  ttag/.style={draw=black!60,fill=black!6,align=center,text width=2.0cm,minimum height=9mm,font=\small},
  tchk/.style={draw=v5blue,rounded corners=3pt,fill=v5blue!12,align=center,text width=2.6cm,minimum height=9mm,font=\small},
  tres/.style={draw=black!60,thick,fill=white,align=left,text width=3.4cm,minimum height=9mm,font=\small},
  tlbl/.style={font=\scriptsize,color=black!70,inner sep=1pt},
]
\node[tsrc] (src) at (0,0) {The tag of one tool: from the caller's table, else from the tagger};
\node[ttag] (t1) at (3.9,2.4) {\code{read}, exactly};
\node[ttag] (t2) at (3.9,0.8) {\code{update}};
\node[ttag] (t3) at (3.9,-0.8) {\code{create}};
\node[ttag] (t4) at (3.9,-2.4) {any other tag, or no tag};
\node[tchk] (c2) at (7.6,0.8) {the five checks of the table};
\node[tchk] (c3) at (7.6,-0.8) {\code{target\_type} is a type in O};
\node[tres] (e1) at (12.4,2.4) {Read tool. No target.};
\node[tres] (e2) at (12.4,0.8) {Write, update. Target argument and target type. Target id item.};
\node[tres] (e3) at (12.4,-0.8) {Write, create. Owner argument when exactly one fits.};
\node[tres] (e4) at (12.4,-2.4) {Write, unknown effect.};
\foreach \t in {t1,t2,t3,t4} \draw[arr] (src.east)--(\t.west);
\draw[arr] (t1.east)--(e1.west);
\draw[arr] (t2.east)--(c2.west);
\draw[arr] (c2.east)--node[tlbl,above]{pass}(e2.west);
\draw[arr] (t3.east)--(c3.west);
\draw[arr] (c3.east)--node[tlbl,above]{pass}(e3.west);
\draw[arr] (t4.east)--(e4.west);
\node[tlbl,anchor=north west,text width=15.4cm,align=left] at (-1.5,-3.4) {Blue: a code check. A failed check also gives a write with unknown effect.};
\end{tikzpicture}
\end{center}
\end{figure}
```

### G1 done check
- `grep -n 'hours\\_since' sec_3.tex` hits.
- `grep -c "bfseries\\\\color{v5blue}" sec_3.tex` gives 5 (Types, Actions, Arguments, Names, Items). The aim said four; Items is a fifth part of 3.4 and keeps its own heading.
- `grep -c "begin{figure}" sec_3.tex` gives 3 (oslice plus the two new ones). `grep -n "Input shape" sec_3.tex` hits.
- `grep -n "textbf{Types.}\|textbf{Actions.}\|textbf{Arguments.}\|textbf{Names.}\|textbf{Items.}" sec_3.tex` is empty.
- Test compile is clean for `sec_3.tex`: no error, no overfull box over 5pt from its lines. Both figures sit inside the text width on the PNG.

---

## Group G2: `RR/report/full/sec_4.tex`

Issues: SA-01 (report), SA-09 (report), SA-10, SA-11, SA-12, SA-18 (report), SA-35 (report), SA-43.

### G2.1 Chunk-loop figure (SA-43)
Source: R2 findings, top fix 1; `RB/contracts/draft_checks.md` B3-B6; `draft.md` B35 (fix-ups before the rounds). The figure adds no new fact.
Anchor (line 28), old:
```
A later chunk can reuse what an earlier one added.
```
New:
```
A later chunk can reuse what an earlier one added.
The figure shows the loop.

% figure: the chunk loop (stage1.md; draft.md B35; draft_checks.md B3-B6)
\begin{figure}[H]
\begin{center}
\begin{tikzpicture}[every node/.append style={execute at begin node={\hyphenpenalty=10000\exhyphenpenalty=10000}}]
\node[data] (ch) at (0,0) {chunk $C_i$ of the policy};
\node[data] (ctx) at (4.6,1.9) {O so far and the rules of earlier chunks};
\node[llm] (m) at (4.6,0) {Stage~1 model call, one per chunk};
\node[data] (d) at (9.2,0) {draft};
\node[code] (fx) at (9.2,-2.2) {fix-ups: derived-from lists, key arguments};
\node[code] (rd) at (4.6,-2.2) {check round: stub or drop the failed parts};
\node[code] (ap) at (0,-2.2) {apply the draft to O};
\draw[arr] (ch)--(m);
\draw[arr] (ctx)--(m);
\draw[arr] (m)--(d);
\draw[arr] (d)--(fx);
\draw[arr] (fx)--(rd);
\draw[arr] (rd)--node[above,font=\scriptsize]{no fault}(ap);
\draw[arr] (rd.south east) .. controls +(0.9,-1.1) and +(-0.9,-1.1) .. node[below,font=\scriptsize]{a fault: run another round}(rd.south west);
\draw[arr] (ap)--node[left,font=\scriptsize,align=right]{next chunk,\\ larger O}(ch);
\end{tikzpicture}
\end{center}
\end{figure}
```

### G2.2 Skip sentence (SA-10, F11)
Source: prompt s1-6 block P2 (`skip`: a boolean name of O; `skip_value: true` only where the policy waives the question) and block P10 (a skip may not name a question item, directly or through a code item), `PC/v5/stage1/prompt.py`:36-37, :101. Code: `draft_checks.md` B24, B33, B39 (a skip is checked as an expression); `stage2.md` B18 (`skip reads a question` stub); `PC/v5/stage2/__init__.py`:82-104.
Anchor (lines 51-56), old:
```
A question item can carry a \emph{skip}.
A skip is a code expression on the question item.
When it is true, the item takes a set value, its \emph{skip value}.
No question is asked then.
% prompt as run (Skip rules section), not on the sheet
The prompt asks the model to use a skip only for a case that code can decide.
```
New:
```
A question item can carry a \emph{skip}.
When the skip is true, the item takes a set value, its \emph{skip value}.
No question is asked then.
% prompt s1-6 P2 and P10 (skip lines); code: draft_checks.md B24, B33, B39; stage2.md B18
The prompt asks for a skip that is one boolean name of O.
Code accepts more: any expression that passes the formula checker and the field check.
The prompt also asks that a skip never reach a question item, directly or through a code item.
Code checks this one.
Stage~2 makes such an item a stub (section~5).
The prompt asks for a skip value of true only where the policy waives the question.
```

### G2.3 Exception fields in the draft table (SA-01, F1)
Source: `ar_rulings_part4.md` R2 (:37-41); `RB/contracts/draft.md` B21.
Anchor (line 88), old:
```
\code{exception\_of} and \code{exception\_subtype}: both set or both null (see Exceptions, below). \\
```
New:
```
\code{exception\_of} and \code{exception\_subtype}: both set or both null. One case differs: on a record-free action, \code{exception\_subtype} is null (see Exceptions, below). \\
```

### G2.4 Function intro names hours_since (SA-09, F5)
Source: `formula.md` B5; `ar_rulings_part4.md` R1.
Anchor (line 138), old:
```
The functions read database records, the versions shown to the user, and earlier tool calls.
```
New:
```
The functions read database records, the versions shown to the user, earlier tool calls, and the hours since a stored time.
```

### G2.5 Function table: events, date, hours_since (SA-09, SA-12, F5, F6)
Source: `formula.md` B5, T23, T58a; `PC/v5/formula/check.py`:87 (hours_since note), :326-334 (events tool must be a text constant that is an O action).
Edit a. Anchor (line 268), old:
```
\code{events} & 0 to 1, keywords \code{tool} and \code{ok} & Earlier executed tool calls, as a list of dicts, filtered by tool name and by success (True or False). \\
```
New:
```
\code{events} & 0 to 1, keywords \code{tool} and \code{ok} & Earlier executed tool calls, as a list of dicts, filtered by tool name and by success (True or False). The tool name is a text constant that names an O action. \\
```
Edit b. Anchor (line 269), old:
```
\code{date} & 1 & A \code{\textquotesingle{}YYYY-MM-DD\textquotesingle{}} or \code{\textquotesingle{}YYYY-MM-DD HH:MM:SS\textquotesingle{}} text as a date-time, or None when it does not parse. A date alone gives midnight. \\
```
New (the old row, one sentence added, then a new row):
```
\code{date} & 1 & A \code{\textquotesingle{}YYYY-MM-DD\textquotesingle{}} or \code{\textquotesingle{}YYYY-MM-DD HH:MM:SS\textquotesingle{}} text as a date-time, or None when it does not parse. A date alone gives midnight. The stored form with a \code{T} gives None. \\
% ar_rulings_part4 R1; formula.md B5, T58a, T58b
\code{hours\_since} & 1 & The hours from a stored time to \code{today}, as a number. It is negative when the time is after \code{today}. The text is \code{YYYY-MM-DD}, \code{YYYY-MM-DD HH:MM:SS} or \code{YYYY-MM-DDTHH:MM:SS}. A time window is written \code{hours\_since(x) <= 24}. \\
```

### G2.6 Bare names after the function table (SA-18)
Source: commit 77c128e (`formula.evaluate(..., allow_value=True)` for a code item read as a bare name, `PC/v5/fact_eval.py`:280; test `test_formula_eval_value_s7.py`); commit f5dea36 (call-argument and target-id bare names bind); `fact_eval.md` B30.
Note for the lead: `fixes_general.md` says "a code item with an int value can be a condition name". Code says otherwise. The non-bool value is accepted only where a code item is read by name inside another expression. A condition name still needs True or False (`evaluate` default, run-time table row 1). The text below follows code.
Anchor: the end of the function table and the next line (lines 278-280), old:
```
\end{xltabular}

At run time, an expression can still fail.
```
New:
```
\end{xltabular}

% commit 77c128e (code item value as a bare name), commit f5dea36 (argument items); fact_eval.md B30
A bare O name in an expression reads that item's value.
Read this way, a code item's value may be a number or a text, not only True or False.
A call-argument or target-id name reads that argument of the pending call.
A name in a rule's condition is different: its value must be True or False.

At run time, an expression can still fail.
```

### G2.7 Run-time table: hours_since row (SA-09)
Source: `formula.md` T58b.
Anchor (line 301), old:
```
division, \code{\%} or \code{//} by zero; \code{0 ** -1}; float overflow; a complex result & the blocking value \\
```
New:
```
division, \code{\%} or \code{//} by zero; \code{0 ** -1}; float overflow; a complex result & the blocking value \\
\code{hours\_since} gets a value that is not text in one of its forms, or \code{today} is None & the blocking value \\
```

### G2.8 Delete the field-read prompt lines (moved to the prompt table, G2.13) (SA-43)
Source: SA-43 ("group The prompt asks ... into one list"); prompt s1-6 P6.
Anchor (lines 312-316), old (delete, with the blank line after it):
```
The prompt asks the model to read a field as \code{x[\textquotesingle{}k\textquotesingle{}]}.
It asks for \code{.get}, \code{exists} or \code{is None} only when the policy sentence speaks about absence.
Reason: a direct read of a missing value already blocks.
So the model needs no extra code for it.

```
New: nothing.

### G2.9 Exceptions: null subtype for a record-free action (SA-01, F1)
Source: `ar_rulings_part4.md` R2 (:37-41); `draft.md` B21 (`record_free`); `draft_checks.md` B20 (a broken exception is dropped, the parent stays).
Anchor (lines 327-334), old:
```
\code{exception\_of} names the parent rule: a local id earlier in this draft, or the global id of an earlier rule.
\code{exception\_subtype} names the subtype the exception is for.
% not on sheet: the next three checks are read from the draft format spec and the draft checker (built)
Code checks four things.
The parent exists.
The parent is not itself an exception, so there are no chains.
The parent has the same action.
The subtype exists in O or in this draft.
```
New:
```
\code{exception\_of} names the parent rule: a local id earlier in this draft, or the global id of an earlier rule.
\code{exception\_subtype} names the subtype the exception is for.
% ar_rulings_part4 R2; draft.md B21
It is null only on a \emph{record-free} action: a tool of O with no argument that refers to a type.
\code{respond} counts as record-free.
Reason: such an action names no record, so a subtype could never match one.
% not on sheet: the next three checks are read from the draft format spec and the draft checker (built)
Code checks four things.
The parent exists.
The parent is not itself an exception, so there are no chains.
The parent has the same action.
The subtype exists in O or in this draft, or it is null and the action is record-free.
An exception that fails a check is dropped.
Its parent stays in force.
```

### G2.10 Helper try line (SA-11)
Source: prompt s1-6 P9 ("Inside a helper, do not catch errors"); prompt P11 item 5; ruling r10 (state both).
Anchor (line 363), old:
```
\code{raise} and \code{try} are both allowed (section~7, row~5).
```
New:
```
The helper checker allows \code{raise} and \code{try}.
The prompt asks the model not to catch errors in a helper (table below).
Code cannot catch a helper that does (section~7, row~5).
```

### G2.11 Delete the helper prompt lines (moved to G2.13) (SA-43)
Source: SA-43; prompt s1-6 P9.
Anchor (lines 369-371), old (delete):
```
The prompt asks the model not to change a helper's arguments.
% scope "for a helper used as a test" added; the sheet line says only "every path returns True or False"
It also asks that every path of a helper return True or False, for a helper used as a test.
```
New: nothing.

### G2.12 Helpers table: word lists move to a reference box (SA-43, ruling r6)
Source: ruling r6 (`fixes_general.md` section 5); SA-43.
Anchor (lines 353-356): the rows `Refused names`, the comment line, `Refused attributes` and `Builtins`. Old (exact):
```
Refused names & \code{\_\_import\_\_} \code{breakpoint} \code{builtins} \code{compile} \code{delattr} \code{dir} \code{eval} \code{exec} \code{exit} \code{getattr} \code{globals} \code{help} \code{id} \code{importlib} \code{input} \code{locals} \code{memoryview} \code{object} \code{open} \code{os} \code{print} \code{quit} \code{setattr} \code{subprocess} \code{super} \code{sys} \code{type} \code{vars}. \\
% not on sheet: .os .sys .subprocess are in the helper checker's deny list, not in the prompt's list
Refused attributes & Any that starts with \code{\_}, \code{co\_}, \code{f\_}, \code{gi\_}, \code{cr\_}, \code{ag\_} or \code{tb\_}. And \code{.choice} \code{.choices} \code{.ctime} \code{.format} \code{.format\_map} \code{.func\_closure} \code{.func\_code} \code{.func\_globals} \code{.getrandbits} \code{.gmtime} \code{.localtime} \code{.monotonic} \code{.mro} \code{.now} \code{.os} \code{.perf\_counter} \code{.process\_time} \code{.randint} \code{.random} \code{.randrange} \code{.shuffle} \code{.sleep} \code{.strftime\_now} \code{.subprocess} \code{.sys} \code{.time} \code{.time\_ns} \code{.today} \code{.uniform} \code{.urandom} \code{.utcnow} \code{.with\_traceback}. Assigning to or deleting an attribute is refused, such as \code{math.pi = 0} or \code{datetime.datetime = datetime.date}. \\
Builtins & Only \code{abs} \code{all} \code{any} \code{bool} \code{dict} \code{divmod} \code{enumerate} \code{filter} \code{float} \code{int} \code{isinstance} \code{len} \code{list} \code{map} \code{max} \code{min} \code{range} \code{reversed} \code{round} \code{set} \code{sorted} \code{str} \code{sum} \code{tuple} \code{zip}, and the error classes \code{Exception} \code{ValueError} \code{TypeError} \code{KeyError} \code{IndexError} \code{AttributeError} \code{OverflowError} \code{ZeroDivisionError}. \\
```
New:
```
Names and attributes & A fixed list of names is refused, such as \code{eval}, \code{open} and \code{sys}. So is a fixed list of attributes, such as \code{.now} and \code{.random}. Any attribute that starts with \code{\_}, \code{co\_}, \code{f\_}, \code{gi\_}, \code{cr\_}, \code{ag\_} or \code{tb\_} is refused. Assigning to or deleting an attribute is refused, such as \code{math.pi = 0}. The reference box at the end of this section gives the full lists. \\
Builtins & Only a fixed list, such as \code{len}, \code{range} and \code{sorted}, and eight error classes. The reference box gives the list. \\
```
Keep the comment line: it moves into the reference box (G2.15).

### G2.13 Checks on each draft: one table (SA-43, SA-35, SA-12, F6)
Source: `draft_checks.md` B3-B5 (rounds), B10-B11 (fates), B16-B22, B24-B40; `draft.md` B35, B42 (derived-from fix-up), B43b [AR-P4-R8] (`key_arg_resolved`); `PC/v5/formula/check.py`:326-334 (events name); `stage2.md` B20 deleted [A2-X52] (no rewrite of events names; state B23 matches the O name); `PC/v5/state.py`:269-280 (an event row keeps the O action name in `tool`).
Stale text removed: "inside `events()`, code rewrites an O tool name to the tool's real name" (A2-X52 deleted that rewrite) and "No check catches a wrong tool name there" (F6: a non-action name is caught).
Anchor: lines 373-451, from `% block 4.9 [F]` through `No check catches a wrong tool name there, such as a typo (section~7, row~4).` Replace the whole block. Old first lines:
```
% block 4.9 [F]
\textbf{Checks on each draft.}
Code checks every draft before it applies it.
```
Old last lines:
```
Second, inside \code{events()}, code rewrites an O tool name to the tool's real name.
No check catches a wrong tool name there, such as a typo (section~7, row~4).
```
New (whole block):
```
% block 4.9 [F]
% sources: draft.md B35, B42, B43b (AR-P4-R8); draft_checks.md B3-B5, B10-B11, B16-B22, B24-B40
\textbf{Checks on each draft.}
Code checks every draft before it applies it.
First it makes two fix-ups.
Then it runs the checks in \emph{rounds}.
One round runs every check of the table on the draft as it stands.
Code then stubs or drops the parts that failed (section~7).
It runs a new round on the result.
Code stops when a round finds no fault.
So the result does not depend on the order of the checks.

\begin{xltabular}{\linewidth}{@{}L{3.0cm}Y L{4.4cm}@{}}
\toprule
\hd{Check} & \hd{What it reads} & \hd{On failure} \\
\midrule
\endhead
\multicolumn{3}{@{}l}{\emph{Fix-ups, once, before the rounds}} \\
Derived-from list & A code item's expression. Code writes the list of O names it reads. & No failure. A model list that differs gives a warning. \\
Key argument by argument name & A \code{key\_args} entry that is not an item name, such as \code{order\_id}. Code looks for it among the call arguments of the actions whose rules in this draft name the question. & Exactly one match: the entry becomes that call-argument item. Code logs a \code{key\_arg\_resolved} warning. Else the entry stays, and the question-text check stubs the item. \\
\midrule
\multicolumn{3}{@{}l}{\emph{Checks, in every round}} \\
Field rules & Each part's fields, as in the draft table above. & Item or subtype: stub. Rule or helper: dropped. \\
O after the merge & The draft merged into a copy of O: expressions, skip names, subtype parents, test items, reserved names, and cycles between items. & Stub. A bad skip goes to the skip check. \\
Field check & Every literal key read from a database record, in code expressions, skips and subtype tests. & Stub. A bad skip goes to the skip check. \\
Question text & A \code{\{placeholder\}} in the question or its second wording. The key arguments: at most 2, no repeats, call-argument or target-id items of one tool. & Stub. \\
Skips & The skip, checked as a code expression, field check included. & Stub, or the skip is cleared (below). \\
Helpers & Each helper's source, by the Helpers table above. & Helper dropped. Items that call it become stubs in the next round. \\
Rule check & The action is an O tool or \code{respond}. The condition parses. Each name is a boolean O name. An exception passes the four checks of Exceptions, above. & Rule dropped. A dropped exception leaves its parent in force. \\
Arguments per rule & Every \code{args[\textquotesingle{}k\textquotesingle{}]} read that the rule reaches. & Rule dropped. \\
Binding & Every call-argument and target-id item that the rule reaches. & Rule dropped. \\
Reply rule & A rule on \code{respond} that reaches a stub. & Rule dropped. Reason: a stub would block every reply. \\
\bottomrule
\end{xltabular}

A rule that reads a stub is kept, so it blocks its action.
In each round, code applies the stubs before the rule drops.
The build summary lists every dropped rule (section~7).

\textbf{O after the merge.}
Only the problems the draft adds count.
Code finds cycles from the names each expression uses.
It also uses the stored derived-from lists.
So two items whose expressions name each other form a cycle, whatever their lists say.

\textbf{Field check.}
Every literal key read from a database record must be a field of that record's O type at that path.
This covers reads after \code{db}, \code{db\_all}, \code{shown} and \code{shown\_all}, with \code{x[\textquotesingle{}k\textquotesingle{}]}, \code{x.get(\textquotesingle{}k\textquotesingle{})} or an index, nested fields included.
A loop variable over typed records keeps their type.
A row inside a list display is checked.
So is a code item that holds a row: code types it by walking its expression once.
On a map keyed by data, such as a flight's dates, a literal key is a data key: \code{dates[\textquotesingle{}2024-05-01\textquotesingle{}]} passes.
On such a map, a literal key that is a field of the map's elements is a problem.
For example, \code{db(\textquotesingle{}flight\textquotesingle{}, F)[\textquotesingle{}dates\textquotesingle{}].get(\textquotesingle{}status\textquotesingle{})} leaves out the date level, so it fails.

The field check does not cover five shapes.
Two hold a record of unknown type: a record passed into a helper, and a loop over a list of unknown type.
Code logs each such read as unchecked.
The build summary counts them.
The other three are not logged: values read from \code{args}, the inside of a field that holds free-form data, and helper bodies.
So every field the check can type exists in O.
Nothing is claimed for the rest.
The prompt tells the model that field names are checked only in the shapes the check covers.
No check covers the keys of argument elements, such as \code{qty} in each element of \code{args[\textquotesingle{}lines\textquotesingle{}]} (section~7, row~3).

\textbf{Arguments per rule and binding.}
A rule can read only arguments its own action has.
Code collects every \code{args[\textquotesingle{}k\textquotesingle{}]} read that the rule reaches: through the items in its condition, their skips, and subtype tests.
% not on sheet: decisions log D2 (stubs skipped)
A read inside an item that is already a stub does not count.
A read is valid for a rule on action A only when A has an argument \code{k}, under its O name or its real name.
A nested path counts by itself or by its top segment: \code{lines} for \code{lines[].qty}.
% not on sheet: binding check, rule 9 of the draft format spec (built)
The same holds for call-argument and target-id items the rule reaches.
This includes a question's key arguments and subtype parents.
Each must belong to the rule's action.

\textbf{Skips.}
A skip is bad when it names something that does not exist, uses a function outside the language, does not parse, or fails the field check.
Then code compares the skip value with the item's blocking value.
When the two are equal, or the blocking value is not known, the whole item becomes a stub.
Reason: clearing such a skip would loosen the rule.
Otherwise code clears the skip.
The question is then asked at every check.
The blocking value here counts every use of the item, also as the test of an exception subtype.
A cleared skip value stays on the item.
Stage~2 later knows the blocking values over all rules.
Any item whose final blocking value equals that kept value then becomes a stub.
So a rule in a later chunk cannot make a cleared skip fail open.

\textbf{Derived-from lists.}
Code writes each list from the expression (section~3).
A read of \code{args[\textquotesingle{}k\textquotesingle{}]} adds no call-argument item to the list.
A question's key arguments are not listed either.
For the baggage item the list is empty: its expression names only \code{args}, \code{db} and a helper.

\textbf{Tool names in events.}
% formula/check.py:326-334; prompt s1-6 P8; stage2.md B20 deleted (A2-X52); state.py events rows keep the O action name
Inside \code{events()}, the tool name must be a text constant that names an O action.
The formula checker refuses any other name.
So a name that is not an O action makes the item a stub.
A name that is an O action but the wrong one is not caught.
The list is then about the wrong tool (section~7, row~4).
The guard stores each executed call under its O action name, so the name needs no rewrite.

% block 4.9b [F]: the prompt's rules next to what code checks
% sources: prompt s1-6 (PC/v5/stage1/prompt.py) blocks P2, P6, P7, P8, P9, P10; hole list P11 = section 7 rows 1-7; ruling r10
\textbf{What the prompt asks, and what code checks.}
The prompt holds rules that code does not enforce, or enforces only in part.
The table lists them.
Where code allows what the prompt forbids, the row says both.
Section~7 gives the faults that still get past every check.

\begin{xltabular}{\linewidth}{@{}Y L{5.8cm}@{}}
\toprule
\hd{The prompt asks} & \hd{Code} \\
\midrule
\endhead
Word every question so that yes allows the action. Never write \code{NOT} before a question item in a rule. & Does not refuse it. Such a rule can let a step through (section~7, row~1). \\
Never write \code{not q} inside a code item, for a question item \code{q}. & Does not refuse it (section~7, row~1). \\
A skip is one boolean name of O. & Accepts any expression that passes the formula checker and the field check. \\
A skip never reaches a question item, directly or through a code item. & Checks it. Stage~2 makes the item a stub (section~5). \\
For ``the tool was called'', use the log-event item of O. & Does not check the choice. \\
A tool name inside \code{events()} is an O action name. & Checks it. Another name makes the item a stub. A wrong O action name is not caught (section~7, row~4). \\
An item that reads \code{args[\textquotesingle{}k\textquotesingle{}]} serves only actions with an argument \code{k}. & Checks it. A rule that breaks it is dropped. \\
Read a field as \code{x[\textquotesingle{}k\textquotesingle{}]}. Use \code{.get}, \code{exists} or \code{is None} only when the policy sentence speaks about absence. Reason: a direct read of a missing value already blocks. & A \code{.get} with a wrong key is not caught (section~7, row~3). \\
Convert texts to numbers before \code{<}. Keep in mind that a bool counts 1 or 0 in \code{sum}. & Does not refuse either. A text compare goes letter by letter (section~7, row~6). \\
Do not write \code{date(x) == today}. \code{date()} gives midnight and \code{today} has a clock time, so it is always False. & Does not refuse it (section~7, row~7). \\
Read a stored time with a \code{T} through \code{hours\_since}, not \code{date()}. Write a time window as code, \code{hours\_since(x) <= N}. Do not ask it. & Does not check the choice. \code{date()} gives None for the \code{T} form. \\
Do not write \code{args and args[\textquotesingle{}k\textquotesingle{}] > 5}. & Gives the blocking value at run time, because \code{args} is not True or False. \\
Inside a helper, do not catch errors. A raised error already blocks. A caught error hides the fault. & The helper checker allows \code{try}. Code cannot catch a helper that hides its error (section~7, row~5). \\
Do not change a helper's arguments later. Every path of a helper used as a test returns True or False. & Does not check the paths. A test value that is not True or False gives the blocking value. \\
Make \code{second} differ from \code{ask} and be shorter than the whole question. & Stage~2 logs a wording warning. The question stays. \\
\bottomrule
\end{xltabular}
```
Notes for the implementer: the old paragraph `The prompt asks the model to use an item that reads ... only for actions that have an argument k.` and the old `Two more jobs of code on a draft.` paragraph are inside the replaced range. They are gone on purpose: their facts are in the new block.

### G2.14 Check of the prompt-line count (SA-43)
No edit. After G2.8, G2.11 and G2.13, `grep -c "The prompt asks" sec_4.tex` should be at most 6 (line 46, the table cell at line 106, the skip lines of G2.2, the try line of G2.10, the table head). Report the count.

### G2.15 Reference box at the end of the section (SA-43, ruling r6)
Source: ruling r6; the word lists are the old rows of G2.12, unchanged.
Anchor: the last line of the file (line 466), old:
```
An abort writes ``aborted'' to the build summary and raises the error again.
```
New:
```
An abort writes ``aborted'' to the build summary and raises the error again.

% block 4.11 [F]: reference lists of the helper checker (ruling r6: no appendix file; lists moved from the Helpers table)
\begin{v5box}
\small
\textbf{Reference: the helper checker's word lists.}

\smallskip
\textbf{Refused names.} \code{\_\_import\_\_} \code{breakpoint} \code{builtins} \code{compile} \code{delattr} \code{dir} \code{eval} \code{exec} \code{exit} \code{getattr} \code{globals} \code{help} \code{id} \code{importlib} \code{input} \code{locals} \code{memoryview} \code{object} \code{open} \code{os} \code{print} \code{quit} \code{setattr} \code{subprocess} \code{super} \code{sys} \code{type} \code{vars}.

\smallskip
% not on sheet: .os .sys .subprocess are in the helper checker's deny list, not in the prompt's list
\textbf{Refused attributes.} Any that starts with \code{\_}, \code{co\_}, \code{f\_}, \code{gi\_}, \code{cr\_}, \code{ag\_} or \code{tb\_}. And \code{.choice} \code{.choices} \code{.ctime} \code{.format} \code{.format\_map} \code{.func\_closure} \code{.func\_code} \code{.func\_globals} \code{.getrandbits} \code{.gmtime} \code{.localtime} \code{.monotonic} \code{.mro} \code{.now} \code{.os} \code{.perf\_counter} \code{.process\_time} \code{.randint} \code{.random} \code{.randrange} \code{.shuffle} \code{.sleep} \code{.strftime\_now} \code{.subprocess} \code{.sys} \code{.time} \code{.time\_ns} \code{.today} \code{.uniform} \code{.urandom} \code{.utcnow} \code{.with\_traceback}. Assigning to or deleting an attribute is refused, such as \code{math.pi = 0} or \code{datetime.datetime = datetime.date}.

\smallskip
\textbf{Allowed builtins.} \code{abs} \code{all} \code{any} \code{bool} \code{dict} \code{divmod} \code{enumerate} \code{filter} \code{float} \code{int} \code{isinstance} \code{len} \code{list} \code{map} \code{max} \code{min} \code{range} \code{reversed} \code{round} \code{set} \code{sorted} \code{str} \code{sum} \code{tuple} \code{zip}, and the error classes \code{Exception} \code{ValueError} \code{TypeError} \code{KeyError} \code{IndexError} \code{AttributeError} \code{OverflowError} \code{ZeroDivisionError}.
\end{v5box}
```

### G2 done check
- `grep -c 'hours\\_since' sec_4.tex` gives at least 4 (intro, function row, run-time row, prompt table).
- `grep -n "both set or both null (see\|rewrites an O tool name\|No check catches a wrong tool name\|are both allowed\|A skip is a code expression\|Two more jobs" sec_4.tex` is empty.
- `grep -n "iff" sec_4.tex` shows no "subtype iff exception\_of" claim.
- `grep -n "record-free" sec_4.tex` hits (G2.3, G2.9). `grep -n 'key\\_arg\\_resolved' sec_4.tex` hits.
- `grep -n "What the prompt asks, and what code checks\|Reference: the helper checker" sec_4.tex` gives both.
- `grep -n "^Refused names &\|^Refused attributes &" sec_4.tex` is empty.
- `grep -c "begin{figure}" sec_4.tex` gives 1. The checks table has the head `Check / What it reads / On failure`.
- Test compile is clean for `sec_4.tex`. No overfull table on its PNG pages. The chunk-loop figure fits the text width.

---

## Group G3: `RR/report/full/sec_5.tex`

Issues: SA-01 (report), SA-13 (report), SA-44 (page 16 box), F7.

### G3.1 Example box: fact part a, and the cramped "Written by" column (SA-13, F7, SA-44 page 16)
Source: `stage2.md` B15 (source by what the expression reaches), B16 (a code item's part holds its `expr`); `fact_eval.md` B30 (a code item name runs its expr). Layout: SA-44 ("p16 box cramped, Written by column"), handed to R2 by the R3 concretizer (`edits_R3.md`, d6b6a12).
Change: the part a cell is reworded. Columns go from `L{4.6cm}Y L{2.0cm}` to `L{3.0cm}Y L{3.4cm}`. Small skips separate the box parts, so the table rules no longer touch the text. Words are otherwise unchanged. Checked by a test compile of the box alone: no overfull box, "model, copied by code" wraps once.
Anchor: lines 24-50, the whole figure from `\begin{figure}[H]` after `% block 5.2 [S]` to its `\end{figure}`. Old (exact):
```
\begin{figure}[H]
{\tcbset{v5base/.append style={unbreakable}}%
\begin{v5box}
\textbf{The baggage rule as the guard reads it}, as compiled in the test.

\textbf{The rule}, in the rule file:\\
\code{update\_reservation\_baggages IMPLIES}\\
\code{\ \ (baggage\_update\_count\_correct)}

\textbf{Fact} \code{baggage\_update\_count\_correct}, in the fact file:

\begin{tabularx}{\linewidth}{@{}L{4.6cm}Y L{2.0cm}@{}}
\toprule
\hd{Field} & \hd{Value} & \hd{Written by} \\
\midrule
fact part a & Read from the database. Its expression is the code item's expression from section 4. & model \\
combine & a: the fact is the value of fact part a. & code \\
blocking value & false & code \\
missing-row value & false & code \\
sentences & the ids of the three baggage sentences & model, copied by code \\
rules & the guard's number for this rule & code \\
\bottomrule
\end{tabularx}

\textbf{Rule table:} the fact blocks when it is false.
\end{v5box}}
\end{figure}
```
New:
```
\begin{figure}[H]
{\tcbset{v5base/.append style={unbreakable}}%
\begin{v5box}
\textbf{The baggage rule as the guard reads it}, as compiled in the test.
\par\smallskip
\textbf{The rule}, in the rule file:\\
\code{update\_reservation\_baggages IMPLIES}\\
\code{\ \ (baggage\_update\_count\_correct)}
\par\smallskip
\textbf{Fact} \code{baggage\_update\_count\_correct}, in the fact file:\par\smallskip
\begin{tabularx}{\linewidth}{@{}L{3.0cm}Y L{3.4cm}@{}}
\toprule
\hd{Field} & \hd{Value} & \hd{Written by} \\
\midrule
fact part a & Runs the code item's expression from section~4 at each check. The expression reads the database, so the part's source is \code{database}. & model \\
combine & a: the fact is the value of fact part a. & code \\
blocking value & false & code \\
missing-row value & false & code \\
sentences & the ids of the three baggage sentences & model, copied by code \\
rules & the guard's number for this rule & code \\
\bottomrule
\end{tabularx}
\par\medskip
\textbf{Rule table:} the fact blocks when it is false.
\end{v5box}}
\end{figure}
```

### G3.2 Stubs: causes as a table, and question parts (SA-13, F7)
Source: `stage2.md` B16, B17, B18, B19 [AR-C2-R2], B31 [AR-C3-R6], B32, B33, B35, B37, B38, B39; `PC/v5/stage2/__init__.py`:81-120 (reason texts); `fact_eval.md` B19a [AR-C3-R6].
Anchor (lines 59-62), old:
```
\textbf{Stubs.}
A stub compiles to a fact with one fact part.
That part always gives the blocking value.
A fact whose expression reaches a stub, at any depth, compiles as a stub whole.
```
New:
```
\textbf{Stubs.}
% stage2.md B18, B19, B32, B33, B35, B37, B38, B39; reason texts from stage2/__init__.py
A stub compiles to a fact with one fact part.
That part always gives the blocking value.
A stub can come from Stage~1, or Stage~2 can make one.
The table gives each cause.

\begin{xltabular}{\linewidth}{@{}Y L{5.4cm}@{}}
\toprule
\hd{Cause} & \hd{Reason in the fact file} \\
\midrule
\endhead
The item or subtype is already a stub from Stage~1. & Its Stage~1 reason. \\
The fact reaches a Stage~1 stub, at any depth. & \code{reaches broken <name>} \\
The item's skip reaches a question item. & \code{skip reads a question} \\
One part reaches two or more question items, or two parts each reach one. & \code{reaches several questions} \\
A field or subtype the fact reads cannot be tied to exactly one record of the rule's call. & \code{unbound name} \\
A condition name is not an O item or subtype. & \code{unknown name} \\
A cleared skip kept a value that equals the fact's blocking value. & \code{kept skip value is blocking} \\
The fact reaches a Stage~2 stub from the rows above. & \code{reaches stub <name>} \\
\bottomrule
\end{xltabular}

A rule that reads a stub stays, so it blocks its action.
A rule on \code{respond} that reads a Stage~2 stub is dropped instead, because a stub would block every reply (section~7).

\textbf{Question parts.}
% stage2.md B16, B17, B19 (AR-C2-R2), B31 (AR-C3-R6); fact_eval.md B19a, B30
A fact has at most one question part.
A question item's own fact has part \code{a}, which asks the question.
With a skip, part \code{b} runs the skip first.
The combine is then \code{b OR a} for a skip value of true, and \code{NOT b AND a} for false.
A code item or subtype can also reach one question item \code{q}.
Its part then has the source \code{question}.
It still runs its own expression.
Inside that expression, the name \code{q} reads the answer: yes is True, no is False.
An unclear answer blocks such a fact, even when \code{q} lets an unclear answer through.
Reason: only the facts of \code{q} itself carry that permission.
```

### G3.3 Exceptions: fold table (SA-01, F1)
Source: `ar_rulings_part4.md` R2 (:37-41); `stage2.md` B9 (null subtype valid only on a record-free action, else `broken exception`), B10 (both fold forms; two exceptions nest left to right).
Anchor (lines 64-66), old:
```
\textbf{Exceptions.}
Stage~2 rewrites the condition of each exception's parent rule to this:\par\nopagebreak[4]\smallskip
\code{(parent condition) OR (subtype AND (exception condition))}
```
New:
```
\textbf{Exceptions.}
% stage2.md B9, B10 (ar_rulings_part4 R2)
Stage~2 rewrites the condition of each exception's parent rule.
The form depends on the exception's subtype.\par\nopagebreak[4]\smallskip

\begin{tabularx}{\linewidth}{@{}L{4.4cm}Y@{}}
\toprule
\hd{Exception subtype} & \hd{Parent condition after the rewrite} \\
\midrule
set & \code{(parent condition) OR (subtype AND (exception condition))} \\
null, only on a record-free action (section~4) & \code{(parent condition) OR (exception condition)} \\
\bottomrule
\end{tabularx}

Two exceptions on one parent nest left to right.
A null subtype on any other action fails the check.
Stage~2 then drops the exception, and the parent stays in force.
```

### G3.4 Waiver sentence covers both forms (SA-01, F1)
Source: `stage2.md` B10.
Anchor (line 77), old:
```
In this form, an exception waives the parent's whole condition for its subtype.
```
New:
```
In both forms, an exception waives the parent's whole condition.
With a subtype, it does so for that subtype.
With a null subtype, it does so whenever its own condition holds.
```

### G3 done check
- `grep -n "Read from the database\|L{4.6cm}Y L{2.0cm}" sec_5.tex` is empty.
- `grep -n "reaches several questions\|skip reads a question\|unbound name" sec_5.tex` gives 3 hits.
- `grep -n "record-free" sec_5.tex` hits. `grep -n "OR (exception condition)" sec_5.tex` hits.
- `grep -n "iff" sec_5.tex` is empty.
- Test compile is clean for `sec_5.tex`. The two new tables fit the text width on the PNG.

---

## Amendment rows (for LOG)

None. R2 edits report text only. No contract row changes.

## Notes for the lead

- SA-18 wording: `fixes_general.md` says "a code item with an int value can be a condition name". Code at 77c128e accepts a non-bool value only where a code item is read by name inside another expression (`fact_eval.py`:280, `allow_value=True`). A condition name still needs True or False. G2.6 follows code.
- F11 (skip): code does enforce one half of the prompt rule. Stage 2 stubs an item whose skip reaches a question item (`stage2.md` B18). G2.2 and the G2.13 table say so. The other half (a skip is one name) is prompt only.
- F6 (events): the old sec_4 claim "code rewrites an O tool name to the tool's real name" was stale since A2-X52. G2.13 removes it. R3 owns the matching `sec_7` row 4.
- `fig/oslice.tex`: no edit needed.
- No "no source" items.
