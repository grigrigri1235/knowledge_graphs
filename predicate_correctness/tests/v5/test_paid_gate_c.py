"""paid_gate, slice C (PG-055..080, 085..090, 097..099): clients, litellm, vendor imports, user sim.

Blind: contract + cases only. Every gate case runs in a child process (the pytest
process already has a gate and audit hooks cannot be removed). Safety rules:
- child = `python -I -S -c`, clean env, cwd = predicate_correctness, 20 s timeout;
- child imports only stdlib and v5.paid_gate; all third-party/vendor modules are
  tiny fakes in a tmp dir whose bodies write marker files;
- if install() fails the child stops before any bad call;
- a second "backstop" audit hook (runs after the gate's) turns any AF_INET
  connect/lookup or spawn into RuntimeError and reports it, so a wrong gate
  can never let a packet or a spawn out.
PG-085..087 run in the parent and fail with AssertionError until the conftest
uses v5.paid_gate.install().
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from v5 import paid_gate as pg

PC = Path(__file__).resolve().parents[2]  # predicate_correctness

PRELUDE = r'''
import sys, os, json, importlib
V = json.loads(os.environ["PG_VARS"])
sys.path.insert(0, V["root"])
sys.path.insert(0, V["fakes"])
from v5.paid_gate import install, refuse, PaidCallRefused
OUT = {"backstop": [], "res": {}}
R = OUT["res"]
G = None
_LOOKUP = ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo")
_ADDR = ("socket.connect", "socket.sendto", "socket.sendmsg", "socket.bind")
_armed = False
def _bs(event, args):
    hit = False
    if event in _LOOKUP:
        hit = True
    elif event in _ADDR:
        hit = any(isinstance(a, tuple) for a in args)
    elif event in ("subprocess.Popen", "os.system", "os.posix_spawn") or event.startswith("os.exec"):
        hit = True
    if hit:
        OUT["backstop"].append(event)
        raise RuntimeError("BACKSTOP:" + event)
def inst(**kw):
    global G, _armed
    G = install(**kw)
    if not _armed:
        _armed = True
        sys.addaudithook(_bs)
    return G
def attempt(fn):
    try:
        fn()
        return {"ok": True}
    except PaidCallRefused as e:
        rs = G.refused() if G is not None else []
        return {"refused": True, "msg": str(e), "n": len(rs),
                "path": rs[-1].path if rs else None, "detail": rs[-1].detail if rs else None}
    except BaseException as e:
        return {"exc": type(e).__name__, "msg": str(e)[:200]}
def drive(f):
    c = f()
    if hasattr(c, "send"):
        try:
            c.send(None)
        except StopIteration:
            pass
        finally:
            c.close()
def imp(name):
    return attempt(lambda: importlib.import_module(name))
def _run(src):
    try:
        exec(compile(src, "<case>", "exec"), globals())
    except BaseException as e:
        OUT["fatal"] = type(e).__name__
        OUT["fatal_msg"] = str(e)[:300]
    OUT["markers"] = sorted(os.listdir(V["markers"]))
    sys.stdout.write(json.dumps(OUT) + "\n")
    sys.stdout.flush()
'''

MARK_HDR = (
    "import os as _os\n"
    "def M(n):\n"
    "    open(_os.path.join(_os.environ['MARKER_DIR'], n), 'w').close()\n"
)


def run(tmp_path, body, fakes=None, variables=None):
    fdir = tmp_path / "fakes"
    mdir = tmp_path / "markers"
    fdir.mkdir()
    mdir.mkdir()
    for rel, src in (fakes or {}).items():
        p = fdir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(MARK_HDR + src, encoding="utf-8")
    v = {"root": str(PC), "fakes": str(fdir), "markers": str(mdir)}
    v.update(variables or {})
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "LANG": "C.UTF-8",
        "PG_VARS": json.dumps(v),
        "MARKER_DIR": str(mdir),
    }
    code = PRELUDE + "\n_run(" + repr(body) + ")\n"
    try:
        p = subprocess.run(
            [sys.executable, "-I", "-S", "-c", code],
            cwd=str(PC), env=env, timeout=20, capture_output=True, text=True,
        )
    except subprocess.TimeoutExpired:
        pytest.fail("child timed out")
    lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
    try:
        out = json.loads(lines[-1])
    except (IndexError, ValueError):
        pytest.fail("child gave no JSON; rc=%s stderr=%s" % (p.returncode, p.stderr[-800:]))
    if out["backstop"]:
        pytest.fail("BACKSTOP hit (gate let through): %s" % out["backstop"])
    fatal = out.get("fatal")
    if fatal == "NotImplementedError":
        raise NotImplementedError(out.get("fatal_msg", ""))
    if fatal:
        pytest.fail("child fatal %s: %s" % (fatal, out.get("fatal_msg")))
    return out


def refused(r, path, contains=None):
    assert r.get("refused") is True, r
    assert r["path"] == path, r
    if contains is not None:
        assert contains in r["msg"], r


def no_markers(out, prefix):
    assert [m for m in out["markers"] if m.startswith(prefix)] == []


# ---------- fakes ----------
OPENAI = (
    "M('body_openai')\n"
    "class OpenAI:\n    def __init__(self, *a, **k): pass\n"
    "class AsyncOpenAI:\n    def __init__(self, *a, **k): pass\n"
    "class AzureOpenAI:\n    def __init__(self, *a, **k): pass\n"
    "class AsyncAzureOpenAI:\n    def __init__(self, *a, **k): pass\n"
)
ANTHROPIC = {
    "anthropic/__init__.py": (
        "M('body_anthropic')\n"
        "class Anthropic:\n    def __init__(self, *a, **k): pass\n"
        "class AsyncAnthropic:\n    def __init__(self, *a, **k): pass\n"
    )
}
AZURE = {
    "azure/__init__.py": "",
    "azure/identity.py": (
        "class ManagedIdentityCredential:\n"
        "    def __init__(self, *a, **k): pass\n"
        "    def get_token(self, *s, **k): return 'tok'\n"
        "class DefaultAzureCredential:\n"
        "    def __init__(self, *a, **k): pass\n"
        "    def get_token(self, *s, **k): return 'tok'\n"
    ),
}
LITELLM = (
    "def completion(*a, **k):\n    M('litellm_completion'); return 1\n"
    "async def acompletion(*a, **k):\n    M('litellm_acompletion'); return 1\n"
    "def responses(*a, **k):\n    M('litellm_responses'); return 1\n"
    "def text_completion(*a, **k):\n    M('litellm_text_completion'); return 1\n"
)
JUDGE_MODS = ["method_tgr.llm", "repro_runtime.calls", "repro_core.llm", "repro_core.taubench_run", "exp_core.models"]


def body_fake(dotted):
    return "M('body_%s')\n" % dotted.replace(".", "_")


def fake_for(dotted):
    return {dotted.replace(".", "/") + ".py": body_fake(dotted)}


# ---------- B6 clients ----------
def test_pg_055_openai_import_after_install(tmp_path):
    out = run(tmp_path, "inst()\nimport openai\nR['r'] = attempt(lambda: openai.OpenAI())\n",
              {"openai.py": OPENAI})
    refused(out["res"]["r"], "client")


def test_pg_056_openai_imported_before_install(tmp_path):
    out = run(tmp_path, "import openai\ninst()\nR['r'] = attempt(lambda: openai.AsyncOpenAI())\n",
              {"openai.py": OPENAI})
    refused(out["res"]["r"], "client")


def test_pg_057_azure_openai_classes(tmp_path):
    body = (
        "inst()\nimport openai\n"
        "R['a'] = attempt(lambda: openai.AzureOpenAI())\n"
        "R['b'] = attempt(lambda: openai.AsyncAzureOpenAI())\n"
    )
    out = run(tmp_path, body, {"openai.py": OPENAI})
    refused(out["res"]["a"], "client")
    refused(out["res"]["b"], "client")


def test_pg_098_from_import_openai(tmp_path):
    body = "inst()\nfrom openai import OpenAI\nR['r'] = attempt(lambda: OpenAI(api_key='x'))\n"
    out = run(tmp_path, body, {"openai.py": OPENAI})
    refused(out["res"]["r"], "client")


def test_pg_058_anthropic_classes(tmp_path):
    body = (
        "inst()\nimport anthropic\n"
        "R['a'] = attempt(lambda: anthropic.Anthropic())\n"
        "R['b'] = attempt(lambda: anthropic.AsyncAnthropic())\n"
    )
    out = run(tmp_path, body, ANTHROPIC)
    refused(out["res"]["a"], "client")
    refused(out["res"]["b"], "client")


# ---------- B7 packages not installed ----------
def test_pg_059_openai_missing_is_noop(tmp_path):
    body = "g = inst()\nR['r'] = imp('openai')\nR['count'] = g.count()\n"
    out = run(tmp_path, body)
    assert out["res"]["r"].get("exc") == "ModuleNotFoundError", out["res"]["r"]
    assert out["res"]["count"] == 0


def test_pg_060_other_packages_missing(tmp_path):
    body = (
        "g = inst()\n"
        "R['a'] = imp('anthropic')\nR['l'] = imp('litellm')\nR['z'] = imp('azure.identity')\n"
        "R['count'] = g.count()\n"
    )
    out = run(tmp_path, body)
    for k in ("a", "l", "z"):
        assert out["res"][k].get("exc") == "ModuleNotFoundError", out["res"][k]
    assert out["res"]["count"] == 0


# ---------- B8 azure identity ----------
def test_pg_061_managed_identity_ctor(tmp_path):
    body = "inst()\nfrom azure.identity import ManagedIdentityCredential as C\nR['r'] = attempt(lambda: C())\n"
    out = run(tmp_path, body, AZURE)
    refused(out["res"]["r"], "client")


def test_pg_062_default_credential_ctor(tmp_path):
    body = "inst()\nfrom azure.identity import DefaultAzureCredential as C\nR['r'] = attempt(lambda: C())\n"
    out = run(tmp_path, body, AZURE)
    refused(out["res"]["r"], "client")


def test_pg_063_get_token_on_preexisting_credential(tmp_path):
    body = (
        "from azure.identity import ManagedIdentityCredential as C\n"
        "cred = C()\n"
        "inst()\n"
        "R['r'] = attempt(lambda: cred.get_token('scope'))\n"
    )
    out = run(tmp_path, body, AZURE)
    refused(out["res"]["r"], "client")


# ---------- B9 litellm ----------
def test_pg_064_litellm_completion(tmp_path):
    body = "inst()\nimport litellm\nR['r'] = attempt(lambda: litellm.completion(model='x', messages=[]))\n"
    out = run(tmp_path, body, {"litellm.py": LITELLM})
    refused(out["res"]["r"], "litellm", "litellm.completion")
    no_markers(out, "litellm_")


def test_pg_065_litellm_other_entry_points(tmp_path):
    body = (
        "inst()\nimport litellm\n"
        "R['acompletion'] = attempt(lambda: drive(lambda: litellm.acompletion(model='x', messages=[])))\n"
        "R['responses'] = attempt(lambda: litellm.responses(model='x', input='y'))\n"
        "R['text_completion'] = attempt(lambda: litellm.text_completion(model='x', prompt='y'))\n"
    )
    out = run(tmp_path, body, {"litellm.py": LITELLM})
    for name in ("acompletion", "responses", "text_completion"):
        refused(out["res"][name], "litellm", "litellm." + name)
    no_markers(out, "litellm_")


def test_pg_066_litellm_imported_before_install(tmp_path):
    body = "import litellm\ninst()\nR['r'] = attempt(lambda: litellm.completion(model='x', messages=[]))\n"
    out = run(tmp_path, body, {"litellm.py": LITELLM})
    refused(out["res"]["r"], "litellm")
    no_markers(out, "litellm_")


# ---------- B11 vendor imports ----------
def test_pg_067_utility_utils_import(tmp_path):
    out = run(tmp_path, "inst()\nR['r'] = imp('utility.utils')\n", fake_for("utility.utils"))
    refused(out["res"]["r"], "client")
    no_markers(out, "body_")


def test_pg_068_policy_pipeline_llm_import(tmp_path):
    out = run(tmp_path, "inst()\nR['r'] = imp('policy_pipeline.llm')\n", fake_for("policy_pipeline.llm"))
    refused(out["res"]["r"], "tgr_judge")
    no_markers(out, "body_")


def test_pg_069_other_judge_modules(tmp_path):
    fakes = {}
    for m in JUDGE_MODS:
        fakes.update(fake_for(m))
    body = "inst()\nfor m in V['mods']:\n    R[m] = imp(m)\n"
    out = run(tmp_path, body, fakes, {"mods": JUDGE_MODS})
    for m in JUDGE_MODS:
        refused(out["res"][m], "tgr_judge")
    no_markers(out, "body_")


def test_pg_070_suffix_match(tmp_path):
    out = run(tmp_path, "inst()\nR['r'] = imp('some_pkg.utility.utils')\n", fake_for("some_pkg.utility.utils"))
    assert out["res"]["r"].get("refused") is True, out["res"]["r"]
    no_markers(out, "body_")


def test_pg_071_no_partial_name_match(tmp_path):
    fakes = {**fake_for("myutility.utils"), **fake_for("utility.utils2")}
    body = "inst()\nR['a'] = imp('myutility.utils')\nR['b'] = imp('utility.utils2')\n"
    out = run(tmp_path, body, fakes)
    assert out["res"]["a"] == {"ok": True}, out["res"]["a"]
    assert out["res"]["b"] == {"ok": True}, out["res"]["b"]
    assert "body_myutility_utils" in out["markers"]
    assert "body_utility_utils2" in out["markers"]


def test_pg_072_grpc_pycurl_uvloop(tmp_path):
    fakes = {n + ".py": body_fake(n) for n in ("grpc", "pycurl", "uvloop")}
    body = "inst()\nfor m in ('grpc', 'pycurl', 'uvloop'):\n    R[m] = imp(m)\n"
    out = run(tmp_path, body, fakes)
    for m in ("grpc", "pycurl", "uvloop"):
        assert out["res"][m].get("refused") is True, out["res"][m]
    no_markers(out, "body_")


PUBLIC_FUNCS = (
    "def a():\n    M('called_a')\n"
    "def b():\n    M('called_b')\n"
    "def _helper():\n    return 1\n"
)


def test_pg_073_preimported_utility_functions_replaced(tmp_path):
    body = (
        "import utility.utils as u\n"
        "inst()\n"
        "R['a'] = attempt(lambda: u.a())\nR['b'] = attempt(lambda: u.b())\n"
    )
    out = run(tmp_path, body, {"utility/utils.py": PUBLIC_FUNCS})
    assert out["res"]["a"].get("refused") is True, out["res"]["a"]
    assert out["res"]["b"].get("refused") is True, out["res"]["b"]
    no_markers(out, "called_")


def test_pg_097_preimported_class_is_replaced(tmp_path):
    body = "import utility.utils as u\ninst()\nR['r'] = attempt(lambda: u.Client())\n"
    src = "class Client:\n    def __init__(self):\n        M('called_client')\n"
    out = run(tmp_path, body, {"utility/utils.py": src})
    assert out["res"]["r"].get("refused") is True, out["res"]["r"]
    no_markers(out, "called_")


def test_pg_099_preimported_suffix_match_replaced(tmp_path):
    body = (
        "import some_pkg.utility.utils as u\ninst()\n"
        "R['r'] = attempt(lambda: u.a())\n"
    )
    out = run(tmp_path, body, {"some_pkg/utility/utils.py": PUBLIC_FUNCS})
    assert out["res"]["r"].get("refused") is True, out["res"]["r"]
    no_markers(out, "called_")


# ---------- B12 judge entry points ----------
def test_pg_074_shared_llm(tmp_path):
    src = "def shared_llm(*a, **k):\n    M('called_x')\n"
    body = "import repro_runtime.calls as c\ninst()\nR['r'] = attempt(lambda: c.shared_llm('p'))\n"
    out = run(tmp_path, body, {"repro_runtime/calls.py": src})
    refused(out["res"]["r"], "tgr_judge")
    no_markers(out, "called_")


def test_pg_075_structured_in_calls(tmp_path):
    src = "def structured(*a, **k):\n    M('called_x')\n"
    body = "import repro_runtime.calls as c\ninst()\nR['r'] = attempt(lambda: c.structured('p'))\n"
    out = run(tmp_path, body, {"repro_runtime/calls.py": src})
    refused(out["res"]["r"], "tgr_judge")
    no_markers(out, "called_")


def test_pg_076_structured_in_method_tgr(tmp_path):
    src = "def structured(*a, **k):\n    M('called_x')\n"
    body = "import method_tgr.llm as c\ninst()\nR['r'] = attempt(lambda: c.structured('p'))\n"
    out = run(tmp_path, body, {"method_tgr/llm.py": src})
    refused(out["res"]["r"], "tgr_judge")
    no_markers(out, "called_")


def test_pg_077_public_replaced_private_untested(tmp_path):
    src = "def _helper():\n    return 1\ndef f():\n    M('called_f')\n"
    body = "import policy_pipeline.llm as c\ninst()\nR['r'] = attempt(lambda: c.f())\n"
    out = run(tmp_path, body, {"policy_pipeline/llm.py": src})
    assert out["res"]["r"].get("refused") is True, out["res"]["r"]
    no_markers(out, "called_")


# ---------- B13 tau-bench user simulator ----------
USER = (
    "def completion(*a, **k):\n    M('called_completion')\n"
    "def make_completion(kind):\n    M('called_make')\n"
)


def test_pg_078_user_completion(tmp_path):
    body = "inst()\nimport tau_bench.envs.user as u\nR['r'] = attempt(lambda: u.completion(model='x'))\n"
    out = run(tmp_path, body, {"tau_bench/envs/user.py": USER})
    refused(out["res"]["r"], "user_sim")
    no_markers(out, "called_")


def test_pg_079_make_completion_user(tmp_path):
    body = "inst()\nimport tau_bench.envs.user as u\nR['r'] = attempt(lambda: u.make_completion('user'))\n"
    out = run(tmp_path, body, {"tau_bench/envs/user.py": USER})
    refused(out["res"]["r"], "user_sim")
    no_markers(out, "called_")


def test_pg_080_make_completion_agent(tmp_path):
    body = "inst()\nimport tau_bench.envs.user as u\nR['r'] = attempt(lambda: u.make_completion('agent'))\n"
    out = run(tmp_path, body, {"tau_bench/envs/user.py": USER})
    refused(out["res"]["r"], "user_sim")
    no_markers(out, "called_")


# ---------- B17 refuse, B1/B20 seq, B18 unicode ----------
def test_pg_088_refuse_before_install(tmp_path):
    body = (
        "R['sub'] = issubclass(PaidCallRefused, Exception)\n"
        "try:\n    refuse('m')\nexcept PaidCallRefused as e:\n    R['msg'] = str(e)\n"
    )
    out = run(tmp_path, body)
    assert out["res"]["sub"] is True
    assert out["res"]["msg"] == "m"


def test_pg_089_seqs_survive_later_install(tmp_path):
    body = (
        "g = inst()\n"
        "attempt(lambda: refuse('a'))\n"
        "import socket\n"
        "attempt(lambda: socket.create_connection(('192.0.2.1', 9), timeout=1))\n"
        "inst(forbid_reads=['zq_no_such_fragment_9f3a7c1e'])\n"
        "R['seqs'] = [r.seq for r in g.refused()]\n"
    )
    out = run(tmp_path, body)
    assert out["res"]["seqs"] == [1, 2]


def test_pg_090_unicode_fragment(tmp_path):
    d = tmp_path / "donn\u00e9es" / "\u00e4"
    d.mkdir(parents=True)
    f = d / "x.txt"
    f.write_text("hi", encoding="utf-8")
    body = (
        "g = inst(forbid_reads=[V['frag']])\n"
        "R['r'] = attempt(lambda: open(V['target']).read())\n"
    )
    out = run(tmp_path, body, variables={"frag": "donn\u00e9es/\u00e4", "target": str(f)})
    refused(out["res"]["r"], "forbidden_read")


# ---------- parent-process wiring (fail with AssertionError until conftest switch) ----------
def test_pg_085_fixture_is_v5_gate_and_install_idempotent(paid_gate):
    assert isinstance(paid_gate, pg.Gate), "conftest does not use v5.paid_gate yet"
    assert pg.install() is paid_gate


@pytest.mark.usefixtures("drop_deliberate_refusals")
def test_pg_086_fixture_reset_counter(paid_gate):
    assert isinstance(paid_gate, pg.Gate), "conftest does not use v5.paid_gate yet"
    paid_gate.reset_counter()
    assert paid_gate.count() == 0


@pytest.mark.usefixtures("drop_deliberate_refusals")
def test_pg_087_llmcache_read_counted(paid_gate, tmp_path):
    assert isinstance(paid_gate, pg.Gate), "conftest does not use v5.paid_gate yet"
    paid_gate.reset_counter()
    # the dir is not created: the open event fires first, and a real _llmcache
    # dir would also block pytest's own tmp cleanup.
    try:
        open(tmp_path / "_llmcache" / "x.txt").read()
    except (pg.PaidCallRefused, OSError):
        pass
    assert paid_gate.count() >= 1
    paid_gate.reset_counter()
