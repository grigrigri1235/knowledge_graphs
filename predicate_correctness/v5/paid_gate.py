"""$0 guard: blocks paid or networked paths. Contract: paid_gate.md.

One `install()` per process. It does three things, and none can be undone:
1. One `sys.addaudithook` refuses network use (B3, B4, B22), reads of forbidden
   paths (B18, B21) and process spawns (B22).
2. One `sys.meta_path` finder refuses vendor LLM modules at import (B11) and
   patches paid clients as they load (B6, B8, B9, B13).
3. Modules already imported are patched in place (B6, B11, B12, B13).

Stated limit: C-level network code that is not refused at import is not seen.
Stated limit: the `open` audit event carries no `dir_fd`. A relative open made
through `dir_fd` (`os.open(name, dir_fd=fd)`, `os.listdir(fd)`, `os.fwalk`) is
checked against the cwd, so a read under a forbidden directory reached that way
is not seen (B18).
The gate never reads API key env vars (B5) and never imports vendor code (B14).
"""
from __future__ import annotations

import importlib.abc
import importlib.machinery
import ipaddress
import os
import socket
import sys
import threading
import types
from dataclasses import dataclass
from typing import NoReturn, Sequence

try:  # multiprocessing spawn/forkserver start children through this (fix: B22)
    import _posixsubprocess
except ImportError:  # pragma: no cover - not POSIX
    _posixsubprocess = None


class PaidCallRefused(Exception):
    """Raised by every blocked path; message names the path."""


@dataclass(frozen=True)
class Refusal:
    seq: int
    path: str  # in {"socket","imds","client","litellm","tgr_judge","user_sim","forbidden_read","subprocess","other"}
    detail: str


# ---------------------------------------------------------------- tables

# B11: vendor modules refused at import. Value = refusal path.
_VENDOR_MODULES = {
    "utility.utils": "client",
    "policy_pipeline.llm": "tgr_judge",
    "method_tgr.llm": "tgr_judge",
    "repro_runtime.calls": "tgr_judge",
    "repro_core.llm": "tgr_judge",
    "repro_core.taubench_run": "tgr_judge",
    "exp_core.models": "tgr_judge",
}
# B13: names in vendor modules that start the user simulator.
_USER_SIM_NAMES = frozenset({"make_completion"})
# B11 [A1-X33]: networked C-level packages refused at import.
_REFUSED_PACKAGES = ("grpc", "pycurl", "uvloop")

_OPENAI_CLASSES = ("OpenAI", "AsyncOpenAI", "AzureOpenAI", "AsyncAzureOpenAI", "Client", "AsyncClient")
_ANTHROPIC_CLASSES = (
    "Anthropic", "AsyncAnthropic", "AnthropicBedrock", "AsyncAnthropicBedrock",
    "AnthropicVertex", "AsyncAnthropicVertex", "Client", "AsyncClient",
)
_BASE_CLIENT_CLASSES = ("SyncAPIClient", "AsyncAPIClient", "BaseClient")
_LITELLM_FUNCS = (
    "completion", "acompletion", "responses", "aresponses", "text_completion",
    "atext_completion", "embedding", "aembedding", "batch_completion",
    "completion_with_retries", "acompletion_with_retries",
)
_LITELLM_REQUIRED = ("completion", "acompletion", "responses", "text_completion")  # B9
_CREDENTIAL_METHODS = ("__init__", "get_token", "get_token_info")

_SOCKET_ADDR_EVENTS = frozenset({"socket.connect", "socket.sendto", "socket.sendmsg", "socket.bind"})
_SOCKET_LOOKUP_EVENTS = frozenset({
    "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo",
})
_SPAWN_EVENTS = frozenset({"subprocess.Popen", "os.system", "os.posix_spawn", "os.exec", "os.spawn"})
_DIR_EVENTS = frozenset({"os.listdir", "os.scandir"})

# Tools refused even with allow_subprocess=True: they reach the network or Azure.
_NET_TOOLS = frozenset({
    "curl", "wget", "nc", "ncat", "netcat", "socat", "telnet", "ssh", "scp", "sftp",
    "rsync", "az", "aria2c", "ftp", "lynx", "links",
})

_LLMCACHE_DIR = "_llmcache"  # B21: always refused, no caller fragment needed.

# Shells whose `-c` script is scanned for network tools (allow_subprocess=True).
_SHELLS = frozenset({"sh", "bash", "dash", "zsh", "ksh", "ash", "mksh", "busybox"})
# Words that run the next word as the command (`env curl`, `nohup ssh`).
_EXEC_WRAPPERS = frozenset({
    "env", "exec", "command", "nohup", "time", "sudo", "nice", "timeout", "xargs", "stdbuf", "setsid",
})
_SELFTEST_EVENT = "v5.paid_gate.selftest"


# ---------------------------------------------------------------- gate


class Gate:
    """One per process. Holds the refusal list. Guards stay on for the process life."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._refusals: list[Refusal] = []
        self._seq = 0
        self._forbid_reads: list[str] = []
        self._allow_subprocess = False

    def refused(self) -> list[Refusal]:
        """Every refusal so far, in order (counter)."""
        with self._lock:
            return list(self._refusals)

    def count(self) -> int:
        """len(refused())."""
        with self._lock:
            return len(self._refusals)

    def reset_counter(self) -> None:
        """Clears the list only; guards stay on. `seq` keeps counting."""
        with self._lock:
            self._refusals.clear()

    # internal ---------------------------------------------------------------
    def _record(self, path: str, detail: str) -> None:
        with self._lock:
            self._seq += 1
            self._refusals.append(Refusal(self._seq, path, detail))

    def _add_fragments(self, frags: Sequence[str]) -> None:
        if isinstance(frags, (str, bytes)):
            frags = [frags]
        with self._lock:
            for frag in frags:
                if isinstance(frag, bytes):
                    frag = frag.decode("utf-8", "replace")
                frag = str(frag)
                if frag and frag not in self._forbid_reads:
                    self._forbid_reads.append(frag)

    def _fragments(self) -> list[str]:
        with self._lock:
            return list(self._forbid_reads)


_GATE: Gate | None = None
_INSTALL_LOCK = threading.RLock()
_FINDER: "_GuardFinder | None" = None
_TLS = threading.local()  # re-entry flag for the audit hook
_SELFTEST_SEEN = False  # set by _audit when install() fires its private event (B2)


def _refuse(path: str, detail: str, message: str | None = None) -> NoReturn:
    """Record (if installed), then raise. Record first so a caught raise still counts."""
    gate = _GATE
    if gate is not None:
        gate._record(path, detail)
    raise PaidCallRefused(message if message is not None else f"$0 gate refused [{path}] {detail}")


def refuse(what: str) -> NoReturn:
    """Record a refusal and raise PaidCallRefused(what). B17."""
    _refuse("other", what, what)


# ---------------------------------------------------------------- helpers


def _text(x) -> str:
    if x is None:
        return ""
    if isinstance(x, (bytes, bytearray)):
        return bytes(x).decode("utf-8", "replace")
    if isinstance(x, str):
        return x
    return repr(x)


def _is_imds(host) -> bool:
    h = _text(host).strip().lower().strip("[]").split("%", 1)[0].rstrip(".")
    if h.startswith("169.254."):
        return True
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        ip = None
    if ip is not None:
        mapped = getattr(ip, "ipv4_mapped", None)
        if mapped is not None:
            ip = mapped
        return isinstance(ip, ipaddress.IPv4Address) and str(ip).startswith("169.254.")
    try:  # short or numeric IPv4 forms, e.g. "2852039166"
        packed = socket.inet_aton(h)
    except (OSError, ValueError, UnicodeError):
        return False
    return packed[0] == 169 and packed[1] == 254


def _net_refuse(event: str, host, port=None) -> NoReturn:
    path = "imds" if _is_imds(host) else "socket"
    h = _text(host)
    detail = f"{h}:{port}" if port is not None else h
    _refuse(path, detail, f"$0 gate refused [{path}] {event} {detail}")


def _make_refuser(path: str, label: str, message: str | None = None):
    def refused(*_a, **_k):
        _refuse(path, label, message)

    refused.__name__ = label.rsplit(".", 1)[-1]
    refused.__qualname__ = refused.__name__
    refused._v5_paid_gate = True
    return refused


def _patch_class(cls, path: str, label: str, methods: Sequence[str] = ("__init__",)) -> None:
    if not isinstance(cls, type):
        return
    for meth in methods:
        if meth != "__init__" and not hasattr(cls, meth):
            continue
        name = label if meth == "__init__" else f"{label}.{meth}"
        try:
            setattr(cls, meth, _make_refuser(path, name))
        except (TypeError, AttributeError):
            pass


def _vendor_key(name: str) -> str | None:
    """B11: listed name if `name` equals it or ends with `.<listed>`."""
    for listed in _VENDOR_MODULES:
        if name == listed or name.endswith("." + listed):
            return listed
    return None


def _refused_package(name: str) -> str | None:
    for pkg in _REFUSED_PACKAGES:
        if name == pkg or name.startswith(pkg + "."):
            return pkg
    return None


def _wants_patch(name: str) -> bool:
    return (
        name in ("openai", "anthropic", "litellm", "litellm.main",
                 "openai._base_client", "anthropic._base_client", "tau_bench.envs.user")
        or name == "azure.identity"
        or name.startswith("azure.identity.")
    )


# ---------------------------------------------------------------- patchers


# id(original) -> (original, refuser). Holds the originals, so ids stay valid.
_REPLACED: dict[int, tuple[object, object]] = {}


def _note(orig, refuser) -> None:
    """Remember a replaced callable so `_sweep` rebinds other references to it (B12)."""
    if orig is None or getattr(orig, "_v5_paid_gate", False):
        return
    _REPLACED.setdefault(id(orig), (orig, refuser))


def _owned(val, name: str, prefix: str) -> bool:
    try:
        owner = getattr(val, "__module__", None)
    except Exception:
        return False
    return isinstance(owner, str) and (
        owner == name or owner == prefix or owner.startswith(prefix + ".")
    )


def _patch_public(mod: types.ModuleType, path: str, name: str, prefix: str,
                  sim_names: frozenset = frozenset()) -> None:
    """Replace every public callable of `mod` with a refuser.

    Callables defined in the module itself (or under `prefix`) are also noted for
    `_sweep`, and classes get a refusing `__init__`, so a reference held by
    another module is refused too (B12 "any route").
    """
    for attr, val in list(vars(mod).items()):
        if attr.startswith("_") or isinstance(val, types.ModuleType) or not callable(val):
            continue
        if getattr(val, "_v5_paid_gate", False):
            continue
        p = "user_sim" if attr in sim_names else path
        ref = _make_refuser(p, f"{name}.{attr}")
        try:
            setattr(mod, attr, ref)
        except (TypeError, AttributeError):
            pass
        if _owned(val, name, prefix):
            _note(val, ref)
            if isinstance(val, type):
                _patch_class(val, p, f"{name}.{attr}")


def _patch_vendor(mod: types.ModuleType, listed: str) -> None:
    """B11/B12/B13: replace every public callable of an already-imported vendor module."""
    name = getattr(mod, "__name__", listed) or listed
    _patch_public(mod, _VENDOR_MODULES[listed], name, name, _USER_SIM_NAMES)


def _sweep() -> None:
    """Rebind, in every other loaded module, names that still point at a replaced original.

    Covers `from repro_runtime.calls import shared_llm`, `from litellm import completion`
    and the like done before `install()` (B9, B12, B13). Modules the gate patches itself
    are skipped: their own patch set the right refuser.
    """
    if not _REPLACED:
        return
    me = sys.modules.get(__name__)
    for name, mod in list(sys.modules.items()):
        if not isinstance(mod, types.ModuleType) or mod is me:
            continue
        if _wants_patch(name) or _vendor_key(name) is not None or _refused_package(name) is not None:
            continue
        try:
            items = list(vars(mod).items())
        except Exception:
            continue
        for attr, val in items:
            hit = _REPLACED.get(id(val))
            if hit is not None and hit[0] is val:
                try:
                    setattr(mod, attr, hit[1])
                except Exception:
                    pass


def _patch_module(mod: types.ModuleType) -> None:
    name = getattr(mod, "__name__", "") or ""
    ns = vars(mod)
    if name == "openai":
        for c in _OPENAI_CLASSES:
            _patch_class(ns.get(c), "client", f"openai.{c}")
    elif name == "anthropic":
        for c in _ANTHROPIC_CLASSES:
            _patch_class(ns.get(c), "client", f"anthropic.{c}")
    elif name in ("openai._base_client", "anthropic._base_client"):
        for c in _BASE_CLIENT_CLASSES:
            _patch_class(ns.get(c), "client", f"{name}.{c}")
    elif name in ("litellm", "litellm.main"):
        for f in _LITELLM_FUNCS:
            if f in ns or (name == "litellm" and f in _LITELLM_REQUIRED):
                label = f"litellm.{f}"
                ref = _make_refuser("litellm", label, label)
                orig = ns.get(f)
                setattr(mod, f, ref)
                if callable(orig):
                    _note(orig, ref)
    elif name == "azure.identity" or name.startswith("azure.identity."):
        for k, v in list(ns.items()):
            if isinstance(v, type) and k.endswith("Credential"):
                _patch_class(v, "client", f"{name}.{k}", _CREDENTIAL_METHODS)
        if "get_bearer_token_provider" in ns:
            orig = ns.get("get_bearer_token_provider")
            ref = _make_refuser("client", f"{name}.get_bearer_token_provider")
            mod.get_bearer_token_provider = ref
            _note(orig, ref)
    elif name == "tau_bench.envs.user":
        for f in ("completion", "make_completion"):
            if f == "completion" or f in ns:
                orig = ns.get(f)
                ref = _make_refuser("user_sim", f"tau_bench.envs.user.{f}")
                setattr(mod, f, ref)
                if callable(orig):
                    _note(orig, ref)
    else:
        listed = _vendor_key(name)
        if listed is not None:
            _patch_vendor(mod, listed)
            return
        pkg = _refused_package(name)
        if pkg is not None:  # B11 [A1-X33]: loaded before install -> refuse its callables
            _patch_public(mod, "other", name, pkg)


class _PatchingLoader(importlib.abc.Loader):
    """Wrap the real loader. Run the module, then patch its paid entry points."""

    _v5_paid_gate = True

    def __init__(self, inner) -> None:
        self._inner = inner

    def create_module(self, spec):
        create = getattr(self._inner, "create_module", None)
        return create(spec) if create is not None else None

    def exec_module(self, module) -> None:
        self._inner.exec_module(module)
        _patch_module(module)
        _sweep()

    def __getattr__(self, attr):
        return getattr(self._inner, attr)


class _GuardFinder(importlib.abc.MetaPathFinder):
    _v5_paid_gate = True

    def find_spec(self, fullname, path=None, target=None):
        listed = _vendor_key(fullname)
        if listed is not None:
            _refuse(_VENDOR_MODULES[listed], f"import {fullname}")
        if _refused_package(fullname) is not None:
            _refuse("other", f"import {fullname}")
        if not _wants_patch(fullname):
            return None
        spec = None
        for finder in list(sys.meta_path):
            if finder is self or getattr(finder, "_v5_paid_gate", False):
                continue
            find = getattr(finder, "find_spec", None)
            if find is None:
                continue
            spec = find(fullname, path, target)
            if spec is not None:
                break
        if spec is None:
            return None  # B7: package not installed -> no-op
        loader = spec.loader
        if loader is not None and not isinstance(loader, importlib.machinery.NamespaceLoader) \
                and not getattr(loader, "_v5_paid_gate", False):
            spec.loader = _PatchingLoader(loader)
        return spec


def _ensure_finder_first() -> None:
    finder = _FINDER
    if finder is None:
        return
    mp = sys.meta_path
    if mp and mp[0] is finder:
        return
    try:
        mp.remove(finder)
    except ValueError:
        pass
    mp.insert(0, finder)


# ---------------------------------------------------------------- audit hook


def _check_socket(event: str, args) -> None:
    if event in _SOCKET_ADDR_EVENTS:
        sock = args[0] if args else None
        addr = args[1] if len(args) > 1 else None
        if not isinstance(addr, tuple):  # AF_UNIX path, abstract name, or None (B22)
            return
        fam = getattr(sock, "family", None)
        if fam is not None and fam not in (socket.AF_INET, socket.AF_INET6):
            return
        host = addr[0] if addr else None
        port = addr[1] if len(addr) > 1 else None
        _net_refuse(event, host, port)
    elif event == "socket.getaddrinfo":
        _net_refuse(event, args[0] if args else None, args[1] if len(args) > 1 else None)
    elif event in ("socket.gethostbyname", "socket.gethostbyaddr"):
        _net_refuse(event, args[0] if args else None)
    elif event == "socket.getnameinfo":
        sa = args[0] if args else None
        if isinstance(sa, tuple) and sa:
            _net_refuse(event, sa[0], sa[1] if len(sa) > 1 else None)
        else:
            _net_refuse(event, sa)


def _as_path(p) -> str | None:
    if p is None or isinstance(p, (int, bool)):
        return None
    if isinstance(p, (bytes, bytearray)):
        return bytes(p).decode("utf-8", "replace")
    if isinstance(p, str):
        return p
    try:
        p = os.fspath(p)
    except TypeError:
        return None
    return p.decode("utf-8", "replace") if isinstance(p, bytes) else p


def _vendor_source(hay: str) -> str | None:
    """B11: listed module whose source or bytecode file `hay` is (no module body runs).

    Import reads source through `io.open_code`, which fires `open` before the body
    runs. So this also catches `importlib.import_module` with the guard finder not
    first, and loads by file path.
    """
    if not (hay.endswith(".py") or hay.endswith(".pyc")):
        return None
    for listed in _VENDOR_MODULES:
        parts = listed.split(".")
        mod_path = "/".join(parts)
        parent, last = "/".join(parts[:-1]), parts[-1]
        if hay.endswith("/" + mod_path + ".py") or hay.endswith("/" + mod_path + "/__init__.py"):
            return listed
        if hay.endswith(".pyc"):
            head, _, fname = hay.rpartition("/")
            if head.endswith("/" + parent + "/__pycache__") and fname.startswith(last + "."):
                return listed
            if head.endswith("/" + mod_path + "/__pycache__") and fname.startswith("__init__."):
                return listed
    return None


def _check_read(event: str, p, flags=None) -> None:
    """B18, B21: refuse a path that holds a forbidden fragment or lies in `_llmcache`.

    On `open`, also refuse the source or bytecode of a B11 vendor module.
    """
    if p is None and event in _DIR_EVENTS:
        p = "."
    s = _as_path(p)
    if s is None:
        return
    if event == "open" and not os.path.isabs(s) and isinstance(flags, int) \
            and not flags & os.O_CREAT and not os.path.lexists(s):
        # Likely a `dir_fd`-relative open (e.g. shutil.rmtree): the event has no
        # dir_fd, so the cwd path is the wrong one. A cwd read of a missing path
        # fails anyway. See the module docstring limit.
        return
    forms = {os.path.normpath(os.path.abspath(s))}
    try:
        forms.add(os.path.realpath(s))
    except (OSError, ValueError):
        pass
    gate = _GATE
    frags = gate._fragments() if gate is not None else []
    for form in forms:
        hay = form.replace(os.sep, "/")
        if event == "open" and not (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR)):
            listed = _vendor_source(hay)  # reads only: writing a source runs nothing
            if listed is not None:
                _refuse(_VENDOR_MODULES[listed], f"open {s}")
        if _LLMCACHE_DIR in hay.split("/"):
            _refuse("forbidden_read", f"{event} {s}")
        for frag in frags:
            if frag in hay:
                _refuse("forbidden_read", f"{event} {s}")


def _spawn_exe_and_text(event: str, args) -> tuple[str, str]:
    if event in ("subprocess.Popen", "os.exec", "os.posix_spawn"):
        exe, argv = args[0], args[1]
    elif event == "os.spawn":
        exe, argv = args[1], (args[2] if len(args) > 2 else None)
    else:  # os.system
        exe, argv = None, args[0]
    if isinstance(argv, (list, tuple)):
        parts = [_text(a) for a in argv]
    else:
        parts = [_text(argv)] if argv is not None else []
    text = " ".join(parts)
    if exe is None:
        exe = text.split()[0] if text.split() else ""
    if isinstance(exe, (bytes, os.PathLike)):
        exe = os.fsdecode(exe)
    return _text(exe), text


def _spawn_argv(event: str, args) -> tuple[list[str], str | None]:
    """(argv words, shell script or None). os.system runs its string through a shell."""
    if event == "os.system":
        return [], _text(args[0])
    argv = args[2] if event == "os.spawn" else args[1]
    if isinstance(argv, (list, tuple)):
        words = [_text(os.fsdecode(a) if isinstance(a, os.PathLike) else a) for a in argv]
    elif argv is None:
        words = []
    else:
        words = [_text(argv)]
    return words, None


def _command_words(words: list[str]) -> list[str]:
    """Basenames that run as a command: the first word, plus the word after
    wrappers like `env`/`nohup` (assignments `X=y` and options skipped)."""
    out: list[str] = []
    for w in words:
        if not w:
            continue
        if "=" in w and not w.startswith("/") and not out:
            continue  # leading VAR=value
        if out and (w.startswith("-") or "=" in w):
            continue  # option or assignment after a wrapper
        base = os.path.basename(w)
        out.append(base)
        if base not in _EXEC_WRAPPERS:
            break
    return out


def _script_segments(script: str) -> list[list[str]]:
    for sep in (";", "|", "&", "\n", "(", ")", "`", "$(", "{", "}"):
        script = script.replace(sep, "\n")
    segs = []
    for line in script.split("\n"):
        words = [w.strip("'\"") for w in line.split()]
        if words:
            segs.append(words)
    return segs


def _check_spawn(event: str, args) -> None:
    try:
        exe, text = _spawn_exe_and_text(event, args)
    except Exception:  # unknown arg shape: refuse, never pass
        exe, text = "?", "?"
    gate = _GATE
    if gate is None or not gate._allow_subprocess:
        _refuse("subprocess", f"{event} {exe}".strip())
    # Allowed: still refuse tools that reach the network, directly or through a shell.
    # Only command words are matched, never other args (a `python -c` source, paths).
    try:
        words, script = _spawn_argv(event, args)
    except Exception:
        _refuse("subprocess", f"{event} {exe}".strip())
    cmds = [os.path.basename(exe)] if exe else []
    cmds += _command_words(words)
    if script is None and words and any(c in _SHELLS for c in cmds):
        # shell with -c: the script is the first non-option word after an option holding "c"
        rest = words[1:]
        for i, w in enumerate(rest):
            if w.startswith("-") and not w.startswith("--") and "c" in w[1:]:
                tail = [x for x in rest[i + 1:] if not x.startswith("-")]
                script = tail[0] if tail else ""
                break
    if script is not None:
        for seg in _script_segments(script):
            cmds += _command_words(seg)
    for base in cmds:
        if base in _NET_TOOLS:
            _refuse("subprocess", f"{event} runs {base}")


def _audit(event: str, args) -> None:
    global _SELFTEST_SEEN
    if event == _SELFTEST_EVENT:
        _SELFTEST_SEEN = True
        return
    if _GATE is None or getattr(_TLS, "busy", False):
        return
    _TLS.busy = True
    try:
        if event.startswith("socket."):
            if event in _SOCKET_ADDR_EVENTS or event in _SOCKET_LOOKUP_EVENTS:
                _check_socket(event, args)
        elif event == "open":
            # Imports read source through io.open_code, which fires "open".
            # importlib.import_module fires no "import" event, so re-check here.
            _ensure_finder_first()
            _check_read(event, args[0] if args else None, args[2] if len(args) > 2 else None)
        elif event in _DIR_EVENTS:
            _check_read(event, args[0] if args else None)
        elif event == "import":
            _ensure_finder_first()
            name = _text(args[0]) if args else ""
            listed = _vendor_key(name)
            if listed is not None:
                _refuse(_VENDOR_MODULES[listed], f"import {name}")
            if _refused_package(name) is not None:
                _refuse("other", f"import {name}")
        elif event in _SPAWN_EVENTS:
            _check_spawn(event, args)
    finally:
        _TLS.busy = False


# ---------------------------------------------------------------- fork_exec wall


def _wrap_fork_exec() -> None:
    """B22: multiprocessing `spawn`/`forkserver` call `_posixsubprocess.fork_exec`
    directly, which fires no audit event. Replace the module attribute (read at
    call time by `multiprocessing.util.spawnv_passfds`) with a refusing wrapper.
    `subprocess` keeps its own bound reference and is gated by its audit event.
    """
    mod = _posixsubprocess
    if mod is None:
        return
    real = getattr(mod, "fork_exec", None)
    if real is None or getattr(real, "_v5_paid_gate", False):
        return

    def fork_exec(*args, **kwargs):
        gate = _GATE
        if gate is None or not gate._allow_subprocess:
            exe = "?"
            try:
                exe = _text(os.fsdecode(args[1][0]))
            except Exception:
                pass
            _refuse("subprocess", f"fork_exec {exe}")
        return real(*args, **kwargs)

    fork_exec._v5_paid_gate = True
    mod.fork_exec = fork_exec


def _undo_install(finder) -> None:
    global _GATE, _FINDER
    _GATE = None
    _FINDER = None
    try:
        sys.meta_path.remove(finder)
    except ValueError:
        pass


# ---------------------------------------------------------------- install


def install(*, forbid_reads: Sequence[str] = (), allow_subprocess: bool = False) -> Gate:
    """Idempotent per process; returns the one Gate.

    A later call merges `forbid_reads` into the first and installs nothing else.
    `allow_subprocess` is fixed by the first call.
    """
    global _GATE, _FINDER
    with _INSTALL_LOCK:
        if _GATE is not None:
            _GATE._add_fragments(forbid_reads)
            return _GATE

        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # B10

        gate = Gate()
        gate._add_fragments(forbid_reads)
        gate._allow_subprocess = bool(allow_subprocess)

        finder = _GuardFinder()
        _FINDER = finder
        sys.meta_path.insert(0, finder)

        # Patch modules imported before the gate (B6, B11, B12, B13). No new imports (B14).
        for name, mod in list(sys.modules.items()):
            if mod is None or not isinstance(mod, types.ModuleType):
                continue
            if _wants_patch(name) or _vendor_key(name) is not None \
                    or _refused_package(name) is not None:
                try:
                    _patch_module(mod)
                except Exception:
                    pass
        try:
            _sweep()
        except Exception:
            pass

        # B2: the hook cannot be removed and lives for the process. CPython drops a new
        # hook silently when an older hook raises RuntimeError on `sys.addaudithook`.
        # So fire a private event and check the hook saw it; else no Gate is returned.
        global _SELFTEST_SEEN
        _SELFTEST_SEEN = False
        _GATE = gate
        try:
            sys.addaudithook(_audit)
            sys.audit(_SELFTEST_EVENT)
        except BaseException:
            _undo_install(finder)
            raise
        if not _SELFTEST_SEEN:
            _undo_install(finder)
            raise PaidCallRefused("$0 gate: audit hook not live (sys.addaudithook was blocked)")
        _wrap_fork_exec()
        return gate
