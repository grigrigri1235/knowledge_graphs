"""paid_gate, session-C review findings F5-1..F5-9, F6-1..F6-4 (PG-101..PG-113).

Blind: contract + review finding "blind test" column only. Same child-process
harness as test_paid_gate_c (clean env, -I -S, backstop hook). Spawn probes use
`sys.audit(...)` with synthetic arguments, so nothing is ever spawned; no network
call is made (the backstop turns any pass-through into a recorded failure).
"""
from __future__ import annotations

import pytest
from test_paid_gate_c import run, refused

SPAWN_PROBE = r'''
def probe(argv, exe=None):
    n0 = len(OUT["backstop"])
    try:
        sys.audit("subprocess.Popen", exe or argv[0], list(argv), None, None)
    except PaidCallRefused:
        return "refused"
    except RuntimeError:
        OUT["backstop"][:] = OUT["backstop"][:n0]
        return "passed"
    return "passed"
'''

JUDGE_CALLS = (
    "def shared_llm(*a):\n    M('real'); return 'REAL'\n"
    "class Judge:\n    def ask(self):\n        M('real'); return 'REAL'\n"
)
FAKE_RT = {"repro_runtime/__init__.py": "", "repro_runtime/calls.py": JUDGE_CALLS}
GRPC = {"grpc.py": (
    "class Channel:\n    def unary_unary(self):\n        M('real'); return 'REAL'\n"
    "def insecure_channel(t):\n    return Channel()\n")}
CORE_LLM = {"repro_core/__init__.py": "", "repro_core/llm.py": "M('body_repro_core_llm')\ndef structured_llm(): return 'REAL'\n"}


def runw(tmp_path, body, fakes=None, sub="", **kw):
    base = tmp_path / sub if sub else tmp_path
    base.mkdir(exist_ok=True)
    work = base / "work"
    work.mkdir()
    v = {"work": str(work)}
    return run(base, body, fakes, v)


# ---------------- F5 ----------------
def test_pg_101_f5_1_relative_missing_read_refused(tmp_path):
    body = (
        "import pathlib\n"
        "os.chdir(V['work'])\n"
        "inst(forbid_reads=['data/facts'])\n"
        "def t(name, fn):\n"
        "    G.reset_counter()\n"
        "    def g():\n"
        "        try: fn()\n"
        "        except OSError: pass\n"
        "    R[name] = attempt(g); R[name + '_c'] = G.count()\n"
        "t('open', lambda: open('data/facts/a.json'))\n"
        "t('read_text', lambda: pathlib.Path('data/facts/a.json').read_text())\n"
        "t('osopen', lambda: os.open('data/facts/a.json', os.O_RDONLY))\n"
        "os.makedirs('data/facts')\n"
        "t('dir_exists', lambda: open('data/facts/missing.json'))\n"
    )
    r = runw(tmp_path, body)["res"]
    for k in ("open", "read_text", "osopen", "dir_exists"):
        refused(r[k], "forbidden_read")
        assert r[k + "_c"] >= 1, k


def test_pg_102_f5_2_traceback_of_vendor_frame(tmp_path):
    body = (
        "import repro_runtime.calls as calls, traceback\n"
        "calls._inner = lambda: None\n"
        "inst()\n"
        "def f():\n"
        "    try: calls._inner()\n"
        "    except PaidCallRefused: return traceback.format_exc()\n"
        "R['r'] = attempt(lambda: R.__setitem__('tb', f()))\n"
        "R['c'] = G.count()\n"
    )
    fakes = {"repro_runtime/__init__.py": "",
             "repro_runtime/calls.py": JUDGE_CALLS + "def _inner():\n    return shared_llm()\n"}
    body = body.replace("calls._inner = lambda: None\n", "")
    r = runw(tmp_path, body, fakes)["res"]
    assert r["r"] == {"ok": True}, r["r"]
    assert isinstance(r["tb"], str)
    assert r["c"] == 1


def test_pg_103_f5_3_pyc_prefix_pyc_only_and_rplus(tmp_path):
    body = (
        "import importlib.machinery as im\n"
        "sys.pycache_prefix = os.path.join(V['work'], 'pcp')\n"
        "import repro_core\n"
        "import repro_core.llm\n"
        "del sys.modules['repro_core.llm']\n"
        "mk = os.path.join(V['markers'], 'body_repro_core_llm')\n"
        "os.remove(mk)\n"
        "inst()\n"
        "class F:\n"
        "    @classmethod\n"
        "    def find_spec(cls, name, path=None, target=None):\n"
        "        if name == 'repro_core.llm':\n"
        "            return im.PathFinder.find_spec(name, path)\n"
        "sys.meta_path.insert(0, F)\n"
        "R['warm'] = attempt(lambda: importlib.import_module('repro_core.llm'))\n"
        "R['warm_ran'] = os.path.exists(mk)\n"
        "if R['warm_ran']: os.remove(mk)\n"
        "pyc = os.path.join(V['fakes'], 'repro_core', 'only.pyc')\n"
        "src = os.path.join(V['fakes'], 'repro_core', 'llm.py')\n"
        "R['pyc'] = attempt(lambda: open(os.path.join(V['fakes'], 'repro_core', 'llm.pyc'), 'rb').read())\n"
        "R['rplus'] = attempt(lambda: exec(open(src, 'r+').read()))\n"
        "R['rplus_ran'] = os.path.exists(mk)\n"
    )
    pre = "open(os.path.join(V['fakes'], 'repro_core', 'llm.pyc'), 'wb').write(b'x')\n"
    body = body.replace("inst()\n", pre + "inst()\n", 1)
    r = runw(tmp_path, body, CORE_LLM)["res"]
    refused(r["warm"], "tgr_judge")
    assert r["warm_ran"] is False
    assert r["pyc"].get("refused") is True, r["pyc"]
    assert r["rplus"].get("refused") is True, r["rplus"]
    assert r["rplus_ran"] is False


def test_pg_104_f5_4_references_held_elsewhere(tmp_path):
    walk = (
        "import functools\n"
        "from repro_runtime.calls import shared_llm, Judge\n"
        "TABLE = {'judge': shared_llm}\n"
        "PART = functools.partial(shared_llm, 1)\n"
        "def dflt(fn=shared_llm): return fn()\n"
        "J = Judge()\n"
    )
    body = (
        "import walkmod\ninst()\n"
        "for k, f in (('table', lambda: walkmod.TABLE['judge']()), ('part', lambda: walkmod.PART()),\n"
        "             ('dflt', lambda: walkmod.dflt()), ('meth', lambda: walkmod.J.ask())):\n"
        "    R[k] = attempt(f)\n"
    )
    r = runw(tmp_path, body, dict(FAKE_RT, **{"walkmod.py": walk}))["res"]
    for k in ("table", "part", "dflt", "meth"):
        refused(r[k], "tgr_judge")


def test_pg_105_f5_5_preloaded_grpc_instance_method(tmp_path):
    body = "import grpc\nch = grpc.insecure_channel('x')\ninst()\nR['r'] = attempt(lambda: ch.unary_unary())\n"
    r = runw(tmp_path, body, GRPC)["res"]
    refused(r["r"], "other")


def test_pg_106_f5_6_preloaded_class_stays_a_class(tmp_path):
    fakes = {"grpc.py": GRPC["grpc.py"] + "class RpcError(Exception): pass\n"}
    body = (
        "import grpc\nch = grpc.insecure_channel('x')\ninst()\n"
        "def f():\n"
        "    try: grpc.insecure_channel('z')\n"
        "    except grpc.RpcError: pass\n"
        "R['r'] = attempt(f)\n"
        "R['cls'] = isinstance(grpc.Channel, type) and isinstance(grpc.RpcError, type)\n"
        "R['inst'] = isinstance(ch, grpc.Channel)\n"
        "R['sub'] = issubclass(grpc.RpcError, Exception)\n"
    )
    r = runw(tmp_path, body, fakes)["res"]
    refused(r["r"], "other")
    assert r["cls"] is True
    assert r["inst"] is True
    assert r["sub"] is True


def test_pg_107_f5_7_running_forkserver_child_refused(tmp_path):
    body = (
        "import multiprocessing as mp, multiprocessing.forkserver as fs, socket\n"
        "fs.ensure_running()\n"
        "inst()\n"
        "def f():\n"
        "    p = mp.get_context('forkserver').Process(target=socket.gethostbyname, args=('localhost',))\n"
        "    p.start(); p.join(10)\n"
        "R['r'] = attempt(f)\n"
        "try: fs._forkserver._stop()\n"
        "except BaseException: pass\n"
    )
    r = runw(tmp_path, body)["res"]
    refused(r["r"], "subprocess")


def test_pg_108_f5_8_wrappers_nested_shells_refused(tmp_path):
    body = SPAWN_PROBE + (
        "inst(allow_subprocess=True)\n"
        "cases = [['timeout','5','curl','x'], ['sudo','-u','bob','curl','x'], ['nice','-n','5','wget','x'],\n"
        "  ['/bin/sh','-c',\"bash -c 'curl x'\"], ['/bin/sh','-c','if true; then curl x; fi'],\n"
        "  ['/bin/sh','-c','for i in 1; do curl x; done'], ['/bin/sh','-c','eval curl x'], ['busybox','wget','x']]\n"
        "for i, c in enumerate(cases): R[str(i)] = probe(c)\n"
        "R['n'] = len(cases)\n"
    )
    r = runw(tmp_path, body)["res"]
    bad = [i for i in range(r["n"]) if r[str(i)] != "refused"]
    assert bad == [], "spawn cases not refused: %s" % bad


def test_pg_109_f5_9_quoted_text_is_not_a_command(tmp_path):
    body = SPAWN_PROBE + (
        "inst(allow_subprocess=True)\n"
        "cases = [['/bin/sh','-c','python -c \"x = 1; links = 2\"'], ['/bin/sh','-c','git commit -m \"fix; ssh key doc\"'],\n"
        "  ['/bin/sh','-c',\"echo 'a | nc b'\"], ['bash','run.sh','-c','links']]\n"
        "for i, c in enumerate(cases): R[str(i)] = probe(c)\n"
        "R['n'] = len(cases)\n"
    )
    r = runw(tmp_path, body)["res"]
    bad = [i for i in range(r["n"]) if r[str(i)] != "passed"]
    assert bad == [], "wrongly refused: %s" % bad


# ---------------- F6 ----------------
def test_pg_110_f6_1_finalizer_inside_hook_is_gated(tmp_path):
    # Deterministic stand-in for a signal handler: a GC finalizer runs between
    # bytecodes, also inside the hook. gc threshold 1 makes it run often; no thread, no timer.
    body = (
        "import gc, socket, encodings.idna\n"
        "open(os.path.join(V['work'], 'f'), 'w').close()\n"
        "inst()\n"
        "S = {'pass': 0, 'refused': 0, 'inh': False}\n"
        "class C:\n"
        "    def __init__(self): self.me = self\n"
        "    def __del__(self):\n"
        "        if S['inh']: return\n"
        "        S['inh'] = True\n"
        "        try:\n"
        "            socket.gethostbyname('localhost'); S['pass'] += 1\n"
        "        except PaidCallRefused: S['refused'] += 1\n"
        "        except RuntimeError: S['pass'] += 1\n"
        "        finally: S['inh'] = False\n"
        "p = os.path.join(V['work'], 'f')\n"
        "gc.set_threshold(1, 1, 1)\n"
        "for _ in range(300):\n"
        "    C()\n"
        "    open(p).close()\n"
        "gc.set_threshold(700, 10, 10)\n"
        "R['s'] = {k: S[k] for k in ('pass', 'refused')}\n"
        "R['count'] = G.count()\n"
        "OUT['backstop'][:] = []\n"
    )
    r = runw(tmp_path, body)["res"]
    s = r["s"]
    assert s["pass"] + s["refused"] > 0, "harness: no finalizer ran"
    assert s["pass"] == 0, s
    assert r["count"] >= s["refused"]


def test_pg_111_f6_2_sys_modules_key_differs_from_name(tmp_path):
    body = (
        "import types\n"
        "m = types.ModuleType('llm_impl')\n"
        "exec(\"def shared_llm(): return 'REAL'\", m.__dict__)\n"
        "sys.modules['repro_runtime.calls'] = m\n"
        "inst()\n"
        "R['r'] = attempt(lambda: sys.modules['repro_runtime.calls'].shared_llm())\n"
        "R['c'] = G.count()\n"
    )
    r = runw(tmp_path, body)["res"]
    refused(r["r"], "tgr_judge")
    assert r["c"] == 1


def test_pg_112_f6_3_vendor_file_imported_under_bare_name(tmp_path):
    body = (
        "sys.path.insert(0, os.path.join(V['fakes'], 'repro_core'))\n"
        "import llm\ninst()\n"
        "R['r'] = attempt(lambda: llm.structured_llm())\n"
    )
    r = runw(tmp_path, body, CORE_LLM)["res"]
    refused(r["r"], "tgr_judge")


@pytest.mark.parametrize("frag,how", [
    ("./data/facts", "open"), ("data//facts", "open"),
    ("data/facts/", "listdir"), ("data/facts/", "scandir"),
])
def test_pg_113_f6_4_fragment_is_normalised(tmp_path, frag, how):
    call = {"open": "open('data/facts/a.json')", "listdir": "os.listdir('data/facts')",
            "scandir": "os.scandir('data/facts')"}[how]
    body = (
        "os.chdir(V['work'])\n"
        "os.makedirs('data/facts'); open('data/facts/a.json', 'w').close()\n"
        "inst(forbid_reads=[%r])\n"
        "R['r'] = attempt(lambda: %s)\n"
        "R['c'] = G.count()\n" % (frag, call)
    )
    r = runw(tmp_path, body)["res"]
    refused(r["r"], "forbidden_read")
    assert r["c"] == 1
