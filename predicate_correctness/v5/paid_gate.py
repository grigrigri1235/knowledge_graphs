"""$0 guard: blocks paid or networked paths. Contract: paid_gate.md.

One `install()` per process. It does three things, and none can be undone:
1. One `sys.addaudithook` refuses network use (B3, B4, B22), reads of forbidden
   paths (B18, B21) and process spawns (B22).
2. One `sys.meta_path` finder refuses vendor LLM modules at import (B11) and
   patches paid clients as they load (B6, B8, B9, B13).
3. Modules already imported are patched in place (B6, B11, B12, B13).

Stated limit: C-level network code that is not refused at import is not seen.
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


def _patch_vendor(mod: types.ModuleType, listed: str) -> None:
    """B11/B12/B13: replace every public callable of an already-imported vendor module."""
    path = _VENDOR_MODULES[listed]
    name = getattr(mod, "__name__", listed)
    for attr, val in list(vars(mod).items()):
        if attr.startswith("_") or isinstance(val, types.ModuleType) or not callable(val):
            continue
        if getattr(val, "_v5_paid_gate", False):
            continue
        p = "user_sim" if attr in _USER_SIM_NAMES else path
        try:
            setattr(mod, attr, _make_refuser(p, f"{name}.{attr}"))
        except (TypeError, AttributeError):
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
                setattr(mod, f, _make_refuser("litellm", label, label))
    elif name == "azure.identity" or name.startswith("azure.identity."):
        for k, v in list(ns.items()):
            if isinstance(v, type) and k.endswith("Credential"):
                _patch_class(v, "client", f"{name}.{k}", _CREDENTIAL_METHODS)
        if "get_bearer_token_provider" in ns:
            mod.get_bearer_token_provider = _make_refuser("client", f"{name}.get_bearer_token_provider")
    elif name == "tau_bench.envs.user":
        mod.completion = _make_refuser("user_sim", "tau_bench.envs.user.completion")
        if "make_completion" in ns:
            mod.make_completion = _make_refuser("user_sim", "tau_bench.envs.user.make_completion")
    else:
        listed = _vendor_key(name)
        if listed is not None:
            _patch_vendor(mod, listed)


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


def _check_read(event: str, p) -> None:
    """B18, B21: refuse a path that holds a forbidden fragment or lies in `_llmcache`."""
    if p is None and event in _DIR_EVENTS:
        p = "."
    s = _as_path(p)
    if s is None:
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


def _check_spawn(event: str, args) -> None:
    try:
        exe, text = _spawn_exe_and_text(event, args)
    except Exception:  # unknown arg shape: refuse, never pass
        exe, text = "?", "?"
    gate = _GATE
    if gate is None or not gate._allow_subprocess:
        _refuse("subprocess", f"{event} {exe}".strip())
    # Allowed: still refuse tools that reach the network, directly or through a shell.
    for sep in ";|&()`$<>\n\t'\"":
        text = text.replace(sep, " ")
    for tok in [exe, *text.split()]:
        base = os.path.basename(tok)
        if base in _NET_TOOLS:
            _refuse("subprocess", f"{event} runs {base}")


def _audit(event: str, args) -> None:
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
            _check_read(event, args[0] if args else None)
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
            if _wants_patch(name) or _vendor_key(name) is not None:
                try:
                    _patch_module(mod)
                except Exception:
                    pass

        _GATE = gate
        sys.addaudithook(_audit)  # B2: cannot be removed; lives for the process
        return gate
