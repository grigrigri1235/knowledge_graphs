# Session C final notes: spec-gap findings (phase 3)

Sources: `reviews/*.md`, `log.md`, `fix_batch.md` status table, `ar_rulings_c2/c3/c4.md`, `amendments.md`, `git log`.
Cost rule (user): one review per module, no re-review (`handoff_part3.md` line 5). So "fixed" means: the fix batch row covers the finding, tests were written first, and the builder commit passed. No second review confirmed any fix.
Per-finding proof: a test file names the finding for F4, F5, F6, O3/4, O6-1, O7, O8, O10, O11, O13, O14, O15. For the other ids the status comes from the batch row scope ("every BLOCKER and SHOULD") plus the commit message. NITs are not listed (skipped by rule).
Status words: fixed / ruled-not-a-bug / downgraded / open.

| id | module | sev | what | status | commit / ruling |
|---|---|---|---|---|---|
| F1-1 | formula check | blocker | helper named min/max/abs/round/exists runs the built-in; guard allows | fixed | 647e154; R7, R8 (c3) |
| F1-2 | formula language_spec | should | "`**` has no size limit" never printed | fixed | 647e154 |
| F1-3 | formula check | should | bad subtype record raises AttributeError | fixed | 647e154 |
| F1-4 | formula language_spec | should | accepted-forms text hand-written | fixed | 647e154; SC-F1-4 (ACCEPTED_FORMS) |
| F1-5 | formula check | should | `names_used` returns args/today | fixed | 647e154 |
| F2-1 | formula evaluate | blocker | NaN/inf into a helper not blocked | fixed | 647e154 |
| F2-2 | formula evaluate | blocker | same as F1-1 (reserved names) | fixed | 647e154; R8 (c3) |
| F2-3 | formula evaluate | should | `sum` on floats differs from Python | fixed | 647e154; SC-F2-3 |
| F2-4 | formula evaluate | should | NaN into db/shown/date/.get gives plain result | fixed | 647e154 |
| F2-5 | formula evaluate | should | huge int in detail text gives `internal` | fixed | 647e154 |
| F3-1 | formula condition | should | deep nesting raises RecursionError | fixed | 647e154 (depth cap) |
| F3-2 | formula condition | should | atoms/polarity raise on bad tree | fixed | 647e154 |
| F4-1 | guard/replay | blocker | replay passes `compiled/`, Guard.load wants build dir; every replay exits 2 | fixed | 743ba54 |
| F4-2 | guard | blocker | tool call named `respond` allowed | fixed | 080250e; AR-C2-R1 |
| F4-3 | guard | should | circuit key not an O action accepted | fixed | 080250e |
| F4-4 | guard | should | reply `Pending.args` empty | fixed | 080250e |
| F5-1 | paid_gate | blocker | relative-read skip blinds the v4 tripwire | fixed | efcf007 |
| F5-2 | paid_gate | should | read-only open of listed source refused | fixed | efcf007 |
| F5-3 | paid_gate | should | three .pyc/file shapes not matched | fixed | efcf007 |
| F5-4 | paid_gate | should | sweep misses refs held outside module top level | fixed | efcf007 |
| F5-5 | paid_gate | should | grpc/pycurl/uvloop not walled | fixed | efcf007 |
| F5-6 | paid_gate | should | refused class replaced by function | fixed | efcf007; AR-C4-R11 (pg_106 test was wrong) |
| F5-7 | paid_gate | should | running forkserver escapes fork_exec | fixed | efcf007 |
| F5-8 | paid_gate | should | shell scan passes some forms | fixed | efcf007 |
| F5-9 | paid_gate | should | wrong refusal on `shell=True` path | fixed | efcf007 |
| F6-1 | paid_gate | blocker -> should | re-entrancy skip (signal/GC) ungated; no v5 trigger | downgraded by lead, fixed | efcf007 (hook depth) |
| F6-2 | paid_gate | should | sys.modules key vs `__name__` | fixed | efcf007 |
| F6-3 | paid_gate | should | vendor file pre-imported under bare name | fixed | efcf007 |
| F6-4 | paid_gate | should | path fragment matched as raw substring | fixed | efcf007 |
| O1-1 | stage0 backends | should | non-str request_hash gives exit 3 not 2 | fixed | 38f66a6 |
| O1-2 | stage0 backends | should | fake backends no type check | fixed | 38f66a6 |
| O2-1 | stage0 | should | objects in lists skip map rules | fixed | 38f66a6; SC-O2-1 |
| O2-2 | stage0 | should | key with `.` read as null | fixed | 38f66a6; SC-O2-2 (raises Stage0Error) |
| O3-1 | ontology | should | subtype `test` keys not checked | fixed | 51efed9 |
| O3-2 | ontology | should | unknown key in subtype `test` | fixed | 51efed9 |
| O3-3 | ontology | should | foreign_keys/nested_in values not type-checked | fixed | 51efed9 |
| O3-4 | ontology | should | save/load round trip drops broken keys | fixed | 51efed9 |
| O4-1 | ontology | should | any tool named `respond` exempt | fixed | 51efed9; AR-C2-R1 |
| O4-2 | ontology | should | `ok: 1` passes | fixed | 51efed9 |
| O4-3 | ontology | should | real tool names not unique | fixed | 51efed9; lead ruling, AR-C2-R1 |
| O4-4 | ontology | should | wrong error text for provenance | fixed | 51efed9 |
| O5-1 | stage1 | blocker | prompt never says earlier-chunk parent needs global id | fixed | 4aaba14 (prompt only) |
| O5-2 | stage1 | should | exception fold not in prompt | fixed | 4aaba14 |
| O5-3 | stage1 | should | `skip` meaning not in prompt | fixed | 4aaba14 |
| O5-4 | stage1 | should | example question 690 chars, limit 600 | fixed | 4aaba14, dadb8f8 |
| O5-5 | stage1 | should | subtype test fields not in prompt | fixed | 4aaba14 |
| O5-6 | splitter | should | numbered line after plain line is continuation | fixed | 4aaba14; SC-O5-6 (lead adopted) |
| O6-1 | draft | should | deep nesting RecursionError (= F3-1) | fixed | 647e154 |
| O6-2 | draft | should | broken subtype skips `parent_unknown` | open (not known: no fix found; log says caught later) | not known |
| O7-1 | draft_checks | blocker | unusable-name fault raises, exit 2 | fixed | 803fe03 |
| O7-2 | draft_checks | blocker | stub with missing parent raises | fixed | 803fe03 |
| O7-3 | draft_checks | blocker | stub keeps bad value, raises | fixed | 803fe03 |
| O7-4 | draft_checks | blocker | fault tied to no part raises, should be DraftFormatError case | fixed | 803fe03 |
| O7-5 | draft_checks | should | drop reason depends on check order | fixed | 803fe03 |
| O8-1 | draft_checks | blocker | subtype parent cycle: stubs keep edges, exit 2 | fixed | 803fe03 |
| O8-2 | field_check | should | unchecked-read count off | fixed | 803fe03 |
| O8-3 | field_check | should | loop over data-keyed map not flagged | fixed | 803fe03 (more `unknown_loop` warnings, no block change) |
| O8-4 | draft_checks | should | warning kind `chunk_id_replaced` outside the 9 | ruled-not-a-bug | lead: keep 9 kinds; SC-O8-4; 803fe03 drops the warning |
| O9-1 | stage2 | should | question/code reach gap | fixed | a3d7f59 |
| O9-2 | stage2 checker | should | checker misses polarity/combine tampering | fixed | a3d7f59 |
| O9-3 | stage2 checker | should | actions/cited_sentences tampering | fixed | a3d7f59 |
| O9-4 | stage2 | should | `load` raises UnicodeDecodeError | fixed | a3d7f59 |
| O10-1 | stage2 facts | blocker | subtype whose parent reads a question | fixed | a3d7f59; AR-C2-R2 |
| O10-2 | stage2 facts | blocker | contract conflict B19 vs fact_eval B21 | fixed | a3d7f59; AR-C2-R2 |
| O10-3 | stage2 facts | blocker | B38 stub does not spread to atoms | fixed | a3d7f59 (adopted as reviewed, c3) |
| O10-4 | stage2 facts | should | `sources` not sorted/unique | fixed | a3d7f59 |
| O11-1 | helpers | blocker | import hook refuses datetime internals; strptime helpers always fail | fixed | 8319260, 52cabdf, c64230c |
| O11-2 | helpers | should | set order varies by hash seed | ruled-not-a-bug | lead skipped; spec allows set |
| O11-3 | helpers | should | `from math import nonexistent` passes check | fixed | 52cabdf |
| O12-1 | window | should | `has_id` misses overlapping match | fixed | 3526fde |
| O13-1 | state | blocker | `shown()` misses records with stage0-added id | fixed | 9006f30; AR-C2-R3 |
| O13-2 | questions | should | set_answer allow not `unclear_allow` | fixed | 9006f30; SC-O13-2 |
| O14-1 | fact_eval | should | nested allowed_unclear/question not in guard log | fixed | 3b82584, f3fd904; AR-C2-R4 |
| O15-1 | replay | should | BackendError escapes main, exit 1 | fixed | 743ba54 |
| O15-2 | replay | should | load_saved reads folder names above root | fixed | 743ba54 |
| RV4-1 | window (part 4 review) | should | W2 only on `unknown` effect | fixed | 83b25f9 |
| RV4-2 | stage1 prompt (part 4 review) | should | P3 "together" contradicts null subtype | fixed (commit inferred) | bb07690 / de877f5; not confirmed |
| RV4-3 | stage1 prompt (part 4 review) | should | hours_since missing in P10 | fixed (commit inferred) | bb07690 / de877f5; not confirmed |

O11b (build) was CLEAN: 0 blocker, 0 should.

## Extra defects found outside the reviews (not in the totals)
- E2E seam: unbound call-arg names in code facts; key_args not mapped to Arg.path. Fixed f5dea36 (+ AR-C4-R12).
- E2E-015 order dependence (replay `gate_start`). Fixed bc56db8.
- R6 fail-open: question-source code part ran as the question alone (found by ruler, not a review). Fixed 3b82584; AR-C3-R6.
- 19#7 integer helper blocked every book call (`not_bool`). Fixed 77c128e.

## Totals (reviews only, NITs excluded)
| class | found | fixed | ruled-not-a-bug | open |
|---|---|---|---|---|
| blockers | 17 (F6-1 counted as should after the lead downgrade) | 17 | 0 | 0 |
| shoulds | 61 (58 spec-gap reviews incl. F6-1, 3 part-4 review) | 58 | 2 (O8-4, O11-2) | 1 (O6-2, fix not known) |

No fix was re-reviewed (cost rule). RV4-2 and RV4-3 commits are inferred from message text, not confirmed.
