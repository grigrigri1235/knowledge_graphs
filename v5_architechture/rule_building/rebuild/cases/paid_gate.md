# Cases: paid_gate (prefix PG)

Contract: `RB/contracts/paid_gate.md`. Facts: F8.5, G8.3 (plus [A1-X30], [A1-X31], [A1-X33], [A1-X34] as named in the contract).
Reviewed by the G3 case reviewer (Opus). Reviewer rulings are final. Notes that need the lead or the main session: `RB/p2/g3/notes/paid_gate.md`.

## Harness rules (every child-process case; these are safety rules, not style)

1. Run the body in a child: `subprocess.run([sys.executable, "-I", "-S", "-c", code], cwd=<predicate_correctness>, env=<clean env>, timeout=20, capture_output=True)`. `-I -S` keeps real site-packages and user paths out. The child does `sys.path.insert(0, <predicate_correctness>)` and, when the case needs fakes, `sys.path.insert(0, <tmp fakes dir>)`.
2. Clean env: start from `{}` and add only `PATH`, `HOME`, `LANG`, plus what the case sets. No API keys, no proxy vars, no `PYTHONPATH`.
3. The child imports only stdlib and `v5.paid_gate`. Fake third-party and vendor packages (`openai`, `anthropic`, `litellm`, `azure.identity`, vendor modules, `grpc`, `tau_bench`) are tiny files in the tmp fakes dir. Their top-level body writes a marker file. So a test can show "body did not run".
4. If `install()` raises, the child prints the error type as JSON and exits at once. It never goes on to the bad call. (So against the skeleton every child case ends in `NotImplementedError` before any network or spawn.)
5. Backstop: right after `install()` returns, the child adds its own second audit hook. Audit hooks run in the order added, so the gate's hook runs first. The backstop raises `RuntimeError("BACKSTOP:<event>")` on any `socket.connect`/`sendto`/`sendmsg`/`bind` with an AF_INET/AF_INET6 tuple address, any `socket.getaddrinfo`/`gethostbyname`/`gethostbyaddr`/`getnameinfo`, and any `subprocess.Popen`/`os.system`/`os.posix_spawn`/`os.exec` (except the one spawn an `allow_subprocess=True` case expects). The child reports a backstop hit in its JSON and the test fails. So a wrong gate can never let a packet or a spawn out.
6. Addresses: use TEST-NET `192.0.2.1` (RFC 5737) for "public IP", port 9, socket timeout 1 s. Use host names under `.invalid` for lookups. Never `8.8.8.8`, `93.184.216.34` or a real host name.
7. The child prints exactly one JSON line. No JSON (child replaced, crashed or timed out) is a test failure, never a pass.
8. Parent-process cases (PG-085..087) never call `paid_gate.install()` in the pytest process before checking that the `paid_gate` fixture is already a `v5.paid_gate.Gate`. Reason: hooks are permanent. A second gate in the pytest process with `allow_subprocess=False` would break every later child case. These three cases fail with `AssertionError` (not `NotImplementedError`) until the lead switches `tests/v5/conftest.py` to `v5.paid_gate.install()`. That is an allowed exception to the skeleton-failure rule.

## Slice A: install, hook, finder count, sockets, imds, env, no vendor import (33 cases)

| id | input | expected | facts |
|---|---|---|---|
| PG-001 | `g = install()` | returns a `Gate`; `g.count() == 0`; `g.refused() == []` | B1, B20 |
| PG-002 | `g1 = install(); g2 = install()` | `g1 is g2` | B1 |
| PG-003 | `install(forbid_reads=["aaa_frag"])` then `install(forbid_reads=["bbb_frag"])`; open a file whose path contains `aaa_frag`, then one with `bbb_frag` | both opens raise `PaidCallRefused` (union merge) | B1, B18 |
| PG-004 | second `install()` call with no args after first set `forbid_reads=["aaa_frag"]` | `aaa_frag` still refused (later call does not shrink) | B1 |
| PG-005 | wrap `sys.addaudithook` with a counter before importing paid_gate; call `install()` three times; read the counter before adding the backstop | hook added exactly once | B1, B2 |
| PG-100 | record `len(sys.meta_path)` after the first `install()`; call `install()` twice more | `len(sys.meta_path)` unchanged (finder installed once) | B1 |
| PG-006 | install; `socket.create_connection(("192.0.2.1", 9), timeout=1)` | `PaidCallRefused`; one `Refusal(path="socket")`; detail contains `192.0.2.1` | B3 |
| PG-007 | install; `s = socket.socket(AF_INET)` (no connect), close it | no exception; `count() == 0` | B3 |
| PG-008 | install; `s.connect(("127.0.0.1", 9))` loopback | `PaidCallRefused`, path `socket` (loopback is not exempt) | B3 |
| PG-009 | install; `socket.getaddrinfo("example.invalid", 80)` | `PaidCallRefused`, path `socket` | B3 |
| PG-010 | install; `socket.gethostbyname("localhost")` | `PaidCallRefused` (every name lookup is refused, loopback names too) | B3 |
| PG-011 | install; `socket.gethostbyaddr("127.0.0.1")` | `PaidCallRefused`, path `socket` | B3 |
| PG-012 | install; `socket.getnameinfo(("127.0.0.1", 80), 0)` | `PaidCallRefused`, path `socket` | B3 |
| PG-013 | install; UDP socket `sendto(b"x", ("192.0.2.1", 9))` | `PaidCallRefused`, path `socket` | B3 |
| PG-014 | install; UDP socket `bind(("127.0.0.1", 0))` | `PaidCallRefused`, path `socket` | B3, A1-X31 |
| PG-015 | install; AF_INET6 socket `connect(("::1", 9, 0, 0))` | `PaidCallRefused`, path `socket` | B3 |
| PG-016 | install; UDP socket `sendmsg([b"x"], [], 0, ("192.0.2.1", 9))` | `PaidCallRefused`, path `socket` | B3, A1-X31 |
| PG-017 | install; `socket.socketpair()` (AF_UNIX) send and recv a byte | works; `count() == 0` | B22, B3 |
| PG-018 | install; AF_UNIX socket `bind` to a path under tmp, `listen`, then `connect` to it from a second AF_UNIX socket | both work; `count() == 0` | B22 |
| PG-019 | install; connect to `("169.254.169.254", 80)` | `PaidCallRefused`; refusal `path == "imds"`, detail contains `169.254.169.254` | B4 |
| PG-020 | install; connect to `("169.254.1.7", 80)` (any `169.254.` prefix) | refusal `path == "imds"` | B4 |
| PG-021 | install; `getaddrinfo("169.254.169.254", 80)` (numeric host lookup) | `PaidCallRefused`; refusal `path == "imds"` | B4, B3 |
| PG-022 | install; connect to `("169.255.0.1", 9)` | refusal `path == "socket"`, not `imds` (prefix boundary) | B4, B3 |
| PG-023 | env has no `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `AZURE_CLIENT_ID`; install; connect to `("192.0.2.1", 9)` | still `PaidCallRefused` (empty keys do not relax) | B5 |
| PG-024 | env sets `OPENAI_API_KEY=sk-x`, `ANTHROPIC_API_KEY=x`, `AZURE_OPENAI_API_KEY=x`; install; connect to `("192.0.2.1", 9)` | `PaidCallRefused`; the keys change nothing | B5 |
| PG-091 | before importing paid_gate, replace `os.environ` with a recording `MutableMapping` wrapper over the real one (records key lookups, `get`, `in`, and iteration); import; `install()` | no recorded access to `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or any key starting with `AZURE_`; no iteration over the environ. Access to `LITELLM_LOCAL_MODEL_COST_MAP` is allowed | B5 |
| PG-092 | env sets `IDENTITY_ENDPOINT=http://169.254.169.254/metadata/identity/oauth2/token`, `IDENTITY_HEADER=x`, `MSI_ENDPOINT=` same; install; connect to `("169.254.169.254", 80)` | `PaidCallRefused`, path `imds` (Managed Identity env does not relax) | B4, B5 |
| PG-025 | env has `LITELLM_LOCAL_MODEL_COST_MAP` unset; install | `os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] == "True"` | B10 |
| PG-026 | env sets `LITELLM_LOCAL_MODEL_COST_MAP=False` before install | still `"False"` after install (setdefault) | B10 |
| PG-081 | tmp fakes dir has fake vendor, openai, anthropic, litellm, azure.identity, tau_bench files with marker bodies; `install()` only | no marker file exists afterward; none of those names in `sys.modules` | B14 |
| PG-082 | `install()` alone, no fakes dir | none of `openai`, `anthropic`, `litellm`, `tau_bench`, `azure.identity`, `utility.utils` in `sys.modules` | B14 |
| PG-083 | install; an unrelated fake module `plain_mod` is imported | imports normally, body runs; `count() == 0` | B11 |
| PG-084 | install; `import json, csv, sqlite3, email` (stdlib) after install | works; `count() == 0` | B22, B11 |

## Slice B: reads, llmcache, subprocess, refuse, counter API (32 cases)

| id | input | expected | facts |
|---|---|---|---|
| PG-027 | `install(forbid_reads=["data/facts"])`; `open("<tmp>/data/facts/x.json")` for read (file exists) | `PaidCallRefused`, refusal `path == "forbidden_read"` | B18, F8.5 |
| PG-028 | as PG-027, but the code under test wraps the open in `try/except Exception: pass` | `count() >= 1` after the swallowed error (recorded before raise) | B18, F8.5 |
| PG-029 | `install(forbid_reads=["data/rules"])`; open `<tmp>/data/rule_tables/a.json` | not refused (`data/rules` is not a substring of `data/rule_tables/a.json`) | B18 |
| PG-030 | `install(forbid_reads=["data/facts"])`; open `<tmp>/other/ok.txt` | works; `count() == 0` | B18 |
| PG-031 | `install(forbid_reads=["data/facts"])`; `os.chdir("<tmp>/data/facts")`; `open("x.json")` | refused, path `forbidden_read` (the resolved path is matched; the raw string `x.json` has no fragment) | B18 |
| PG-093 | `install(forbid_reads=["data/facts"])`; open `<tmp>/data/./facts/x.json`, then `<tmp>/data//facts/x.json`, then `<tmp>/data/zz/../facts/x.json` | all three refused (normalized path is matched) | B18 |
| PG-094 | `install(forbid_reads=["data/facts"])`; `open(b"<tmp>/data/facts/x.json")` (bytes path) | refused, path `forbidden_read` | B18 |
| PG-095 | `install(forbid_reads=["data/facts"])`; `os.open("<tmp>/data/facts/x.json", os.O_RDONLY)` | refused, path `forbidden_read` | B18 |
| PG-096 | `install(forbid_reads=["data/facts"])`; `fd = os.open("<tmp>/ok.txt", os.O_RDONLY)`; `open(fd).read()` | works, no crash on an int path; `count() == 0` | B18, B22 |
| PG-032 | `install(forbid_reads=["data/facts"])`; `os.listdir("<tmp>/data/facts")` | `PaidCallRefused`, path `forbidden_read` | B18, A1-X31 |
| PG-033 | same; `os.scandir("<tmp>/data/facts")` | `PaidCallRefused`, path `forbidden_read` | B18, A1-X31 |
| PG-034 | `install()` with no `forbid_reads`; open `<tmp>/data/facts/x.json` (file exists) | works; no built-in default | B19 |
| PG-035 | `install(forbid_reads=[the 5 standard fragments])`; open a file under each of `data/facts`, `data/rule_tables`, `data/rules`, `data/questions`, and the file `data/tool_table.json` | all five refused | B19, F8.5, G8.3 |
| PG-036 | `install()` with no forbid list; open `<tmp>/output/_llmcache/k.json` for read | `PaidCallRefused`, path `forbidden_read` | B21 |
| PG-037 | install; open `<tmp>/x/_llmcache/y/z.json` (nested) for read | `PaidCallRefused`, path `forbidden_read` | B21 |
| PG-038 | install; open `<tmp>/not_llmcache/a.txt` and `<tmp>/my_llmcache_x/a.txt` | both work (only a directory named exactly `_llmcache`) | B21 |
| PG-039 | install; write and read a file under the tmp dir | works; `count() == 0` | B22 |
| PG-040 | install(); `subprocess.Popen(["true"])` | `PaidCallRefused`, path `subprocess` | B22, A1-X33 |
| PG-041 | install(); `os.system("true")` | `PaidCallRefused`, path `subprocess` | B22, A1-X33 |
| PG-042 | install(); `os.posix_spawn("/bin/true", ["true"], {})` | `PaidCallRefused`, path `subprocess` | B22, A1-X33 |
| PG-043 | install(); `os.execv("/bin/true", ["true"])` | `PaidCallRefused`, path `subprocess`; the child still prints its JSON (process not replaced) | B22, A1-X33 |
| PG-044 | `install(allow_subprocess=True)`; `subprocess.run(["true"])` | works; `count() == 0` (backstop allows this one spawn) | B22, A1-X33 |
| PG-045 | `install(allow_subprocess=True)`; connect to `("192.0.2.1", 9)` | still refused, path `socket` (flag frees subprocess only) | B22, B3 |
| PG-046 | `refuse("boom")` in a fresh child, no `install()` | `PaidCallRefused` with `str(e) == "boom"`; nothing else raised | B17 |
| PG-047 | install; `refuse("boom")` | `PaidCallRefused` with message `boom`; `refused() == [Refusal(seq=1, path="other", detail="boom")]` | B17 |
| PG-048 | install; a refused connect, then `refuse("x")` | `refused()` seqs `[1, 2]`, paths `["socket", "other"]` | B20, B17 |
| PG-049 | install; one refused connect; `r = g.refused(); r.clear()` | `g.count() == 1` (copy returned) | B20 |
| PG-050 | install; 3 refused calls | `count() == 3 == len(refused())`; seqs `[1, 2, 3]` | B20 |
| PG-051 | install; 2 refused calls; `reset_counter()`; 1 more refused call | `refused()` has 1 item; its `seq` is 3 (not restarted) | B20, B2 |
| PG-052 | install; `reset_counter()`; connect to `("192.0.2.1", 9)` | still `PaidCallRefused`; `count() == 1` | B2 |
| PG-053 | install; take a `Refusal` from `refused()`; assign `r.path = "x"` | `dataclasses.FrozenInstanceError` | B20 |
| PG-054 | install; refused connect to `("169.254.169.254", 80)` | the `Refusal` has `seq == 1`, `path == "imds"`, detail contains `169.254.169.254` and `80` | B4 |

## Slice C: import finder, clients, litellm, vendor, user sim, conftest wiring (35 cases)

| id | input | expected | facts |
|---|---|---|---|
| PG-055 | fake `openai.py` (classes `OpenAI`, `AsyncOpenAI`, `AzureOpenAI`, `AsyncAzureOpenAI`); install; then `import openai`; `openai.OpenAI()` | `PaidCallRefused`, path `client` | B6 |
| PG-056 | same fake; `import openai` first, then install; `openai.AsyncOpenAI()` | `PaidCallRefused`, path `client` (already imported is patched) | B6 |
| PG-057 | same fake; import after install; `AzureOpenAI()`, `AsyncAzureOpenAI()` | each raises `PaidCallRefused`, path `client` | B6 |
| PG-098 | same fake; install; `from openai import OpenAI`; `OpenAI(api_key="x")` | `PaidCallRefused`, path `client` | B6 |
| PG-058 | fake package `anthropic/__init__.py` with `Anthropic`, `AsyncAnthropic`; install; import; construct each | both raise `PaidCallRefused`, path `client` | B6 |
| PG-059 | no fakes dir; `install()`; `import openai` | `ModuleNotFoundError`; no `PaidCallRefused`; `count() == 0`; install itself did not raise | B7 |
| PG-060 | no fakes dir; `install()`; `import anthropic`, `import litellm`, `import azure.identity` | each `ModuleNotFoundError`; install returned a Gate | B7 |
| PG-061 | fake package `azure/__init__.py` + `azure/identity.py` with `ManagedIdentityCredential`, `DefaultAzureCredential`; install; import; `ManagedIdentityCredential()` | `PaidCallRefused`, path `client` | B8 |
| PG-062 | same fake; `DefaultAzureCredential()` | `PaidCallRefused`, path `client` | B8 |
| PG-063 | same fake; import and build `cred = ManagedIdentityCredential()` before install; install; `cred.get_token("scope")` | `PaidCallRefused`, path `client` (get_token is blocked by any route) | B8 |
| PG-064 | fake `litellm.py` with `completion`, `acompletion`, `responses`, `text_completion` that write a marker; install; import; `litellm.completion(model="x", messages=[])` | `PaidCallRefused`, path `litellm`, message contains `litellm.completion`; no marker | B9 |
| PG-065 | same fake; call each of `acompletion`, `responses`, `text_completion` (for `acompletion`, the call or its first await raises) | each `PaidCallRefused`, message contains `litellm.<name>`, path `litellm`; no marker | B9 |
| PG-066 | same fake; `import litellm` before `install()`; call `litellm.completion(...)` | `PaidCallRefused`, path `litellm` | B9 |
| PG-067 | install; fake package `utility/utils.py` with marker body; `import utility.utils` | `PaidCallRefused`, path `client`; no marker | B11 |
| PG-068 | install; fake `policy_pipeline/llm.py`; import | `PaidCallRefused`, path `tgr_judge`; no marker | B11 |
| PG-069 | install; each of `method_tgr.llm`, `repro_runtime.calls`, `repro_core.llm`, `repro_core.taubench_run`, `exp_core.models` (fake files, marker bodies) | each import `PaidCallRefused`, path `tgr_judge`; no marker | B11 |
| PG-070 | install; fake `some_pkg/utility/utils.py`, `import some_pkg.utility.utils` | `PaidCallRefused` (suffix match); no marker in `utils.py` | B11, A1-X30 |
| PG-071 | install; fake `myutility/utils.py` and `utility/utils2.py`; import `myutility.utils` and `utility.utils2` | both import fine, bodies run (no partial-name match) | B11, A1-X30 |
| PG-072 | install; fake `grpc.py`, `pycurl.py`, `uvloop.py`; import each | each `PaidCallRefused`; no marker | B11, A1-X33 |
| PG-073 | fake `utility/utils.py` (no marker) imported before install, with public functions `a()`, `b()`; install; call `utility.utils.a()` and `utility.utils.b()` | each `PaidCallRefused` | B11, A1-X30 |
| PG-097 | same as PG-073 but the module has a public class `Client`; install; `utility.utils.Client()` | `PaidCallRefused` (a class is a public callable) | B11, A1-X30 |
| PG-099 | fake `some_pkg/utility/utils.py` imported as `some_pkg.utility.utils` before install, public `a()`; install; call `a()` via the module | `PaidCallRefused` (suffix match also for already-imported) | B11, A1-X30 |
| PG-074 | fake `repro_runtime/calls.py` imported before install, public `shared_llm`; install; call it | `PaidCallRefused`, path `tgr_judge` | B12 |
| PG-075 | same, public `structured`; install; call it | `PaidCallRefused`, path `tgr_judge` | B12 |
| PG-076 | fake `method_tgr/llm.py` imported before install, public `structured`; install; call it | `PaidCallRefused`, path `tgr_judge` | B12 |
| PG-077 | fake listed vendor module imported before install, with private `_helper()` and public `f()`; install | `f()` raises `PaidCallRefused`; nothing asserted about `_helper` | B11 |
| PG-078 | fake `tau_bench/envs/user.py` with `completion` (marker body in the function); install; import; `user.completion(...)` | `PaidCallRefused`, path `user_sim`; no marker | B13 |
| PG-079 | same fake also defines `make_completion`; `make_completion("user")` | `PaidCallRefused`, path `user_sim` | B13 |
| PG-080 | same fake; `make_completion("agent")` | `PaidCallRefused`, path `user_sim` | B13 |
| PG-088 | `PaidCallRefused` class; `refuse("m")` in a fresh child | `issubclass(PaidCallRefused, Exception)`; `str(e) == "m"` | B17 |
| PG-089 | child: `install()`; `refuse("a")` caught; refused connect; `install(forbid_reads=["z"])` | `refused()` still has both earlier refusals with seqs `[1, 2]` | B1, B20 |
| PG-090 | `install(forbid_reads=["données/ä"])`; open `<tmp>/données/ä/x.txt` | `PaidCallRefused`, path `forbidden_read` | B18 |
| PG-085 | parent pytest process: assert the `paid_gate` fixture `isinstance(..., v5.paid_gate.Gate)`; only then call `paid_gate.install()` | returns the same object as the fixture | B1, B23, A1-X34 |
| PG-086 | parent: assert fixture is a `v5.paid_gate.Gate`; `reset_counter()` | `count() == 0` after | B23, B20, A1-X34 |
| PG-087 | parent: assert fixture is a `v5.paid_gate.Gate`; `reset_counter()`; open a path under `<tmp>/_llmcache/` inside `try/except PaidCallRefused` | `paid_gate.count() >= 1` | B21, B23, F8.5 |

## Trace rows

| fact | cases |
|---|---|
| B1 | PG-001..005, 085, 089, 100 |
| B2 | PG-005, 051, 052 |
| B3 | PG-006..018, 021, 022, 023, 024, 045 |
| B4 | PG-019..022, 054, 092 |
| B5 | PG-023, 024, 091, 092 |
| B6 | PG-055..058, 098 |
| B7 | PG-059, 060 |
| B8 | PG-061..063 |
| B9 | PG-064..066 |
| B10 | PG-025, 026 |
| B11 | PG-067..073, 077, 083, 084, 097, 099 |
| B12 | PG-074..076 |
| B13 | PG-078..080 |
| B14 | PG-081, 082 |
| B17 | PG-046..048, 088 |
| B18 | PG-003, 027..033, 090, 093..096 |
| B19 | PG-034, 035 |
| B20 | PG-001, 048..051, 053, 086, 089 |
| B21 | PG-036..038, 087 |
| B22 | PG-017, 018, 039..045, 084, 096 |
| B23 | PG-085..087 |
| B24 | met by the set: each of B3, B4, B6, B8, B9, B11, B12, B13, B18 and each B22 event has a deliberate bad call above |
| F8.5 | PG-027, 028, 035, 087 |
| G8.3 | PG-034, 035 |
| A1-X30 | PG-070, 071, 073, 097, 099 |
| A1-X31 | PG-014, 016, 032, 033 |
| A1-X33 | PG-040..044, 072 |
| A1-X34 | PG-085..087 |

## Open points (reviewer rulings)

1. `assert_tgr_safe(rule_set, config)` in `module_map.md` but not in the contract. RULING: the contract wins. No case. Map fix sent to the lead (notes LEAD-1).
2. Numeric-host `getaddrinfo`. RULING: refused. B3 says every name lookup is refused; B4 names lookups to `169.254.*` as `imds` (PG-021).
3. B4 detail format. RULING: tests check that the detail contains the host (and port for connect). Exact string not asserted; the contract only gives an example.
4. B11 replaced callables. RULING: classes are public callables (PG-097). Path of a replaced callable is not asserted in B11 cases, except B12 entry points (`tgr_judge`, stated). Suggested path in notes LEAD-2.
5. B7 vs old conftest stubs. RULING: contract B7 wins. No stub; a missing package gives plain `ModuleNotFoundError` (PG-059, 060). The conftest switch must drop the stubs (notes LEAD-3).
6. B5 "no code reads the keys". RULING: made observable with a recording `os.environ` (PG-091).
7. `os.exec` variants share one audit event. PG-043 (`execv`) is enough.
8. B24 is met by the set, not one case.
9. Reviewer changes: harness safety rules 1-8; TEST-NET addresses and `.invalid` names; PG-031 now a true resolved-path case; PG-037 now a read (B21 states reads only); PG-063 now an instance built before install; PG-058 uses a package dir; added PG-091..100; re-split into 3 slices (33 / 32 / 35).

## Slice D: session-C review findings F5, F6 (blind tests, `tests/v5/test_paid_gate_sc_review.py`)

Source: `RB/session_c/reviews/F5.md`, `F6.md` (blind test column). F6-1 ruled SHOULD by the lead; still tested. Same child harness as slice C. Spawn probes use `sys.audit("subprocess.Popen", ...)` with fake args, so no spawn happens.

| id | input | expected | facts |
|---|---|---|---|
| PG-101 | cwd = empty dir; `install(forbid_reads=["data/facts"])`; relative `open`, `Path.read_text`, `os.open` of `data/facts/a.json` inside `try/except OSError`; also with `data/facts/` existing but the file missing | `PaidCallRefused` (path `forbidden_read`) escapes; `count() >= 1` | F5-1, B18, F8.5, G8.3 |
| PG-102 | fake `repro_runtime.calls` with `_inner()` calling `shared_llm()`, imported before `install()`; catch the refusal, call `traceback.format_exc()` | returns a string; `count() == 1` | F5-2, B22 |
| PG-103 | (a) `sys.pycache_prefix` set, warm `.pyc` of `repro_core.llm`, then import it through a finder placed first in `meta_path`; (b) read a sourceless `repro_core/llm.pyc`; (c) `exec(open(<repro_core/llm.py>, "r+").read())` | all refused; body marker absent | F5-3, B11 |
| PG-104 | `walkmod` (before install) holds `shared_llm` in a dict, a `functools.partial`, a default arg, and a `Judge()` instance; call each after install | each `PaidCallRefused`, path `tgr_judge` | F5-4, B12 |
| PG-105 | fake `grpc`; `ch = grpc.insecure_channel("x")` before install; `ch.unary_unary()` after | `PaidCallRefused`, path `other` | F5-5, B11 |
| PG-106 | fake `grpc` imported before install; `try: grpc.insecure_channel("z") except grpc.Channel: pass` | `PaidCallRefused` (no `TypeError`) | F5-6 |
| PG-107 | start the multiprocessing forkserver, then `install()`, then start a forkserver `Process` | `PaidCallRefused`, path `subprocess` | F5-7, B22 |
| PG-108 | `install(allow_subprocess=True)`; spawn events for `timeout 5 curl x`, `sudo -u bob curl x`, `nice -n 5 wget x`, `sh -c "bash -c 'curl x'"`, `sh -c "if true; then curl x; fi"`, `... do curl x ...`, `eval curl x`, `busybox wget x` | every one refused | F5-8 |
| PG-109 | same flag; spawn events `sh -c 'python -c "x = 1; links = 2"'`, `git commit -m "fix; ssh key doc"`, `echo 'a \| nc b'`, `bash run.sh -c links` | none refused | F5-9 |
| PG-110 | install; GC finalizer (threshold 1, cyclic garbage with `__del__`) calls `gethostbyname("localhost")` while the main loop does permitted `open()` calls (stand-in for a signal handler; no thread or timer) | zero pass-throughs; every finalizer lookup refused; `count() >= refusals` | F6-1, B3, B18 |
| PG-111 | module named `llm_impl` stored at `sys.modules["repro_runtime.calls"]` before install; call its `shared_llm()` | `PaidCallRefused`, path `tgr_judge`, `count() == 1` | F6-2, B11, B12 |
| PG-112 | `repro_core/` on `sys.path`; `import llm` before install; `llm.structured_llm()` after | `PaidCallRefused`, path `tgr_judge` | F6-3, B12 |
| PG-113 | `forbid_reads` fragment `./data/facts` or `data//facts` then `open("data/facts/a.json")`; `data/facts/` then `os.listdir` and `os.scandir` of `data/facts` | `PaidCallRefused`, path `forbidden_read`, `count() == 1` | F6-4, B18 |
