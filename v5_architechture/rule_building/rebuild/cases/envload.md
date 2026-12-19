# Cases: envload

Contract: `RB/contracts/envload.md`. Facts: F0.2, F1.1, F9.2, F6.96, F6.97, F6.98 (owned); F6.94, F6.33, G3.1, G3.7 (cited by B rows).
Public names: `load_domain`, `DomainInputs` (`domain, policy_text, has_package, tables, tool_schemas, fresh_db(), run_tool()`), `EnvLoadError`.

Notation: `ROOT` = `tmp_path / "envs"`. `P` = `tmp_path / "policy.txt"`. All cases call `load_domain(d, env_root=ROOT, policy_path=P)` unless the input says otherwise. "build FX" = write the files of that fixture under ROOT.

## Fixtures

### FX-POLICY (file `P`, written as bytes, UTF-8)
`"# Airline Agent Policy\r\n\r\nThe current time is 2024-05-15 15:00:00 EST.\n  Café — naïve ✈  \n\n"`
(CRLF, trailing blanks, unicode, final blank lines: must come back unchanged.)

### FX-MIN: package `ROOT/shop/`
`data/orders.json`:
```json
{"#A2": {"id": "#A2", "total": 5}, "#A1": {"id": "#A1", "total": 7, "items": [{"sku": "x", "qty": 1}]}}
```
`data/users.json`:
```json
{"u_b": {"name": "Bo", "orders": ["#A2"]}, "u_a": {"name": "Al", "orders": []}}
```
`tools/__init__.py`: empty file.
`tools/get_order.py`:
```python
from typing import Any, Dict
from tau_bench.envs.tool import Tool

class GetOrderDetails(Tool):
    @staticmethod
    def invoke(data: Dict[str, Any], order_id: str) -> str:
        import json
        orders = data["orders"]
        if order_id not in orders:
            return "Error: order not found"
        return json.dumps(orders[order_id])

    @staticmethod
    def get_info() -> Dict[str, Any]:
        return {"type": "function", "function": {"name": "get_order_details", "description": "Get an order.", "parameters": {"type": "object", "properties": {"order_id": {"type": "string", "description": "The id, such as '#A1'."}}, "required": ["order_id"]}}}
```
`tools/cancel_order.py`: same layout, class `CancelOrder`, `get_info` name `cancel_order_v2` (file stem differs from name), params `order_id` (required). `invoke(data, order_id)`: if id missing return `"Error: order not found"`; else `data["orders"][order_id]["status"] = "cancelled"` and return `"cancelled"`.
`tools/count_orders.py`: class `CountOrders`, name `count_orders`, no params. `invoke(data)` returns the int `len(data["orders"])` (non-string).
`tools/boom.py`: class `Boom`, name `boom`, params `{}`. `invoke(data)` raises `ValueError("kaput")`.
`tools/unknown_prefix.py`: class `Echo`, name `echo`, param `text`. `invoke(data, text)` returns `text` (used for prefix checks).

So FX-MIN tool files sorted by stem: `boom, cancel_order, count_orders, get_order, unknown_prefix`. Names in that order: `boom, cancel_order_v2, count_orders, get_order_details, echo`.
Tables sorted by stem: `orders, users`.

### FX-OK-INFO (valid `get_info` body used by fixtures below)
`{"type": "function", "function": {"name": "<N>", "description": "d", "parameters": {"type": "object", "properties": {}, "required": []}}}`

### Helper tool file template TOOL(name, cls)
`from tau_bench.envs.tool import Tool` + `class <cls>(Tool)` with static `invoke(data)` returning `"ok"` and static `get_info()` returning FX-OK-INFO with `<N>=name`.

### FX-BARE: package `ROOT/bare/`
`data/t.json` = `{"k": {"v": 1}}`, `tools/a.py` = TOOL("a_tool","A"). Smallest valid package.

## Cases

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| ENV-1 | B1, B2 | build FX-MIN, FX-POLICY; `r = load_domain("shop", env_root=ROOT, policy_path=P)` | `isinstance(r, DomainInputs)`; `r.domain == "shop"`; `r.has_package is True`; `r.policy_text`, `r.tables`, `r.tool_schemas` all non-empty | F1.1 |
| ENV-2 | B2 | build FX-BARE twice as `bare` and as `shop2` (same files); load both | two results; `r1.domain == "bare"`, `r2.domain == "shop2"`; each has own tables | F1.1 |
| ENV-3 | B1 | FX-MIN plus a stray `ROOT/shop/notes.txt` containing `"{{not json"` and a stray `ROOT/other/data/x.json` with invalid JSON; load `shop` | succeeds; `set(r.tables) == {"orders","users"}`; stray files not read | F0.2 |
| ENV-4 | B1 | FX-MIN; `dataclasses.fields(DomainInputs)` | the public fields (names not starting with `_`) are exactly `domain, policy_text, has_package, tables, tool_schemas`. A private field holding tool code is allowed (B1: "plus tool code for replay") | F0.2, F9.2 |
| ENV-5 | B1 | FX-MIN; set cwd to an empty tmp dir; no `TAU_BENCH_DIR` env var; pass env_root and policy_path | load works; no per-domain hand data file is needed | F9.2 |
| ENV-6 | B3 | FX-POLICY at P; load FX-BARE | `r.policy_text == "# Airline Agent Policy\r\n\r\nThe current time is 2024-05-15 15:00:00 EST.\n  Café — naïve ✈  \n\n"` (no strip, CRLF kept, no newline added or removed) | F0.2 |
| ENV-7 | B3 | P is an empty file | `r.policy_text == ""`, no error | F0.2 |
| ENV-8 | B3 | P does not exist | `EnvLoadError` (message content not fixed for B3) | F6.98 |
| ENV-9 | B3 | P is a directory | `EnvLoadError` | F6.98 |
| ENV-10 | B3 | P holds bytes `b"\xff\xfe\x00bad"` (not UTF-8) | `EnvLoadError` (unreadable) | F6.98 |
| ENV-11 | B3 | P has no trailing newline: `"abc"` | `policy_text == "abc"` | F0.2 |
| ENV-12 | B3 | `monkeypatch.chdir(REPO)` where `REPO` = the nearest ancestor of the test file that contains `predicate_correctness/data/policies/airline_wiki.txt`; `policy_path=None`; env_root has FX-BARE named `airline` | `r.policy_text == (REPO/"predicate_correctness/data/policies/airline_wiki.txt").open(encoding="utf-8", newline="").read()`; it starts with `"# Airline Agent Policy"`. Cwd is the repo root so a cwd-relative and a package-relative default both pass (see Q2) | F0.2 |
| ENV-13 | B3 | `monkeypatch.chdir(REPO)` (as ENV-12); `policy_path=None`; domain `nodefault` with a valid FX-BARE package under ROOT (no `nodefault_wiki.txt` exists) | `EnvLoadError` | F6.98 |
| ENV-14 | B4 | `env_root=None`, `monkeypatch.delenv("TAU_BENCH_DIR", raising=False)`, valid P | `EnvLoadError`; message contains `"TAU_BENCH_DIR not set"` | F6.98 |
| ENV-15 | B4 | `env_root=None`, `TAU_BENCH_DIR=str(ROOT)` set, FX-MIN under ROOT | loads; same result as ENV-1 | F6.98 |
| ENV-16 | B4 | `env_root=ROOT_A`, env var points at ROOT_B (other valid tree with different `shop`) | result is from ROOT_A (argument wins) | F6.98 |
| ENV-17 | B4 | `env_root=tmp_path/"missing"` (does not exist) | `EnvLoadError` (not a "no package" result: `has_package=False` is NOT returned) | F6.97, F6.98 |
| ENV-18 | B4 | `env_root` is an existing regular file | `EnvLoadError` | F6.98 |
| ENV-19 | B4 | `env_root=None`, `TAU_BENCH_DIR` points at a non-directory path | `EnvLoadError` | F6.98 |
| ENV-20 | REMOVED: `TAU_BENCH_DIR=""` is not fixed: `Path("")` is `.`, a directory, so a reading of "set" gives a no-package result, not an error (Q1) | | | |
| ENV-21 | B5 | ROOT exists and is empty; `load_domain("ghost", ...)`, valid P | no exception; `has_package is False`; `tables == {}`; `tool_schemas == []`; `policy_text` is P's text; `domain == "ghost"` | F6.96 |
| ENV-22 | B5 | no package: `fresh_db()` | returns `{}` | F6.96 |
| ENV-23 | B5 | no package, policy file missing | `EnvLoadError` (policy error still counts) | F6.98 |
| ENV-24 | B5 | no package: `run_tool({}, "anything", {})` | returns `"Unknown action anything"` | F6.96 |
| ENV-25 | B5 | ROOT has `shop/` (FX-MIN) and `shopx/` absent; load `shopx` | `has_package is False` (a name-prefix sibling `shop` does not make `shopx` exist; a prefix match is not a package) | F6.97 |
| ENV-26 | B6 | ROOT has `shopx/` only (FX-MIN renamed); load `shop` | `has_package is False`, tables `{}` (no prefix match either way) | F6.97 |
| ENV-27 | B6 | `ROOT/shop` is a regular file | `EnvLoadError`; message contains `"shop"` | F6.97 |
| ENV-28 | B6 | `ROOT/shop/` exists but is empty (no `data/`, no `tools/`) | `EnvLoadError` (not an empty-DB result) | F6.97, F6.98 |
| ENV-29 | B6 | package exists, `data/` present with `t.json`, `tools/` missing | `EnvLoadError` (a `FileNotFoundError` inside an existing package is an error, never `has_package=False`) | F6.97 |
| ENV-30 | B6 | tool file does `import nonexistent_pkg_zz` at top, in an existing package | `EnvLoadError` (an import error does not give the empty DB) | F6.97 |
| ENV-31 | B6 | `ROOT/shop` is a symlink to a directory holding FX-MIN | loads, `has_package is True` (symlink to a directory counts as existing directory) | F6.96 |
| ENV-32 | B7 | FX-BARE minus `data/` dir | `EnvLoadError`; message contains the path of `.../bare/data` | F6.98 |
| ENV-33 | B7 | FX-BARE with `data/` empty | `EnvLoadError`; message contains `.../bare/data` | F6.98 |
| ENV-34 | B7 | FX-BARE with `data/` holding only `readme.txt` (no `*.json`) | `EnvLoadError` | F6.98 |
| ENV-35 | B7 | FX-BARE plus `data/bad.json` = `{"k": ` (truncated) | `EnvLoadError`; message contains `bad.json` | F6.98 |
| ENV-36 | B7 | FX-BARE plus `data/list.json` = `[1, 2]` | `EnvLoadError`; message contains `list.json` | F6.98 |
| ENV-37 | B7 | FX-BARE with `data/s.json` = `"text"`, then another with `null`, then `3` (three runs) | each `EnvLoadError` naming `s.json` | F6.98 |
| ENV-38 | B7 | FX-BARE with `data/empty.json` of 0 bytes | `EnvLoadError` naming `empty.json` | F6.98 |
| ENV-39 | B7 | FX-BARE with `data/e.json` = `{}` (valid empty object) alongside `t.json` | loads; `r.tables["e"] == {}` | G3.1 |
| ENV-40 | B7 | FX-BARE minus `tools/` dir | `EnvLoadError`; message contains `.../bare/tools` | F6.98 |
| ENV-41 | B7 | FX-BARE with `tools/` containing only `__init__.py` | `EnvLoadError` | F6.98 |
| ENV-42 | B7 | FX-BARE with `tools/` empty | `EnvLoadError` | F6.98 |
| ENV-43 | B7 | FX-BARE plus `tools/bad.py` whose top line is `raise RuntimeError("load fail")` | `EnvLoadError`; message contains `bad.py` | F6.98 |
| ENV-44 | B7 | FX-BARE plus `tools/syn.py` with text `def (:` (syntax error) | `EnvLoadError` naming `syn.py` | F6.98 |
| ENV-45 | B7 | tool whose `get_info()` returns `{"type": "function"}` (no `function`) | `EnvLoadError` naming the tool file | F6.98 |
| ENV-46 | B7 | `get_info()` returns `{"type": "other", "function": {...valid...}}` | `EnvLoadError` | F6.98 |
| ENV-47 | B7 | `get_info()` function dict lacks `description` | `EnvLoadError` | F6.98 |
| ENV-48 | B7 | `get_info()` function dict lacks `parameters` | `EnvLoadError` | F6.98 |
| ENV-49 | B7 | `get_info()` function dict lacks `name` | `EnvLoadError` | F6.98 |
| ENV-50 | B7 | `get_info()` returns a list, not a dict | `EnvLoadError` | F6.98 |
| ENV-51 | B7 | `get_info()` itself raises `KeyError("x")` | `EnvLoadError` naming the file | F6.98 |
| ENV-52 | B7 | two tool files `a.py` (class A) and `b.py` (class B), both `get_info` name `same` | `EnvLoadError` (message content not fixed) | F6.98 |
| ENV-53 | B7 | extra key in `get_info` (e.g. `"function": {..., "strict": true}`) with valid core | loads; `tool_schemas[0]` equals the dict returned by `get_info()` exactly (extras kept) | G3.1 |
| ENV-54 | B8 | FX-MIN | `list(r.tables) == ["orders", "users"]` (sorted stems), even if files are created in the order `users.json`, `orders.json` | G3.1 |
| ENV-55 | B8 | FX-MIN | `list(r.tables["orders"]) == ["#A2", "#A1"]` (file order, not sorted); `list(r.tables["users"]) == ["u_b", "u_a"]` | G3.1 |
| ENV-56 | B8 | FX-MIN | `r.tables["orders"]["#A1"] == {"id": "#A1", "total": 7, "items": [{"sku": "x", "qty": 1}]}`; values kept as parsed (int stays int, nested list kept) | G3.1 |
| ENV-57 | REMOVED: "sorted alphabetically" does not fix mixed-case order (code-point vs case-folded). ENV-54 and ENV-61 cover order with lowercase stems (Q9) | | | |
| ENV-58 | B8 | FX-BARE plus `data/sub/inner.json` (in a subdirectory) and `data/y.json.bak` | `set(r.tables) == {"t"}`: only top-level `data/*.json` files are tables | G3.1 |
| ENV-59 | B8 | table file with unicode key `"clé_ü"` and value `{"nom": "é"}`, saved UTF-8 | kept exactly | G3.1 |
| ENV-60 | REMOVED: record shape inside a table is not an error rule in B7; a non-object record is not fixed either way (Q8) | | | |
| ENV-61 | B9 | FX-MIN | `[s["function"]["name"] for s in r.tool_schemas] == ["boom", "cancel_order_v2", "count_orders", "get_order_details", "echo"]` (files sorted by stem; `__init__.py` skipped; name from `get_info`, not file or class) | G3.1, G3.7 |
| ENV-62 | B9 | FX-MIN | `r.tool_schemas[3] == {"type": "function", "function": {"name": "get_order_details", "description": "Get an order.", "parameters": {"type": "object", "properties": {"order_id": {"type": "string", "description": "The id, such as '#A1'."}}, "required": ["order_id"]}}}` | G3.1 |
| ENV-63 | B9 | tool file with zero Tool classes (only a helper function) | `EnvLoadError` naming the file | F6.98 |
| ENV-64 | B9 | tool file with two classes that each define static `get_info` and `invoke` | `EnvLoadError` naming the file | F6.98 |
| ENV-65 | B9 | tool file with one Tool class plus an unrelated helper class that has no `get_info`/`invoke` | loads; the one Tool class is used | G3.1 |
| ENV-66 | B9 | tool file with a class defining `get_info` but no `invoke` | `EnvLoadError` (zero Tool classes) | F6.98 |
| ENV-67 | B9 | no tool named `respond` in tools; FX-MIN | `"respond"` not in names (stage0 adds it) | G3.1 |
| ENV-68 | REMOVED: mixed-case stem order not fixed (see ENV-57, Q9) | | | |
| ENV-69 | B9 | tools dir holds a subdirectory `tools/sub/t.py` | subdirectory file ignored | G3.1 |
| ENV-70 | B10 | ensure `"tau_bench" not in sys.modules` before; load FX-MIN | after return: `"tau_bench" not in sys.modules`, `"tau_bench.envs" not in sys.modules`, `"tau_bench.envs.tool" not in sys.modules` | F0.2 |
| ENV-71 | B10 | before the call `sys.modules["tau_bench"] = sentinel` (a `types.ModuleType("tau_bench")` object) and a sentinel for `tau_bench.envs.tool`; load FX-MIN | after return: both entries are the same sentinel objects (restored) | F0.2 |
| ENV-72 | B10 | `monkeypatch.delitem(sys.modules, "litellm", raising=False)` before; load FX-MIN | `"litellm" not in sys.modules` after | F0.2 |
| ENV-73 | B10 | tool file with `from tau_bench.envs.other import X` | `EnvLoadError` naming the file | F6.98 |
| ENV-74 | B10 | tool file with `import tau_bench.types` | `EnvLoadError` | F6.98 |
| ENV-75 | REMOVED: a tool file that itself imports `litellm` is not fixed: B10 forbids the loader importing it and gives no stub rule for it (Q3). ENV-72 covers the loader | | | |
| ENV-76 | B10 | load fails with `EnvLoadError` (ENV-43 setup) while a sentinel sits in `sys.modules["tau_bench"]` | sentinel restored after the exception | F0.2 |
| ENV-77 | B10 | monkeypatch `socket.socket` to raise `AssertionError` in the test; load FX-MIN; compare `dict(os.environ)` before and after | no socket call; environment unchanged | F0.2 |
| ENV-78 | B10 | tool class takes the `Tool` base from the stub: `class X(Tool)` with no other base setup | loads with no error (the stub provides `tau_bench.envs.tool.Tool`) | F0.2 |
| ENV-79 | B11 | FX-MIN; `a = r.fresh_db(); b = r.fresh_db()` | `a == b`; `a is not b`; `a["orders"] is not b["orders"]`; `a == r.tables`; `a is not r.tables` | F6.94 |
| ENV-80 | B11 | `a["orders"]["#A1"]["items"].append("z")`; `a["users"].clear()` | `r.tables` unchanged (equals the FX-MIN literals); a new `r.fresh_db()` equals the literals; `b` unchanged | F6.94 |
| ENV-81 | B11 | `r.fresh_db()` key order | `list(db) == ["orders","users"]`; inner key orders equal those in ENV-55 | F6.94 |
| ENV-82 | B11 | run `r.run_tool(a, "cancel_order_v2", {"order_id": "#A1"})`, then `r.fresh_db()` | fresh db has no `status` in `#A1` (start data unchanged by a run on an earlier copy) | F6.94 |
| ENV-83 | B12 | `db = r.fresh_db()`; `r.run_tool(db, "get_order_details", {"order_id": "#A2"})` | returns `'{"id": "#A2", "total": 5}'` (exact text of `json.dumps`) | F6.94 |
| ENV-84 | B12 | `r.run_tool(db, "cancel_order_v2", {"order_id": "#A1"})` | returns `"cancelled"`; `db["orders"]["#A1"]["status"] == "cancelled"`; `r.tables["orders"]["#A1"]` has no `status` (in-place on `db` only) | F6.94 |
| ENV-85 | B12 | `real_name="cancel_order"` (the file stem, not the schema name) | returns `"Unknown action cancel_order"`; db unchanged | F6.94 |
| ENV-86 | B12 | `real_name="nope"` | returns `"Unknown action nope"` exactly (type `str`, no raise) | F6.94 |
| ENV-87 | B12 | `real_name=""` | returns `"Unknown action "` (trailing space) | F6.94 |
| ENV-88 | B12 | `real_name="respond"` | returns `"Unknown action respond"` (not a tool here) | F6.94 |
| ENV-89 | B12 | `run_tool(db, "boom", {})` | returns `"Error: kaput"`; no exception | F6.33 |
| ENV-90 | B12 | `run_tool(db, "get_order_details", {})` (missing arg) | returns a `str` starting with `"Error: "`; message contains `"order_id"` | F6.33 |
| ENV-91 | B12 | `run_tool(db, "get_order_details", {"order_id": "#A1", "extra": 1})` (unknown arg) | returns a `str` starting with `"Error: "`; no raise | F6.33 |
| ENV-92 | B12 | `run_tool(db, "count_orders", {})` | returns `2` (an `int`, unchanged, not a string) | F6.33 |
| ENV-93 | B12 | `run_tool(db, "get_order_details", {"order_id": "#NOPE"})` | returns `"Error: order not found"` (tool's own text passes through unchanged, no second prefix) | F6.33 |
| ENV-94 | B12 | `run_tool(db, "echo", {"text": "héllo ✈"})` | returns `"héllo ✈"` | F6.94 |
| ENV-95 | B12 | `args` dict passed is not mutated by `run_tool` (deep compare before/after) | equal | F6.94 |
| ENV-96 | B12 | tool whose `invoke` raises an exception with empty text (`raise ValueError()`) | returns `"Error: "` | F6.33 |
| ENV-97 | B12 | tool whose `invoke` raises `Exception("a\nb")` | returns `"Error: a\nb"` | F6.33 |
| ENV-98 | B12 | `run_tool` on a db passed by the caller that is not from `fresh_db` (a hand-made `{"orders": {"#Z": {"id":"#Z","total":1}}}`) | tool runs on it: `get_order_details` with `#Z` returns `'{"id": "#Z", "total": 1}'` | F6.94 |
| ENV-99 | B12 | FX-MIN; `db = r.fresh_db()`; `r.run_tool(db, "cancel_order_v2", {"order_id": "#A1"})`, then `r.run_tool(db, "get_order_details", {"order_id": "#A1"})` | second call returns `'{"id": "#A1", "total": 7, "items": [{"sku": "x", "qty": 1}], "status": "cancelled"}'` (the later call sees the earlier write on the same db) | F6.94 |
| ENV-100 | B12, B13 | `run_tool(db, "echo", {"text": "Error: x"})` | returns `"Error: x"` unchanged (a tool's own `Error` text passes through, no extra prefix) | F6.33 |
| ENV-101 | B13 | unknown tool output | `out.startswith("Unknown action")` is True | F6.33 |
| ENV-102 | B13 | tool exception output | `out.startswith("Error")` is True | F6.33 |
| ENV-103 | B13 | tool success output `'{"id": "#A2", "total": 5}'` | `startswith(("Error","Unknown action"))` is False | F6.33 |
| ENV-104 | B14 | FX-MIN, load twice | `r1.tables == r2.tables`; `r1.tool_schemas == r2.tool_schemas`; `r1.policy_text == r2.policy_text`; `list(r1.tables) == list(r2.tables)`; same key orders per table | F0.2 |
| ENV-105 | REMOVED: pins no caching across loads; B14 fixes only equal results, and caching is `state`'s concern | | | |
| ENV-106 | B14 | `DomainInputs` frozen: `r.domain = "x"` | `dataclasses.FrozenInstanceError` | F0.2 |
| ENV-107 | B15 | `load_domain("Airline", ...)` | `EnvLoadError` (capital) | F6.98 |
| ENV-108 | B15 | `"../shop"`, `"a/b"`, `"a\\b"`, `".."`, `"."`, `""` | each `EnvLoadError` | F6.98 |
| ENV-109 | B15 | `"1shop"`, `"_shop"`, `"shop-x"`, `"shop x"`, `"shöp"` | each `EnvLoadError` | F6.98 |
| ENV-110 | B15 | `"a"`, `"a1"`, `"a_b_9"` with matching packages | load without error | F6.98 |
| ENV-111 | B15 | `"../outside"` where `tmp_path/outside/data/t.json` and `tools/a.py` exist as a valid package outside ROOT | `EnvLoadError`, no result with `has_package` True (no path escape) | F6.98 |
| ENV-112 | B15 | bad domain and missing policy file together | `EnvLoadError` (either cause) | F6.98 |
| ENV-113 | B7 | message names path: FX-BARE with `data/bad.json` invalid | `str(exc)` contains `str(ROOT / "bare" / "data" / "bad.json")` | F6.98 |
| ENV-114 | B7 | `EnvLoadError` is an `Exception` subclass, not a subclass of `FileNotFoundError` / `OSError` | `issubclass(EnvLoadError, Exception)` True; `issubclass(EnvLoadError, OSError)` False | F6.97 |
| ENV-115 | B12 | `run_tool` after a failed first call keeps working: `boom` then `get_order_details` | second call returns normal output | F6.33 |
| ENV-116 | REMOVED: "static `get_info()` and `invoke()`" does not clearly fix a non-static `invoke` (Q4). Real env tools are all static | | | |
| ENV-117 | REMOVED: tool-module state across two loads is not fixed by the contract (Q5) | | | |
| ENV-118 | B12, B13 | `run_tool(db, "echo", {"text": "Unknown action y"})` | returns `"Unknown action y"` unchanged | F6.33 |

## Trace

F0.2 -> ENV-3, ENV-4, ENV-6, ENV-7, ENV-11, ENV-12, ENV-70, ENV-71, ENV-72, ENV-76, ENV-77, ENV-78, ENV-104, ENV-106
F1.1 -> ENV-1, ENV-2
F9.2 -> ENV-4, ENV-5
F6.96 -> ENV-21, ENV-22, ENV-24, ENV-31
F6.97 -> ENV-17, ENV-25, ENV-26, ENV-27, ENV-28, ENV-29, ENV-30, ENV-114
F6.98 -> ENV-8, ENV-9, ENV-10, ENV-13, ENV-14, ENV-15, ENV-16, ENV-17, ENV-18, ENV-19, ENV-23, ENV-28, ENV-32 to ENV-38, ENV-40 to ENV-52, ENV-63, ENV-64, ENV-66, ENV-73, ENV-74, ENV-107 to ENV-113
F6.94 (cited) -> ENV-79 to ENV-88, ENV-94, ENV-95, ENV-98, ENV-99
F6.33 (cited) -> ENV-89 to ENV-93, ENV-96, ENV-97, ENV-100 to ENV-103, ENV-115, ENV-118
G3.1 (cited) -> ENV-39, ENV-53 to ENV-56, ENV-58, ENV-59, ENV-61, ENV-62, ENV-65, ENV-67, ENV-69
G3.7 (cited) -> ENV-61

## Questions

None of these changes what the guard blocks or allows, the cost, or the run shape. Real tau-bench env packages use lowercase stems, static tools, no module state and set `TAU_BENCH_DIR` to a real directory. So the lead can settle them without the user.

- Q1: `TAU_BENCH_DIR=""`: unset (error) or the path `.` (may give a no-package result)? (blocks: ENV-20)
- Q2: default `policy_path` base: repo root found from the package file, or cwd? Cases run with cwd = repo root, so both pass. (blocks: none; ENV-12, ENV-13 loosened)
- Q3: a tool file that does `import litellm`: stub it, fail as `EnvLoadError`, or let it import? (blocks: ENV-75)
- Q4: is a class with static `get_info` and a plain `invoke` a Tool class? (blocks: ENV-116)
- Q5: do two `load_domain` calls share tool-module state? (blocks: ENV-117)
- Q6: B12 "any exception": does it include `BaseException` subclasses (`KeyboardInterrupt`, `SystemExit`)? Likely only `Exception`, because catching Ctrl-C would be a bug. Not tested. (blocks: none)
- Q7: B8/B9 "sorted alphabetically": code-point order or case-folded? (blocks: ENV-57, ENV-68)
- Q8: a record inside a table that is not an object (`{"k": 5}`): error or kept? (blocks: ENV-60)
- Q9: broken symlink as `<env_root>/<domain>`, or a directory named `x.json` in `data/`: not fixed. Not tested. (blocks: none)
- Open (contract): with no package `tool_schemas=[]`, so stage0 has no tools. Settled for envload (ENV-21); stage0's side is open.

## Not yet covered

- Real airline/retail packages under `TAU_BENCH_DIR` (tests use tmp fixtures per B4).
- Q6, Q9 items.

## Review (Opus)

Counts: fixed 12, added 1, removed 8. Active cases: 110 (ENV-1..118 minus 8 removed).

- ENV-4 fixed: only public fields pinned; a private tool-code field is allowed (B1 "plus tool code").
- ENV-8, ENV-10 fixed: dropped "message contains P". B3 does not require naming the path (B7's rule covers "other" errors).
- ENV-12, ENV-13 fixed: cwd set to the repo root, found from the test file. Both base choices pass (Q2).
- ENV-20 removed: `""` is not fixed (Q1). An impl reading it as `.` returns no-package, not an error.
- ENV-52 fixed: dropped "message contains same". B7 only says the error names the path.
- ENV-57, ENV-68 removed: mixed-case sort not fixed (Q7).
- ENV-58 fixed: dropped `x.JSON` (case-sensitive glob is OS-dependent); now on FX-BARE with an exact expected set.
- ENV-60 removed: record shape is not a B7 error rule (Q8).
- ENV-72 fixed: test pops `litellm` from `sys.modules` first, so the check is not vacuous.
- ENV-75 removed: tool-side `import litellm` not fixed (Q3).
- ENV-97 fixed: wording only.
- ENV-99 fixed: now observable (read after write returns the exact JSON with `status`).
- ENV-100 fixed and split: was five checks of Python's `str.startswith`; now one exact pass-through check. Second half moved to ENV-118 (added).
- ENV-105 removed: pinned no caching; B14 fixes only equal results.
- ENV-109 fixed: dropped `"shop\n"`. Python `$` matches before a final newline, so it pins `fullmatch` vs `match`.
- ENV-116, ENV-117 removed: not fixed by the contract (Q4, Q5).
- Test-writer note: FX-MIN tool files import `Tool` into their namespace. The stub `Tool` base must not count as a second Tool class; ENV-1 and ENV-61 already catch that.
