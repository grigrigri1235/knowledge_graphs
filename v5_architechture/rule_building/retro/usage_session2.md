# Token use, session 2 (harness numbers)

| Run | Model | Tokens | Tool uses | Note |
|---|---|---|---|---|
| plan PDF | Sonnet | 46k | 3 | |
| plan PDF rev 2 | Sonnet | 58k (cumulative) | 2 | |
| 0c stand-in entry | Sonnet medium | 60k | 10 | in budget |
| 0a tag uses | Sonnet medium | 73k | 12 | in budget; left a background task running |
| 0b v4 deps audit | Sonnet medium | 165k | 51 | OVER budget (retro candidate) |
| wave 1 e2e | Sonnet medium | 126k | 40 | OVER budget (retro candidate) |
| 2-B4a file backend | Sonnet medium | 57k | 5 | in budget |
| 2-B1 state from O | Sonnet medium | 74k | 10 | in budget |
| 2-B4 tagger | Sonnet medium | 73k | 10 | in budget |
| 2-B5 stage2/runtime | Sonnet medium | 74k | 17 | in budget |
| 2-C minus/clash/ids | Sonnet medium | 70k | 21 | in budget |
| 2-B2 block msg/memory | Sonnet medium | 95k | 20 | near edge (v4 glue) |
| 2-B3 guard wiring | Sonnet medium | 112k | 36 | slightly over (v4 glue) |
| 2-S2 scripts + e2e rerun | Sonnet medium | 89k | 19 | in budget |
| 2-B6 acceptance test | Sonnet medium | 133k | 30 | OVER budget (new fixture env package) |
| wave 3 checker | Sonnet medium | 47k | 9 | in budget |
| R1 review | Opus medium | 143k | 29 | OVER budget (7 modules) |
| R2 review | Opus medium | 181k | 43 | OVER budget (6 modules + prompt) |
| R3 review | Opus medium | 163k | 59 | OVER budget (8 files, never reviewed before) |
| F5 runtime fixes | Sonnet medium | 54k | 9 | in budget |
| F2 splitter/window | Sonnet medium | 54k | 12 | in budget; tried git stash (denied) |
| F1a tagger fixes | Sonnet medium | 53k | 9 | in budget; tried git stash (denied); stage0 tests red mid-F1b edit |
| F6a answers hook | Sonnet medium | 65k | 12 | in budget |
| F1b stage0 fixes | Sonnet medium | 62k | 16 | in budget |
| F6b arm/tracker | Sonnet medium | 79k | 22 | in budget |
| F3b draft fixes | Sonnet medium | 84k | 19 | in budget |
| F4 stage2 fixes | Sonnet medium | 97k | 22 | near edge |
| F3a stage1/backend/prompt | Sonnet medium | 90k | 18 | in budget |
| G1 stage1 follow-ups | Sonnet medium | 70k | 12 | in budget |
| G3 O follow-ups | Sonnet medium | 67k | 9 | in budget |
| G2 guard/runner follow-ups | Sonnet medium | 72k | 20 | in budget |
| wave 4 checker | Sonnet medium | 59k | 15 | in budget |
| council effect p1 sonnet | Sonnet medium | 45k | 4 | |
| council effect p1 fable | Fable medium | 64k | 8 | |
| council effect p1 opus | Opus medium | 79k | 10 | |
| council effect p2 sonnet | Sonnet medium | 44k | 2 | |
| council effect p2 opus | Opus medium | 46k | 2 | |
| council effect p2 fable | Fable medium | 48k | 4 | |
| fable tie-break judge | Fable medium | 40k | 2 | |
| H2 window/no-hook | Sonnet medium | 68k | 19 | in budget |
| H1 tagger effect | Sonnet medium | 100k | 18 | at the edge |
| W5-prep driver | Sonnet medium | 77k | 12 | in budget |
| pre-wave-5 checker | Sonnet medium | n/a | 12 | |
| 6a plan.tex refresh | Sonnet medium | 107k | 21 | slightly over |
| stand-in retail part 1 | Sonnet medium | 78k | 14 | tagger + C1-C5 |
| stand-in airline part 1 | Sonnet medium | 85k | 14 | tagger + C1-C5 |
| stand-in airline part 2 | Sonnet medium | 62k | 4 | C6, compiled |
| stand-in retail part 2 | Sonnet medium | 71k | 8 | C6-C8, compiled |
| E1 stand-in build eval | Sonnet medium | 81k | 22 | in budget |
| E2 stand-in guard eval | Sonnet medium | 99k | 24 | near edge |
| E1/E2 done; L2 cap removal | Sonnet medium | 48k | 7 | |
| council formula p1 opus | Opus medium | 58k | 10 | |
| council formula p1 fable_b | Fable medium | 72k | 8 | |
| council formula p1 fable_a | Fable medium | 74k | 10 | |
| formula rundown writer | Sonnet high | 124k | 34 | over (high effort) |
| formula rundown Opus check | Opus medium | 75k | 20 | 6 claims + 3 line cites fixed |
| council formula p2 fable_a | Fable medium | 48k | 5 | |
| council formula p2 opus | Opus medium | 48k | 4 | |
| council formula p2 fable_b | Fable medium | 55k | 8 | |
| council formula p3 fable_a | Fable medium | 51k | 2 | |
| council formula p3 fable_b | Fable medium | 51k | 2 | |
| council formula p3 opus | Opus medium | 52k | 4 | |
| council formula result writer | Sonnet high | 72k | 9 | |
| pdf merge | Sonnet medium | 37k | 1 | |
| formula pages redo (style file) | Sonnet high | 73k | 17 | |
| B4 stub-rate gate | Sonnet medium | 53k | 8 | |
| B1 formula engine | Sonnet high | 98k | 23 | |
| B3 prompt from checker | Sonnet high | 109k | 17 | slightly over |
| B5 revert + field check | Sonnet high | 115k | 36 | slightly over |
| formula checker (stopped) | Sonnet medium | n/a | | stopped by coordinator |
| formula checker v2 | Sonnet medium | n/a | 10 | |
| formula checker v2 tokens | | 47k | | |
| stand-in run2 retail part 1 | Sonnet medium | 81k | 14 | tagger + C1-C5 |
| stand-in run2 airline part 1 | Sonnet medium | 83k | 14 | tagger + C1-C5 |
| stand-in run2 airline part 2 | Sonnet medium | n/a | 4 | C6, 0 stubs |
| stand-in run2 retail part 2 | Sonnet medium | n/a | 10 | C6-C8, stub gate failed 32% |
| stand-in run2 retail part 2 tokens | | 77k | | |
| E1 run2 build eval | Sonnet medium | 82k | 24 | |
| E2 run2 guard eval | Sonnet medium | 69k | 15 | |
| D1 derived_from fix | Sonnet medium | n/a | 14 | C6-C8 stale in run2b |
| D1 tokens | | 73k | 18 | introduced cross-tool derived_from bug |
| stand-in run2b retail C6-C8 | Sonnet medium | n/a | 12 | 9 rules dropped by D1 bug |
| stand-in run2b tokens | | 83k | 9 | |
| 6b wiki ingest+lint | Sonnet medium | n/a | | 13 pages added, 22 updated |
| 6b wiki tokens | | 130k | 19 | over |
| D2 args per rule fix | Sonnet high | n/a | 14 | run2c retail clean |
| D2 tokens | | 75k | 16 | |
| final check + run2c eval | Sonnet medium | n/a | 22 | |
| C3.r5 check | Sonnet medium | 59k | 15 | true catch |
| G4 dropped/uncited report | Sonnet medium | n/a | 13 | |
| G4 tokens | | 56k | 10 | |
| close-out wiki | Sonnet medium | n/a | | |
| close-out plan rev 3 | Sonnet high | n/a | | 6 pages, v5doc style |
