# Edits R3: report run side (2026-12-19)

Input: `fixes_general.md` sections 1, 2, 3 (R3), 5. Paths: RR = `v5_architechture/rule_building/`. All files below are under `RR/report/`.
Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`.

## How to apply

- Each edit: find the **old** text exactly once in the file. Replace it with the **new** text. An empty **new** means delete the old text.
- Apply edits in the order listed. Old text is copied from HEAD. If an anchor is not found once, stop and report it. Do not guess.
- No code, no tests, no other files. Commit only your group's files by name: `git add <files> && git commit -m "Spec fix R3: <group>"`. Never `git add -A`. If `.git/index.lock` exists, wait 10 s and retry.
- Test compile: `cd RR/report && mkdir -p /tmp/specfix_r3 && pdflatex -interaction=nonstopmode -halt-on-error -output-directory=/tmp/specfix_r3 report_full.tex`. Do not write `report_full.pdf` in the repo.
- All edits were applied to a copy of HEAD and compiled by the concretizer: exit 0, 0 overfull boxes. Layout was checked on the rendered pages.

## Groups

| group | files | edits | Sonnet |
|---|---|---|---|
| A | `full/sec_6.tex`, `fig/runtime.tex`, `fig/window.tex` | A1-A9 | 1 |
| B | `full/sec_7.tex` | B1-B12 | 1 |

Groups touch different files. They can run in parallel. Each compiles the whole report, so a compile error in the other group's file is not yours: report it.

## Shared facts used

- F2 (window cases, cap 12,000, `window_type`): edits A5-A7, A9. Code also widens a mention window for an agent quote (W1), and caps W1 at 12,000. Both are stated (CR concretizer note, `window.py` `widen`).
- F3 (exit table 2, 3, 6): edits B1, B10, B11.
- F4 (quote check on one message): edit A7.
- F6 (`events()` names): edits B1, B5.
- F8 (stand-ins answered, not paid models): edit A1.
- F12 (several calls per message): edit A8.

## Group A: sec_6.tex, fig/runtime.tex, fig/window.tex

### A1. `full/sec_6.tex`

Issues: SA-45. Source: final_report.tex:25-36, 125-160 (F8); guard.md B21.

Old:

```latex
The figure shows the conversation and both checks.
```

New:

```latex
The figure shows the conversation and both checks.
It is one saved check from an earlier test (airline 5/0, check 11).
It shows how the guard reaches its decision.
It is not a measured result.
In stand-in runs 1 to 4, stand-in models answered the questions (section~8).
No paid model has answered them.
```

### A2. `fig/runtime.tex`

Issues: SA-45. Source: guard.md B21 (question still asked and logged).

Old:

```latex
  It reads only its window. No model answered it in the test.};
```

New:

```latex
  It reads only its window. It is still asked and logged. The figure leaves out its answer: the baggage rule blocks the call either way.};
```

### A3. `fig/runtime.tex`

Issues: SA-45. Source: wording only.

Old:

```latex
The window of the confirmation question is worked out from the window rule: the test did not save it.
```

New:

```latex
The window of the confirmation question is worked out from the window rule: the saved check did not store it.
```

### A4. `full/sec_6.tex`

Issues: SA-44. Source: window.md key filter; PC/v5/window.py key_ok (lines 75-85).

Old:

```latex
A match id is ignored when one of three tests holds.
It is shorter than 4 characters.
Or it has letters only (no digit, ``\_'' or ``-'') and is not all upper case.
Or it is in the system's word list, when the machine has one.
So ``refund'' and ``Premium'' count as words.
But ``ABCDEF'', ``BK7731'' and ``mia\_li\_3468'' count as ids.
With no word list, the first two tests alone decide.
```

New:

```latex
A match id is ignored when one of three tests in the table holds.

\begin{tabularx}{\linewidth}{@{}L{6.4cm}Y Y@{}}
\toprule
\hd{Ignored when the id \ldots} & \hd{Ignored} & \hd{Kept} \\
\midrule
is shorter than 4 characters & ``L1'' & ``BK7731'' \\
has letters only (no digit, ``\_'' or ``-'') and is not all upper case & ``refund'', ``Premium'' & ``ABCDEF'', ``mia\_li\_3468'' \\
is in the system's word list, case ignored, when the machine has one & ``GOLD'' (the word ``gold'') & ``ABCDEF'' \\
\bottomrule
\end{tabularx}
\smallskip

With no word list, the first two tests alone decide.
```

### A5. `full/sec_6.tex`

Issues: SA-02. Source: window.md B50, B50w, B50x, B51, constants (WIDE_CHARS); questions.md B41; ar_rulings_part4.md R4 (W1, W2); PC/v5/window.py:225-306, questions.py:208-211; commit 83b25f9 (P4-R2).

Old:

```latex
\item \textbf{Fallback.}
With no mention, code uses the \emph{fallback window}: the last agent message and the last 2 user turns.
There is no retry window then.
\end{enumerate}

The figure below shows the window rule in three cases.
Panel 3 is the example.
```

New:

```latex
\item \textbf{Fallback.}
With no mention, code uses the \emph{fallback window}.
There is no retry window then.
The fallback window has three cases (table below).
It takes its messages from all user and agent messages after the floor, not only the last 8.
\end{enumerate}

\textbf{The three window cases.}
The base case is the fallback rule of step~6.
Two cases add messages to a window.
Each adds them newest first.
It stops at the first message that does not fit under the cap.
The cap is 12,000 characters of added text.
The base messages are always kept and do not count toward the cap.
No window holds a tool call or a tool output, in any case.
The guard logs the case as \code{window\_type}, next to \code{window\_kind} (mention, fallback or empty).

\begin{xltabular}{\linewidth}{@{}L{1.7cm}Y Y L{1.5cm}L{2.5cm}@{}}
\toprule
\hd{Case} & \hd{When} & \hd{What the window holds} & \hd{Cap} & \hd{\code{window\_type}} \\
\midrule
\endhead
Base & No mention, and neither row below applies. & The last agent message and the last 2 user messages after the floor. & none & \code{generic\_v5} \\
Wide chat & No mention, and the pending call is a write with no argument that refers to a type (today: transfer). No message can ever mention such a call's match ids. & The base messages, plus earlier user and agent messages after the floor. & 12,000 characters & \code{wide\_chat} \\
Wide agent & The question quotes the agent. The window was found by a mention or is a fallback. Never for a reply step. Never on top of wide chat. & The first window and the retry window, each plus agent messages after the floor. & 12,000 characters & \code{wide\_agent} \\
\bottomrule
\end{xltabular}

A mention window that is not widened is also logged as \code{generic\_v5}.
A question that quotes the user, or either speaker, is never widened.

The figure below shows the window rule.
Strip 1 is a window found by a mention.
Strip 2 shows the three fallback cases.
Strip 3 is the example.
```

### A6. `full/sec_6.tex`

Issues: SA-02. Source: questions.md B41 (ask calls widen first); window.py widen.

Old:

```latex
It uses a wider window, the item's shorter second wording (its \code{second} field), or both.
```

New:

```latex
It uses a wider window, the item's shorter second wording (its \code{second} field), or both.
For a question that quotes the agent, code widens both windows before call~1 (wide agent, above).
```

### A7. `full/sec_6.tex`

Issues: SA-02. Source: ruling U5 (F4); questions.py quote_ok on the read window.

Old:

```latex
The quote of a yes must appear word for word inside one message of the item's speaker (section~4), in the window that call read.
```

New:

```latex
The quote of a yes must appear word for word inside one message of the item's speaker (section~4), in the window that call read.
Code checks only that one message.
No check over the whole window runs first.
In a widened window, the quote may come from an added message.
```

### A8. `full/sec_6.tex`

Issues: SA-16, SA-44. Source: guard.md B24 (D1-D5), B27, check table row unknown_tool (AR-C2-R1, U4); conversation B6 / AR-C4-R10; vendor/tgr/repro_online/episode.py:95-190 at HEAD (step-limit reply, n_exec counts replies too); plan_multicall.md D1-D6.

Old:

```latex
\textbf{Where the live database comes from.}
Online, the guard reads the environment's own database.
If one assistant message holds several tool calls, the loop checks them one at a time, in order.
The guard reads the database again right before each call runs, so a later call sees the effect of an earlier one.
A call after a blocked call is not run.
% updated 2026-12-19, R5-loop
The environment is the program that holds the domain's database and runs its tools.

Offline, the guard checks a saved conversation.
Code recreates the database by replaying the saved conversation's tool calls with the environment's own tool code.

A domain with no environment package gets an empty database.
``No package'' means the domain's environment folder does not exist.
The guard then holds only the objects shown in the messages.
Any other load error stops the guard with an error.
A missing file inside an existing environment package is such an error.
```

New:

```latex
\Needspace{16\baselineskip}
\textbf{Where the live database comes from.}
The \emph{environment} is the program that holds the domain's database and runs its tools.
The guard gets its database from one of three sources.

\begin{center}
\begin{tikzpicture}[node distance=6mm and 5mm]
\node[data,text width=4.5cm] (on1) {\textbf{Online}\\ the environment's own database};
\node[data,text width=4.5cm,right=of on1] (off1) {\textbf{Offline}\\ a saved conversation};
\node[data,text width=4.5cm,right=of off1] (np1) {\textbf{No package}\\ the domain's environment folder does not exist};
\node[code,text width=4.5cm,below=of on1] (on2) {read again right before each call runs};
\node[code,text width=4.5cm,below=of off1] (off2) {replay the saved tool calls with the environment's own tool code};
\node[code,text width=4.5cm,below=of np1] (np2) {start from an empty database};
\node[data,text width=4.5cm,below=of on2] (on3) {live database: a later call sees the effect of an earlier one};
\node[data,text width=4.5cm,below=of off2] (off3) {recreated database};
\node[data,text width=4.5cm,below=of np2] (np3) {only the objects shown in the messages};
\foreach \a/\b in {on1/on2,on2/on3,off1/off2,off2/off3,np1/np2,np2/np3} \draw[arr] (\a)--(\b);
\end{tikzpicture}
\end{center}

Online, the guard reads the environment's own database.
It reads it again right before each call runs.
So a later call sees the effect of an earlier one.

Offline, the guard checks a saved conversation.
Code recreates the database by replaying the saved conversation's tool calls with the environment's own tool code.

A domain with no environment package gets an empty database.
``No package'' means the domain's environment folder does not exist.
The guard then holds only the objects shown in the messages.
Any other load error stops the guard with an error.
A missing file inside an existing environment package is such an error.

% block 6.8 [F]
\textbf{Several calls in one message, and other quiet cases.}
One assistant message can hold several tool calls.
The online loop checks them one at a time, in order.
Every call gets exactly one reply, in call order.
The table gives the cases the loop handles without a rule.
Here \emph{k} is the number of the call that stopped the message, counted from 1.

\begin{xltabular}{\linewidth}{@{}L{5.0cm}Y@{}}
\toprule
\hd{Case} & \hd{What happens} \\
\midrule
\endhead
A call after a blocked call & Not run. Its reply is ``not run: call k was blocked''. \\
A call whose arguments are not valid JSON & Not run and not sent to the guard. Its reply starts with ``invalid arguments''. The calls after it get ``not run: call k was blocked''. It is not a guard block. The count of blocks in a row stays as it was. \\
A call after one that ends the episode & Not run. Its reply is ``not run: episode ended''. The loop stops. \\
A call after the step limit is reached & Not run. Its reply is ``not run: step limit reached''. The step limit counts executed steps: each call that ran and each reply that was sent. A blocked step never counts. \\
A call whose name is not an O tool, or a call named like the reply action \code{respond} & Blocked. The guard logs the reason \code{unknown\_tool}. A call named \code{respond} is not a reply. \\
An assistant message with no tool calls, also one with empty or no text & One reply step, action \code{respond}. It is checked like any reply. With no \code{respond} rule it is allowed, reason \code{no\_rule}. \\
Blocks in a row (the cap) & The loop counts per assistant message. A message with a blocked call adds 1. A message with none resets the count to 0. When the count has reached the cap, the next blocked call runs anyway. The count then restarts at 0. \\
\bottomrule
\end{xltabular}

The executed history holds only the calls that ran, with their replies.
Blocked calls and feedback go only to the messages the agent sees.
```

### A9. `fig/window.tex`

Issues: SA-02, SA-44. Source: window.md B50, B50w, B50x; ar_rulings_part4.md R4; questions.md B41.

Replace the whole file with this text (it keeps strip 1 and strip 3 as they are; strip 3 and the key move down in a `scope` with `yshift`):

```latex
% fig/window.tex (block 6.4, full version only): the window rule on a message timeline.
% Strips 1 and 2 are schematic. Strip 2 shows the three fallback cases (window.md B50, B50w, B50x; R4 in ar_rulings_part4.md). Strip 3 is the example call (the confirmation question, check 11): no floor; window rebuilt from the rule.
% Fragment: needs tikz with positioning, arrows.meta, calc.
\begin{center}
\begin{tikzpicture}[
  every node/.append style={execute at begin node={\hyphenpenalty=10000\exhyphenpenalty=10000}},
  wmsg/.style={draw=black!55,fill=black!6,minimum width=1.15cm,minimum height=0.75cm,inner sep=1pt},
  wold/.style={draw=black!25,fill=white,text=black!40,minimum width=1.15cm,minimum height=0.75cm,inner sep=1pt},
  wadd/.style={draw=v5amber,thick,fill=v5amber!25,minimum width=1.15cm,minimum height=0.75cm,inner sep=1pt},
  wcall/.style={draw=black!85,thick,fill=white,align=center,minimum width=1.3cm,minimum height=0.75cm,inner sep=2pt},
  wpend/.style={draw=black!85,very thick,fill=black!12,align=center,minimum width=1.5cm,minimum height=0.75cm,inner xsep=5pt,inner ysep=2pt},
  wid/.style={fill=v5amber!25,draw=v5amber,rounded corners=2pt,inner sep=1.5pt,anchor=south},
  wtitle/.style={anchor=south west,font=\bfseries,color=black!70,inner sep=0pt},
  wlab/.style={inner sep=1pt,align=left},
  wwin/.style={v5amber,very thick},
  wret/.style={v5amber,thick,dashed},
]
% ---------- strip 1: schematic, an update call with a floor ----------
\node[wtitle] at (-0.6,1.95) {1. Schematic: a pending update call on one id};
\node[wold] (p1) at (0,0) {agent};
\node[wlab,anchor=south,color=black!45,align=center] at ($(p1.north)+(0,0.05)$) {never\\ read};
\node[wcall] (f) at (1.4,0) {earlier\\ call};
\draw[black!85,very thick] (2.2,-0.6)--(2.2,0.6);
\node[wlab,anchor=north east,text width=3.0cm,align=right] at (2.1,-0.6) {\textbf{floor}: the last successful call of the same tool on the same id};
\node[wold] (o1) at (2.95,0) {user};
\node[wlab,anchor=south,color=black!45,align=center] at ($(o1.north)+(0.2,0.05)$) {not\\ searched};
\foreach \r/\m [count=\i] in {agent/0,user/0,agent/1,user/0,agent/0,user/0,agent/1,user/0}{
  \node[wmsg] (a\i) at ({4.25+(\i-1)*1.3},0) {\r};
  \ifnum\m=1 \node[wid] at (a\i.north) {id}; \fi
}
\node[wpend] at (14.75,0) {pending\\ call};
\draw[black!70,thick] ($(a1.north west)+(0,0.55)$)--++(0,0.2)-|($(a8.north east)+(0,0.55)$);
\node[wlab,anchor=south] at ($(a1.north west)!0.5!(a8.north east)+(0,0.8)$) {the last 8 user and agent messages after the floor (tool calls left out)};
\draw[wwin] ($(a6.south west)+(0,-0.15)$)--++(0,-0.25)-|($(a8.south east)+(0,-0.15)$);
\node[wlab,anchor=north east,color=v5amber,text width=7.0cm,align=right] at ($(a8.south east)+(0,-0.5)$) {\textbf{window}: from one message before the latest mention, up to now};
% ---------- strip 2: schematic, no mention, three cases ----------
\node[wtitle] at (-0.6,-3.6) {2. Schematic: no message names the id. Three cases.};
% 2a: base fallback (B50)
\node[wlab,anchor=south west] at (-0.6,-4.25) {\textbf{2a.} Base case. Logged as \code{generic\_v5}.};
\draw[black!85,very thick] (3.45,-5.25)--(3.45,-4.35);
\node[wlab,anchor=east] at (3.35,-4.80) {floor};
\foreach \r/\st [count=\i] in {agent/2,user/2,agent/2,user/2,agent/2,user/2,agent/2,user/2}{
  \ifnum\st=0 \node[wold] (b\i) at ({4.25+(\i-1)*1.3},-4.80) {\r}; \fi
  \ifnum\st=1 \node[wadd] (b\i) at ({4.25+(\i-1)*1.3},-4.80) {\r}; \fi
  \ifnum\st=2 \node[wmsg] (b\i) at ({4.25+(\i-1)*1.3},-4.80) {\r}; \fi
}
\node[wpend] at (14.75,-4.80) {pending\\ call};
\draw[wwin] ($(b6.south west)+(0,-0.15)$)--++(0,-0.25)-|($(b8.south east)+(0,-0.15)$);
\node[wlab,anchor=north east,color=v5amber,text width=12.5cm,align=flush right] at ($(b8.south east)+(0,-0.5)$) {\textbf{fallback window}: the last agent message and the last 2~user turns};
% 2b: a write with no id argument (W2, B50w)
\node[wlab,anchor=south west] at (-0.6,-7.25) {\textbf{2b.} The pending call is a write with no id argument, such as transfer. Logged as \code{wide\_chat}.};
\draw[black!85,very thick] (3.45,-8.25)--(3.45,-7.35);
\node[wlab,anchor=east] at (3.35,-7.80) {floor};
\foreach \r/\st [count=\i] in {agent/0,user/0,agent/1,user/1,agent/1,user/2,agent/2,user/2}{
  \ifnum\st=0 \node[wold] (d\i) at ({4.25+(\i-1)*1.3},-7.80) {\r}; \fi
  \ifnum\st=1 \node[wadd] (d\i) at ({4.25+(\i-1)*1.3},-7.80) {\r}; \fi
  \ifnum\st=2 \node[wmsg] (d\i) at ({4.25+(\i-1)*1.3},-7.80) {\r}; \fi
}
\node[wpend] at (14.75,-7.80) {pending\\ call};
\draw[wwin] ($(d6.south west)+(0,-0.15)$)--++(0,-0.25)-|($(d8.south east)+(0,-0.15)$);
\node[wlab,anchor=north east,color=v5amber,text width=12.5cm,align=flush right] at ($(d8.south east)+(0,-0.5)$) {\textbf{wide chat}: the base messages plus earlier messages, newest first, up to 12,000 characters. The two oldest do not fit.};
% 2c: a question that quotes the agent (W1, B50x)
\node[wlab,anchor=south west] at (-0.6,-10.25) {\textbf{2c.} The question quotes the agent. Logged as \code{wide\_agent}.};
\draw[black!85,very thick] (3.45,-11.25)--(3.45,-10.35);
\node[wlab,anchor=east] at (3.35,-10.80) {floor};
\foreach \r/\st [count=\i] in {agent/1,user/2,agent/1,user/2,agent/1,user/2,agent/2,user/2}{
  \ifnum\st=0 \node[wold] (e\i) at ({4.25+(\i-1)*1.3},-10.80) {\r}; \fi
  \ifnum\st=1 \node[wadd] (e\i) at ({4.25+(\i-1)*1.3},-10.80) {\r}; \fi
  \ifnum\st=2 \node[wmsg] (e\i) at ({4.25+(\i-1)*1.3},-10.80) {\r}; \fi
}
\node[wpend] at (14.75,-10.80) {pending\\ call};
\draw[wwin] ($(e6.south west)+(0,-0.15)$)--++(0,-0.25)-|($(e8.south east)+(0,-0.15)$);
\node[wlab,anchor=north east,color=v5amber,text width=12.5cm,align=flush right] at ($(e8.south east)+(0,-0.5)$) {\textbf{wide agent}: the base messages plus every agent message after the floor, same cap. A mention window widens the same way.};
% ---------- strip 3: the example call (moved down by the strip 2 rows) ----------
\begin{scope}[yshift=-5.55cm]
\node[wtitle] at (-0.6,-7.85) {3. The example: the confirmation question at the bag-update call on FQ8APE};
\foreach \r/\m [count=\i] in {user/0,agent/0,user/0,agent/1,user/0,agent/1,user/0}{
  \node[wmsg] (c\i) at ({13.35-(7-\i)*1.3},-9.00) {\r};
  \ifnum\m=1 \node[wid,font=\ttfamily\fontsize{11.5}{13}\selectfont] at (c\i.north) {FQ8APE}; \fi
}
\node[wpend] at (14.75,-9.00) {pending\\ call};
\node[wlab,anchor=east,text width=4.0cm,align=right] at ($(c1.west)+(-0.25,0)$) {no earlier bag update on FQ8APE, so no floor};
\draw[wwin] ($(c5.south west)+(0,-0.15)$)--++(0,-0.25)-|($(c7.south east)+(0,-0.15)$);
\node[wlab,anchor=north east,color=v5amber] at ($(c7.south east)+(0,-0.5)$) {\textbf{window}, found by the window rule};
\draw[wret] ($(c3.south west)+(0,-1.25)$)--++(0,-0.25)-|($(c7.south east)+(0,-1.25)$);
\node[wlab,anchor=north east,color=v5amber] at ($(c7.south east)+(0,-1.6)$) {\textbf{retry window}, for call~2: from one message before the earliest mention};
% ---------- key ----------
\node[wlab,anchor=north west,text width=15.3cm] at (-0.6,-12.0) {%
  \tikz[baseline=-0.6ex]\node[wid,anchor=center]{id}; a message that names the pending call's id (step~3).\\
  \tikz[baseline=-0.6ex]\node[wadd,minimum width=0.6cm,minimum height=0.4cm,anchor=center]{}; a message added by widening (table below). The cap counts only these.\\
  Pale boxes: messages the rule does not read. In strip~1, one is before the floor and one is older than the last 8 messages. In strip~2b, the two oldest do not fit under the cap.};
\end{scope}
\end{tikzpicture}
\end{center}
```

### Done check, group A

Run in `RR/report/`.
- `grep -c '12,000' full/sec_6.tex` is at least 2. `grep -c 'wide..chat\|wide..agent' full/sec_6.tex` is at least 2. The tex form is `wide\_chat`, so the literal grep in `fixes_general.md` (`wide_chat`) does not hit; use this one.
- `grep -n "The three window cases\|Several calls in one message\|not run: step limit reached\|Where the live database" full/sec_6.tex`: 4 hits.
- `grep -n "CHECK\|iffalse\|updated 2026-12-19, R5-loop" full/sec_6.tex` is empty.
- `grep -n "No model answered\|the test did not" fig/runtime.tex` is empty.
- `grep -c "wadd" fig/window.tex` ≥ 4. `grep -n "yshift=-5.55cm" fig/window.tex` hits.
- Test compile exits 0. `grep -c Overfull /tmp/specfix_r3/report_full.log` is 0.
- Look at the window figure page and the live-database page (`pdftoppm -r 60`). No text overlaps. The heading "Where the live database comes from" sits on the same page as its diagram.

## Group B: sec_7.tex

### B1. `full/sec_7.tex`

Issues: SA-44, SA-06, SA-12. Source: build.md exit table (codes 2, 3); PC/v5/build.py:305-345; PC/v5/formula/check.py:326-334 (F6); guard.md check table unknown_tool (AR-C2-R1).

Old:

```latex
\textbf{What code checks.}
\begin{itemize}
\item In the build, a broken draft part becomes a stub or is dropped. A fault tied to no single part loses the whole chunk (table below).
\item A backend or network error stops the build (sections 3 and 4). It never counts as a drop.
\item At run time, a fault in an expression or a helper gives the blocking value. Examples: a missing record, a missing field read with \code{x[\textquotesingle k\textquotesingle]}, arithmetic on \code{None}, division by zero, a helper that raises. Section~4 lists every case.
\item A question fact blocks when no backend is set up to answer questions. A missing \code{on\_unclear} setting counts as block. So does a bad one (table below).
\item On the empty database (section~6), a read that needs a record takes the blocking value.
\item Gates at the end of the build fail it on too many stubs, a dropped rule or a lost sentence (the last two are defined below). The end of this section gives the gates.
% full-only below (was block 7.5 [F]; cut for the short version)
\item A skip that fails its check never loosens a rule (section~4).
\item For a write tool with unknown effect, code does not know which row the call changes. So every fact that needs to know this takes the blocking value.
\item A question can have no stored allow value (section~6). Its uses may disagree on which answer allows. Or the allowing answer may not be known. Then an unclear answer blocks, even with \code{on\_unclear} set to allow. Any error on this path gives the blocking value.
% end full-only
\end{itemize}
```

New:

```latex
\textbf{What code checks.}
In the build:
\begin{itemize}
\item A broken draft part becomes a stub or is dropped. A fault tied to no single part loses the whole chunk (table below).
\item A raw tool name inside \code{events()} that is not an O action makes the item a stub (section~4).
\item A skip that fails its check never loosens a rule (section~4).
\item A backend or network error stops the build with exit~2 (sections 3 and 4). It never counts as a drop.
\item A file answer that is missing, blank or stale stops the build with exit~3. The build is pending: it waits for the answer. It is not an abort.
\item Gates at the end of the build fail it on too many stubs, a dropped rule or a lost sentence (the last two are defined below). The end of this section gives the gates.
\end{itemize}
At run time:
\begin{itemize}
\item A fault in an expression or a helper gives the blocking value. Examples: a missing record, a missing field read with \code{x[\textquotesingle k\textquotesingle]}, arithmetic on \code{None}, division by zero, a helper that raises. Section~4 lists every case.
\item A question fact blocks when no backend is set up to answer questions. A missing \code{on\_unclear} setting counts as block. So does a bad one (table below).
\item On the empty database (section~6), a read that needs a record takes the blocking value.
\item For a write tool with unknown effect, code does not know which row the call changes. So every fact that needs to know this takes the blocking value.
\item A question can have no stored allow value (section~6). Its uses may disagree on which answer allows. Or the allowing answer may not be known. Then an unclear answer blocks, even with \code{on\_unclear} set to allow. Any error on this path gives the blocking value.
\item A call whose name is not an O tool, or a call named \code{respond}, is blocked with the reason \code{unknown\_tool} (section~6).
\end{itemize}
```

### B2. `full/sec_7.tex`

Issues: SA-48. Source: dead short-version marker.

Old:

```latex
% full-only below (was block 7.5 [F]; cut for the short version)
\item A write with unknown effect takes its floor
```

New:

```latex
\item A write with unknown effect takes its floor
```

### B3. `full/sec_7.tex`

Issues: SA-48. Source: dead short-version marker.

Old:

```latex
The step then goes through.
% end full-only
\end{itemize}
```

New:

```latex
The step then goes through.
\end{itemize}
```

### B4. `full/sec_7.tex`

Issues: SA-47. Source: stale: row 4 has a build check now, check.py:326-334.

Old:

```latex
% CV list 3. Build checks for rows 3 and 4 are held for the user; not part of this design.
```

New: (delete the old text)

### B5. `full/sec_7.tex`

Issues: SA-12. Source: F6: PC/v5/formula/check.py:326-334; prompt.py P8, P11 item 4.

Old:

```latex
4 & A wrong tool name inside \code{events()} & The list is always empty. & Use O's log-event item. A raw name must be an O action name. \\
```

New:

```latex
4 & A wrong tool name inside \code{events()} that is still an O action & The list is about the wrong tool. A name that is not an O action is caught: the item becomes a stub. & Use O's log-event item. A raw name must be the right O action name. \\
```

### B6. `full/sec_7.tex`

Issues: SA-47. Source: prompt.py _P7 (Known limits), P11 items 6-7, PROMPT_VERSION s1-6.

Old:

```latex
Nothing raises. The first needs a domain that stores numbers as text. & The prompt's language section states both facts. \\
7 & \code{date(x) == today} & Always False. \code{date()} gives midnight. \code{today} has a clock time. & The prompt's language section states this fact. \\
```

New:

```latex
Nothing raises. The first needs a domain that stores numbers as text. & The prompt's known-limits block states both facts. \\
7 & \code{date(x) == today} & Always False. \code{date()} gives midnight. \code{today} has a clock time. & The prompt's known-limits block states this fact. \\
```

### B7. `full/sec_7.tex`

Issues: SA-48, SA-47. Source: dead block; lost chunk keeps its one definition in block 7.3.

Old:

```latex
% block 7.2 [S]
% Short version only. The full version replaces this block with 7.3, so it is switched off here.
% CHECK: compare each row with the code once the drop gate (exit 6) is built.
\iffalse
A \emph{dropped rule} is a rule that failed code's checks and was removed.
It no longer checks its action.
A \emph{lost chunk} is a chunk whose draft has a fault tied to no single part.
Its whole draft is dropped.
Its sentences are listed.

\begin{tabularx}{\linewidth}{@{}L{4.4cm}Y@{}}
\toprule
\hd{Failure} & \hd{What happens} \\
\midrule
Broken item & It becomes a stub. \\
Rule that reads a stub & Kept, so it blocks. A rule on the reply action is dropped and listed instead. \\
Unknown tool effect & Code does not know which row the call changes. So every fact that needs to know this takes the blocking value. Its floor is the last successful call of the same tool, with any arguments (section~6). \\
Fault at run time, such as a missing record & Blocking value. An empty window answers ``no''. \\
Broken rule & Dropped and listed. The build fails. \\
Fault tied to no single part & The chunk is lost. Its sentences are listed. The build fails. \\
\bottomrule
\end{tabularx}
\fi
```

New: (delete the old text)

### B8. `full/sec_7.tex`

Issues: SA-47. Source: stale: exit 6 gate built (build.py _gates:250-276).

Old:

```latex
% CHECK: compare the last column with the code once the drop gate (exit 6) is built.
```

New: (delete the old text)

### B9. `full/sec_7.tex`

Issues: SA-47. Source: stale comment.

Old:

```latex
% block 7.4 [S]
% CHECK: compare with the code once the drop gate (exit 6) is built.
```

New:

```latex
% block 7.4 [S]
```

### B10. `full/sec_7.tex`

Issues: SA-06, SA-47, SA-46 (v4 validators void). Source: build.md exit table + B1, B3 [A1-X3, A1-X15]; PC/v5/build.py:114, 134, 250-345, 365-414, 477-496 (69e288d: TAU_BENCH_DIR before clear); ruling r3.

Old:

```latex
% block 7.6 [F]
% CHECK: compare with the code once the drop gate (exit 6) is built.
\textbf{Gates and reports.}
The gates run when the build reaches its end.
A gate fails the build.
A failed build still writes all its files.
It exits with the code below.
A build that stops early, such as on a backend error, never reaches the gates.

\noindent\begin{tabularx}{\linewidth}{@{}L{1.0cm}Y@{}}
\toprule
\hd{Exit} & \hd{The build ends this way when} \\
\midrule
0 & No gate below fires. \\
1 & The validators carried over from v4 report a problem in the compiled files. \\
5 & The stub rate is above the limit. The build prints \code{STUB RATE x\% above limit y\%}. \\
6 & A rule is dropped, a sentence is lost, the Stage~1 status is not ``complete'', or the build has 0 rules. \\
\bottomrule
\end{tabularx}
```

New:

```latex
% block 7.6 [F]
\textbf{Gates and reports.}
The gates run when the build reaches its end.
A gate fails the build.
A build that reaches the gates writes all its files, also when a gate fails it.
It exits with the code below.
A build that stops early never reaches the gates.
It exits with 2 or 3.
So 2 and 3 never combine with 1, 5 or 6.

\noindent\begin{tabularx}{\linewidth}{@{}L{1.0cm}Y@{}}
\toprule
\hd{Exit} & \hd{The build ends this way when} \\
\midrule
0 & No gate below fires. Only then does the build write \code{compiled/build\_ok.json}, as its last step. \\
1 & \code{stage2.check} or \code{ontology.validate} finds a problem in the compiled files, and no higher gate fires. \\
2 & The build stops early. Causes: bad arguments, \code{TAU\_BENCH\_DIR} not set, an environment that fails to load (no package included), an out folder that is not a build folder, a bad tags file, a backend or network error, a refused paid call, or an internal error. \\
3 & A file answer is missing, blank or stale. The build is \emph{pending}: it stops and waits for the answer. \\
5 & The stub rate is above the limit. The build prints \code{STUB RATE x\% above limit y\%}. \\
6 & A rule is dropped, a chunk is lost, the Stage~1 status is not ``complete'', or the build has 0 rules. \\
\bottomrule
\end{tabularx}
```

### B11. `full/sec_7.tex`

Issues: SA-06. Source: build.py:283-285 (before _clear), 365-414 (failed/pending flags, writes only when cleared), 477-483; build.md B3 [A1-X15, AR-G2-B1].

Old:

```latex
\item The build summary's \code{failed} is true for exit 1, 5 and 6. The build summary lists \code{exit\_code} and every reason.
\item A build first deletes the old O, rule list, compiled files and build summary. So a build that fails never leaves an old pass behind.
```

New:

```latex
\item The build summary's \code{failed} is true for exit 1, 2, 5 and 6. Its \code{pending} is true for exit 3 only. The summary lists \code{exit\_code} and every reason.
\item A build first deletes the old O, rule list, compiled files and build summary. So a build that fails leaves no old pass behind.
\item Three exit-2 cases are found before that delete: bad arguments, \code{TAU\_BENCH\_DIR} not set, and an out folder that is not a build folder. They write no file. So the old files stay, an old pass included.
```

### B12. `full/sec_7.tex`

Issues: SA-48. Source: short version is gone (B7).

Old:

```latex
are the full-only bullets in the lists of 7.1.
```

New:

```latex
are bullets in the lists of 7.1.
```

### Done check, group B

Run in `RR/report/`.
- `grep -n "CHECK\|iffalse\|full-only\|CV list\|v4" full/sec_7.tex` is empty.
- `grep -c "emph{lost chunk}" full/sec_7.tex` is 1 (one definition, block 7.3).
- The exit table has rows 0, 1, 2, 3, 5, 6: `grep -n "^[0-9] &" full/sec_7.tex` shows them after the 7 fault rows.
- `grep -n "exit 1, 2, 5 and 6\|In the build:\|At run time:\|that is still an O action" full/sec_7.tex`: 4 hits.
- Test compile exits 0. `grep -c Overfull /tmp/specfix_r3/report_full.log` is 0.

## Not edited here, for other packages

- **For R1 (sec_0).** The open-fault count stays seven. Prompt s1-6 P11 at HEAD lists seven faults, and the sec_7 table keeps 7 rows. Row 4 is narrowed (a wrong name that is still an O action), not removed. So sec_0 "Seven faults" needs no change.
- **For R1 (sec_7 exit 1, raised by R1).** Fixed here in B10: exit 1 now names `stage2.check` and `ontology.validate`, not v4 validators.
- **For R2 (sec_5).** SA-44 names the cramped p16 box with the "Written by" column. That table is in `full/sec_5.tex`:37, owned by R2, not R3. Not edited here. R2 should widen that column.
- **For R2 (sec_4).** B1 and B5 point to section 4 for the `events()` stub rule (F6). sec_4 must state it (SA-12, R2).
- **For CR (guard.md B24).** Code at HEAD (`vendor/tgr/repro_online/episode.py`:145-147) gives the reply "not run: step limit reached" to calls past the step limit, and the step limit also counts reply steps (`n_exec` grows on a sent reply). B24 D2 says only "`max_num_steps` counts calls (`env.step`)" and does not name that reply. Edit A8 follows code. CR or LOG decides the contract text.
- **Smoke mode** remaps exit 5 and 6 to 1 (`build.py`:271-275). Not in the report and not in any R3 issue. Left out.

## Amendment rows

None. This package edits report text only. No contract row changes.

## No source list

Empty. Every edit cites a ruling, a contract row or code at HEAD.
