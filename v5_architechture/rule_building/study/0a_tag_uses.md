# 0a: what the read/write tag is used for (commit 27540c7, read-only study)

Terms. "tag" = `Tool.writes` / `Tool.kind` (read or write). "Fail open" = a policy breach gets through.
Checked by reading code. Nothing was run except a DB-size timing. "Not checked" marks gaps.

## 1. Use sites

| # | file:line | needs | if every tool = write | if every tool = read | when | live-DB diff replaces it? |
|---|---|---|---|---|---|---|
| 1 | stage0.py:322 `tag_write_tools` (source of the tag, reads tool_table.json) | one bool per tool | n/a (the source) | n/a | build time | n/a |
| 2 | stage0.py:381-424 `build_tool` (target_type, create/update, target_arg, owner) | write only: which row type, which arg holds its id, create vs update | Reads get a made-up target. A search tool with no id arg is a "create" on `types[0]` (a guess, logged). An id read becomes "update". Extra `__target` items (stage2_facts:471 area). Mostly noise; floor gets narrower (see 6) | Writes get no target. Floor, keys, `__target` binding all lost for them | build time (static, from schema) | Partly. A diff of an executed call shows table, row id, new vs changed row (create vs update). That gives the target for a past call. It cannot give `target_arg` (which arg holds the id) for a call not yet run |
| 3 | stage0.py:471 `__target` item only for `writes and effect == update` | same as 2 | more `target_id` items, many wrong | none; rules cannot name "the row being changed" | build time | no (static item list) |
| 4 | ontology.py:698-732, 807 validator: `writes == (kind=="write")`; a read has no effect/target fields; an update needs target_arg that refers_to target_type; `target_id` needs update write | consistent tag and fields | every tool must pass the target checks; a read with no id arg fails the validator ("create has no target_arg" holds, but target_type guess may be wrong) | writes lose fields -> validator rejects `target_id` uses | build time | no |
| 5 | stage1.py:98 prompt line `write: update X via arg Y` | tells the drafter what each action does | the drafter is told reads change rows. It may write rules like "only after approval" for reads. Likely over-blocks, because rules then guard reads; not checked | the drafter is not told writes change rows. It may draft no approval rule for them. This is a fail-open risk in the rule set, not at run time | build time (prompt) | no |
| 6 | window.py:156-252 `_is_write`, floor of the pending call (executed events) | for each EXECUTED event: was it a write, and its target values (`_target_values`, uses effect/target_arg) | Every executed read is a floor. Floor moves up after each read, window shrinks, an old approval falls outside the window. Fails closed (asks again, blocks more). Update-floor needs same tool and same target id, so only repeats of the same read move it. Create-floor: any ok call of the same tool | No executed call is a floor, floor = None, window = from conversation start. A user "yes" given before an earlier change still counts for a later change. FAILS OPEN | the executed calls: only after (past). The pending call's own kind: before the call | Executed events: yes in principle. A diff after each executed call says "this call changed row R of table T". Floor for an update = last diff that touched the same id. Needs the diff stream in the guard (see section 3). Pending call kind: no, see row 7 |
| 7 | window.py:212-224 key rule by the PENDING call's kind (update: target id; create: other FK args; read: all id args; respond: ids in reply) | the kind of the call that has not run yet | pending read is treated as write: keys narrow to target arg (or create keys). A multi-id read loses keys; if no target, fallback window. Smaller read set, fails closed-ish | pending write treated as read: keys = all id args, floor = last write on any of them. Mostly a wider key set; with update the floor for "same tool only" (agreed3) is lost. Likely fail open (agreed3 same-tool floor dropped), not run | BEFORE the call | Only with a dry run on a DB copy (see 3.2). A past diff cannot say what a new call will do |
| 8 | stage2_facts.py:140 `row_id` start rows: write update -> target_arg; read -> every id arg | where to start walking foreign keys to a row of kind K (e.g. "the order's user") | a read-id tool starts only at its target arg; other id args are lost; fact becomes unbound, so the rule fact cannot compile. Effect on safety not checked (unbound likely drops the fact: fail direction unknown) | a write starts from every non-list id arg: more starts, `cands` may become ambiguous and raise "unbound" | build time (static) | no |
| 9 | stage2_facts.py:207, 402 `target_id` item to `args[target_arg]` | write update only | wrong tools get a target item | writes have no `target_id`; a rule on the target row cannot be written | build time | no |
| 10 | live_db.py:101 and state.py:420 event field `changes_db` | a flag on each event. I found no consumer in tracker/, scripts/, vendor/ (grep "changes_db") besides the producers | nothing | nothing | after | Yes, trivially. A diff gives the flag. Likely dead; not checked in tests |
| 11 | guard/block_memory.py:31-45, guard/tracker.py:134,201,447 (v4 code on the v5 arm) `write_key`, tiny-block memory, transfer escape | write key `[tool, object id]` from tool_table | not applicable until the tag source changes | With a new domain there is no table entry, so the set is empty, `wk = None`, no tiny block, no escape. Silent loss, not a breach | before the call (key of the pending call) | Partly. Key of a pending call needs the tag; "executed attempt" could come from diff |
| 12 | facts/tool_check.py:264 `is_write_tool`, scoring/*, labels.py, metrics.py, message_check.py | v4 scoring and fact checks | scoring only; not on the v5 decision path (likely; not checked) | same | after / scoring | not relevant |

Rows 11-12 are v4 reads of tool_table.json. They belong to study 0b. They are listed so the tag design does not miss them.

Summary of the tag's real job:
- It does not decide what the guard checks. Every action is checked.
- Static (build time): which tools have a target row, so rules can name it (rows 2,3,5,8,9).
- Run time, the pending call: which key/floor rule applies (row 7).
- Run time, the past: which executed calls reset the approval floor (row 6).
- The one fail-open direction that matters at run time is "write tagged read" (rows 6, 7, 5). "Read tagged write" fails closed (more blocks, shorter windows) or breaks compile.

## 2. Can Stage 0's FK target finding run for every tool?

Yes, with limits.
- `refers_to` is already computed for every arg of every tool (stage0.py:~380, before the `if not writes` return). So args of reads already carry their type.
- The target step (named type, junction, FK hit, create) is only skipped by the early return for reads. It could run for all tools.
- For a read it would give a "subject": the row type and id arg the call looks at. Example shape: get_x_details(x_id) -> target x via x_id. This matches what window.py already derives for reads (all id args, `_ref_values`), so the window does not need it.
- For list / search reads with no id arg it would give nonsense. The code falls back to `types[0]` and logs a guess. A run-for-all version must return None, not guess, when no FK hit or type name is found.
- The validator (ontology.py:716-718) rejects target fields on a read, so it must be relaxed, or the subject goes in a new field.
- Value: the target finding does not depend on the tag. So the tag can be reduced to one bit used only at the floor and key rules. A wrong tag then does not corrupt the target fields.
- Not checked: whether `junction_type` behaves for reads.

## 3. Live-DB diff in the guard

### 3.1 Where executed calls are seen
- Online: `vendor/tgr/repro_online/episode.py` calls `guard.check` (line 77), then `guard.commit` for an override (100), then `env.step(action)` (102). The runner binds the env for the thread (`tracker/runner/run.py:385`, `live_db.bind(env)`), and `live_db.current_db()` returns `env.data`.
- The guard itself sees an executed call only on the next check, as a saved tool message in `history`. `NoReplayTracker.apply_call` (live_db.py:84-103) builds an event from the saved output. It does not run the tool.
- So the guard has no hook at execution time. Two choices: (a) wrap `env.step` in the runner/episode (a v4/vendor file edit, additive), or (b) snapshot at every `check` and diff against the snapshot of the previous `check`. (b) needs no hook: between two checks exactly the calls executed since then ran. It lumps calls together if more than one ran (one per step in this episode loop; not checked for parallel calls).
- Offline (saved conversation): there is no env. `offline_source()` is None, and `build_state` replays calls on a private copy (`state.run_tool`). A diff here needs a before/after copy around each replayed call. The Wave 1 task already asks whether the offline replay reads the DB via `LiveState`; it does not (it uses the rebuilt State), so the diff would be a separate path. Not checked in detail.

### 3.2 How to snapshot and compare
- Snapshot: serialise `env.data` (json.dumps sort_keys) and hash, plus keep a per-table row hash map {table: {row_id: hash}} to say which row changed. Compare maps: new key = create, changed hash = update, missing key = delete.
- Row id per table: the type's id_field from O (Stage 0 already derives it).
- Dry run for the PENDING call (to decide kind before it runs): `tool_check.run_on_copy` already exists: deepcopy the DB, run the tool on the copy, compare. Requires the tool callable. Online the env has it (`env.tools_map`, not checked in detail). It has no side effects outside the DB; a tool with external effects (transfer, send) would show no diff and be tagged read. That is a fail-open hole.
- A call that errors or does nothing (same values) shows no diff. For the past floor that is right (failed calls never set the floor, window.py:30). For "kind of the pending call" it is wrong, because a write that would fail now is still a write.

### 3.3 Cost (measured, airline DB, 3.3 MB JSON, three files)
| step | time |
|---|---|
| deepcopy of the DB | 0.11 s |
| json.dumps (sorted) | 0.03 s |
| sha256 of the dump | 0.004 s |
| full equality compare | 0.003 s |
Per executed call: about 0.03-0.04 s with a dump+hash, about 0.15 s with a deepcopy dry run. An episode is up to 30 steps, so under 5 s per episode. Next to LLM latency this is small. Row-level diff costs about the same as a dump plus a loop over rows (not measured). Memory: one extra copy (3 MB) per live episode thread. The retail DB is smaller (about 2.3 MB). A large real domain DB would scale linearly (not known).

## 4. Design options

| | A: LLM tag, unclear = write | B: diff only | C: A + diff catch |
|---|---|---|---|
| Covers | rows 2-9 (static), pending-call kind (7), past floor (6) | past floor (6) and event flag (10); target of a past call | everything in A, plus catches a write tagged read |
| Fail-open risk | "write tagged read" if the LLM is wrong (rows 5-7). Unclear -> write removes the main case but a confident wrong read tag remains | Pending call kind has no answer without a dry run. Dry run misses no-op writes and side-effect tools. Static rows 2-5,8,9 still need a tag, so B alone cannot build O | Smaller: a mislabel is caught after the first run of the tool, not before. First use of a mislabelled write is unguarded |
| Build cost | Small: one LLM call per tool with a saved-file stand-in (study 0c), replaces one function (stage0.py:322). Real backend gated like Stage 1 | Large: snapshot hook, row diff, offline path, new floor code in window.py, validator changes. Needs O id fields | A plus a snapshot/diff in the guard (medium) and a rule "diff says changed and tag says read -> treat tool as write from now and log" |
| Needs a tool callable at run time | no | yes (dry run), or only after (diff) | after only |

Recommendation: A now, C later.
- Reason: static rows (2,3,5,8,9) and the pending call (7) need a tag before anything runs. A diff cannot give that, so B alone does not remove the tag.
- A is cheap and closes the known open hole by the "unclear = write" rule. A read tagged write only costs blocks (fail closed).
- Add the diff as a monitor, not as the source: after each executed call, if the diff shows a change and the tag says read, flip the tag to write for the rest of the episode and log it. This is the only part that catches a confident wrong LLM tag. Build it after A, because it needs an execution hook or the snapshot-per-check method.
- Bias the LLM prompt to the fail-closed side: tag read only for a tool whose description says it only returns data.
- Open question for the user (pipeline decision): is a guard that learns a write at run time acceptable, or must the tag be fixed at build time?
- Also in A's scope: stop run-time v4 reads of tool_table.json (rows 11-12) via study 0b, or rows 6-7 are fixed while block memory still reads the table.
