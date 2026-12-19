# paid_gate

The $0 guard. It makes the paid or networked paths listed below raise before any money is spent. Stated limit: C-level network code not in the B11 list is not seen. [A1-X33] It works even though Azure Managed Identity lets calls work with no API key on this VM.
Files under `predicate_correctness/v5/`: `paid_gate.py`. Tests: the repo-root `conftest.py` calls `install()` once per session, before any other import. [A1-X34]

## Interface

```python
class PaidCallRefused(Exception): ...          # raised by every blocked path; message names the path

class Gate:
    def refused(self) -> list[Refusal]: ...    # every refusal so far, in order (counter)
    def count(self) -> int: ...                # len(refused())
    def reset_counter(self) -> None: ...       # clears the list only; guards stay on
    def snapshot(self) -> tuple[Refusal, ...]: ...  # opaque copy of the list, only for restore()
    def restore(self, snap) -> None: ...       # list back to snap: later refusals dropped, earlier kept (also after reset_counter()); guards stay on; seq keeps counting

@dataclass(frozen=True)
class Refusal:
    seq: int; path: str; detail: str           # path in {"socket","imds","client","litellm","tgr_judge","user_sim","forbidden_read","subprocess","other"}

def install(*, forbid_reads: Sequence[str] = (), allow_subprocess: bool = False) -> Gate: ...  # [A1-X33]   # idempotent per process; returns the one Gate
def refuse(what: str) -> NoReturn: ...         # record a refusal and raise PaidCallRefused(what)
```

## Behavior

| # | Rule |
|---|---|
| B1 | `install()` returns a `Gate`. A second call in the same process returns the same `Gate` and installs nothing again; a different `forbid_reads` on a later call is merged (union) into the first. (a §6, b 1.8) |
| B2 | `install()` registers one `sys.addaudithook`. Audit hooks cannot be removed, so the hook stays for the process life. `reset_counter()` clears the list only. (b 1.8, b §0) |
| B3 | Any audit event `socket.connect`, `socket.getaddrinfo`, `socket.gethostbyname`, `socket.sendto`, `socket.bind`, `socket.sendmsg`, `socket.gethostbyaddr`, `socket.getnameinfo` raises `PaidCallRefused` and appends a `Refusal(path="socket")`. Every name lookup is refused. Connect, send, sendmsg and bind are refused only for AF_INET/AF_INET6 tuple addresses. [A1-X31] Creating a socket object alone is allowed; use of the network is not. (b P1, P2, a §6.3) |
| B4 | A connect or lookup to `169.254.169.254` (IMDS), or any host with prefix `169.254.`, is recorded as `path="imds"`. It is refused the same way as B3. Reason: the Managed Identity token fetch hits it. (a §6.3, b §0) |
| B5 | Unset or empty API keys do not make the gate relax. No code in the gate reads `OPENAI_API_KEY`, `AZURE_*` or `ANTHROPIC_API_KEY`. (task rule: Managed Identity) |
| B6 | After `install()`, constructing `openai.OpenAI`, `openai.AsyncOpenAI`, `openai.AzureOpenAI`, `openai.AsyncAzureOpenAI`, `anthropic.Anthropic`, `anthropic.AsyncAnthropic` raises `PaidCallRefused` (`path="client"`). Applies only if the package is already imported or imported later; the gate patches on import through a `sys.meta_path` finder, so import order does not matter. (a §5.5, §6.2) |
| B7 | If `openai`, `anthropic` or `azure.identity` are not installed, B6 is a no-op for that package. It is not an error. (lead: stdlib-only repo) |
| B8 | `azure.identity.ManagedIdentityCredential` and `DefaultAzureCredential` construction or `get_token` raises `PaidCallRefused` (`path="client"`). (a §6.3, b P1) |
| B9 | `litellm.completion`, `litellm.acompletion`, `litellm.responses` and `litellm.text_completion` are replaced by functions that call `refuse("litellm.<name>")` (`path="litellm"`). Replacement happens at import of `litellm`. (a §5.5, §6.2, b P5) |
| B10 | `install()` sets `os.environ["LITELLM_LOCAL_MODEL_COST_MAP"]="True"` with `setdefault`, so the import of `litellm` does not fetch a price map. (b P5) |
| B11 | After `install()`, importing or calling the vendor modules `utility.utils`, `policy_pipeline.llm`, `method_tgr.llm`, `repro_runtime.calls`, `repro_core.llm`, `repro_core.taubench_run`, `exp_core.models` raises `PaidCallRefused` (`path="tgr_judge"` for the judge modules, `path="client"` for `utility.utils`). The gate blocks at the import finder, so no module body runs. A module name matches when it equals a listed name or ends with `.<listed name>`. [A1-X30] The finder also refuses import of `grpc`, `pycurl`, `uvloop`. [A1-X33] `install()` with a listed module already in `sys.modules` replaces every public callable of that module with a refuser. [A1-X30] (a §5.5, §6.1, b P3) |
| B11a | A public class defined in a listed module, or in `grpc`, `pycurl` or `uvloop`, loaded before `install()`, stays bound to the class. The class refuses when it is built and when a public method is called. So `isinstance`, `issubclass` and `except <module>.<Class>` on that name still work. Only a class that cannot be patched is replaced by a refuser. [AR-C4-R11] |
| B11b | The gate also closes the side routes in "Side routes" below. (efcf007) |
| B12 | The vendor TGR judge entry points `repro_runtime.calls.shared_llm`, `structured` and `method_tgr.llm.structured` raise `PaidCallRefused(path="tgr_judge")` when reached by any route (including an already-imported module). (b P3, 3.2, 1.6) |
| B13 | The τ-bench user simulator is blocked: `tau_bench.envs.user.completion` and `make_completion("user"/"agent")` raise `PaidCallRefused(path="user_sim")`. (b P2, a §5.5) |
| B14 | `install()` never imports a vendor or τ-bench module itself. Patches wait for the finder (B6, B9, B11, B13). Reason: no vendor code runs before the guard is live. (common rule) |
| B17 | `refuse(what)` appends `Refusal(path="other", detail=what)` unless called from a gate path that sets its own path, then raises `PaidCallRefused(what)`. It works before `install()` too; with no `Gate` it only raises. (module_map seam) |
| B18 | `forbid_reads` is a list of path fragments. After `install()`, an `open` audit event whose resolved path contains any fragment raises `PaidCallRefused` with `path="forbidden_read"`. The gate records the refusal before it raises, so a test sees `count() >= 1` even when the code under test catches the exception. It also watches `os.listdir` and `os.scandir`. [A1-X31] (F8.5) |
| B19 | The standard fragments are `data/facts`, `data/rule_tables`, `data/rules`, `data/questions`, `data/tool_table.json`; callers pass them. `install()` has no built-in default for `forbid_reads`. (G8.3) |
| B20 | `Gate.refused()` returns a copy. `seq` starts at 1 and is unique per process. Tests assert `gate.count() == 0` after a clean run, and `>= 1` after a deliberate bad path. (b 1.6 `CallCounter`) |
| B21 | Disk LLM caches (`output/_llmcache`, `cache_dir` in `repro_core/config.json`) are not read or written by v5. A read under any directory named `_llmcache` is refused as `forbidden_read` after `install()`. Reason: a warm cache hides a paid call. (a §6.5) |
| B22 | The gate permits file I/O under the repo and `/tmp`, and local `AF_UNIX` sockets used by pytest internals. Only `AF_INET`/`AF_INET6` events are refused by B3. Event args carry the address; a non-tuple address (unix path) passes. Refused audit events: `subprocess.Popen`, `os.system`, `os.posix_spawn`, `os.exec` (`path="subprocess"`) unless `install(allow_subprocess=True)`. [A1-X33] (lead) |
| B23 | The repo-root `conftest.py` [A1-X34] calls `install(forbid_reads=…)` once at import time of the conftest (session scope, not per test) and exposes the `Gate` as a session fixture `paid_gate`. A per-test fixture may call `reset_counter()`. (b 1.8) |
| B24 | A test of the gate itself (`tests/v5/test_paid_gate.py`) proves each of B3, B4, B6, B8, B9, B11, B12, B13, B18 with a deliberate bad call and a `PaidCallRefused` assertion. It also tests each refused event of B22. [A1-X33] No call leaves the machine because the hook fires first. (F8.5) |

### Side routes (B11b)

What the gate also blocks after `install()`, by class. This is what is blocked, not how. Source: efcf007, `paid_gate.py` at HEAD.

| Class | What is blocked |
|---|---|
| trap bodies | Every reference to a plain function of a listed module refuses, also one taken before `install()`: a dict value, a `functools.partial`, a default argument, a bound method. Stated limit: a function with a closure keeps its body when another reference holds it. |
| owned classes kept | See B11a. |
| module keys | A listed module loaded before `install()` is found by its `sys.modules` key. One imported under a bare name (`import llm` from `repro_core/`) is found by its file path. |
| source and pyc reads | Opening a listed module's source or bytecode file for reading is refused. Bytecode forms: `__pycache__/<mod>.<tag>.pyc`, a sourceless `<mod>.pyc`, and the `PYTHONPYCACHEPREFIX` form. |
| linecache | Allowed, not blocked: `linecache` may read a vendor source file (tracebacks). That runs no module body. |
| relative reads | Every relative read is checked against the cwd, missing or not. Only a bare-name `os.open` of a name missing in the cwd is skipped. Stated limit: the `open` audit event carries no `dir_fd`. |
| forkserver stop | A `multiprocessing` forkserver running at `install()` is stopped. So a later start passes the spawn check (B22). A failed stop fails `install()`. |
| shell tokenizer | With `install(allow_subprocess=True)`, a command that starts a network tool (`curl`, `wget`, `ssh`, `az` and others) is still refused. Quoted text stays one word. A shell `-c` script, `eval`, wrappers such as `env` or `timeout`, and command substitution are scanned too, nested up to depth 8. |
| hook depth | An audit event raised inside the gate's own hook (a signal handler, a GC finalizer) is checked like any other. Nesting deeper than 8 is refused. |
| fragment normpath | `forbid_reads` fragments are stored after `os.path.normpath`. So `./data/facts`, `data//facts` and `data/facts/` match like `data/facts`. |

## Files

| File | Access | Content |
|---|---|---|
| none | — | The gate reads and writes no file. B18 only watches `open` events. |

`Refusal` example (in memory, also returned by `refused()`): `Refusal(seq=1, path="imds", detail="169.254.169.254:80")`.

## Errors and exit codes

| Class | Raised when |
|---|---|
| `PaidCallRefused(Exception)` | any B3–B13, B17, B18, B21 refusal |

Exit codes: none. The gate never calls `sys.exit`. A driver that catches `PaidCallRefused` treats it as exit 2 (aborted); that mapping is `build`'s and `replay`'s. (lead)

## Not in scope

- Approval, budget or `check_real_mode` paths: none exist. `RealBackend` in `backends` always refuses. [1e:22]
- Write guard (writes only under `output/`): dropped; not in the spec. (module_map dropped list)
- Choosing the backend or `--backend` flag: `backends`, `build`, `replay`.
- Disk write limits, stdout target checks: dropped.
- Cost metering, `Budget`, `DevLedger`: dropped.

## Seam requests

none

covers: F8.5 (B1, B18, B19, B24). Context only: inventory a §5.5, §5.6, §6 and b §0, 1.6, 1.8, 3.2 (sources of B3–B15, B21). U9 stated in Not in scope.
