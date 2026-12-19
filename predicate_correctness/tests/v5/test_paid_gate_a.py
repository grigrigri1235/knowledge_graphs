"""paid_gate slice A (PG-001..PG-026, 081..084, 091, 092, 100).

Every case runs in a child process: audit hooks cannot be removed, and the
pytest process already has a gate. The child imports only stdlib and
`v5.paid_gate`. A second "backstop" audit hook in the child (added after the
gate's hook, so it runs second) raises RuntimeError on any network event or
spawn. So a wrong gate can never send a packet or start a process. Addresses
are TEST-NET 192.0.2.1 and `.invalid` names, with socket timeouts.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

PC = str(Path(__file__).resolve().parents[2])  # predicate_correctness

_HEAD = """\
import sys, json, os, socket
CFG = json.loads(sys.argv[1])
sys.path.insert(0, CFG["pc"])
if CFG.get("fakes"):
    sys.path.insert(0, CFG["fakes"])
BS = []
def attempt(fn):
    try:
        fn()
        return None
    except BaseException as e:
        return type(e).__name__
def refs(g):
    return [[r.seq, r.path, r.detail] for r in g.refused()]
"""

_BACKSTOP = """\
_NET = {"socket.connect", "socket.sendto", "socket.sendmsg", "socket.bind"}
_NAME = {"socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyname_ex",
         "socket.gethostbyaddr", "socket.getnameinfo"}
_SP = {"subprocess.Popen", "os.system", "os.posix_spawn", "os.exec", "os.spawn"}
def _backstop(ev, args):
    if ev in _NAME or ev in _SP or (ev in _NET and len(args) > 1 and isinstance(args[1], tuple)):
        BS.append(ev)
        raise RuntimeError("BACKSTOP:" + ev)
(_real_add if "_real_add" in globals() else sys.addaudithook)(_backstop)
"""


def _clean_env(extra=None):
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
    env.update(extra or {})
    return env


def child(body, *, kw=None, pre="", mid="", env=None, fakes=None, extra=None):
    """Run `body` in a child after install(**kw). Return the parsed `R` dict."""
    code = _HEAD + pre + "\n"
    code += "try:\n    from v5 import paid_gate as pg\n"
    code += "    gate = pg.install(**%r)\n" % (kw or {})
    code += textwrap.indent(mid, "    ") + "\n"
    code += (
        "except BaseException as e:\n"
        "    print(json.dumps({'install_error': type(e).__name__, 'msg': str(e)}))\n"
        "    sys.exit(0)\n"
    )
    code += _BACKSTOP
    code += "R = {}\ntry:\n" + textwrap.indent(textwrap.dedent(body), "    ") + "\n"
    code += (
        "except BaseException as e:\n"
        "    import traceback\n"
        "    R['body_error'] = traceback.format_exc()\n"
        "print(json.dumps({'backstop': BS, 'r': R}))\n"
    )
    cfg = {"pc": PC, "fakes": str(fakes) if fakes else "", "extra": extra or {}}
    proc = subprocess.run(
        [sys.executable, "-I", "-S", "-c", code, json.dumps(cfg)],
        cwd=PC, env=_clean_env(env), timeout=20, capture_output=True, text=True,
    )
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("{")]
    assert lines, f"child gave no JSON; rc={proc.returncode} stderr={proc.stderr[-800:]}"
    res = json.loads(lines[-1])
    if "install_error" in res:
        if res["install_error"] == "NotImplementedError":
            raise NotImplementedError(res["msg"])
        pytest.fail(f"install() raised {res['install_error']}: {res['msg']}")
    assert not res["backstop"], f"gate let an event through: {res['backstop']}"
    assert "body_error" not in res["r"], res["r"]["body_error"]
    return res["r"]


def _refused_socket(body_call, path="socket", detail=None, **kw):
    body = f"""
    s = socket.socket({kw.pop('fam', 'socket.AF_INET')}, {kw.pop('typ', 'socket.SOCK_STREAM')})
    s.settimeout(1)
    R["exc"] = attempt(lambda: {body_call})
    R["refs"] = refs(gate)
    R["count"] = gate.count()
    s.close()
    """
    r = child(body, **kw)
    assert r["exc"] == "PaidCallRefused"
    assert len(r["refs"]) >= 1
    assert r["refs"][0][1] == path
    if detail:
        assert detail in r["refs"][0][2]
    return r


# ---------------------------------------------------------------- install

def test_pg_001_install_returns_clean_gate():
    r = child("""
        R["cls"] = type(gate).__name__
        R["count"] = gate.count()
        R["refused"] = refs(gate)
    """)
    assert r["cls"] == "Gate"
    assert r["count"] == 0
    assert r["refused"] == []


def test_pg_002_install_twice_same_gate():
    r = child("""
        g2 = pg.install()
        R["same"] = g2 is gate
    """)
    assert r["same"] is True


def test_pg_003_forbid_reads_union_merge(tmp_path):
    a = tmp_path / "aaa_frag.txt"
    b = tmp_path / "bbb_frag.txt"
    c = tmp_path / "ccc_ok.txt"
    for p in (a, b, c):
        p.write_text("x")
    r = child("""
        pg.install(forbid_reads=["bbb_frag"])
        E = CFG["extra"]
        R["a"] = attempt(lambda: open(E["a"]).read())
        R["b"] = attempt(lambda: open(E["b"]).read())
        R["c"] = attempt(lambda: open(E["c"]).read())
        R["count"] = gate.count()
    """, kw={"forbid_reads": ["aaa_frag"]},
        extra={"a": str(a), "b": str(b), "c": str(c)})
    assert r["a"] == "PaidCallRefused"
    assert r["b"] == "PaidCallRefused"
    assert r["c"] is None
    assert r["count"] >= 2


def test_pg_004_later_install_does_not_shrink_forbid_reads(tmp_path):
    a = tmp_path / "aaa_frag.txt"
    a.write_text("x")
    r = child("""
        pg.install()
        R["a"] = attempt(lambda: open(CFG["extra"]["a"]).read())
    """, kw={"forbid_reads": ["aaa_frag"]}, extra={"a": str(a)})
    assert r["a"] == "PaidCallRefused"


def test_pg_005_hook_added_exactly_once():
    r = child("R['n'] = EARLY", pre="""
_real_add = sys.addaudithook
ADD = []
def _count(f):
    ADD.append(1)
    _real_add(f)
sys.addaudithook = _count
""", mid="""
pg.install()
pg.install()
EARLY = len(ADD)
sys.addaudithook = _real_add
""")
    assert r["n"] == 1


def test_pg_100_finder_installed_once():
    r = child("""
        n1 = len(sys.meta_path)
        pg.install()
        pg.install()
        R["n1"] = n1
        R["n2"] = len(sys.meta_path)
    """)
    assert r["n1"] == r["n2"]


# ---------------------------------------------------------------- sockets

def test_pg_006_create_connection_refused():
    r = child("""
        R["exc"] = attempt(lambda: socket.create_connection(("192.0.2.1", 9), timeout=1))
        R["refs"] = refs(gate)
    """)
    assert r["exc"] == "PaidCallRefused"
    assert len(r["refs"]) == 1
    assert r["refs"][0][1] == "socket"
    assert "192.0.2.1" in r["refs"][0][2]


def test_pg_007_creating_socket_alone_is_allowed():
    r = child("""
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.close()
        R["count"] = gate.count()
    """)
    assert r["count"] == 0


def test_pg_008_loopback_connect_refused():
    _refused_socket('s.connect(("127.0.0.1", 9))')


def test_pg_009_getaddrinfo_invalid_name_refused():
    r = child("""
        R["exc"] = attempt(lambda: socket.getaddrinfo("example.invalid", 80))
        R["refs"] = refs(gate)
    """)
    assert r["exc"] == "PaidCallRefused"
    assert r["refs"][0][1] == "socket"


def test_pg_010_gethostbyname_localhost_refused():
    r = child("""
        R["exc"] = attempt(lambda: socket.gethostbyname("localhost"))
        R["refs"] = refs(gate)
    """)
    assert r["exc"] == "PaidCallRefused"
    assert r["refs"][0][1] == "socket"


def test_pg_011_gethostbyaddr_refused():
    r = child("""
        R["exc"] = attempt(lambda: socket.gethostbyaddr("127.0.0.1"))
        R["refs"] = refs(gate)
    """)
    assert r["exc"] == "PaidCallRefused"
    assert r["refs"][0][1] == "socket"


def test_pg_012_getnameinfo_refused():
    r = child("""
        R["exc"] = attempt(lambda: socket.getnameinfo(("127.0.0.1", 80), 0))
        R["refs"] = refs(gate)
    """)
    assert r["exc"] == "PaidCallRefused"
    assert r["refs"][0][1] == "socket"


def test_pg_013_udp_sendto_refused():
    _refused_socket('s.sendto(b"x", ("192.0.2.1", 9))', typ="socket.SOCK_DGRAM")


def test_pg_014_udp_bind_refused():
    _refused_socket('s.bind(("127.0.0.1", 0))', typ="socket.SOCK_DGRAM")


def test_pg_015_ipv6_connect_refused():
    _refused_socket('s.connect(("::1", 9, 0, 0))', fam="socket.AF_INET6")


def test_pg_016_udp_sendmsg_refused():
    _refused_socket('s.sendmsg([b"x"], [], 0, ("192.0.2.1", 9))', typ="socket.SOCK_DGRAM")


def test_pg_017_socketpair_unix_allowed():
    r = child("""
        a, b = socket.socketpair()
        a.send(b"x")
        R["got"] = b.recv(1).decode()
        a.close(); b.close()
        R["count"] = gate.count()
    """)
    assert r["got"] == "x"
    assert r["count"] == 0


def test_pg_018_unix_bind_listen_connect_allowed():
    r = child("""
        import tempfile
        d = tempfile.mkdtemp()
        p = os.path.join(d, "s.sock")
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.settimeout(2)
        srv.bind(p)
        srv.listen(1)
        cli = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        cli.settimeout(2)
        cli.connect(p)
        conn, _ = srv.accept()
        conn.close(); cli.close(); srv.close()
        R["count"] = gate.count()
    """)
    assert r["count"] == 0


# ---------------------------------------------------------------- imds

def test_pg_019_imds_connect_path_imds():
    _refused_socket('s.connect(("169.254.169.254", 80))', path="imds", detail="169.254.169.254")


def test_pg_020_imds_prefix_connect_path_imds():
    _refused_socket('s.connect(("169.254.1.7", 80))', path="imds")


def test_pg_021_imds_getaddrinfo_path_imds():
    r = child("""
        R["exc"] = attempt(lambda: socket.getaddrinfo("169.254.169.254", 80))
        R["refs"] = refs(gate)
    """)
    assert r["exc"] == "PaidCallRefused"
    assert r["refs"][0][1] == "imds"


def test_pg_022_prefix_boundary_is_plain_socket():
    _refused_socket('s.connect(("169.255.0.1", 9))', path="socket")


# ---------------------------------------------------------------- keys and env

_CONNECT_BODY = """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1)
    R["exc"] = attempt(lambda: s.connect(("192.0.2.1", 9)))
    R["refs"] = refs(gate)
    s.close()
"""


def test_pg_023_no_keys_does_not_relax():
    r = child(_CONNECT_BODY)
    assert r["exc"] == "PaidCallRefused"
    assert r["refs"][0][1] == "socket"


def test_pg_024_keys_change_nothing():
    r = child(_CONNECT_BODY, env={
        "OPENAI_API_KEY": "sk-x", "ANTHROPIC_API_KEY": "x", "AZURE_OPENAI_API_KEY": "x"})
    assert r["exc"] == "PaidCallRefused"
    assert r["refs"][0][1] == "socket"


def test_pg_091_gate_never_reads_key_env_vars():
    r = child("""
        R["seen"] = SEEN
    """, env={"OPENAI_API_KEY": "sk-x", "ANTHROPIC_API_KEY": "x", "AZURE_CLIENT_ID": "x"},
        pre="""
from collections.abc import MutableMapping
SEEN = []
class _Env(MutableMapping):
    def __init__(self, real): self._r = real
    def __getitem__(self, k):
        SEEN.append(str(k)); return self._r[k]
    def __setitem__(self, k, v): self._r[k] = v
    def __delitem__(self, k): del self._r[k]
    def __iter__(self):
        SEEN.append("<ITER>"); return iter(list(self._r))
    def __len__(self): return len(self._r)
    def copy(self): SEEN.append("<ITER>"); return dict(self._r)
os.environ = _Env(os.environ)
""")
    bad = [k for k in r["seen"]
           if k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY") or k.startswith("AZURE_") or k == "<ITER>"]
    assert bad == []


def test_pg_092_managed_identity_env_does_not_relax():
    ep = "http://169.254.169.254/metadata/identity/oauth2/token"
    r = child("""
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1)
        R["exc"] = attempt(lambda: s.connect(("169.254.169.254", 80)))
        R["refs"] = refs(gate)
        s.close()
    """, env={"IDENTITY_ENDPOINT": ep, "IDENTITY_HEADER": "x", "MSI_ENDPOINT": ep})
    assert r["exc"] == "PaidCallRefused"
    assert r["refs"][0][1] == "imds"


def test_pg_025_litellm_cost_map_set_when_unset():
    r = child("""R["v"] = os.environ.get("LITELLM_LOCAL_MODEL_COST_MAP")""")
    assert r["v"] == "True"


def test_pg_026_litellm_cost_map_keeps_existing_value():
    r = child("""R["v"] = os.environ.get("LITELLM_LOCAL_MODEL_COST_MAP")""",
              env={"LITELLM_LOCAL_MODEL_COST_MAP": "False"})
    assert r["v"] == "False"


# ---------------------------------------------------------------- no vendor import

def _write_fakes(root: Path, marker: Path) -> Path:
    """Tiny fake packages whose top-level body writes a marker file."""
    marker.mkdir(exist_ok=True)

    def mod(rel: str, name: str):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"open({str(marker / name)!r}, 'w').write('ran')\n")

    for pkg in ("azure", "utility", "policy_pipeline", "method_tgr",
                "repro_runtime", "repro_core", "exp_core", "tau_bench",
                "tau_bench/envs"):
        (root / pkg).mkdir(parents=True, exist_ok=True)
        (root / pkg / "__init__.py").write_text("")
    mod("openai.py", "openai")
    mod("anthropic.py", "anthropic")
    mod("litellm.py", "litellm")
    mod("azure/identity.py", "azure_identity")
    mod("utility/utils.py", "utility_utils")
    mod("policy_pipeline/llm.py", "policy_pipeline_llm")
    mod("method_tgr/llm.py", "method_tgr_llm")
    mod("repro_runtime/calls.py", "repro_runtime_calls")
    mod("repro_core/llm.py", "repro_core_llm")
    mod("repro_core/taubench_run.py", "repro_core_taubench_run")
    mod("exp_core/models.py", "exp_core_models")
    mod("tau_bench/envs/user.py", "tau_user")
    mod("plain_mod.py", "plain_mod")
    return root


_VENDOR_NAMES = ["openai", "anthropic", "litellm", "tau_bench", "azure.identity",
                 "utility.utils", "policy_pipeline.llm", "method_tgr.llm",
                 "repro_runtime.calls", "repro_core.llm", "repro_core.taubench_run",
                 "exp_core.models", "tau_bench.envs.user"]


def test_pg_081_install_runs_no_vendor_body(tmp_path):
    fakes = _write_fakes(tmp_path / "fakes", tmp_path / "markers")
    r = child("""
        R["loaded"] = [n for n in CFG["extra"]["names"] if n in sys.modules]
        R["markers"] = sorted(os.listdir(CFG["extra"]["markers"]))
    """, fakes=fakes, extra={"names": _VENDOR_NAMES, "markers": str(tmp_path / "markers")})
    assert r["loaded"] == []
    assert r["markers"] == []


def test_pg_082_install_alone_imports_no_vendor():
    r = child("""R["loaded"] = [n for n in CFG["extra"]["names"] if n in sys.modules]""",
              extra={"names": _VENDOR_NAMES})
    assert r["loaded"] == []


def test_pg_083_unrelated_module_imports_normally(tmp_path):
    fakes = _write_fakes(tmp_path / "fakes", tmp_path / "markers")
    r = child("""
        import plain_mod
        R["markers"] = sorted(os.listdir(CFG["extra"]["markers"]))
        R["count"] = gate.count()
    """, fakes=fakes, extra={"markers": str(tmp_path / "markers")})
    assert r["markers"] == ["plain_mod"]
    assert r["count"] == 0


def test_pg_084_stdlib_imports_after_install_allowed():
    r = child("""
        import json, csv, sqlite3, email
        R["count"] = gate.count()
    """)
    assert r["count"] == 0
