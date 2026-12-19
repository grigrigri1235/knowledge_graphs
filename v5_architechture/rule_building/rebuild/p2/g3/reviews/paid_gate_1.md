# paid_gate code review 1 (Fable, high)

Verdict: **FIX**

Code: `predicate_correctness/v5/paid_gate.py` at `6273831` (unchanged at HEAD `bcdf2e2`). Line numbers are from that file.
Tests: 100/100 pass (`tests/v5/test_paid_gate_*.py`, fresh `--basetemp`). PG-085..087 pass now, because the conftest switch landed in `991c075`.
One flaky test and one test-infra problem are listed under "For the lead".

## What holds (checked by probe)
Probes ran in pytest-spawned children, loopback only. Nothing left the machine.
- The socket wall stops every Python-level network path tried: `http.client`, `urllib`, `ssl` wrap + connect, `asyncio.open_connection`, `loop.getaddrinfo`, a lookup in another thread, `asyncio.create_subprocess_exec`, `os.popen`.
- A forked child (`os.fork`, multiprocessing `fork` context) keeps the gate.
- B5 holds: no key env var is read.
- B14 holds: `install()` imports nothing.
- IMDS labelling covers decimal, hex and IPv4-mapped forms. All forms are refused either way.
- Money view: every paid path known in this repo (openai, anthropic, litellm, azure.identity, vendor judge) ends in a Python socket call. So fixes 3, 5 are defense in depth. Fixes 1, 2, 4 are real holes in the wall itself.

## Fix list

1. **`paid_gate.py:521-522` — `install()` never checks that the audit hook is live. Fail-open, silent.** (B2, B3)
   `sys.addaudithook` drops the new hook without an error when an older hook raises `RuntimeError` on the `sys.addaudithook` event (documented CPython behavior).
   Probe: an older hook does that, `install()` returns a `Gate`, then `socket.gethostbyname("localhost")` succeeds and `count() == 0`.
   Also, `_GATE` is set (521) before the hook is added (522). If `addaudithook` raises another exception, the next `install()` returns the `Gate` with no hook.
   Fix: after `addaudithook`, fire a private `sys.audit("v5.paid_gate.selftest")` and check that `_audit` saw it. If not, set `_GATE = None`, remove the finder and raise.

2. **`paid_gate.py:73, 480` — multiprocessing `spawn` and `forkserver` start an ungated Python child, with default `install()`.** (B22 "subprocess refused unless `allow_subprocess=True`")
   These start methods call `_posixsubprocess.fork_exec` directly. That fires no audit event.
   Probe: `mp.get_context("spawn").Process(target=socket.gethostbyname, args=("localhost",))` runs, the child resolves the name, exit code 0, `count() == 0`. Same for `forkserver`. `ProcessPoolExecutor` with those contexts takes the same path.
   The child is a fresh interpreter: no hook, no finder.
   Fix: at `install()`, replace the attribute `_posixsubprocess.fork_exec` with a wrapper. It refuses (`path="subprocess"`) unless `allow_subprocess`, else calls through. `multiprocessing.util.spawnv_passfds` reads that attribute at call time. v5 code uses no multiprocessing today, so this guards future code and third-party code.

3. **`paid_gate.py:244-257` — B12 "reached by any route" fails for a reference held by another module.** (B12, B11 already-imported clause)
   `_patch_vendor` only rebinds names in the vendor module's own namespace.
   Probe: `walkmod.py` does `from repro_runtime.calls import shared_llm` before `install()`. After `install()`, `repro_runtime.calls.shared_llm()` is refused, but `walkmod.shared_llm()` and a wrapper in `walkmod` run the real function. `count()` stays 0 for them.
   Fix: after replacing a callable, sweep every module in `sys.modules` and rebind any attribute that `is` the original object. For classes, also patch `__init__` on the original class. The same gap exists for `from litellm import completion` (B9) and `from tau_bench.envs.user import completion` (B13) done before `install()`; use the same sweep.

4. **`paid_gate.py:512-519` — `grpc`, `pycurl`, `uvloop` already in `sys.modules` at `install()` stay fully usable.** (B11 [A1-X33], stated limit in the contract header)
   The pre-import sweep tests only `_wants_patch` and `_vendor_key`. It never tests `_refused_package`.
   Probe: fake `grpc` imported before `install()`; `grpc.insecure_channel()` runs, `count() == 0`.
   These are the packages whose network code the socket wall cannot see. So here both walls miss.
   Fix: treat them like listed vendor modules at install (replace public callables of every loaded `grpc*`, `pycurl*`, `uvloop*` module). The contract wording covers only "import of"; the lead may want an amendment line.

5. **`paid_gate.py:465-469, 343-354` — B11 "no module body runs" fails through `importlib.import_module` when the finder is not first.** (B11, B6 "import order does not matter")
   `importlib.import_module` fires no `import` audit event. The `open` event re-inserts the finder, but that is after the lookup for the module being opened.
   Probe A: parent package loaded, guard finder removed, `importlib.import_module("repro_core.llm")` runs the body. The finder is back afterwards, too late.
   Probe B: another finder inserted at `sys.meta_path[0]` that finds the module; same result.
   Fix (closes both, and the path-load idea M9 below): in the `open` branch, refuse when the opened path is the source or `.pyc` of a listed module (`…/<pkg>/<mod>.py`, `…/<pkg>/<mod>/__init__.py`, `…/<pkg>/__pycache__/<mod>.*.pyc`). Import reads source through `io.open_code`, which fires `open` before the body runs.

6. **`paid_gate.py:449-454` — with `allow_subprocess=True`, the argv word scan gives wrong refusals.** (B22: with the flag, spawns are allowed; LEAD-3)
   Every argv word is matched against `_NET_TOOLS`, also words inside a `python -c` source string and path basenames.
   Probe in the pytest parent: `subprocess.run([sys.executable, "-c", "links = 1"])` raises `PaidCallRefused: … runs links`. Same for a variable named `az` or `nc`, a path ending in `/links`, a commit message with "ssh".
   The scan is not in the contract. It also does not stop real routes (`python -c`, `bash` with `/dev/tcp`, `git`, `gh`, `pip`).
   Fix: match only the executable basename. For a shell with `-c`, match the first word of each command segment. Do not scan other args.

7. **`paid_gate.py:398-418` — a relative path is resolved against the cwd even when the call used `dir_fd`.** (B18 "resolved path", B21, B22 "file I/O under /tmp permitted")
   The `open` event carries no `dir_fd`. Two effects:
   - Miss: with `forbid_reads=["data/facts"]`, `os.open("facts/a.json", O_RDONLY, dir_fd=<fd of data>)` reads the file. `os.listdir(fd)` and `os.fwalk("…/data")` list it. `count()` stays 0.
   - Wrong refusal: `shutil.rmtree` walks by `dir_fd`. Removing any tree that holds a directory named `_llmcache` raises `PaidCallRefused` (`open _llmcache`). This breaks pytest's tmp cleanup (see "For the lead").
   Fix for the wrong refusal: for a relative path, skip the check when the cwd-based path does not exist (`not os.path.lexists(abs)`) and the event flags (third event arg) have no `O_CREAT`. A plain read of a missing cwd path fails anyway, so nothing is lost. `rmtree` opens with `O_RDONLY | O_NONBLOCK`, so it passes. The miss cannot be closed in an audit hook; state it as a limit in the docstring.

## Lower items (no fix required; lead decides)
- L1 `paid_gate.py:320-321, 478-479`: `import uvloop` (or `grpc`, `pycurl`) raises `PaidCallRefused` even when the package is not installed. A library that does `try: import uvloop / except ImportError` crashes instead of falling back. Probe confirmed. The contract (B11) is unconditional, so this conforms. Suggested amendment: no-op when no other finder has the package, like B7.
- L2 `paid_gate.py:73`: `os.spawn` never fires on Linux. `os.spawnv` forks, and the child is refused at `os.exec`. The parent gets return code 127, no exception, no record (probe). Refusals in any forked child are also missing from the parent's list. So `count() == 0` in the parent does not prove a clean run of its children.
- L3: sub-interpreters have no hook (`sys.addaudithook` is per interpreter). Probe: `_xxsubinterpreters.run_string` resolves a name and binds a port, `count() == 0`. Cheap guard: add `_xxsubinterpreters`, `_interpreters`, `concurrent.interpreters` to the refused imports.
- L4: a socket connected before `install()` keeps working. `send` and `recv` fire no audit event (probe). So a client with an open keep-alive connection, built before `install()`, can still send. Rule for drivers: `install()` is the first statement of `build` and `replay` main. Optional guard: at install, scan `gc.get_objects()` for connected `AF_INET` sockets and raise.
- L5 `paid_gate.py:213, 265, 516-519`: patch failures are swallowed. A class exported lazily through a module `__getattr__` is skipped without a sign (`ns.get(c)` is `None`). The socket wall still holds. Better: `install()` raises when a present paid package could not be patched.
- L6: `ctypes` (`libc.system`, `connect`) is unseen. Probe: `ctypes.CDLL(None).system(b"true")` runs with default `install()`. The contract header states the limit for network code only; it should also name spawn through ctypes.
- L7 `paid_gate.py:497-499`: a later `install()` with the default `allow_subprocess=False` does not tighten a first `install(allow_subprocess=True)`. Under pytest, a driver's own `install()` therefore cannot be tested for spawn refusal in-process. Documented in the docstring. Keep, but name it in the contract.
- L8 `paid_gate.py:458-460`: while the hook runs, events from code the hook itself calls are skipped (`__fspath__`, `__repr__` of event args). Only hostile code hits this. Accept.
- L9: B3 refuses every name lookup, so `socket.getfqdn()` raises `PaidCallRefused` (it catches only `OSError`). `email.utils.make_msgid()` and `smtplib` use it. Run metadata code must use `socket.gethostname()` or `os.uname().nodename`. Also `platform.processor()` and `ctypes.util.find_library` spawn a process and are refused.

## For the lead (tests and conftest, not builder work)
- T1 PG-089 is flaky. Its fragment `"z"` matches a random basetemp name. It failed once here with `--basetemp=$(mktemp -d)` (`/tmp/tmp.X6OhzKdsHJ`). Use a fragment that cannot occur in a temp path.
- T2 A second run with the same `--basetemp` gives 69 errors. Pytest's `rm_rf` of the old basetemp is refused (fix 7). Two causes: the tests leave `_llmcache` and `data/facts` trees under `tmp_path`, and `tests/v5/conftest.py:22` passes `"_llmcache"` as a substring fragment. That fragment also matches the directory name `test_pg_087_llmcache_read_coun0`, and it widens B21 beyond PG-038 in the pytest process. Drop it from `_FORBID_READS` (B21 is built in). The default basetemp rotation hits the same refusal at exit, so old tmp dirs pile up.
- T3 With `allow_subprocess=True`, a child Python is ungated unless it calls `install()` itself. LEAD-3 accepted this. Keep the rule "tests spawn only `sys.executable` with a script that installs the gate first".

## Missing case ideas
- M1 (fix 1): an older audit hook raises `RuntimeError` on `sys.addaudithook`; `install()` must raise, not return a dead `Gate`.
- M2 (fix 2): default `install()`; `multiprocessing.get_context("spawn").Process(...).start()` → `PaidCallRefused`, path `subprocess`. Same for `forkserver`. With `allow_subprocess=True` it starts.
- M3 (fix 3): `from repro_runtime.calls import shared_llm` in a second module before install; calling it through that module is refused. Same for `from litellm import completion` and `from tau_bench.envs.user import completion`.
- M4 (fix 4): fake `grpc` imported before install; a public call is refused.
- M5 (fix 5): guard finder removed, or another finder at index 0, parent package loaded; `importlib.import_module("repro_core.llm")` → `PaidCallRefused`, no marker.
- M6 (fix 6): `install(allow_subprocess=True)`; `subprocess.run([sys.executable, "-c", "links = 1"])` runs; `subprocess.run(["sh", "-c", "curl x"])` is refused if the lead keeps the tool list.
- M7 (fix 7): `shutil.rmtree` of a tmp tree that holds `_llmcache/` works after install; `os.open(name, dir_fd=…)` under a forbidden directory is a stated miss.
- M8 (L2): default `install()`; `os.spawnv(os.P_WAIT, "/bin/true", ["true"])` → the wanted behavior needs a ruling (today: returns 127, no record).
- M9 (fix 5 extension): `importlib.util.spec_from_file_location("x", ".../repro_core/llm.py")` + `exec_module`, `runpy.run_path` on that file, and vendor dir on `sys.path` + `import llm`. All three run the body today (probe). B11 matches by name only, so this needs an amendment.
- M10 (L1): no fake `uvloop` on disk; `try: import uvloop / except ImportError` → plain `ModuleNotFoundError` if the amendment is taken.
- M11 (L4): connect a loopback socket pair before install; pin whatever the lead rules (`send` works today).
- M12: lookup refused in a second thread and inside `asyncio.run` (both pass today; pin them).
- M13: `socket.connect_ex(("127.0.0.1", 9))` → `PaidCallRefused` (same audit event; not in the case list).
- M14 (L3): sub-interpreter import refused, if the lead takes L3.
