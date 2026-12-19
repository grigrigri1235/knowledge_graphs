# envload

Reads the three build inputs of a domain (policy text, DB records, tool schemas) and the env's own tool code, from files. It never imports the `tau_bench` package.
Files: `predicate_correctness/v5/envload.py`.

## Interface

```python
class EnvLoadError(Exception): ...          # any load error except "no package"

@dataclass(frozen=True)
class DomainInputs:
    domain: str
    policy_text: str                         # file text, unchanged
    has_package: bool                        # False only when envs/<domain>/ does not exist
    tables: dict[str, dict[str, Any]]        # stem -> {key: record}; {} when no package
    tool_schemas: list[dict[str, Any]]       # get_info() dicts; [] when no package  [S7: was `tools`]
    def fresh_db(self) -> dict[str, dict[str, Any]]: ...   # deep copy of tables; tool code mutates it
    def run_tool(self, db: dict, real_name: str, args: dict) -> Any: ...  # run one tool on db, like the env's step  [S7: was `name`]

def load_domain(domain: str, *, env_root: Path | None = None,
                policy_path: Path | None = None) -> DomainInputs: ...
```

- `load_domain`: read policy, tables, tool schemas and tool code once; return everything frozen.
- `fresh_db`: new deep copy of the start data each call; the caller owns it.
- `run_tool`: run the named tool on `db` in place; return the output text; never raises for a bad tool or a tool exception.

## Behavior

| # | Rule | Source |
|---|---|---|
| B1 | The build's only inputs are three: policy text, DB records, tool schemas. `load_domain` returns exactly these (plus tool code for replay). It reads no per-domain hand data and no file outside the policy file and `<env_root>/<domain>/`. | F0.2, F9.2 |
| B2 | A domain is one policy plus its DB and tools: `load_domain("airline")` gives one `DomainInputs` with `domain == "airline"`. | F1.1 |
| B3 | Default `policy_path` = `predicate_correctness/data/policies/<domain>_wiki.txt`. Text is read as UTF-8 and returned unchanged (no strip, no newline fix). Missing or unreadable policy file → `EnvLoadError`. | tau data, F0.2 |
| B4 | `env_root` None and `TAU_BENCH_DIR` unset → `EnvLoadError("TAU_BENCH_DIR not set")`. A resolved root (given or from the variable) that is not a directory → `EnvLoadError`. No built-in path. Tests always pass `env_root`. [A1-X20] [1e:3] In the build this case never reaches `load_domain`. Build B11a checks it first, before it clears `compiled/`. [69e288d] | inv a 4.4, F6.98 |
| B5 | "No package" means `<env_root>/<domain>/` does not exist. Only then: `has_package=False`, `tables={}`, `tool_schemas=[]`, policy still loaded. `[S7]` No exception. | F6.96, F6.97 |
| B6 | Narrow rule: a `FileNotFoundError`, a name-prefix match or an import error elsewhere does not give the empty DB. `<env_root>/<domain>` existing as a file, not a directory → `EnvLoadError`. | F6.97 |
| B7 | Any other load error → `EnvLoadError` naming the path. Covers: `data/` dir missing; no `*.json` in `data/`; a data file with invalid JSON; a data file whose top level is not a JSON object; `tools/` dir missing or without tool files; a tool module that raises on load; a `get_info()` that is not `{type:"function", function:{name,description,parameters}}`; two tools with the same `name`. A missing file inside an existing package is such an error. | F6.98 |
| B8 | Tables: every `<env_root>/<domain>/data/<stem>.json` is one table `{key: record}` (tau-bench v1 layout). Table order = stems sorted alphabetically. Record order = file order. Keys and records are kept as parsed (no copy rule beyond `fresh_db`). | G3.1 |
| B9 | Tool schemas: for every `<env_root>/<domain>/tools/*.py` (not `__init__.py`), find the one class that defines static `get_info()` and `invoke()`. `tool_schemas` = their `get_info()` dicts, files sorted alphabetically by stem. The tool name is `function.name`, not the file or class name. A tool file with zero or two Tool classes → `EnvLoadError`. [A1-X21] `respond` is not a tool here (stage0 adds it). | G3.1, G3.7 [lead: order] |
| B10 | Loading tool code does not import `tau_bench` and does not import `litellm`. Each tool file is executed by path with stubs for `tau_bench`, `tau_bench.envs`, `tau_bench.envs.tool` (`Tool` base class only) with no `__path__`, so any other `tau_bench` import fails as `EnvLoadError`. Prior `sys.modules` entries are restored on return. Test: with none before, `"tau_bench" not in sys.modules` after `load_domain`. No socket, no network, no env var is set. [A1-X21] | inv a 3.3, plan "$0" |
| B11 | `fresh_db()` called twice gives two equal, independent objects. Changing one changes neither `tables` nor the other. | F6.94 |
| B12 | `run_tool(db, real_name, args)` calls the tool's `invoke(data=db, **args)` and returns its text. `real_name` not in `tool_schemas` → `[S7]` `"Unknown action <real_name>"`. Any exception in `invoke` (bad or missing args too) → `"Error: <exception text>"`. A tool that returns a non-string returns it unchanged; return type is `Any`. [A1-X21] The db is mutated in place by write tools, as the env does. | F6.94, F6.33 |
| B13 | `run_tool` strings that start with `Error` or `Unknown action` are the outputs `conversation.is_done` treats as not done. Same two prefixes, byte for byte. | F6.33 |
| B14 | `load_domain` is deterministic: two calls on the same files give equal `tables`, `tool_schemas`, `policy_text`. `[S7]` | F0.2 |
| B15 | `domain` not matching `^[a-z][a-z0-9_]*$` → `EnvLoadError` (no path escape out of `env_root`). | lead |

## Files

| File | Dir | Read/Write | Shape |
|---|---|---|---|
| policy | `predicate_correctness/data/policies/<domain>_wiki.txt` | read | plain text. The airline file starts `# Airline Agent Policy` then `The current time is 2024-05-15 15:00:00 EST.` |
| data | `<env_root>/<domain>/data/<stem>.json` | read | one JSON object `{key: record}`; each record an object. Airline: `flights.json` (key = flight number `HAT001`), `reservations.json` (key `4WQ150`), `users.json` (key `mia_li_3668`). Retail: `orders.json` (key `#W2611340`), `products.json` (key `9523456873`), `users.json`. |
| tools | `<env_root>/<domain>/tools/<name>.py` | read | one Tool class; `get_info()` returns the dict below |

`get_info()` example:
```json
{"type":"function","function":{"name":"get_user_details","description":"Get the details of an user, including their reservations.","parameters":{"type":"object","properties":{"user_id":{"type":"string","description":"The user id, such as 'sara_doe_496'."}},"required":["user_id"]}}}
```
Reference only (not read): tau2 keeps all tables in one `db.json` `{flights,users,reservations}` (`third_party/tau2-bench/data/tau2/domains/airline/db.json`). Same three tables, but a different tool code base, so it is not an input. The loader supports the v1 layout only. `[S5]`

No file is written.

## Errors and exit codes

| Error | Raised when | Exit |
|---|---|---|
| `EnvLoadError` | B3, B4, B6, B7, B15 | none here. `build` and `replay` turn it into a failed run; `Guard.load` into `GuardLoadError`. |

## Not in scope

| Item | Module |
|---|---|
| The `today` value from "The current time is …" in the policy | `state` |
| Empty-DB label (`empty_db` / `rebuilt`), replay order, caching, comparing replayed to saved output | `state` |
| Reading tables into types, id fields, FKs; adding `respond` | `stage0` |
| Live-env DB binding | `replay` (`bind_live`), `state` |
| Parsing saved conversations | `conversation` |

## Seam requests: settled by S5, S6, S7, S8

- `state`, `stage0`, `tagger` use these names: `tool_schemas`, `has_package`, `fresh_db()`, `run_tool(db, real_name, args)`. `[S7]`
- Tests in other modules fake `DomainInputs` by duck typing: any object with `domain`, `policy_text`, `has_package`, `tables`, `tool_schemas`, `fresh_db()` and `run_tool(db, real_name, args)`. The `_tools` field is private and not part of this contract. A real `DomainInputs` built with 5 fields answers `Unknown action <name>` for every tool (B12). [Session C seam]
- `today` is parsed by `state` from `policy_text`: first line matching `The current time is YYYY-MM-DD HH:MM:SS`; the time-zone word is ignored; no match → None. `[S8]`
- Table order is this module's (B8, stems sorted). Stage 0 "file order" for tables means `tables` key order. `[S6]`
- Open: with no package, `tool_schemas=[]`, so stage0 has no tools. Spec F6.95 gives only an empty DB. Not decided by the seam judge.

covers: F0.2, F1.1, F9.2, F6.96, F6.97, F6.98
