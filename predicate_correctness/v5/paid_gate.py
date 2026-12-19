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
is not seen (B18). A bare-name `os.open` of a name missing in the cwd is skipped
for that reason; every other relative read is checked, missing or not.
Stated limit: a function with a closure (most decorated functions) held by
another reference keeps its body; its module name is still replaced (B12).
Stated limit: `linecache` may read a vendor source file (tracebacks); that runs
no module body. Every other read of a vendor source or bytecode file is refused.
The gate never reads API key env vars (B5) and never imports vendor code (B14).
"""
from __future__ import annotations

import importlib.abc
import importlib.machinery
import ipaddress
import os
import shlex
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
_SHELLS = frozenset({"sh", "bash", "dash", "zsh", "ksh", "ash", "mksh"})
# Words that run a later word as the command (`env curl`, `timeout 5 curl`,
# `busybox wget`). After one, every later word is matched (option values vary).
_EXEC_WRAPPERS = frozenset({
    "env", "exec", "command", "nohup", "time", "sudo", "nice", "timeout", "xargs", "stdbuf", "setsid",
    "busybox", "doas", "ionice", "chrt", "taskset", "unbuffer", "flock", "watch", "strace", "ltrace",
})
# Shell words that start a segment but are not the command (`then curl x`).
_LEAD_WORDS = frozenset({
    "if", "then", "elif", "else", "do", "while", "until", "!", "{", "}", "fi", "done", "esac",
})
_SHELL_PUNCT = "();<>|&`\n"
_MAX_SCRIPT_DEPTH = 8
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

    def snapshot(self) -> tuple[Refusal, ...]:
        """Opaque copy of the list, only for `restore()`."""
        with self._lock:
            return tuple(self._refusals)

    def restore(self, snap: tuple[Refusal, ...]) -> None:
        """Puts the list back to `snap`: refusals recorded after it are dropped,
        earlier ones are kept (also after a `reset_counter()`). Guards stay on.
        `seq` keeps counting."""
        with self._lock:
            self._refusals[:] = snap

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
                if not frag:
                    continue
                # Store in normal form: `./a`, `a//b`, `a/` all match like `a/b` (B18).
                frag = os.path.normpath(frag).replace(os.sep, "/")
                if frag and frag != "." and frag not in self._forbid_reads:
                    self._forbid_reads.append(frag)

    def _fragments(self) -> list[str]:
        with self._lock:
            return list(self._forbid_reads)


_GATE: Gate | None = None
_INSTALL_LOCK = threading.RLock()
_FINDER: "_GuardFinder | None" = None
_TLS = threading.local()  # audit hook nesting depth per thread
_MAX_HOOK_DEPTH = 8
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


def _trap_template(*_v5_args, _v5_paid_gate_refuser=None, **_v5_kwargs):
    # Runs as the body of a trapped function. It reads no global: the refuser
    # comes in through the function's own keyword default (B12 "any route").
    _v5_paid_gate_refuser()


_TRAP_CODE = _trap_template.__code__


def _trap_function(fn, ref) -> bool:
    """Swap the body of a plain Python function for a call to `ref`.

    Every reference to `fn` (a dict value, a `functools.partial`, a default
    argument, a bound method made before `install()`) then refuses too.
    Only a function with no closure can take the trap body. Returns success.
    """
    if not isinstance(fn, types.FunctionType) or getattr(fn, "_v5_paid_gate", False):
        return False
    if fn.__closure__:
        return False
    try:
        code = fn.__code__
        fn.__code__ = _TRAP_CODE.replace(co_name=code.co_name, co_qualname=code.co_qualname)
        fn.__kwdefaults__ = {"_v5_paid_gate_refuser": ref}
        fn._v5_paid_gate = True
    except (TypeError, AttributeError, ValueError):
        return False
    return True


_ALWAYS_METHODS = ("__init__", "__call__")


def _patch_owned_class(cls, path: str, label: str) -> bool:
    """B11/B12: refuse construction and every public method of an owned class.

    Inherited public methods are shadowed too, so an object built before
    `install()` refuses on any public method. Returns False when the class
    takes no attribute (an extension type): such a class cannot be gated.
    """
    try:
        names = [n for n in dir(cls) if not n.startswith("_") or n in _ALWAYS_METHODS]
    except Exception:
        return False
    owner = getattr(cls, "__module__", "") or ""
    ok = True
    for meth in names:
        raw = None
        for klass in getattr(cls, "__mro__", (cls,)):
            if meth in vars(klass):
                raw = vars(klass)[meth]
                break
        if isinstance(raw, (type, property)):
            continue  # nested class or data: not a method
        inner = raw.__func__ if isinstance(raw, (staticmethod, classmethod)) else raw
        if meth != "__init__" and not callable(inner):
            continue
        name = label if meth == "__init__" else f"{label}.{meth}"
        ref = _make_refuser(path, name)
        if isinstance(inner, types.FunctionType) and getattr(inner, "__module__", None) == owner:
            _trap_function(inner, ref)
        try:
            setattr(cls, meth, ref)
        except (TypeError, AttributeError):
            ok = False
    return ok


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


def _owned(val, name: str, prefix: str, alias: str | None = None) -> bool:
    try:
        owner = getattr(val, "__module__", None)
    except Exception:
        return False
    return isinstance(owner, str) and (
        owner == name or owner == prefix or owner.startswith(prefix + ".")
        or (alias is not None and owner == alias)
    )


# Owned classes of a refused module that could not be patched (extension types).
_UNPATCHABLE: list[str] = []


def _patch_public(mod: types.ModuleType, path: str, name: str, prefix: str,
                  sim_names: frozenset = frozenset()) -> None:
    """Refuse every public callable of `mod`.

    A callable defined in the module itself (or under `prefix`) is refused by
    every route (B12): a plain function gets the trap body, and an owned class
    gets a refusing `__init__` and refusing public methods. Such a class stays
    bound in the module, so `except`/`isinstance` on it still work. Every other
    public callable is replaced in the module by a refuser.
    """
    alias = getattr(mod, "__name__", None)
    for attr, val in list(vars(mod).items()):
        if attr.startswith("_") or isinstance(val, types.ModuleType) or not callable(val):
            continue
        if getattr(val, "_v5_paid_gate", False):
            continue
        p = "user_sim" if attr in sim_names else path
        label = f"{name}.{attr}"
        ref = _make_refuser(p, label)
        owned = _owned(val, name, prefix, alias)
        if owned:
            _note(val, ref)
        if owned and isinstance(val, type):
            if _patch_owned_class(val, p, label):
                continue  # keep the class bound (it refuses on use)
            _UNPATCHABLE.append(label)
        elif owned:
            _trap_function(val, ref)
        try:
            setattr(mod, attr, ref)
        except (TypeError, AttributeError):
            pass


def _patch_vendor(mod: types.ModuleType, listed: str, key: str | None = None) -> None:
    """B11/B12/B13: refuse every public callable of an already-imported vendor module."""
    name = key or getattr(mod, "__name__", listed) or listed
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


def _patch_module(mod: types.ModuleType, key: str | None = None) -> None:
    """Patch one module. `key` is its `sys.modules` key (install loop); the
    loader passes none and the module `__name__` is used (F6-2)."""
    name = key or getattr(mod, "__name__", "") or ""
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
            _patch_vendor(mod, listed, name)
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
            # `<pkg>/__pycache__/<mod>.<tag>.pyc`, a sourceless `<pkg>/<mod>.pyc`, and
            # the `PYTHONPYCACHEPREFIX` form `<prefix>/.../<pkg>/<mod>.<tag>.pyc` (F5-3).
            head, _, fname = hay.rpartition("/")
            if head.endswith("/__pycache__"):
                head = head[: -len("/__pycache__")]
            if head.endswith("/" + parent) and fname.startswith(last + "."):
                return listed
            if head.endswith("/" + mod_path) and fname.startswith("__init__."):
                return listed
    return None


def _linecache_on_stack() -> bool:
    """True when the read comes from `linecache` (traceback, inspect source display).

    Showing source lines runs no module body, so such a read of a vendor source is
    not refused (F5-2). Otherwise a traceback through a vendor frame raises again.
    """
    try:
        f = sys._getframe(1)
    except Exception:
        return False
    n = 0
    while f is not None and n < 64:
        if f.f_globals.get("__name__") == "linecache":
            return True
        f = f.f_back
        n += 1
    return False


_NO_MODE = object()


def _check_read(event: str, p, flags=None, mode=_NO_MODE) -> None:
    """B18, B21: refuse a path that holds a forbidden fragment or lies in `_llmcache`.

    On `open`, also refuse the source or bytecode of a B11 vendor module.
    """
    if p is None and event in _DIR_EVENTS:
        p = "."
    s = _as_path(p)
    if s is None:
        return
    if event == "open" and mode is None and "/" not in s and isinstance(flags, int) \
            and not flags & os.O_CREAT and not os.path.lexists(s):
        # Only the shape a `dir_fd` walk makes (e.g. shutil.rmtree): `os.open` (mode
        # None; builtin open() cannot take dir_fd) of one bare name that is missing in
        # the cwd. The event has no dir_fd, so the cwd path is the wrong one. Every
        # other relative read is checked, missing or not (F5-1, F8.5).
        return
    forms = {os.path.normpath(os.path.abspath(s))}
    try:
        forms.add(os.path.realpath(s))
    except (OSError, ValueError):
        pass
    gate = _GATE
    frags = gate._fragments() if gate is not None else []
    write_only = isinstance(flags, int) and (flags & os.O_ACCMODE) == os.O_WRONLY
    for form in forms:
        hay = form.replace(os.sep, "/")
        if event == "open" and not write_only:  # writing a source runs nothing; O_RDWR reads
            listed = _vendor_source(hay)
            if listed is not None and not _linecache_on_stack():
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


def _is_assign(w: str) -> bool:
    head, eq, _ = w.partition("=")
    return bool(eq) and bool(head) and head.replace("_", "a").isalnum() and not head[0].isdigit()


def _command_words(words: list[str], depth: int = 0) -> list[str]:
    """Basenames that may run as a command in one simple command (argv words).

    Leading `VAR=value` and shell keywords are skipped. After a wrapper
    (`timeout 5 curl`, `sudo -u bob curl`), every later word counts. A shell's
    `-c` script and an `eval` text are scanned too.
    """
    i = 0
    while i < len(words) and (not words[i] or words[i] in _LEAD_WORDS or _is_assign(words[i])):
        i += 1
    if i >= len(words):
        return []
    first = os.path.basename(words[i])
    rest = words[i + 1:]
    out = [first]
    if first == "eval":
        out += _script_words(" ".join(rest), depth + 1)
    elif first in _SHELLS:
        out += _shell_c_words(rest, depth)
    elif first in _EXEC_WRAPPERS:
        for j, w in enumerate(rest):
            base = os.path.basename(w)
            out.append(base)
            if base in _SHELLS:
                out += _shell_c_words(rest[j + 1:], depth)
            elif base == "eval":
                out += _script_words(" ".join(rest[j + 1:]), depth + 1)
    return out


def _shell_c_words(rest: list[str], depth: int) -> list[str]:
    """Command words of a shell's `-c` script. Options end at the first plain word
    (a script file): a `-c` after it is that script's own argument (F5-9)."""
    for i, w in enumerate(rest):
        if not w.startswith("-") and not w.startswith("+"):
            return []
        if w.startswith("-") and not w.startswith("--") and "c" in w[1:]:
            tail = [x for x in rest[i + 1:] if not x.startswith("-")]
            return _script_words(tail[0], depth + 1) if tail else []
    return []


def _script_tokens(script: str) -> list[str]:
    lex = shlex.shlex(script, posix=True, punctuation_chars=_SHELL_PUNCT)
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    return list(lex)


def _script_words(script: str, depth: int) -> list[str]:
    """Command words of a shell script. Quoted text stays one word, so a `;` or
    `|` inside quotes does not start a command (F5-9). Command substitution
    (`$(...)`, backticks), also inside double quotes, is scanned as a script."""
    if depth > _MAX_SCRIPT_DEPTH:
        _refuse("subprocess", "nested shell too deep")
    try:
        tokens = _script_tokens(script)
    except ValueError:  # unbalanced quotes: split on everything, refuse-leaning
        tokens = script
        for sep in _SHELL_PUNCT + "'\"":
            tokens = tokens.replace(sep, " ; " if sep not in "'\"" else " ")
        tokens = tokens.split()
    out: list[str] = []
    seg: list[str] = []
    skip_next = False
    for tok in tokens + [";"]:
        if tok and all(ch in _SHELL_PUNCT for ch in tok):
            if set(tok) <= set("<>&") and ("<" in tok or ">" in tok):
                skip_next = True  # redirect: the next word is a file, same command
                continue
            out += _command_words(seg, depth)
            seg = []
            continue
        if skip_next:
            skip_next = False
            continue
        for mark in ("$(", "`"):
            if mark in tok:
                out += _script_words(tok.split(mark, 1)[1].replace("`", " ; ").replace(")", " ; "), depth + 1)
        seg.append(tok)
    return out


def _check_spawn(event: str, args) -> None:
    try:
        exe, text = _spawn_exe_and_text(event, args)
    except Exception:  # unknown arg shape: refuse, never pass
        exe, text = "?", "?"
    gate = _GATE
    if gate is None or not gate._allow_subprocess:
        _refuse("subprocess", f"{event} {exe}".strip())
    # Allowed: still refuse tools that reach the network, directly, through a
    # wrapper or through a shell. Only command words are matched, never other
    # args (a `python -c` source, paths, quoted text).
    try:
        words, script = _spawn_argv(event, args)
    except Exception:
        _refuse("subprocess", f"{event} {exe}".strip())
    cmds = [os.path.basename(exe)] if exe else []
    if script is not None:
        cmds += _script_words(script, 0)
    else:
        cmds += _command_words(words)
        if exe and words and os.path.basename(exe) != os.path.basename(words[0]):
            cmds += _command_words([exe] + words[1:])
    for base in cmds:
        if base in _NET_TOOLS:
            _refuse("subprocess", f"{event} runs {base}")


def _audit(event: str, args) -> None:
    global _SELFTEST_SEEN
    if event == _SELFTEST_EVENT:
        _SELFTEST_SEEN = True
        return
    if _GATE is None:
        return
    # Python can run a signal handler or a GC finalizer between bytecodes, also
    # inside this hook. So a nested event is checked like any other (F6-1). The
    # gate's own checks fire no audited event that recurses; a deep nest is refused.
    depth = getattr(_TLS, "depth", 0)
    if depth >= _MAX_HOOK_DEPTH:
        _refuse("other", f"hook re-entry {event}")
    _TLS.depth = depth + 1
    try:
        if event.startswith("socket."):
            if event in _SOCKET_ADDR_EVENTS or event in _SOCKET_LOOKUP_EVENTS:
                _check_socket(event, args)
        elif event == "open":
            # Imports read source through io.open_code, which fires "open".
            # importlib.import_module fires no "import" event, so re-check here.
            _ensure_finder_first()
            _check_read(event, args[0] if args else None, args[2] if len(args) > 2 else None,
                        args[1] if len(args) > 1 else _NO_MODE)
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
        _TLS.depth = depth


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


def _loaded_vendor_file(mod) -> str | None:
    """Listed vendor name whose source file `mod` was loaded from, else None."""
    f = getattr(mod, "__file__", None)
    if not isinstance(f, str) or not f:
        return None
    try:
        return _vendor_source(os.path.normpath(os.path.abspath(f)).replace(os.sep, "/"))
    except Exception:
        return None


def _stop_forkserver() -> None:
    """B22: a forkserver running at `install()` forks children with no gate, and the
    parent reaches it over AF_UNIX only. Stop it, so a later start goes through
    the `fork_exec` wall (F5-7). A failed stop fails `install()`."""
    fs = sys.modules.get("multiprocessing.forkserver")
    server = getattr(fs, "_forkserver", None) if fs is not None else None
    if server is None or getattr(server, "_forkserver_pid", None) is None:
        return
    server._stop()
    if getattr(server, "_forkserver_pid", None) is not None:
        raise PaidCallRefused("$0 gate: could not stop the running forkserver")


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
        # Dispatch on the sys.modules key, not `__name__` (F6-2). A vendor file
        # imported under a bare name (`import llm` from `repro_core/`) is found by
        # its file path (F6-3).
        del _UNPATCHABLE[:]
        for name, mod in list(sys.modules.items()):
            if mod is None or not isinstance(mod, types.ModuleType):
                continue
            try:
                if _wants_patch(name) or _vendor_key(name) is not None \
                        or _refused_package(name) is not None:
                    _patch_module(mod, name)
                else:
                    listed = _loaded_vendor_file(mod)
                    if listed is not None:
                        _patch_vendor(mod, listed, name)
            except Exception:
                pass
        try:
            _sweep()
        except Exception:
            pass
        if _UNPATCHABLE:  # B11 [A1-X33]: a loaded refused class we cannot gate
            _undo_install(finder)
            raise PaidCallRefused(
                "$0 gate: cannot gate classes loaded before install(): " + ", ".join(_UNPATCHABLE))
        try:
            _stop_forkserver()
        except BaseException:
            _undo_install(finder)
            raise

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
