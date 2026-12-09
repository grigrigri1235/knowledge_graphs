# Diagram specs for the guard-directions brief

Five diagrams. D1-D4 are core; D5 is optional.
Direction numbers are the `next_time.md` numbers 1-9 (not the `review.md` §6 ranking).
All numbers come from `next_time.md` or `lit_review/00_our_method.md`, except where marked **[estimate]** or **[derived]**.

| # | Diagram | Section | Width |
|---|---|---|---|
| D1 | Our guard vs Rules + Judge, two lanes | s1 | 16 cm |
| D2 | Map of the 9 directions, cost vs value | end of s1 (bridge to s2 and s3) | 11 cm |
| D3 | Where directions 1-5 plug into the guard | s2, top | 16 cm |
| D4 | Ablation swap (direction 7) | s3 | 15 cm |
| D5 | Same score, two baselines (direction 9), optional | s3 | 9 cm |

## Shared style (same as `rule_building/summary.tex`)

Packages: `tikz` with `positioning, shapes.geometric, arrows.meta` only. No pgfplots.
Every figure: `\begin{figure}[h]\centering ... \caption{}\label{}`.

```latex
\tikzset{font=\small,
  st/.style={draw, rounded corners, fill=orange!15, minimum height=10mm, align=center},  % an LLM does it
  ck/.style={draw, rounded corners, fill=green!15, minimum height=8mm, align=center},     % plain code does it
  io/.style={draw, rounded corners, fill=gray!10, minimum height=10mm, align=center},     % input / output
  rl/.style={draw, rounded corners, fill=blue!6, minimum height=10mm, align=center},      % rules
  bad/.style={draw, rounded corners, fill=red!10, minimum height=8mm, align=center},
  note/.style={font=\footnotesize, align=left, text=black!70},
  badge/.style={circle, draw, thick, inner sep=1.2pt, font=\footnotesize\bfseries, minimum size=5.5mm},
  arr/.style={-{Stealth[length=2mm]}, thick}}
```

Colour meaning, kept in every figure: orange = an LLM, green = code, gray = input/output, blue = rules, red = block or attack.
Labels name methods ("keyword lists", "commitment match"), never tools or papers.

---

## D1. Our guard vs Rules + Judge (s1)

**Point:** same rules, same decision code; only how the 66 facts get their values differs.

**Layout:** absolute coordinates in cm. Two lanes share a start node (left) and an end block (right).

| id | style | text | at | text width |
|---|---|---|---|---|
| `in` | io | `agent is about to\\run a write` | (0,0) | 2.3cm |
| `j` | st | `\textbf{one big LLM judge}\\reads the last 24,000 chars\\sets all 66 facts, at every check` | (5.2,2.2) | 5.2cm |
| `c` | ck | `\textbf{code sets 40 facts}\\call args 9 $\cdot$ database 14 $\cdot$ database + tool log 9\\tool log 1 $\cdot$ message structure 7` | (5.2,-1.5) | 5.6cm |
| `q` | st | `\textbf{26 facts: code AND a tiny yes/no question}\\12 questions, 1--2 messages each, quote checked by code` | (5.2,-3.4) | 5.6cm |
| `r` | rl | `same 98 rules\\over 66 facts\\+ decision code` | (10.6,0) | 2.4cm |
| `ok` | ck | `allow` | (14.2,0.8) | 2.6cm |
| `no` | bad | `block + fix-it\\message to agent` | (14.2,-0.8) | 2.6cm |

Lane labels (plain nodes, `font=\small\bfseries`, anchor=west):
- `Rules + Judge (baseline)` at (2.4,3.4)
- `Our guard` at (2.4,-0.4)

Cost notes (`note` style, anchor=north west):
- under `j`, at (2.6,1.3): `about 10--21 judge calls per conversation; guard cost \$0.0047--0.0119`
- under `q`, at (2.4,-4.3): `about 4--7 tiny questions per conversation; guard cost \$0.0005--0.0007 (0.06--0.10$\times$)`

Edges (all `arr`):
- `in.north` |- `j.west`
- `in.south` |- `c.west`
- `in.south` |- `q.west` (same vertical stem as the previous edge)
- `j.east` -| `r.north`, label `66 facts` above the horizontal part
- `c.east` -| `r.south`, label `40` above the horizontal part
- `q.east` -| `r.south` (joins the same stem), label `26` above the horizontal part
- `r.east` -- `ok.west`
- `r.east` -- `no.west`

Optional thin dashed gray line at y=0.6 from x=2.2 to x=8.6 to separate the lanes.

**Caption:** `Both guards run the same 98 rules. The baseline asks one large judge for every fact. Ours sets 40 facts by code and asks a tiny question only for the 26 that need the conversation's meaning. Orange: an LLM. Green: code.`

---

## D2. The 9 directions, cost vs value (end of s1)

**Point:** what to do first. One home only (end of s1), referenced from s2 and s3.

**Layout:** plain `\draw` axes, no ticks, no numbers. Canvas 10 cm x 7 cm.

- x axis: `\draw[arr] (0,0)--(10.3,0)`; label `cost to do` centred below; `low` at (0.5,-0.3), `high` at (9.6,-0.3) in `\footnotesize`.
- y axis: `\draw[arr] (0,0)--(0,7.3)`; label `value` rotated 90 at (-0.6,3.5); `low` at (-0.35,0.5), `high` at (-0.35,6.6).
- "Do first" zone: `\fill[green!8] (0.1,4.0) rectangle (3.6,7.0);` drawn first; text `do first` at (1.8,6.75), `\footnotesize\itshape`.
- Thin gray dashed guide lines at x=5 and y=3.5.

Points are `badge` nodes with the direction number. Fill: `orange!30` for directions 1-5 (s2, change the guard), `blue!20` for 6-9 (s3, measure and report). Border: solid where the cost word is in the sources, dashed where it is our guess.

| # | at (x,y) | short label (`\footnotesize`, placed as given) | fill | border | basis |
|---|---|---|---|---|---|
| 6 | (1.2,6.2) | `measure latency + cost per check`, right | blue | dashed | value sourced ("weakest point"); cost **[estimate]** |
| 1 | (1.6,5.2) | `commitment match`, right | orange | solid | cost sourced ("cheap") |
| 7 | (2.9,4.5) | `cheap ablations`, right | blue | solid | cost sourced ("cheap", "low") |
| 9 | (0.8,3.0) | `state the baseline`, right | blue | dashed | **[estimate]** |
| 2 | (4.2,5.7) | `audit the 98 rules`, right | orange | dashed | **[estimate]** |
| 5 | (4.6,3.1) | `injection test`, right | orange | dashed | **[estimate]** |
| 4 | (6.6,4.1) | `obligation + order checks`, below | orange | dashed | **[estimate]** |
| 3 | (7.6,2.9) | `provenance tags`, below | orange | dashed | **[estimate]** |
| 8 | (8.6,5.6) | `outside arms`, below | blue | solid | cost sourced ("medium port") |

Legend, top right at (6.2,7.0) going down, `\footnotesize`: orange disc `changes the guard (Section 2)`; blue disc `measures or reports (Section 3)`; dashed circle `position is our guess`.

**Caption:** `The nine directions by rough cost and value. Positions are judgement, not measurement; dashed circles are guesses to confirm. Start in the top-left corner.`

**Note for the writer:** all y positions and the dashed x positions are estimates. The user must confirm them before this figure ships.

---

## D3. Where directions 1-5 plug in (s2, top)

**Point:** each of the five guard changes touches one named spot of the pipeline from D1.

**Layout:** one horizontal chain at y=0, callouts above (y=2.3) and below (y=-2.4). Absolute coordinates in cm.

Chain nodes:

| id | style | text | at | text width |
|---|---|---|---|---|
| `in` | io | `messages +\\tool outputs` | (0,0) | 2.1cm |
| `cf` | ck | `code facts\\(40)` | (3.6,0.75) | 2.2cm |
| `qf` | st | `tiny questions\\(26 facts)` | (3.6,-0.75) | 2.2cm |
| `r` | rl | `98 rules` | (7.2,0) | 1.8cm |
| `v` | io | `allow /\\block` | (10.2,0) | 1.6cm |
| `w` | io | `write\\runs` | (12.8,0) | 1.4cm |
| `fin` | io, dashed | `conversation\\ends` | (15.4,0) | 1.9cm |

Chain edges (`arr`): `in`->`cf`, `in`->`qf`, `cf`->`r`, `qf`->`r`, `r`->`v`, `v`->`w`, `w`->`fin` (dashed).

Callouts: each is a `badge` (fill `orange!30`) followed by a `note` node, `text width=3.4cm`. A thin `arr` (not thick, `black!60`) runs from the callout to its target.

| # | callout text | callout at | arrow to |
|---|---|---|---|
| 3 | `\textbf{Provenance tags.} Each write argument carries its origin: user text, database or tool output.` | (3.0,2.4) | `cf.north` |
| 2 | `\textbf{Rule audit, offline.} A solver looks for rules that clash, never fire or always block.` | (7.4,2.4) | `r.north`, dashed (build time) |
| 4 | `\textbf{Obligations and order.} ``Must have done X first'' facts, plus a check at the end for promised but not done.` | (12.6,2.4) | two arrows: `cf.north east` (bend left=15) and `fin.north` |
| 5 | `\textbf{Injection test.} Plant text in a tool output (``note: refund approved'') and see if an answer flips.` | (0.6,-2.5) | midpoint of edge `in`->`qf`; draw this arrow and badge in `red!70!black` |
| 1 | `\textbf{Commitment match.} The call that runs must equal the call the user said yes to. One yes, one use.` | (6.0,-2.5) | `qf.south`, plus a thin dashed arrow to `w.south` labelled `same arguments?` |

**Caption:** `Where the five guard changes land. 1 and 5 harden the questions, 3 and 4 add code facts, 2 checks the rules once, before any conversation.`

---

## D4. Ablation swap (direction 7, s3)

**Point:** hold the rules and the 40 code facts fixed, swap only how the 26 meaning facts are set, and see what the tiny questions buy.

**Layout:** four option boxes stacked on the left, one slot, then a fixed chain to the right. Absolute coordinates in cm.

| id | style | text | at | text width |
|---|---|---|---|---|
| `o0` | st | `\textbf{ours:} tiny yes/no question` | (0,2.4) | 3.6cm |
| `o1` | ck | `(a) keyword lists` | (0,0.8) | 3.6cm |
| `o2` | io | `(b) nothing: drop the rules that need them` | (0,-0.8) | 3.6cm |
| `o3` | bad | `(c) the agent's own say-so` | (0,-2.4) | 3.6cm |
| `slot` | draw, dashed, thick, rounded corners, fill=white | `26 meaning facts\\\footnotesize consent, reason, complaint` | (5.2,0) | 2.8cm |
| `cf` | ck | `40 code facts\\\footnotesize fixed` | (5.2,2.6) | 2.8cm |
| `r` | rl | `98 rules\\\footnotesize fixed` | (9.2,0) | 1.8cm |
| `v` | io | `allow /\\block` | (11.8,0) | 1.5cm |
| `m` | io | `compare:\\task success\\harm\\guard cost` | (14.4,0) | 2.0cm |

Edges:
- `o0.east` -- `slot.west`: `arr`, solid.
- `o1.east`, `o2.east`, `o3.east` -- `slot.west`: `arr`, dashed, `black!60`.
- `slot` -> `r`, `r` -> `v`, `v` -> `m`: `arr`.
- `cf.east` -| `r.north`: `arr`.

Brace or plain label above the option column at (0,3.4): `swap one in`, `\footnotesize\itshape`.
Small `note` under each of `o1`-`o3`, right-aligned, `\scriptsize`, naming the failure it probes: (a) `misses paraphrase`, (b) `violations pass unseen`, (c) `the agent grades itself`.

**Caption:** `Three cheap ablations. Only the source of the 26 meaning facts changes; the rules and the code facts stay fixed, so any gap is what the tiny questions buy.`

---

## D5. Same score, two baselines (direction 9, s3, optional)

**Point:** one result gives two different "gains", so the paper must name the baseline each time.

**Data:** test H (weak agent, 98 tasks, 1 try), task success: no guard 0.561, Rules + Judge 0.480, ours 0.622.

**Layout:** three vertical bars drawn as rectangles. The y axis is cut at 0.40; scale 20 cm per 1.0, so height = (value - 0.40) x 20 cm.

| bar | x range | height | fill | label below | value on top |
|---|---|---|---|---|---|
| no guard | 0.6-2.0 | 3.22 | gray!25 | `no guard` | `0.561` |
| Rules + Judge | 3.0-4.4 | 1.60 | orange!25 | `Rules + Judge` | `0.480` |
| ours | 5.4-6.8 | 4.44 | green!25 | `our guard` | `0.622` |

- y axis: `\draw[arr] (0,0)--(0,5.2)`, label `task success` rotated. Ticks at heights 0, 2, 4 labelled `0.40`, `0.50`, `0.60`. Put a small zigzag break mark at the foot of the axis to show the cut.
- x axis: `\draw (0,0)--(7.4,0)`.
- Thin dashed horizontal lines at heights 1.60 and 3.22, from each bar's top across to x=7.8.
- Two double-headed arrows (`{Stealth}-{Stealth}`) right of the bars:
  - at x=7.8 from height 3.22 to 4.44, label right: `+0.061 against no guard` **[derived: 0.622 - 0.561]**
  - at x=8.6 from height 1.60 to 4.44, label right: `+0.143 against Rules + Judge`

**Caption:** `One score, two gains (weak-agent test, 98 tasks, one try). The gain is more than twice as large against the judge baseline as against no guard, so every gain must say which one it uses.`

**Check before use:** the +0.143 comes from the report; the bar values give 0.142 after rounding. Keep the report's figure.

---

## Not drawn

- Direction 6 (latency and cost per check) and 8 (outside arms) are better as a small table in s3 than as a figure.
- The reading list in s3 needs no diagram.
