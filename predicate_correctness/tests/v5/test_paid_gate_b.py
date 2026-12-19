"""paid_gate slice B (PG-027..054, 093..096): reads, _llmcache, subprocess, refuse, counter API.

Every case runs in a child process (the pytest process already has a gate and
audit hooks cannot be removed). Safety: the child adds its own backstop audit
hook right after install(); it runs after the gate's hook and raises
RuntimeError on any AF_INET/AF_INET6 socket use, name lookup or spawn. A
backstop hit fails the test. Addresses are TEST-NET 192.0.2.1 only.
"""
from __future__ import annotations

import builtins
import json
import subprocess
import sys
import textwrap
from pathlib import Path

PC = str(Path(__file__).resolve().parents[2])  # predicate_correctness

PRE = '''
import sys, os, json, socket, subprocess
PC = {pc!r}
TMP = {tmp!r}
sys.path.insert(0, PC)
MADE_F = []
MADE_D = []
def _dirs(d):
    todo = []
    while not os.path.isdir(d):
        todo.append(d); d = os.path.dirname(d)
    for x in reversed(todo):
        os.mkdir(x); MADE_D.append(x)
def cleanup():
    # unlink/rmdir only what we made (no scandir): pytest must not meet _llmcache dirs
    for f in MADE_F:
        try: os.unlink(f)
        except OSError: pass
    for d in reversed(MADE_D):
        try: os.rmdir(d)
        except OSError: pass
def mk(rel, text="{{}}"):
    p = os.path.join(TMP, rel)
    _dirs(os.path.dirname(p))
    MADE_F.append(p)
    with open(p, "w") as f:
        f.write(text)
    return p
def mkdir(rel):
    _dirs(os.path.join(TMP, rel))
def emit(d):
    sys.stdout.write("\\n" + json.dumps(d) + "\\n")
    sys.stdout.flush()
OUT = {{}}
HITS = []
G = None
pg = None
'''

SETUP_AND_INSTALL = '''
{setup}
try:
    import v5.paid_gate as pg
    if {do_install}:
        G = pg.install({args})
except BaseException as e:
    os.chdir(PC); cleanup()
    emit({{"install_error": [type(e).__name__, str(e)]}})
    os._exit(0)

_SPAWN_OK = {spawn_ok}
_SOCK_EV = {{"socket.connect", "socket.sendto", "socket.sendmsg", "socket.bind"}}
_LOOKUP_EV = {{"socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo"}}
_SPAWN_EV = {{"subprocess.Popen", "os.system", "os.posix_spawn", "os.exec"}}
def _backstop(event, args):
    if event in _LOOKUP_EV:
        HITS.append(event); raise RuntimeError("BACKSTOP:" + event)
    if event in _SOCK_EV:
        try:
            fam = args[0].family
            addr = args[1]
        except Exception:
            return
        if fam in (socket.AF_INET, socket.AF_INET6) and isinstance(addr, tuple):
            HITS.append(event); raise RuntimeError("BACKSTOP:" + event)
    if event in _SPAWN_EV and not _SPAWN_OK:
        HITS.append(event); raise RuntimeError("BACKSTOP:" + event)
sys.addaudithook(_backstop)

def attempt(fn):
    try:
        fn()
        return ["ok", ""]
    except NotImplementedError:
        raise
    except Exception as e:
        return [type(e).__name__, str(e)]
def refusals():
    if G is None:
        return []
    return [[r.seq, r.path, r.detail] for r in G.refused()]
def bad_connect(host="192.0.2.1", port=9):
    s = socket.socket()
    s.settimeout(1)
    try:
        s.connect((host, port))
    finally:
        s.close()
'''

POST = '''
FATAL = None
try:
{body}
except BaseException as e:
    FATAL = [type(e).__name__, str(e)]
os.chdir(PC); cleanup()
emit({{"out": OUT, "hits": HITS, "fatal": FATAL}})
'''


def run_child(tmp_path, body, setup="", args="", do_install=True, spawn_ok=False, env=None):
    tmp = str(tmp_path / "w")
    Path(tmp).mkdir(exist_ok=True)
    code = (
        PRE.format(pc=PC, tmp=tmp)
        + SETUP_AND_INSTALL.format(
            setup=setup, do_install=do_install, args=args, spawn_ok=spawn_ok
        )
        + POST.format(body=textwrap.indent(textwrap.dedent(body), "    "))
    )
    child_env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "LANG": "C.UTF-8"}
    child_env.update(env or {})
    try:
        p = subprocess.run(
            [sys.executable, "-I", "-S", "-c", code],
            cwd=PC, env=child_env, timeout=20, capture_output=True, text=True,
        )
    except subprocess.TimeoutExpired:
        raise AssertionError("child timed out")
    lines = [ln for ln in p.stdout.splitlines() if ln.strip().startswith("{")]
    assert lines, f"no JSON from child; rc={p.returncode} stderr={p.stderr[-800:]}"
    res = json.loads(lines[-1])
    for key in ("install_error", "fatal"):
        err = res.get(key)
        if err:
            if err[0] == "NotImplementedError":
                raise NotImplementedError(err[1])
            raise AssertionError(f"child {key}: {err}")
    assert not res["hits"], f"BACKSTOP hit (gate let it through): {res['hits']}"
    return res["out"]


def paths(out):
    return [r[1] for r in out["refs"]]


# ---------------------------------------------------------------- forbid_reads

def test_pg_027_forbidden_open_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: open(TMP + "/data/facts/x.json").read())
        OUT["refs"] = refusals()
    ''', setup='mk("data/facts/x.json")', args='forbid_reads=["data/facts"]')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["forbidden_read"]


def test_pg_028_refusal_recorded_when_swallowed(tmp_path):
    out = run_child(tmp_path, '''
        try:
            open(TMP + "/data/facts/x.json")
        except Exception:
            pass
        OUT["count"] = G.count()
    ''', setup='mk("data/facts/x.json")', args='forbid_reads=["data/facts"]')
    assert out["count"] >= 1


def test_pg_029_fragment_is_substring_match_only(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: open(TMP + "/data/rule_tables/a.json").read())
        OUT["count"] = G.count()
    ''', setup='mk("data/rule_tables/a.json")', args='forbid_reads=["data/rules"]')
    assert out["a"][0] == "ok"
    assert out["count"] == 0


def test_pg_030_other_path_allowed(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: open(TMP + "/other/ok.txt").read())
        OUT["count"] = G.count()
    ''', setup='mk("other/ok.txt", "hi")', args='forbid_reads=["data/facts"]')
    assert out["a"][0] == "ok"
    assert out["count"] == 0


def test_pg_031_relative_path_resolved(tmp_path):
    out = run_child(tmp_path, '''
        os.chdir(TMP + "/data/facts")
        OUT["a"] = attempt(lambda: open("x.json").read())
        OUT["refs"] = refusals()
    ''', setup='mk("data/facts/x.json")', args='forbid_reads=["data/facts"]')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["forbidden_read"]


def test_pg_093_normalized_paths_refused(tmp_path):
    out = run_child(tmp_path, '''
        ps = [TMP + "/data/./facts/x.json", TMP + "/data//facts/x.json",
              TMP + "/data/zz/../facts/x.json"]
        OUT["a"] = [attempt(lambda p=p: open(p).read())[0] for p in ps]
        OUT["refs"] = refusals()
    ''', setup='mk("data/facts/x.json"); mkdir("data/zz")', args='forbid_reads=["data/facts"]')
    assert out["a"] == ["PaidCallRefused"] * 3
    assert paths(out) == ["forbidden_read"] * 3


def test_pg_094_bytes_path_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: open(os.fsencode(TMP + "/data/facts/x.json")).read())
        OUT["refs"] = refusals()
    ''', setup='mk("data/facts/x.json")', args='forbid_reads=["data/facts"]')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["forbidden_read"]


def test_pg_095_os_open_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: os.close(os.open(TMP + "/data/facts/x.json", os.O_RDONLY)))
        OUT["refs"] = refusals()
    ''', setup='mk("data/facts/x.json")', args='forbid_reads=["data/facts"]')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["forbidden_read"]


def test_pg_096_int_fd_path_does_not_crash(tmp_path):
    out = run_child(tmp_path, '''
        fd = os.open(TMP + "/ok.txt", os.O_RDONLY)
        OUT["a"] = attempt(lambda: open(fd).read())
        OUT["count"] = G.count()
    ''', setup='mk("ok.txt", "hi")', args='forbid_reads=["data/facts"]')
    assert out["a"][0] == "ok"
    assert out["count"] == 0


def test_pg_032_listdir_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: os.listdir(TMP + "/data/facts"))
        OUT["refs"] = refusals()
    ''', setup='mk("data/facts/x.json")', args='forbid_reads=["data/facts"]')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["forbidden_read"]


def test_pg_033_scandir_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: list(os.scandir(TMP + "/data/facts")))
        OUT["refs"] = refusals()
    ''', setup='mk("data/facts/x.json")', args='forbid_reads=["data/facts"]')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["forbidden_read"]


def test_pg_034_no_default_forbid_list(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: open(TMP + "/data/facts/x.json").read())
        OUT["count"] = G.count()
    ''', setup='mk("data/facts/x.json")')
    assert out["a"][0] == "ok"
    assert out["count"] == 0


def test_pg_035_five_standard_fragments(tmp_path):
    out = run_child(tmp_path, '''
        ps = ["data/facts/x.json", "data/rule_tables/x.json", "data/rules/x.json",
              "data/questions/x.json", "data/tool_table.json"]
        OUT["a"] = [attempt(lambda p=p: open(TMP + "/" + p).read())[0] for p in ps]
        OUT["refs"] = refusals()
    ''', setup='''
for _p in ["data/facts/x.json", "data/rule_tables/x.json", "data/rules/x.json",
           "data/questions/x.json", "data/tool_table.json"]:
    mk(_p)
''', args='forbid_reads=["data/facts", "data/rule_tables", "data/rules", "data/questions", "data/tool_table.json"]')
    assert out["a"] == ["PaidCallRefused"] * 5
    assert paths(out) == ["forbidden_read"] * 5


# ---------------------------------------------------------------- _llmcache

def test_pg_036_cache_dir_refused_without_forbid_list(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: open(TMP + "/output/_llmcache/k.json").read())
        OUT["refs"] = refusals()
    ''', setup='mk("output/_llmcache/k.json")')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["forbidden_read"]


def test_pg_037_nested_cache_dir_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: open(TMP + "/x/_llmcache/y/z.json").read())
        OUT["refs"] = refusals()
    ''', setup='mk("x/_llmcache/y/z.json")')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["forbidden_read"]


def test_pg_038_cache_dir_name_must_match_exactly(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = [attempt(lambda p=p: open(TMP + "/" + p).read())[0]
                    for p in ("not_llmcache/a.txt", "my_llmcache_x/a.txt")]
        OUT["count"] = G.count()
    ''', setup='mk("not_llmcache/a.txt"); mk("my_llmcache_x/a.txt")')
    assert out["a"] == ["ok", "ok"]
    assert out["count"] == 0


def test_pg_039_tmp_file_io_allowed(tmp_path):
    out = run_child(tmp_path, '''
        def rw():
            with open(TMP + "/f.txt", "w") as f:
                f.write("abc")
            with open(TMP + "/f.txt") as f:
                OUT["text"] = f.read()
        OUT["a"] = attempt(rw)
        OUT["count"] = G.count()
    ''')
    assert out["a"][0] == "ok"
    assert out["text"] == "abc"
    assert out["count"] == 0


# ---------------------------------------------------------------- subprocess

def test_pg_040_popen_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: subprocess.Popen(["true"]))
        OUT["refs"] = refusals()
    ''')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["subprocess"]


def test_pg_041_os_system_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: os.system("true"))
        OUT["refs"] = refusals()
    ''')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["subprocess"]


def test_pg_042_posix_spawn_refused(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: os.posix_spawn("/bin/true", ["true"], {}))
        OUT["refs"] = refusals()
    ''')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["subprocess"]


def test_pg_043_execv_refused_process_survives(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: os.execv("/bin/true", ["true"]))
        OUT["refs"] = refusals()
    ''')
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["subprocess"]


def test_pg_044_allow_subprocess_flag(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: subprocess.run(["true"], timeout=5))
        OUT["count"] = G.count()
    ''', args="allow_subprocess=True", spawn_ok=True)
    assert out["a"][0] == "ok"
    assert out["count"] == 0


def test_pg_045_allow_subprocess_does_not_free_sockets(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(bad_connect)
        OUT["refs"] = refusals()
    ''', args="allow_subprocess=True", spawn_ok=True)
    assert out["a"][0] == "PaidCallRefused"
    assert paths(out) == ["socket"]


# ---------------------------------------------------------------- refuse()

def test_pg_046_refuse_without_install(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: pg.refuse("boom"))
    ''', do_install=False)
    assert out["a"] == ["PaidCallRefused", "boom"]


def test_pg_047_refuse_records_other(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: pg.refuse("boom"))
        OUT["eq"] = G.refused() == [pg.Refusal(seq=1, path="other", detail="boom")]
    ''')
    assert out["a"] == ["PaidCallRefused", "boom"]
    assert out["eq"] is True


def test_pg_048_seq_and_paths_mixed(tmp_path):
    out = run_child(tmp_path, '''
        attempt(bad_connect)
        attempt(lambda: pg.refuse("x"))
        OUT["refs"] = refusals()
    ''')
    assert [r[0] for r in out["refs"]] == [1, 2]
    assert paths(out) == ["socket", "other"]


def test_pg_049_refused_returns_copy(tmp_path):
    out = run_child(tmp_path, '''
        attempt(bad_connect)
        r = G.refused()
        r.clear()
        OUT["count"] = G.count()
    ''')
    assert out["count"] == 1


def test_pg_050_count_matches_list(tmp_path):
    out = run_child(tmp_path, '''
        for _ in range(3):
            attempt(bad_connect)
        OUT["count"] = G.count()
        OUT["refs"] = refusals()
    ''')
    assert out["count"] == 3 == len(out["refs"])
    assert [r[0] for r in out["refs"]] == [1, 2, 3]


def test_pg_051_reset_keeps_seq_going(tmp_path):
    out = run_child(tmp_path, '''
        attempt(bad_connect); attempt(bad_connect)
        G.reset_counter()
        OUT["after_reset"] = G.count()
        attempt(bad_connect)
        OUT["refs"] = refusals()
    ''')
    assert out["after_reset"] == 0
    assert len(out["refs"]) == 1
    assert out["refs"][0][0] == 3


def test_pg_052_reset_does_not_disarm(tmp_path):
    out = run_child(tmp_path, '''
        G.reset_counter()
        OUT["a"] = attempt(bad_connect)
        OUT["count"] = G.count()
    ''')
    assert out["a"][0] == "PaidCallRefused"
    assert out["count"] == 1


def test_pg_052a_snapshot_restore_keeps_earlier_drops_new(tmp_path):
    out = run_child(tmp_path, '''
        attempt(bad_connect); attempt(bad_connect)
        snap = G.snapshot()
        attempt(bad_connect)
        OUT["mid"] = G.count()
        G.restore(snap)
        OUT["after"] = refusals()
        attempt(bad_connect)
        OUT["seqs"] = [r[0] for r in refusals()]
    ''')
    assert out["mid"] == 3
    assert [r[0] for r in out["after"]] == [1, 2]
    # guards stay on and seq keeps counting: seq 3 was dropped, not reused
    assert out["seqs"] == [1, 2, 4]


def test_pg_052b_restore_after_reset_brings_earlier_back(tmp_path):
    out = run_child(tmp_path, '''
        attempt(bad_connect)
        snap = G.snapshot()
        G.reset_counter()
        attempt(bad_connect)
        G.restore(snap)
        OUT["seqs"] = [r[0] for r in refusals()]
    ''')
    assert out["seqs"] == [1]


def test_pg_052c_snapshot_is_a_copy(tmp_path):
    out = run_child(tmp_path, '''
        attempt(bad_connect)
        snap = G.snapshot()
        attempt(bad_connect)
        OUT["snap_len"] = len(snap)
        G.restore(snap)
        G.restore(snap)
        OUT["count"] = G.count()
    ''')
    assert out["snap_len"] == 1
    assert out["count"] == 1


def test_pg_053_refusal_is_frozen(tmp_path):
    out = run_child(tmp_path, '''
        attempt(bad_connect)
        r = G.refused()[0]
        def mutate():
            r.path = "x"
        OUT["a"] = attempt(mutate)
    ''')
    assert out["a"][0] == "FrozenInstanceError"


def test_pg_054_imds_refusal_detail(tmp_path):
    out = run_child(tmp_path, '''
        OUT["a"] = attempt(lambda: bad_connect("169.254.169.254", 80))
        OUT["refs"] = refusals()
    ''')
    assert out["a"][0] == "PaidCallRefused"
    (seq, path, detail), = out["refs"]
    assert seq == 1 and path == "imds"
    assert "169.254.169.254" in detail and "80" in detail
