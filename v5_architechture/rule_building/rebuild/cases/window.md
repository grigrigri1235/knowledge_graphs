# Cases: window (prefix WN)

Blind case list from `contracts/window.md` and facts F6.x. Public interface only: `windows`, `has_id`, `key_ok`, constants, dataclasses.
Reviewed by the case reviewer (Opus): 158 cases, 5 slices. Deleted ids are gone on purpose; do not re-add them. Rulings are marked **R:**.

## Fixtures (shared by all cases)
- **Fake conversation** (`FakeConv`): `talk_before(i)` returns the given `Talk(index, role, text)` items with `index < i`, in order. `executed_before(step)` returns the given `Call` list as is (the fake does the "earlier" filter, not `window`). Seam: contract inputs, no monkeypatch. Tests pass a real `Step` with `index` = the pending message index.
- **Fake O**: the skeleton `O.tool` / `O.tool_by_real` raise `NotImplementedError` (G1 owns ontology). So use a small fake class with `tool(name)` and `tool_by_real(real)` that returns skeleton `Tool` objects built with skeleton `Arg` dataclasses. `tool_by_real` looks up `original`, else `name`; unknown names give `None`.
- Tools (name / original / kind / effect / target_arg / args):
  - `update_booking` / `UpdateBooking` / write / update / `booking_id` / `booking_id` (refers_to booking), `note` (plain).
  - `create_order` / `CreateOrder` / write / create / - / `customer_id` (refers_to customer), `owner_id` (owner=True, refers_to customer), `item_ids` (value_type list, refers_to item), `memo` (plain).
  - `touch_thing` / `TouchThing` / write / None / - / `thing_id` (refers_to thing), `owner_id` (owner=True, refers_to thing), `thing_ids` (value_type list, refers_to thing).
  - `get_booking` / `GetBooking` / read / - / - / `booking_id` (refers_to booking), `ids` (value_type list, refers_to booking).
  - `respond` / `respond` / respond / - / - / no args.
- A list arg always has both a list `value_type` in O and a list value in the call, so a test never depends on which of the two the code reads.
- Arg order: `pending.args` and call `args` dicts are built in the same order as the O `args` list, so "arg order" is one order.
- Words: pass `words=[]` unless a case says otherwise (an empty list ignores nothing). Word-list entries in tests are always lower case (open point 1).
- A `Call` is `Call(index, pos, call_id, name=<real name>, args, args_error=None, output, executed=True, done)`.
- Notation: `T[i] u:"text"` = Talk index i, user; `a:` = agent. `uN`/`aN` = user/agent Talk at index N. Window results are lists of `pos`.
- **floor=k** in slices D and E means: pending `update_booking(booking_id="BK7731")`, and one earlier call `UpdateBooking(booking_id="BK7731")` at index k with `done=True`. There may or may not be an agent Talk with the same index k (same message); the case says.
- Unless stated: pending is `update_booking(booking_id="BK7731")`, step index = one past the last Talk, no calls (no floor), filler text has no id.

## Slice A: key filter, has_id, constants, errors (39 cases)

| id | input | expected | facts |
|---|---|---|---|
| WN-001 | constants `SPAN`, `MIN_KEY_LEN`, `FALLBACK_USER_TURNS` | 8, 4, 2 | F6.25 |
| WN-003 | `key_ok("AB1", [])` (3 chars, has digit) | False (too short) | F6.47 |
| WN-004 | `key_ok("AB12", [])` (exactly 4) | True (boundary) | F6.47 |
| WN-006 | `key_ok("", [])` | False | F6.47 |
| WN-007 | `key_ok("refund", [])` (letters only, lower) | False | F6.48, F6.50 |
| WN-008 | `key_ok("Premium", [])` (letters only, capitalised) | False | F6.48, F6.50 |
| WN-009 | `key_ok("ABCDEF", [])` (letters only, all upper) | True | F6.48, F6.50 |
| WN-010 | `key_ok("abcdef1", [])` (digit makes it an id) | True | F6.48 |
| WN-011 | `key_ok("mia_li_3468", [])` | True | F6.48, F6.50 |
| WN-012 | `key_ok("abcd_efgh", [])` (`_`, lower, no digit) | True | F6.48 |
| WN-013 | `key_ok("abcd-efgh", [])` (`-`) | True | F6.48 |
| WN-014 | `key_ok("ABCDEF", ["abcdef"])` (all upper, lower-cased form in list) | False | F6.49 |
| WN-015 | `key_ok("BK7731", ["bk7731"])` list hits an id with digits | False (list applies to every id that passed B9, B10) | F6.49 |
| WN-016 | `key_ok("BK7731", ["other"])` | True | F6.49 |
| WN-017 | `key_ok("BK7731", [])` empty list ignores nothing | True | F6.49 |
| WN-018 | `key_ok("BK7731", None)` (system list may or may not exist on the host) | True, no exception (an id with digits is not a dictionary word) | F6.49, B12, B13 |
| WN-020 | `has_id("Booking BK7731 is set", "BK7731")` | True | F6.51 |
| WN-021 | `has_id("booking bk7731 ok", "BK7731")` text lower | True | F6.51 |
| WN-022 | `has_id("BK7731", "bk7731")` id lower, whole text | True | F6.51 |
| WN-023 | `has_id("see #BK7731.", "BK7731")` | True | F6.51, B58 |
| WN-024 | `has_id("see (BK7731)", "BK7731")` | True | F6.51, B58 |
| WN-025 | `has_id("BK7731-x", "BK7731")` hyphen after | True | F6.51 |
| WN-026 | `has_id("BK7731x", "BK7731")` letter after | False | F6.52 |
| WN-027 | `has_id("aBK7731", "BK7731")` letter before | False | F6.51 |
| WN-028 | `has_id("bk7731_", "BK7731")` underscore after | False | F6.52 |
| WN-029 | `has_id("a_BK7731", "BK7731")` underscore before | False | F6.51 |
| WN-030 | `has_id("BK77310", "BK7731")` digit after | False | F6.51 |
| WN-031 | `has_id("1BK7731", "BK7731")` digit before | False | F6.51 |
| WN-032 | `has_id("xmia_li_3468", "mia_li_3468")` | False | F6.51, B19 |
| WN-033 | `has_id("hi mia_li_3468!", "mia_li_3468")` id with `_` | True | F6.51 |
| WN-034 | `has_id("CU-44210 and CU-4421", "CU-4421")` first hit is a longer token, a later hit is whole | True (any whole occurrence counts) | F6.51 |
| WN-037 | `has_id("", "BK7731")` | False | F6.51 |
| WN-038 | `has_id("bk 7731", "BK7731")` | False (no fuzzy match) | F6.52 |
| WN-039 | `has_id("BK7731", "BK-7731")` | False (no fuzzy on punctuation) | F6.52 |
| WN-040 | `has_id("é BK7731", "BK7731")`; `has_id("éBK7731", "BK7731")` | True; False (`é` is a letter by `isalpha`) | F6.51, B19 |
| WN-041 | `has_id("٣BK7731", "BK7731")` Arabic-Indic digit before | False (`isdigit`) | F6.51, B19 |
| WN-187 | `has_id("réservation ré-4421 confirmée", "RÉ-4421")` | True (case ignored for non-ASCII letters) | F6.51 |
| WN-043 | `windows(...)` with `pending.action="nope"` (fake `o.tool("nope")` gives None) | raises `WindowError` | B4, F1.9 |
| WN-044 | `windows(...)` with `pending=Pending("respond", {}, "ok")`, one user Talk | no error; returns a `Windows` | B4, B5 |

## Slice B: match ids per kind (32 cases)

Setup: one Talk `T[0] u:"hi"` unless stated, step index 1. Check `Windows.match_ids`.

| id | input | expected | facts |
|---|---|---|---|
| WN-050 | update `booking_id="BK7731"`, `note="x"` | `("BK7731",)` (plain arg `note` gives no id) | F6.42 |
| WN-051 | update, `booking_id=12345` (int) | `("12345",)` (int turned to text) | F6.42, G6.19 |
| WN-052 | update, `booking_id=True` | `()` (bool is not an int here) | G6.19 |
| WN-053 | update, `booking_id=""` | `()`, no error | F6.34, G6.19 |
| WN-054 | update, `booking_id` missing | `()` | F6.34 |
| WN-055 | update, `booking_id` = `["BK7731"]`, `1.5`, `None` (parametrised) | `()` each | G6.19, B16 |
| WN-056 | update, `booking_id="abc"` | `()` (too short) | F6.47 |
| WN-057 | update, `booking_id="refund"` | `()` (letters only) | F6.48 |
| WN-058 | update, `booking_id="ABCDEF"`, `words=["abcdef"]` | `()` | F6.49 |
| WN-059 | create `customer_id="CU-4421"`, `owner_id="CU-9999"`, `item_ids=["IT-1111"]`, `memo="MM-0001"` | `("CU-4421",)` (owner left out; list value left out; plain arg left out) | F6.43, B-X44 |
| WN-061 | unknown effect `thing_id="TH-1001"`, `owner_id="TH-2002"` | `("TH-1001", "TH-2002")` (owner included, arg order) | F6.44 |
| WN-062 | unknown effect `thing_id="TH-1001"`, `thing_ids=["TH-3003"]` | `("TH-1001",)` (list arg skipped) | F6.44 |
| WN-063 | unknown effect `thing_id="TH-1001"`, `owner_id="TH-1001"` | `("TH-1001",)` (kept once) | B15 |
| WN-064 | read `booking_id="BK7731"`, `ids=["BK1111","BK2222"]` | `("BK7731","BK1111","BK2222")` (list expanded, in order) | F6.45, G6.20 |
| WN-065 | read `ids=["BK1111", None, True, "ab", "BK2222"]` | `("BK1111","BK2222")` | G6.19, F6.47 |
| WN-066 | read `booking_id="BK1111"`, `ids=["BK1111","BK1111"]` | `("BK1111",)` | B15 |
| WN-067 | read with `args={}` | `()` | F6.45 |
| WN-069 | reply `reply_text="Booking BK7731 is done"`; earlier `GetBooking(booking_id="BK7731")` `done=True` | `("BK7731",)` | F6.46, G6.21 |
| WN-070 | reply, same, but the earlier call has `done=False` | `("BK7731",)` (failed executed calls count) | G6.21, B-X45 |
| WN-071 | reply text holds `BK7731`; earlier `UpdateBooking(booking_id="BK9001", note="BK7731")` | `()` (plain arg is no source) | F6.46 |
| WN-072 | reply text holds `BK7731`; it is only in an earlier call's `output` | `()` (outputs are no source) | C6.1, G6.21 |
| WN-073 | reply text holds only `BK2222`; earlier `GetBooking(ids=["BK1111","BK2222"])` | `("BK2222",)` | F6.46, G6.20 |
| WN-074 | reply text "BK2222 and BK1111"; earlier calls passed `BK1111` then `BK2222` | **R:** assert `set(match_ids)=={"BK1111","BK2222"}` and `len==2`; order not asserted (open point 2) | F6.46 |
| WN-075 | reply text "ab done"; earlier `GetBooking(booking_id="ab")` | `()` (key filter on known ids) | G6.21, F6.47 |
| WN-076 | reply text "refund done"; earlier `GetBooking(booking_id="refund")` | `()` | G6.21, F6.48 |
| WN-077 | reply `reply_text=None`; earlier call with `BK7731` | `()`, no error | B63, F3.27 |
| WN-078 | reply `reply_text=123` | `()`, no error | B63 |
| WN-079 | reply `reply_text=""` | `()` | B62 |
| WN-080 | reply text "BK7731"; no earlier calls | `()` | B62 |
| WN-081 | reply text holds `MX-5555`; earlier `MysteryTool(ref="MX-5555")`, name not in O | **R:** `()`. B15: a known id must come from a type-referring arg; an unknown tool has none. | F6.46, B15 |
| WN-082 | reply text "BK7731x"; known id `BK7731` | `()` | F6.52 |
| WN-083 | reply text "bk7731 done"; known id `BK7731` | `("BK7731",)` (the known id, as spelled in the call) | F6.51 |

## Slice C: floor (30 cases)

Setup: filler Talk `u0`, `a1`, ... up to the step; calls at the stated indices. Check `Windows.floor`. Calls are `done=True` unless stated.

| id | input | expected | facts |
|---|---|---|---|
| WN-084 | update `BK7731`; earlier `UpdateBooking(booking_id="BK7731")` at 2 | `floor=2` | F6.26 |
| WN-085 | same-target updates at 2 and 4 | `floor=4` | F6.26 |
| WN-086 | only an earlier `UpdateBooking(booking_id="BK9001")` | `None` | F6.26, F6.36 |
| WN-087 | same-target update at 2, `done=False` | `None` | F6.31 |
| WN-088 | same-target update `done=True` at 2, `done=False` at 4 | `floor=2` | F6.31 |
| WN-089 | earlier `TouchThing(thing_id="BK7731")` | `None` (other tool) | F6.26 |
| WN-090 | earlier `GetBooking(booking_id="BK7731")` | `None` (read tool) | F6.32 |
| WN-091 | earlier `UpdateBooking(note="x")` (no target arg) at 3 | `floor=3` | F6.35, B24 |
| WN-092 | earlier `UpdateBooking(booking_id="")` at 3 | `floor=3` | F6.35, B24 |
| WN-093 | pending `booking_id=12345`; earlier `UpdateBooking(booking_id="12345")` at 3 | `floor=3` (compared as text) | F6.26, B22 |
| WN-094 | pending update with `booking_id` missing; earlier `UpdateBooking(booking_id="BK9001")` at 3 | `floor=3` (any args) | F6.34, B23 |
| WN-095 | pending update with no target; only earlier same-tool call has `done=False` | `None` | F6.34, F6.31 |
| WN-097 | create; earlier `CreateOrder(customer_id="CU-0001")` at 3 | `floor=3` (any args) | F6.27 |
| WN-098 | create; only an earlier `UpdateBooking` | `None` | F6.27 |
| WN-099 | create; only an earlier `CreateOrder` with `done=False` | `None` | F6.31 |
| WN-100 | unknown effect `thing_id="TH-1001"`; earlier `TouchThing(thing_id="TH-9999")` at 5 | `floor=5` (any args) | F6.28, B26 |
| WN-101 | unknown effect; only an earlier `UpdateBooking` at 5 | `None` (same tool only) | F6.28, F6.60 |
| WN-102 | read `booking_id="BK7731"`; earlier `UpdateBooking(booking_id="BK7731")` at 4 | `floor=4` | F6.29 |
| WN-103 | read `booking_id="BK7731"`; earlier `CreateOrder(item_ids=["BK7731"])` at 4 | `floor=4` (any write tool, list expanded, any referred type) | F6.29, F6.37, B27 |
| WN-104 | read `BK7731`; earlier `UpdateBooking(booking_id="BK9001", note="BK7731")` | `None` (plain arg) | F6.29 |
| WN-105 | read `BK7731`; earlier `GetBooking(booking_id="BK7731")` | `None` (read never floors) | F6.32 |
| WN-106 | read `BK7731`; earlier same-id `UpdateBooking` with `done=False` | `None` | F6.31 |
| WN-107 | read `BK7731`; earlier `UpdateBooking(booking_id="bk7731")` | `None` (exact text, case matters) | B27, C6.2 |
| WN-108 | read `booking_id="BK7731"`, `ids=["BK1111"]`; writes holding `BK7731` at 2 and `BK1111` at 6 | `floor=6` | F6.29 |
| WN-109 | read `BK7731`; earlier `MysteryTool(ref="BK7731")` (not in O), `done=True` at 4 | **BLOCKED (AMENDMENT A1).** Proposed: `floor=4` | F6.39, B-X46 |
| WN-110 | reply text "BK7731 done"; earlier `GetBooking(booking_id="BK7731")` at 2 and `UpdateBooking(booking_id="BK7731")` at 4 | `floor=4` | F6.30 |
| WN-111 | reply text "all done" (no known id); earlier `UpdateBooking(booking_id="BK7731")` at 4 | `None` | F6.30, F6.36 |
| WN-112 | reply text "BK7731"; known from `GetBooking(booking_id="BK7731")` at 2; `UpdateBooking(booking_id="BK9001")` at 4 whose output holds "BK7731" | `None` | C6.1 |
| WN-113 | reply text "BK7731"; known from `GetBooking` at 2; `MysteryTool(ref="BK7731")` `done=True` at 4 | **BLOCKED (AMENDMENT A1).** Proposed: `floor=4` | B-X46, B28 |
| WN-114 | pending step `(index=3, pos=1)`; `executed_before` returns `UpdateBooking(booking_id="BK7731")` at `(index=3, pos=0)` with an output | `floor=3` (the call's `index`) | B20, B-X1 |

Blocked cases: test writers write WN-109 and WN-113 with the proposed value and mark them `@pytest.mark.xfail(reason="AMENDMENT A1", strict=False)` until the main session rules.

## Slice D: span, mentions, start, retry (31 cases)

"retry from k" = `retry.start == k` and retry runs to the last message.

| id | input | expected | facts |
|---|---|---|---|
| WN-120 | `u0:"hi"`, `a1:"ok"`, `u2:"BK7731 please"` | `kind="mention"`, `first.msgs=[1,2]`, `first.start=1` | F6.53, F6.55 |
| WN-121 | `u0:"BK7731"`, `a1`, `u2` | `first.msgs=[0,1,2]`, `start=0` (no extra before the first message) | F6.55, B43 |
| WN-122 | talk 0..7 alternating `u0,a1,...`; `u4` mentions | `first.msgs=[3..7]` | F6.55, B2 |
| WN-123 | pending `respond` with `reply_text="REPLY BK7731"`; `u0:"BK7731?"`; known from a `GetBooking(booking_id="BK7731")` | no `Msg.text` equals the reply text; last msg pos = last Talk index | B2, C6.11 |
| WN-124 | calls with outputs "OUT-TEXT" in the conversation | every `Msg.text` is one of the Talk texts | B3, F6.40, F6.58 |
| WN-125 | talk has a role `"system"` item at 1 and `"tool"` at 2 among user/agent items | those never appear in `first.msgs` or the fallback | B6 |
| WN-126 | `u0:"BK7731"` | `first.msgs[0] == Msg(speaker="user", text="BK7731", pos=0)` | S45 |
| WN-127 | Talk indices 0, 2, 5 (`u0`, `a2`, `u5:"BK7731"`) | `first.msgs=[2,5]` (extra = previous Talk item, not index 4) | B41 |
| WN-128 | talk 0..9, only `u0` mentions | span = 2..9, no mention → `kind="fallback"` | F6.41, B35 |
| WN-129 | talk 0..9 alternating, `u2` mentions | `first.msgs=[1..9]` (extra pos 1 lies outside the span) | F6.55, G6.23 |
| WN-131 | talk 0..8 (9 msgs); Talk 1 is a user message that mentions | `first.msgs=[0..8]` | B41 |
| WN-132 | floor=3 with agent Talk 3 in the same message; talk 0..9; user Talk 4 mentions | `first.msgs=[4..9]`, `start=4` (pos 3 ≤ floor) | B42 |
| WN-133 | floor=3 (no Talk 3); talk 0..2, 4..9; user Talk 5 mentions | `first.msgs=[4..9]` (extra 4 > floor) | B41, B42 |
| WN-134 | floor=3; only `u2` mentions (before floor); talk to 7 | `kind="fallback"`; no msg with pos ≤ 3 | F6.60, B35 |
| WN-135 | floor=3; talk 4..14 after it; user Talk 5 mentions (span is 7..14) | `kind="fallback"` | F6.40, B31 |
| WN-136 | filler 0..3, `u4`, `a5:"BK7731"`, `u6:"thanks"`, `a7:"ok"` | agent 5 counted: `first.msgs=[4..7]` | F6.53, B38 |
| WN-137 | `u0`, `a1`, `u2`, `a3:"BK7731"` (last) | `kind="fallback"` | F6.54, B61 |
| WN-139 | `u0`, `a1:"BK7731"`, `a2:"ok"` | not counted (no user after) → `kind="fallback"` | B39 |
| WN-140 | talk 0..6; `u2` mentions; `a6` mentions, no user after | `first.start=1`, `retry=None` | B39, B40 |
| WN-141 | talk 0..6; Talk 2 and Talk 5 are user messages that mention | `first.start=4` | B40, F6.53 |
| WN-142 | same as WN-141 | `retry.start=1`, `retry.msgs=[1..6]` | F6.56, B45, B60 |
| WN-143 | `u0:"hi"`, `u1:"BK7731"`, `u2:"BK7731 again"` (adjacent mentions) | `first.msgs=[1,2]`; `retry.msgs=[0,1,2]` | B45, B46 |
| WN-144 | `u0:"BK7731"`, `u1:"BK7731"`, `a2` | first start 0 (extra 0), retry start 0 → `retry=None` | B46, G6.24 |
| WN-145 | floor=3 (agent Talk 3 present); user Talks 4 and 5 mention; talk to 7 | first start 4; retry start 4 (extra 3 ≤ floor) → `retry=None` | B42, B46 |
| WN-146 | single user mention | `retry=None` | B47 |
| WN-148 | read `booking_id="BK7731"`, `ids=["BK9001"]`; `u2:"BK7731"`, user Talk 6 `"BK9001"`; talk 0..7 | `first.start=5`, `retry.start=1` | F6.53, F6.56 |
| WN-149 | `u2:"is #BK7731 ok"`; and (param) `u2:"(BK7731)"` | `kind="mention"` | B58 |
| WN-150 | `u2:"BK7731a and a_BK7731"` only | `kind="fallback"` | B59 |
| WN-151 | `u2:"bk7731 please"` | `kind="mention"` | F6.51 |
| WN-152 | update `booking_id="AB1"`; `u2:"AB1"` | `match_ids=()`, `kind="fallback"` | B57 |
| WN-191 | floor=5 with agent Talk 5 (same message as the floor call); user Talk 6 `"BK7731"`; talk 0..7 | `first.msgs=[6,7]`; Talk 5 never in any window | B31, B42, L15 |

## Slice E: fallback, empty, kinds, purity, invariants (26 cases)

Fallback cases use pending update with `booking_id` missing (no match ids) unless stated.

| id | input | expected | facts |
|---|---|---|---|
| WN-154 | `u0,a1,u2,a3,u4,a5` | `kind="fallback"`, `first.msgs=[2,4,5]` | F6.57, G6.25 |
| WN-155 | `u0,a1,u2,u3` | `[1,2,3]` (conversation order) | B50 |
| WN-156 | `u0,u1,u2` | `[1,2]` | B52 |
| WN-157 | `u0,a1` | `[0,1]` | B52, B64 |
| WN-158 | `a0,a1` | `[1]` | B52 |
| WN-159 | `a0`, then `u1..u9` | `[0,8,9]` (fallback looks past the span) | B51 |
| WN-160 | pending update `BK7731`; floor=3; `u0,a1,a2`, no Talk 3, `u4..u9`, no mention after floor | `[8,9]` (agent 2 ≤ floor never enters) | B51, F6.38 |
| WN-162 | WN-154 setup | `retry=None`, `first.start=2` | B48, B49 |
| WN-165 | empty `talk_before`, no calls | `first.msgs=()`, `first.start=None`, `retry=None`, `kind="empty"`, `floor=None` | B55, F6.88 |
| WN-166 | floor=5 with agent Talk 5 as the last Talk; `u2:"BK7731"` before it; step 6 | `kind="empty"`, `first.msgs=()`, `floor=5` | B56, B53 |
| WN-167 | talk 0..4; floor=5 (call after all talk), step index 6 | `kind="empty"`, `first.msgs=()` | B53 |
| WN-169 | reply text "BK7731 done"; known from `GetBooking`; `u2:"BK7731?"` | `kind="mention"` | F6.46, B15 |
| WN-171 | reply `reply_text=None`; talk `u0,a1` | `kind="fallback"`, no error | B63 |
| WN-172 | read `ids=["BK1111","BK2222"]`; `u2:"BK2222"` | `kind="mention"` | G6.20 |
| WN-173 | create `customer_id="CU-4421"`, `owner_id="CU-9999"`; only `u2:"CU-9999"` | `kind="fallback"` | F6.43 |
| WN-174 | unknown effect `thing_id="TH-1001"`, `owner_id="TH-2002"`; `u2:"TH-2002"` | `kind="mention"` | F6.44 |
| WN-175 | unknown effect `thing_id="TH-1001"`; `TouchThing` call at 3; `u2:"TH-1001"`, `u4`, `a5` | `floor=3`, `kind="fallback"`, `first.msgs=[4,5]` | F6.60 |
| WN-176 | one conversation: `TouchThing` at 3, `UpdateBooking(booking_id="BK7731")` at 6; once with pending update `BK7731`, once with pending `touch_thing` | floors 6 and 3 | F6.28, F6.60, F7.46 |
| WN-177 | call `windows` twice with the same input | equal results | B7 |
| WN-178 | call with a floor call present, then same talk with no calls | second has `floor=None`, window from the whole talk | B1, B7 |
| WN-179 | after a call, the fake's Talk and Call lists and `pending.args` are unchanged | unchanged | B7 |
| WN-180 | `u0:"update BK7731"`, `a1:"sure?"`, `u2:"no"`; `UpdateBooking(booking_id="BK7731")` done at 3 (no Talk 3); `u4:"BK7731 again"`, `a5`; step 6 | `floor=3`; `first.msgs=[4,5]`; pos 2 not in `first` (previous Talk 2 ≤ floor) | B30, B42, F6.59, F7.47 |
| WN-181 | update `BK7731`, `words=["bk7731"]`, `u2:"BK7731"` | `match_ids=()`, `kind="fallback"` | B11, B13, F6.49 |
| WN-192 | pending update `BK7731`; talk `u0,a1,u2,a3,u4:"BK7731",a5`; step index 3 | `first.msgs=[0,1,2]`, `kind="fallback"` (talk at or after the step is not seen) | B2 |
| WN-189 | invariant, checked by a helper on every `windows()` result in slices D and E | non-empty `first` ⇒ `first.start == first.msgs[0].pos`; empty ⇒ `start is None`; same for `retry` | Window doc |
| WN-190 | invariant (same helper) | `pos` strictly rises in `first.msgs` and `retry.msgs`; `kind=="empty"` iff `first.msgs==()`; `retry` is None unless kind is mention | B54, B48 |

## Slice F: code review 1 rulings (8 cases)
Fixtures: as in the fixtures section, plus `create_ticket` (create, `target_arg="parent_id"` refers_to ticket, `customer_id` refers_to customer) and `update_misc` (update, `target_arg=None`, `ref_id` refers_to thing). Rulings: `p2/g3/notes/lead_rulings.md` "window (code review 1)".

| case id | input | expected | fact id(s) |
|---|---|---|---|
| WN-193 | `has_id("İBK7731", "BK7731")` | False (the dotted capital I is a letter before the id) | F6.51, B19 |
| WN-194 | pending `UpdateBooking(booking_id="BK7731")`; executed `UpdateBooking(booking_id="BK7731")` done at 2; `UpdateBooking(booking_id="ZZ9999")` done at 4 | `floor=2` (same target wins over the later other-target same-tool call) | F6.26, B22 |
| WN-195 | same pending; executed `GhostTool(booking_id="BK7731")` done at 2 (real name not in O) | `floor=None` | F6.32, B21 |
| WN-196 | pending read `GetBooking(booking_id="BK7731")`; executed `UpdateBooking(booking_id="BK7731")` done at 2, same call done=False at 4 | `floor=2` (failed call never sets the floor) | F6.29, F6.31, B20, B27 |
| WN-197 | pending `create_ticket(parent_id="PARENT77", customer_id="CUST4411")` | `match_ids=("CUST4411",)` (the `target_arg` value is not a match id) | F6.43, B15 |
| WN-198 | pending update `booking_id="John Smith"`; again `"mia.li@shop.com"` | `match_ids=()` both (letters only, even with spaces or dots) | F6.48, B10 |
| WN-199 | pending `update_misc(ref_id="THING77")`; executed `update_misc` done at 2 and at 4 | `match_ids=()`, `floor=4` | F6.34, B16, B23 |
| WN-200 | `words=None`; first system word-list file unreadable, second readable and holding `abcdef`; pending update `booking_id="ABCDEF"`; seam: monkeypatch file access (open / Path / os.path), no contract seam | `match_ids=()` (second file used) | B13, L-b |

## Trace rows
F6.8, F6.9, F6.24 -> WN-177, WN-178, WN-179
F6.25 -> WN-001
F6.26 -> WN-084, WN-085, WN-086, WN-089, WN-093
F6.27 -> WN-097, WN-098
F6.28 -> WN-100, WN-101, WN-176
F6.29 -> WN-102, WN-103, WN-104, WN-108
F6.30 -> WN-110, WN-111
F6.31 -> WN-087, WN-088, WN-095, WN-099, WN-106
F6.32 -> WN-090, WN-105
F6.34 -> WN-053, WN-054, WN-094, WN-095
F6.35 -> WN-091, WN-092
F6.36 -> WN-086, WN-111
F6.37 -> WN-103
F6.40 -> WN-124, WN-135
F6.41 -> WN-128
F6.42 -> WN-050, WN-051
F6.43 -> WN-059, WN-173
F6.44 -> WN-061, WN-062, WN-174
F6.45 -> WN-064, WN-065, WN-067
F6.46 -> WN-069, WN-070, WN-071, WN-073, WN-074, WN-081, WN-169
F6.47 -> WN-003, WN-004, WN-006, WN-056, WN-075
F6.48 -> WN-007..WN-013, WN-057, WN-076
F6.49 -> WN-014..WN-018, WN-058, WN-181
F6.50 -> WN-007, WN-008, WN-009, WN-011
F6.51 -> WN-020..WN-025, WN-027, WN-029..WN-034, WN-037, WN-040, WN-041, WN-151, WN-187
F6.52 -> WN-026, WN-028, WN-038, WN-039, WN-082
F6.53 -> WN-120, WN-136, WN-141, WN-148
F6.54 -> WN-137, WN-139
F6.55 -> WN-120, WN-121, WN-122, WN-129
F6.56 -> WN-142, WN-143, WN-146, WN-148
F6.57 -> WN-154, WN-155
F6.58 -> WN-124
F6.59 -> WN-180
F6.60 -> WN-101, WN-134, WN-175, WN-176
F7.46 -> WN-100, WN-176
F7.47 -> WN-180
F9.4 -> WN-177, WN-190
Context: F6.38 -> WN-160; F6.39 -> WN-109, WN-113 (blocked); G6.19..G6.25 -> WN-051, WN-052, WN-064, WN-070, WN-129, WN-144, WN-154.

## Open points (reviewer rulings)
1. `words=` entries upper case. **R (LEAD):** tests use lower-case entries only. WN-019 deleted. See notes.
2. Order of reply match ids. **R (LEAD):** not asserted; WN-074 checks a set. Other kinds use arg order, which the fixture makes unique.
3. Calls whose real name is not in O. **R:** known ids (WN-081) settled by B15: none. Floor (WN-109, WN-113): AMENDMENT A1 in notes; both blocked.
4. Floor boundary. **R:** settled by B31/B42 and L15. A Talk with the same index as the floor call (same message) has `pos == floor`, so it is cut. WN-132, WN-145, WN-166, WN-191 test it.
5. WN-143 rewritten as the adjacent-mention case.

## Slice F trace rows
F6.43 -> WN-197; F6.48 -> WN-198; F6.26 -> WN-194; F6.29 -> WN-196; F6.34 -> WN-199; F6.51 -> WN-193.
