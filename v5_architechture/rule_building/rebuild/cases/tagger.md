# Cases: tagger
Contract: `RB/contracts/tagger.md` (backend: `RB/contracts/backends.md`, `FakeBackend`).
Facts: F3.47-F3.54, F3.63-F3.76, F3.80-F3.83, F2.4, F9.3, F7.58 (F2.5 context only).
Public names: `get_tags`, `tagger_request`, `parse_answer`, `Tag`, `TagResult`, `TaggerError`, `TAGGER_SYSTEM`; `backends.FakeBackend`, `BackendError`, `AnswerPending`, `StaleAnswer`.

Log line format: `stage0: <event>: <tool>: <detail>` (`<tool>` is `-` where noted). "log has L" means the list contains the exact string L. Log order beyond "first line is tags_source" is not fixed; do not assert order except where stated.

## Fixtures

```python
def sch(name, desc="d", params=None):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": params if params is not None else {"type": "object", "properties": {}}}}

S3 = [sch("get_res", "Look up a reservation.", {"type":"object","properties":{"reservation_id":{"type":"string"}}}),
      sch("upd_res", "Change baggage.", {"type":"object","properties":{"reservation_id":{"type":"string"}}}),
      sch("book_res", "Book a flight.", {"type":"object","properties":{}})]
NAMES3 = ["get_res", "upd_res", "book_res"]

def row(tool, tag, ta=None, tt=None, reason="r"):
    return {"tool": tool, "tag": tag, "target_arg": ta, "target_type": tt, "reason": reason}
import json
def ans(*rows): return json.dumps({"tools": list(rows)})

GOOD = ans(row("get_res","read",None,None,"only looks up"),
           row("upd_res","update","reservation_id","reservation","changes baggage"),
           row("book_res","create",None,"reservation","adds a booking"))

CTRL = ("get_res","upd_res","book_res")   # tool names
UNCL = lambda reason: Tag("unclear", None, None, reason)
```
`FakeBackend({"tag_air": GOOD})` is `FB`. The domain in all `get_tags` cases is `"air"` unless noted.

## Cases

### Source choice and log head (B1-B6)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| TAG-1 | B1 table wins | `get_tags("air", S3, table={"get_res":"read","upd_res":"update","book_res":"create"}, backend=FB)` | `source=="table"`; `FB.calls==[]`; `request is None`; `answer is None` | F3.47, F3.66 |
| TAG-2 | B1 table, no backend | same table, `backend=None` | `source=="table"`, `tags["get_res"]==Tag("read",None,None,None)` | F3.47 |
| TAG-3 | B2 tagger path one call | `get_tags("air", S3, backend=FB)` | `source=="tagger"`; `len(FB.calls)==1`; `FB.calls[0][0]=="tag_air"`; `FB.calls[0][1]==tagger_request(S3)`; `FB.calls[0][1]` is a dict with keys `{"system","user"}` | F3.47, F3.63, F2.4 |
| TAG-4 | B2 key uses domain | `get_tags("retail", S3, backend=FakeBackend({"tag_retail": GOOD}))` | success; call key `"tag_retail"` | F9.3 |
| TAG-5 | B2 request and answer kept | TAG-3 | `result.request == tagger_request(S3)`; `result.answer == GOOD` | F3.63 |
| TAG-6 | B2 tags complete and parsed | TAG-3 | `tags == {"get_res":Tag("read",None,None,"only looks up"), "upd_res":Tag("update","reservation_id","reservation","changes baggage"), "book_res":Tag("create",None,"reservation","adds a booking")}` | F3.64 |
| TAG-7 | B3 none | `get_tags("air", S3)` | `source=="none"`; `tags=={}`; `request is None`; `answer is None` | F3.50, F3.47 |
| TAG-8 | B3/B4 none log | TAG-7 | `log[0]=="stage0: tags_source: -: none (no tag table, no tagger): every tool is a write with unknown effect"` | F3.50, F3.76 |
| TAG-9 | B4 table log head | TAG-1 | `log[0]=="stage0: tags_source: -: table"` | F3.76 |
| TAG-10 | B4 tagger log head | TAG-3 | `log[0]=="stage0: tags_source: -: tagger"` | F3.76 |
| TAG-11 | B3 no inference from words | `get_tags("air", [sch("delete_everything","Deletes all rows")])` | `tags=={}` (no guess from name or description) | F3.52 |
| TAG-12 | B5 one call per domain | `get_tags("air", S3, backend=FB)` (3 tools) | `len(FB.calls)==1` (not 3) | F2.4, F3.63 |
| TAG-13 | B6 no other model call | TAG-3 with `FakeBackend({"tag_air": GOOD})` | `[k for k,_ in calls]==["tag_air"]` | F2.4 |
| TAG-14 | B1 table beats backend even if table empty | `get_tags("air", S3, table={}, backend=FB)` | `source=="table"`; `FB.calls==[]` | F3.66 |

### Table path (B7-B11)
Table cases use `backend=None` and `S3` unless noted. `...` in a table means the S3 tools not named map to `"read"`.
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| TAG-15 | B7 text entry | `table={"get_res":"read","upd_res":"update","book_res":"create"}` | `tags["upd_res"]==Tag("update",None,None,None)` | F3.48 |
| TAG-16 | B7 no strip/lower | `table={"get_res":" READ ","upd_res":"update","book_res":"create"}` | `tags["get_res"].tag==" READ "` | F3.53, F3.54 |
| TAG-17 | B7 `Read` passes through | `table={"get_res":"Read", ...}` | `tags["get_res"].tag=="Read"` | F3.54 |
| TAG-18 | B11 `write` passes through | `table={"upd_res":"write", ...}` | `tags["upd_res"].tag=="write"`; log has no `tool_unclear` line for `upd_res` | F3.53, F3.52 |
| TAG-19 | B7 empty string is text | `table={"get_res":"", ...}` | `tags["get_res"]==Tag("",None,None,None)` | F3.48 |
| TAG-20 | B8 object entry | `table={"upd_res":{"tag":"update","target_arg":"reservation_id","target_type":"reservation"}, others "read"}` | `tags["upd_res"]==Tag("update","reservation_id","reservation",None)` | F3.48 |
| TAG-21 | B8 object, missing keys | `table={"upd_res":{"tag":"update"}, ...}` | `tags["upd_res"]==Tag("update",None,None,None)` | F3.48 |
| TAG-22 | B8 extra keys ignored | `table={"upd_res":{"tag":"update","owner":"x","reason":"y"}, ...}` | `tags["upd_res"]==Tag("update",None,None,None)` | F3.48 |
| TAG-23 | B8 non-text tag in object | `table={"upd_res":{"tag":5,"target_arg":"a","target_type":"t"}, ...}` | `tags["upd_res"]==Tag(None,"a","t",None)`; log has `stage0: tool_unclear: upd_res: table entry has no tag` | F3.48, F3.51 |
| TAG-24 | B8 object with no tag key | `table={"upd_res":{"target_arg":"a"}, ...}` | `tags["upd_res"]==Tag(None,"a",None,None)`; log has `stage0: tool_unclear: upd_res: table entry has no tag` | F3.48 |
| TAG-25 | B8 target fields as given, any type | `table={"upd_res":{"tag":"update","target_arg":7,"target_type":["x"]}, ...}` | `tags["upd_res"]==Tag("update",7,["x"],None)` | F3.48 |
| TAG-26 | B9 True | `table={"get_res":True, ...}` | `tags["get_res"]==Tag(None,None,None,None)`; log has `stage0: tool_unclear: get_res: table entry has no tag` | F3.49 |
| TAG-27 | B9 False | `table={"get_res":False, ...}` | `Tag(None,None,None,None)` | F3.49 |
| TAG-28 | B9 None | `table={"get_res":None, ...}` | `Tag(None,None,None,None)` | F3.49 |
| TAG-29 | B9 number | `table={"get_res":3, ...}` | `Tag(None,None,None,None)` | F3.49 |
| TAG-30 | B9 list | `table={"get_res":["read"], ...}` | `Tag(None,None,None,None)` | F3.49 |
| TAG-31 | B10 tool missing from table | `table={"get_res":"read"}` | `tags["upd_res"]==Tag("unclear",None,None,"not in the table")`; same for `book_res`; log has `stage0: tool_unclear: upd_res: not in the table` and same for `book_res` | F3.51, F3.76 |
| TAG-32 | B10 empty table | `table={}` | all three tools `Tag("unclear",None,None,"not in the table")`; 3 `tool_unclear` lines | F3.51 |
| TAG-33 | B10 stray key | `table={"get_res":"read","upd_res":"update","book_res":"create","ghost":"read"}` | `"ghost" not in tags`; log has `stage0: table_key_ignored: ghost: not a tool of this domain` | F3.51, F3.76 |
| TAG-34 | B10 table is complete | any table cases | `set(tags)==set(NAMES3)` for TAG-1, TAG-31, TAG-33 | F3.47 |
| TAG-35 | B10 clean table has no extra lines | `table={"get_res":"read","upd_res":"update","book_res":"create"}` | `log==["stage0: tags_source: -: table"]` | F3.76 |
| TAG-36 | B10 tool_unclear only for no-tag entries | `table={"get_res":"read","upd_res":"write","book_res":"create"}` | no `tool_unclear` line (only the head line) | F3.52, F3.53 |

### Prompt (B12-B15)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| TAG-37 | B12 shape | `r = tagger_request(S3)` | `set(r)=={"system","user"}`; `r["system"]==TAGGER_SYSTEM`; `isinstance(r["user"], str)` | F3.63 |
| TAG-38 | B12 user is JSON of name/description/parameters in order | `tagger_request(S3)["user"]` | `json.loads(user)` is a list of 3 objects, each with exactly keys `name`, `description`, `parameters`; names in order `["get_res","upd_res","book_res"]`; values equal those in `S3` | F3.63 |
| TAG-39 | B12 indent 2 | same | `user == json.dumps(json.loads(user), indent=2, ensure_ascii=False)` | F3.63 |
| TAG-40 | B12 unicode not escaped | `tagger_request([sch("t","Zürich 机票")])["user"]` | contains `Zürich 机票` and no `\\u` escape | F3.63 |
| TAG-41 | B12 deterministic | call twice with equal input | `tagger_request(S3)==tagger_request(S3)` | F3.63 |
| TAG-42 | B12 order follows schema order | reversed `S3` | names in `user` list are `["book_res","upd_res","get_res"]` | F3.63 |
| TAG-43 | B12 only three fields shown | schema whose function dict also has `"extra":"SECRET_X"` and outer `"type":"function"` | `"SECRET_X" not in user`; objects have exactly `name`,`description`,`parameters` | F3.59 |
| TAG-44 | B12 no type names, DB, policy | `tagger_request(S3)["user"]` | contains none of `"policy"`, `"type_names"`, `"database"` as added keys: parsed objects have no key beyond the three | F3.59 |
| TAG-45 | B13a sentence | `TAGGER_SYSTEM` | contains exactly ``Adding a record under a parent is `create`, even if the parent's id is an argument.`` | F3.80 |
| TAG-46 | B13b sentence | same | contains exactly `Give target_type as the kind of row the call changes.` | F3.81 |
| TAG-47 | B13c sentence | same | contains exactly `A call that sends, notifies or pays outside the system is a change, not a read.` | F3.82 |
| TAG-48 | B13 via request | `tagger_request(S3)["system"]` | contains all three sentences of TAG-45..47 | C3.4 |
| TAG-49 | B14 asks for JSON object with `tools` | `TAGGER_SYSTEM` | contains the text `"tools"` (wording around it not fixed) | F3.64 |
| TAG-50 | B14 five keys | `TAGGER_SYSTEM` | contains each of `tool`, `tag`, `target_arg`, `target_type`, `reason` (no fixed phrase) | F3.65 |
| TAG-51 | B14 tag values | `TAGGER_SYSTEM` | contains each of `read`, `update`, `create`, `unclear` (no fixed phrase or order) | F3.65 |
| TAG-52 | B15 no name | `get_tags("air", [{"type":"function","function":{"description":"x","parameters":{}}}], backend=FB)` | raises `TaggerError`; `FB.calls==[]` | inputs |
| TAG-53 | B15 name not text | `[sch(5)]`, `backend=FB` | `TaggerError`; no call | inputs |
| TAG-54 | REMOVED: B15 says "no `function.name` text"; `""` is text, so the contract does not fix it as malformed. See Questions Q2. | | | |
| TAG-55 | B15 duplicate name | `[sch("a"), sch("a")]`, `backend=FB` | `TaggerError`; `FB.calls==[]` | inputs |
| TAG-56 | REMOVED: the contract fixes `TaggerError` for `get_tags` (B15 "nothing is sent"), not that `tagger_request` itself validates. See Questions Q3. | | | |
| TAG-57 | B15 `TaggerError` is `ValueError` | TAG-55 | `issubclass(TaggerError, ValueError)` | inputs |
| TAG-58 | B15 no `function` key | `[{"type":"function"}]` | `TaggerError` | inputs |
| TAG-59 | B15 raised for table path too | `get_tags("air", [sch("a"), sch("a")], table={"a":"read"})` | `TaggerError` | inputs |
| TAG-127 | B2/B15 empty tool list is legal | `get_tags("air", [], backend=FakeBackend({"tag_air": '{"tools":[]}'}))` | no raise; `source=="tagger"`; exactly one call, key `"tag_air"`; `tags=={}`; `json.loads(result.request["user"])==[]` | F3.63, inputs |

### Answer parse (B16-B26)
Calls: `parse_answer(answer, NAMES3)` returns `(tags, log)`. "line X" means log contains `stage0: X`.
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| TAG-60 | B16 not JSON | `parse_answer("not json", NAMES3)` | all 3 tags `Tag("unclear",None,None,"answer unusable")`; log has `stage0: answer_unusable: -: not JSON` and 3 lines `stage0: tool_unclear: <t>: answer unusable` | F3.68 |
| TAG-61 | B16 empty string | `parse_answer("", NAMES3)` | same as TAG-60 | F3.68 |
| TAG-62 | B16 JSON but not object | `parse_answer("[1,2]", NAMES3)` | all unclear `answer unusable`; log has an `answer_unusable` line with detail `no list 'tools'` | F3.68 |
| TAG-63 | B16 no `tools` key | `parse_answer('{"x":[]}', NAMES3)` | all unclear; `stage0: answer_unusable: -: no list 'tools'` | F3.68 |
| TAG-64 | B16 `tools` not a list | `parse_answer('{"tools":{"a":1}}', NAMES3)` | all unclear; `no list 'tools'` | F3.68 |
| TAG-65 | B16 repeated key at top | `parse_answer('{"tools":[], "tools":[]}', NAMES3)` | all unclear; `stage0: answer_unusable: -: repeated key 'tools'` | F3.68 |
| TAG-66 | B16 repeated key inside a row | text with a row `{"tool":"get_res","tag":"read","tag":"update","target_arg":null,"target_type":null,"reason":"r"}` | whole answer unusable: all 3 `Tag("unclear",None,None,"answer unusable")`; `answer_unusable` line detail `repeated key 'tag'` | F3.68 |
| TAG-67 | B16 never raises | `parse_answer("\x00\xff{{", NAMES3)` | returns normally, all unclear | F3.68 |
| TAG-68 | B16 empty tools list | `parse_answer('{"tools":[]}', NAMES3)` | not unusable: no `answer_unusable` line; all 3 `tags[t].tag=="unclear"`; log has `stage0: tool_unclear: <t>: no row in answer` for each t (B22). Do not assert `Tag.reason` or target fields | F3.74 |
| TAG-69 | happy path | `parse_answer(GOOD, NAMES3)` | same tags as TAG-6; log has no `tool_unclear`, `row_ignored` or `answer_unusable` line | F3.64 |
| TAG-70 | B17 row not object | `{"tools":[5, <the 3 GOOD rows>]}` | tags equal TAG-6 tags; log has `stage0: row_ignored: -: row is not an object` | F3.69, F3.76 |
| TAG-71 | B17 row is a list | `{"tools":[["get_res"], ...good]}` | `row_ignored` `row is not an object` | F3.69 |
| TAG-72 | B17 row is null | `{"tools":[null, ...good]}` | same | F3.69 |
| TAG-73 | B17 tool not text | row `{"tool":7,"tag":"read","target_arg":null,"target_type":null,"reason":"r"}` plus good rows | `stage0: row_ignored: -: tool is not text` | F3.69 |
| TAG-74 | B17 ignored row leaves tool unclear | `'{"tools":[5]}'` | all 3 `tags[t].tag=="unclear"`; log has `stage0: tool_unclear: <t>: no row in answer` for each t; exactly one `row_ignored` line | F3.69, F3.74 |
| TAG-75 | B18 unknown tool | rows = good + `row("ghost","read")` | `"ghost" not in tags`; log has `stage0: row_ignored: -: unknown tool 'ghost'` | F3.70, F3.76 |
| TAG-76 | B18 tool name case differs | `ans(row("GET_RES","read"))` | log has `stage0: row_ignored: -: unknown tool 'GET_RES'`; `"GET_RES" not in tags`; `tags["get_res"].tag=="unclear"`; log has `stage0: tool_unclear: get_res: no row in answer` | F3.70 |
| TAG-77 | B18 name with spaces not stripped | `ans(row(" get_res","read"))` | log has `stage0: row_ignored: -: unknown tool ' get_res'`; `tags["get_res"].tag=="unclear"` | F3.70 |
| TAG-78 | B19 missing key | `get_res` row without `reason` (5-key rows for the others from GOOD) | `tags["get_res"].tag=="unclear"` (other fields not asserted); log has a line starting `stage0: tool_unclear: get_res: row keys are not exactly` (tail not fixed) | F3.71 |
| TAG-79 | B19 extra key | `get_res` row of GOOD plus `"owner":"x"` | `tags["get_res"].tag=="unclear"`; a line starting `stage0: tool_unclear: get_res: row keys are not exactly` | F3.71 |
| TAG-80 | B19 bad row not rescued by good row | rows: bad `get_res` row (missing `reason`) then good `get_res` row | `tags["get_res"].tag=="unclear"` | F3.71 |
| TAG-81 | B19 good row first, bad second | rows: good `get_res` row then bad (extra key) `get_res` row | `tags["get_res"].tag=="unclear"` | F3.71 |
| TAG-82 | B19 other tools unaffected | TAG-78 input with good rows for the other two | `upd_res`, `book_res` parsed as in GOOD | F3.71 |
| TAG-83 | B20 duplicates that agree | rows: `row("get_res","read",None,None,"first")`, `row("get_res","read",None,None,"second")` + good others | `tags["get_res"]==Tag("read",None,None,"first")`; no `tool_unclear` line for `get_res` | F3.72 |
| TAG-84 | B20 agree on three fields, differ in reason | same as TAG-83 | the first row is used (reason `"first"`) | F3.72 |
| TAG-85 | B21 differ in tag | `ans(row("get_res","read"), row("get_res","update"))` | `tags["get_res"].tag=="unclear"`; log has `stage0: tool_unclear: get_res: conflicting rows` | F3.73 |
| TAG-86 | B21 differ in target_arg | `row("upd_res","update","a","t")`, `row("upd_res","update","b","t")` | unclear; `conflicting rows` | F3.73 |
| TAG-87 | B21 differ in target_type | `row("upd_res","update","a","t")`, `row("upd_res","update","a","u")` | unclear; `conflicting rows` | F3.73 |
| TAG-88 | B21 three rows, 2 agree 1 differs | read, read, update for `get_res` | unclear; `conflicting rows` | F3.73 |
| TAG-89 | B21 JSON equality for nested | two rows with `target_arg` `{"a":[1,2]}` both | agree, first used, `tags["upd_res"].target_arg=={"a":[1,2]}` | F3.72 |
| TAG-90 | B22 tool with no row | `ans(<GOOD get_res row>)` only | `tags["upd_res"].tag=="unclear"` and `tags["book_res"].tag=="unclear"` (reason and target fields not asserted); log has `stage0: tool_unclear: upd_res: no row in answer` and `stage0: tool_unclear: book_res: no row in answer` | F3.74 |
| TAG-91 | B23 `write` | row `row("upd_res","write","a","t")` | `tags["upd_res"].tag=="unclear"`; log has `stage0: tool_unclear: upd_res: tag 'write' is not read, update, create or unclear` | F3.75 |
| TAG-92 | B23 `Read` (case) | row `row("get_res","Read")` | unclear; detail `tag 'Read' is not read, update, create or unclear` | F3.75 |
| TAG-93 | B23 padded | row `row("get_res"," read")` | unclear; detail `tag ' read' is not read, update, create or unclear` | F3.75 |
| TAG-94 | B23 number | row `row("get_res",5)` | unclear; detail `tag '5' is not read, update, create or unclear` | F3.75 |
| TAG-95 | B23 null | row `row("get_res",None)` | unclear; a `tool_unclear` line for `get_res` starting `tag ` and ending `is not read, update, create or unclear` | F3.75 |
| TAG-96 | B23 all three valid tags accepted | GOOD | tags `read`, `update`, `create` kept as given | F3.75 |
| TAG-97 | B24 model said unclear | row `row("get_res","unclear",None,None,"cannot tell")` | `tags["get_res"].tag=="unclear"`; log has `stage0: tool_unclear: get_res: model said unclear: cannot tell` | F3.76 |
| TAG-98 | B24 unclear row | `ans(row("upd_res","unclear","a","t","why"))` | `tags["upd_res"].tag=="unclear"`; log has `stage0: tool_unclear: upd_res: model said unclear: why`. B24 writes `Tag("unclear", …)`: target fields and reason not asserted | F3.76 |
| TAG-99 | B25 fields copied unchanged | row `row("upd_res","update",5,["x"],{"k":1})` | `tags["upd_res"]==Tag("update",5,["x"],{"k":1})` | F3.83 |
| TAG-100 | B25 not checked against schema | row `row("get_res","update","no_such_arg","no_such_type","r")` | `tags["get_res"]==Tag("update","no_such_arg","no_such_type","r")` | F3.83 |
| TAG-101 | B25 known hole: wrong but self-consistent accepted | `ans(row("get_res","create",None,None,"r"), <GOOD upd_res, book_res rows>)` | `tags["get_res"]==Tag("create",None,None,"r")`; no `tool_unclear` line for `get_res` | F7.58 |
| TAG-102 | B25 reason null | row with `reason: null` | `tags[...].reason is None` | F3.83 |
| TAG-103 | B26 read keeps fields | row `row("get_res","read","reservation_id","reservation","r")` | `tags["get_res"]==Tag("read","reservation_id","reservation","r")` | F3.64 |
| TAG-104 | B29 every tool covered | `parse_answer(...)` for TAG-60, 70, 75, 85, 90 | `set(tags)==set(NAMES3)` (never an unknown tool, never a missing one) | F3.74 |
| TAG-105 | empty `tool_names` | `parse_answer(GOOD, [])` | `tags=={}`; log has 3 `row_ignored` lines, `unknown tool 'get_res'` etc. | F3.70 |
| TAG-106 | one tool only | `parse_answer(ans(row("only","read")), ["only"])` | `tags=={"only":Tag("read",None,None,"r")}`; no `tool_unclear`, `row_ignored` or `answer_unusable` line | F3.64 |
| TAG-107 | unicode names | tool `"vérifier_vol"`, row for it, `tool_names=["vérifier_vol"]` | parsed, `tags["vérifier_vol"].tag=="read"` | F3.64 |
| TAG-108 | log lines are plain strings | TAG-85 | `all(isinstance(l,str) for l in log)` and every line starts with `stage0: ` | F3.76 |
| TAG-109 | each unclear tool has a line | TAG-90 | `log` contains exactly one `tool_unclear` line per unclear tool (2) | F3.76, F3.78 |
| TAG-110 | parse via get_tags: log merges | `get_tags("air", S3, backend=FakeBackend({"tag_air": ans(row("get_res","read"), row("ghost","read"))}))` | `source=="tagger"`; `log[0]=="stage0: tags_source: -: tagger"`; log also has the `row_ignored` line and 2 `tool_unclear: ... no row in answer` lines | F3.76 |
| TAG-111 | whole-answer unusable via get_tags | `get_tags("air", S3, backend=FakeBackend({"tag_air":"oops"}))` | `source=="tagger"`; `log[0]=="stage0: tags_source: -: tagger"`; all 3 tools `Tag("unclear",None,None,"answer unusable")`; log has `stage0: answer_unusable: -: not JSON`; `result.answer=="oops"`; `result.request==tagger_request(S3)` | F3.68 |

### Backend errors (B27-B28)
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| TAG-112 | B27 BackendError propagates | `get_tags("air", S3, backend=FakeBackend({}))` (no answer for key) | raises `BackendError` (message names `tag_air`) | F3.67 |
| TAG-113 | B27 AnswerPending propagates unchanged | `get_tags("air", S3, backend=FileBackend(tmp_path))` (no answer file) | raises, `type(exc) is AnswerPending` (not wrapped) | F3.67 |
| TAG-114 | B27 StaleAnswer propagates | `FileBackend(tmp_path)`; `tmp_path/"tag_air.answer.json"` holds `{"request_hash": "0"*64, "text": GOOD}` | raises, `type(exc) is StaleAnswer` | F3.67 |
| TAG-115 | B27 same exception object | stub backend raising a prepared `RuntimeError("net")` | `pytest.raises(RuntimeError)` and `excinfo.value is that object` | F3.67 |
| TAG-116 | B27 error does not become a tag | TAG-112 | no `TagResult` returned (the call raises) | F3.67 |
| TAG-117 | B27 exhausted sequence | `FakeBackend({"tag_air": ["x"]})` and call `get_tags` twice | second call raises `BackendError` | F3.67 |
| TAG-118 | B28 non-text answer | stub backend whose `complete` returns `None` | no raise; `source=="tagger"`; all 3 `Tag("unclear",None,None,"answer unusable")`; log has exactly one line starting `stage0: answer_unusable: -: ` (detail not fixed); `result.answer` not asserted | lead |
| TAG-119 | B28 bytes answer | stub returns `b'{"tools":[]}'` | all tools `answer unusable` | lead |
| TAG-120 | B28 int answer | stub returns `5` | all `answer unusable` | lead |
| TAG-121 | B30 key only | `get_tags("air", ...)` with a spy backend | spy sees key `"tag_air"` and a dict request; nothing else | F2.5 |

### Table path result type
| id | behavior | input | expected | fact |
|---|---|---|---|---|
| TAG-122 | `Tag` is frozen | `Tag("read",None,None,None)`; assign `.tag = "x"` | raises `dataclasses.FrozenInstanceError` | F3.48 |
| TAG-123 | `Tag` equality by value | `Tag("read",1,2,3)==Tag("read",1,2,3)` | true | F3.48 |
| TAG-124 | `TagResult` fields | `get_tags("air", S3)` | has attributes `source`, `tags`, `log`, `request`, `answer`; no `fallback_count` attribute | F3.78 |
| TAG-125 | table input not mutated | table dict compared before/after | equal | F3.47 |
| TAG-126 | schemas not mutated | deep copy of `S3` compared after `get_tags(..., backend=FB)` | equal | F3.63 |

## Trace
F3.47 -> TAG-1, TAG-2, TAG-3, TAG-7, TAG-34, TAG-125
F3.48 -> TAG-15, TAG-19, TAG-20, TAG-21, TAG-22, TAG-25, TAG-122, TAG-123
F3.49 -> TAG-26, TAG-27, TAG-28, TAG-29, TAG-30
F3.50 -> TAG-7, TAG-8
F3.51 -> TAG-23, TAG-24, TAG-31, TAG-32, TAG-33
F3.52 -> TAG-11, TAG-18, TAG-36
F3.53 -> TAG-16, TAG-18, TAG-36
F3.54 -> TAG-16, TAG-17
F3.59 -> TAG-43, TAG-44
F3.63 -> TAG-3, TAG-5, TAG-127, TAG-12, TAG-37, TAG-38, TAG-39, TAG-40, TAG-41, TAG-42, TAG-126
F3.64 -> TAG-6, TAG-49, TAG-69, TAG-103, TAG-106, TAG-107
F3.65 -> TAG-50, TAG-51
F3.66 -> TAG-1, TAG-14
F3.67 -> TAG-112, TAG-113, TAG-114, TAG-115, TAG-116, TAG-117
F3.68 -> TAG-60, TAG-61, TAG-62, TAG-63, TAG-64, TAG-65, TAG-66, TAG-67, TAG-111
F3.69 -> TAG-70, TAG-71, TAG-72, TAG-73, TAG-74
F3.70 -> TAG-75, TAG-76, TAG-77, TAG-105
F3.71 -> TAG-78, TAG-79, TAG-80, TAG-81, TAG-82
F3.72 -> TAG-83, TAG-84, TAG-89
F3.73 -> TAG-85, TAG-86, TAG-87, TAG-88
F3.74 -> TAG-68, TAG-74, TAG-90, TAG-104
F3.75 -> TAG-91, TAG-92, TAG-93, TAG-94, TAG-95, TAG-96
F3.76 -> TAG-8, TAG-9, TAG-10, TAG-23, TAG-24, TAG-26, TAG-31, TAG-33, TAG-35, TAG-70, TAG-75, TAG-97, TAG-98, TAG-108, TAG-109, TAG-110
F3.78 -> TAG-109, TAG-124
F3.80 -> TAG-45
F3.81 -> TAG-46
F3.82 -> TAG-47
F3.83 -> TAG-99, TAG-100, TAG-102
F2.4 -> TAG-3, TAG-12, TAG-13
F9.3 -> TAG-4
F7.58 -> TAG-101
F2.5 -> TAG-121 (context only)
C3.4 -> TAG-48
inputs (B15) -> TAG-52, TAG-53, TAG-55, TAG-57, TAG-58, TAG-59, TAG-127 (TAG-54, TAG-56 removed)
Note: facts F3.78/F3.59/C3.4 are cited in B lines; F3.55-F3.62, F3.77, F3.79 are not owned by this contract.

## Questions
Settled by the reviewer (designer doubts):
- `Tag.reason` and target fields for B19/B21/B22/B23/B24 are not fixed by the contract. Only B10 (`not in the table`) and B16 (`answer unusable`) fix the full `Tag`. Cases assert `.tag=="unclear"` plus the log line only (TAG-68, 74, 76, 78, 79, 85, 90, 98).
- B19 tail text is open: prefix only (TAG-78, 79). B23 for a non-text tag: prefix and suffix only (TAG-95). For text and integers `tag '<x>'` with the raw value is fixed (TAG-91..94).
- B14 wording is not verbatim (only B13 is). TAG-49..51 check that the words appear, not phrases.
- `{"tool": 7, ...}`: B17 applies. B19 needs a tool to make unclear, and there is none. No order question.
- TAG-66 stays: B16 and F3.68 say a repeated key "in any object" makes the whole answer unusable. B19 is for well-formed JSON rows.
- Empty `tool_schemas` has no malformed item, so B15 does not apply. B2 then fixes one call (TAG-127).
- `parse_answer` log content beyond the events table is not fixed (whether it adds a `tags_source` line). Cases assert absence of the bad-event lines, not `log==[]`.
- JSON equality for `1` vs `1.0` vs `true` (B20/B21): not tested.

Open (lead decides; none changes what the guard blocks or allows, the cost or the run shape):
- Q1: Should `Tag.reason` equal the log detail for every unclear tool (B19, B21, B22, B23), and should B24 keep the row's target fields? Stage 0 treats any unclear tag as unknown effect, so no guard change. (blocks: none; TAG-68, 90, 98 would tighten)
- Q2: Is `function.name == ""` malformed (B15)? If not, the backend key and log lines still work. (blocks: TAG-54)
- Q3: Does `tagger_request` raise `TaggerError` on malformed schemas, or only `get_tags`? (blocks: TAG-56)
- Q4: `TagResult.answer` for a non-text backend return (B28): raw object, `None` or `str(x)`? Build writes it to `answer.txt`, so build needs to know. (blocks: none; TAG-118 leaves it open)

## Review (Opus)
Counts: fixed 20, added 1, removed 2.
- TAG-49, 50, 51: B14 is not verbatim. Assert words, not phrases.
- TAG-54 REMOVED: `""` is text under B15 wording (Q2).
- TAG-56 REMOVED: contract does not say `tagger_request` validates (Q3).
- TAG-68, 74, 76, 77, 90: reason for B22 not fixed. Assert `.tag` and the exact log line. Inputs made exact.
- TAG-69, 101, 106: `log==[]` / "no log line" loosened to "no bad-event lines", since `parse_answer` log content beyond events is not fixed.
- TAG-70: "good tools parsed" made exact (TAG-6 tags).
- TAG-78, 79: removed the `UNCL(...)` pin; prefix check stated as one line prefix.
- TAG-85: input made exact.
- TAG-98: B24 `Tag("unclear", …)` does not fix the other fields. Assert `.tag` and the `model said unclear: why` line.
- TAG-111: added `log[0]` head check and the `not JSON` line (B4, B16).
- TAG-113, 114: exact FileBackend setup; `type(exc) is` check. A stub raising `AnswerPending(...)` would guess its constructor.
- TAG-118: added one `answer_unusable` line (B28 → B16); detail not fixed.
- TAG-127 added: empty tool list, tagger path, one call, `tags=={}` (B2, B15).
- Table section note: `...` means the other tools map to `"read"`.
- Trace updated (F3.63, F3.76, inputs).

## Session C additions (tests in `test_tagger_sc_ar.py`)
| id | rule | input | expected | fact |
|---|---|---|---|---|
| TAG-sc-T8 | B28, B16 | backend `complete` returns `{"tools": []}` (dict) | every tool `Tag("unclear", None, None, "answer unusable")`; `TagResult.answer is None` | lead |
