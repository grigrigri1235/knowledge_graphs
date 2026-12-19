"""$0 guard for every pytest run under tests/v5.

This file must load before any v5, vendor or tau-bench code runs under pytest.
It is self-contained: stdlib plus pytest only. It imports nothing from `v5`,
`vendor/`, `third_party/` or `v5-old`.

Why it exists: Azure Managed Identity lets paid LLM calls work on this VM with
no API key. So clearing keys is not enough. The guard blocks the network too.

What it does, once per process (idempotent):
1. Network. One `sys.addaudithook` refuses every AF_INET/AF_INET6 connect and
   sendto, loopback included, and every DNS lookup of a non-loopback name.
   IMDS (169.254.*) and endpoints named in Managed Identity / proxy env vars
   are recorded as path "imds". AF_UNIX sockets pass. Audit hooks cannot be
   removed, so no test can switch this off.
2. Env. Clears key, identity and proxy env vars. Sets
   LITELLM_LOCAL_MODEL_COST_MAP=True so importing litellm fetches no price map.
3. Clients. A `sys.meta_path` finder patches openai, anthropic, litellm,
   azure.identity, azure.ai.*, tiktoken.load and tau_bench.envs.user as they
   load, so building a client or calling `completion` raises PaidCallRefused.
   If openai, anthropic or litellm is not installed, a stub module with the
   same refusing entry points is served. Vendor LLM modules are refused at
   import. Modules already imported are patched in place. If a test removes
   the finder, the audit hook puts it back at the next import or file open.
4. Spawns of network tools (curl, wget, nc, az, ...) are refused.
5. Opens under `_llmcache` or the v4 hand-made data paths are refused.
6. Every refusal is counted. The count is printed in the terminal summary.

TODO(phase 2 wave 0): switch this conftest to `v5.paid_gate.install()` once
`predicate_correctness/v5/paid_gate.py` is green against
`rebuild/contracts/paid_gate.md`. Then delete the inline gate below and keep
only the `paid_gate` fixture and the terminal summary hook.
"""

from __future__ import annotations

import importlib.abc
import importlib.machinery
import importlib.util
import ipaddress
import os
import socket
import sys
import threading
import types
import urllib.parse
from dataclasses import dataclass

import pytest

_STATE_KEY = "_v5_zero_cost_gate"

# Vendor modules whose import builds or reaches a paid client (inventory a §5.5).
_REFUSE_IMPORT = {
    "utility.utils": "client",
    "policy_pipeline.llm": "tgr_judge",
    "method_tgr.llm": "tgr_judge",
    "repro_runtime.calls": "tgr_judge",
    "repro_core.llm": "tgr_judge",
    "repro_core.taubench_run": "tgr_judge",
    "exp_core.models": "tgr_judge",
}
# Entry points to replace if a vendor module above was imported before the guard.
_VENDOR_ENTRY_POINTS = (
    "shared_llm", "structured", "structured_llm", "make_completion",
    "base_client", "_get_client", "run_tool_loop", "client", "_llm",
)

_OPENAI_CLASSES = ("OpenAI", "AsyncOpenAI", "AzureOpenAI", "AsyncAzureOpenAI", "Client", "AsyncClient")
_ANTHROPIC_CLASSES = (
    "Anthropic", "AsyncAnthropic", "AnthropicBedrock", "AsyncAnthropicBedrock",
    "AnthropicVertex", "AsyncAnthropicVertex", "Client", "AsyncClient",
)
_BASE_CLIENT_CLASSES = ("SyncAPIClient", "AsyncAPIClient", "BaseClient")
_LITELLM_FUNCS = (
    "completion", "acompletion", "responses", "aresponses", "text_completion",
    "atext_completion", "embedding", "aembedding", "image_generation",
    "aimage_generation", "transcription", "atranscription", "speech", "aspeech",
    "batch_completion", "completion_with_retries", "acompletion_with_retries",
)
_LITELLM_CLASSES = ("Router",)
_STUB_TOP = {
    "openai": (_OPENAI_CLASSES, ()),
    "anthropic": (_ANTHROPIC_CLASSES, ()),
    "litellm": (_LITELLM_CLASSES, _LITELLM_FUNCS),
}

# Env vars to clear. Matched on the upper-cased name.
_ENV_PREFIXES = (
    "OPENAI_", "AZURE_", "ANTHROPIC_", "CLAUDE_API", "LITELLM_", "MSI_", "IDENTITY_",
    "IMDS_", "AWS_", "GOOGLE_", "GEMINI_", "VERTEX", "MISTRAL_", "COHERE_", "GROQ_",
    "TOGETHER", "OPENROUTER_", "DEEPSEEK_", "XAI_", "HF_", "HUGGINGFACE", "REPLICATE_",
    "FIREWORKS_", "PERPLEXITY", "VOYAGE_",
)
_ENV_SUFFIXES = (
    "_API_KEY", "_API_TOKEN", "_ACCESS_KEY", "_ACCESS_KEY_ID", "_SECRET",
    "_SECRET_KEY", "_ACCESS_TOKEN", "_AUTH_TOKEN", "_PROXY",
)
_ENV_EXACT = ("API_KEY", "TIKTOKEN_CACHE_DIR")

# Path fragments no v5 test may open (contract B19, B21). Matched on "/" boundaries.
_FORBID_READS = (
    "_llmcache",
    "data/facts",
    "data/rule_tables",
    "data/rules",
    "data/questions",
    "data/tool_table.json",
)

_NET_TOOLS = frozenset({
    "curl", "wget", "nc", "ncat", "netcat", "socat", "telnet", "ssh", "scp", "sftp",
    "rsync", "az", "aria2c", "ftp", "lynx", "links",
})
_SHELLS = frozenset({"sh", "bash", "dash", "zsh", "ksh"})

_LOOPBACK_NAMES = frozenset({"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"})


class PaidCallRefused(Exception):
    """Raised by every blocked paid or networked path. The message names the path."""


@dataclass(frozen=True)
class Refusal:
    seq: int
    path: str  # socket, imds, client, litellm, tgr_judge, user_sim, forbidden_read, other
    detail: str


class Gate:
    """One per process. Holds the refusal log. Guards stay on for the process life."""

    PaidCallRefused = PaidCallRefused
    Refusal = Refusal

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._refusals: list[Refusal] = []
        self._seq = 0
        self.forbid_reads: list[str] = []
        self.marked_endpoints: set[str] = set()  # hosts from MI / proxy env vars
        self.cleared_env: list[str] = []
        self.finder: _GuardFinder | None = None

    # contract API -----------------------------------------------------------
    def refused(self) -> list[Refusal]:
        with self._lock:
            return list(self._refusals)

    def count(self) -> int:
        with self._lock:
            return len(self._refusals)

    def reset_counter(self) -> None:
        """Clear the list only. Guards stay on. `total` is not reset."""
        with self._lock:
            self._refusals.clear()

    @property
    def total(self) -> int:
        """Every refusal in this process, never reset. Used for the summary."""
        return self._seq

    # internal -----------------------------------------------------------------
    def refuse(self, path: str, detail: str):
        with self._lock:
            self._seq += 1
            self._refusals.append(Refusal(self._seq, path, detail))
        raise PaidCallRefused(f"$0 guard refused [{path}] {detail}")


# ---------------------------------------------------------------- helpers


def _gate() -> Gate:
    return sys.modules[_STATE_KEY].gate


def _host_str(host) -> str | None:
    if host is None:
        return None
    if isinstance(host, (bytes, bytearray)):
        return bytes(host).decode("ascii", "replace")
    if isinstance(host, str):
        return host
    return repr(host)


def _is_loopback(host) -> bool:
    h = _host_str(host)
    if h is None:
        return True
    h = h.strip().lower().rstrip(".").strip("[]").split("%", 1)[0]
    if h in _LOOPBACK_NAMES:
        return True
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        return False
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    return ip.is_loopback


def _net_path(host) -> str:
    h = (_host_str(host) or "").strip().lower().strip("[]")
    if h.startswith("169.254.") or h.startswith("fe80:") or h.startswith("fd00:ec2"):
        return "imds"
    if h in _gate().marked_endpoints:
        return "imds"
    return "socket"


def _refuser(path: str, label: str):
    def refused(*_a, **_k):
        _gate().refuse(path, label)

    refused.__name__ = label.rsplit(".", 1)[-1]
    refused._v5_guard = True
    return refused


def _patch_class(cls, path: str, label: str, methods=("__init__",)) -> None:
    if not isinstance(cls, type):
        return
    for meth in methods:
        try:
            setattr(cls, meth, _refuser(path, f"{label}.{meth}" if meth != "__init__" else label))
        except (TypeError, AttributeError):
            pass


# ---------------------------------------------------------------- patchers


def _patch_module(mod: types.ModuleType) -> None:
    name = getattr(mod, "__name__", "")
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
    elif name == "litellm":
        for f in _LITELLM_FUNCS:
            if f in ns:
                setattr(mod, f, _refuser("litellm", f"litellm.{f}"))
        for c in _LITELLM_CLASSES:
            _patch_class(ns.get(c), "litellm", f"litellm.{c}")
    elif name == "azure.identity" or name.startswith("azure.identity."):
        for k, v in list(ns.items()):
            if isinstance(v, type) and k.endswith("Credential"):
                _patch_class(v, "client", f"{name}.{k}", ("__init__", "get_token", "get_token_info"))
        if "get_bearer_token_provider" in ns:
            mod.get_bearer_token_provider = _refuser("client", f"{name}.get_bearer_token_provider")
    elif name.startswith("azure.ai."):
        for k, v in list(ns.items()):
            if isinstance(v, type) and k.endswith("Client"):
                _patch_class(v, "client", f"{name}.{k}")
    elif name == "tiktoken.load":
        orig = ns.get("read_file")
        if callable(orig) and not getattr(orig, "_v5_guard", False):
            def read_file(blobpath, *a, _orig=orig, **k):
                if "://" in str(blobpath):
                    _gate().refuse("socket", f"tiktoken.load.read_file {blobpath}")
                return _orig(blobpath, *a, **k)

            read_file._v5_guard = True
            mod.read_file = read_file
    elif name == "tau_bench.envs.user":
        mod.completion = _refuser("user_sim", "tau_bench.envs.user.completion")
    elif name in _REFUSE_IMPORT:
        path = _REFUSE_IMPORT[name]
        for attr in _VENDOR_ENTRY_POINTS:
            if attr in ns:
                setattr(mod, attr, _refuser(path, f"{name}.{attr}"))


def _wants_patch(name: str) -> bool:
    return (
        name in ("openai", "anthropic", "litellm", "openai._base_client", "anthropic._base_client",
                 "tiktoken.load", "tau_bench.envs.user")
        or name == "azure.identity"
        or name.startswith("azure.identity.")
        or name.startswith("azure.ai.")
    )


class _PatchingLoader(importlib.abc.Loader):
    """Wrap the real loader. Run the module, then patch its paid entry points."""

    _v5_guard = True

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


class _StubLoader(importlib.abc.Loader):
    """Serve openai / anthropic / litellm when not installed. Every entry point refuses."""

    _v5_guard = True

    def create_module(self, spec):
        return None

    def exec_module(self, module) -> None:
        name = module.__name__
        path = "litellm" if name == "litellm" else "client"
        classes, funcs = _STUB_TOP[name]
        module.__v5_stub__ = True
        for c in classes:
            setattr(module, c, type(c, (), {"__init__": _refuser(path, f"{name}.{c}"), "__module__": name}))
        for f in funcs:
            setattr(module, f, _refuser(path, f"{name}.{f}"))


class _GuardFinder(importlib.abc.MetaPathFinder):
    _v5_guard = True

    def find_spec(self, fullname, path=None, target=None):
        if fullname in _REFUSE_IMPORT:
            _gate().refuse(_REFUSE_IMPORT[fullname], f"import {fullname}")
        if not (_wants_patch(fullname) or fullname in _STUB_TOP):
            return None
        spec = None
        for finder in list(sys.meta_path):
            if finder is self or getattr(finder, "_v5_guard", False):
                continue
            find = getattr(finder, "find_spec", None)
            if find is None:
                continue
            spec = find(fullname, path, target)
            if spec is not None:
                break
        if spec is None:
            if fullname in _STUB_TOP:
                return importlib.util.spec_from_loader(fullname, _StubLoader())
            return None
        if spec.loader is not None and not isinstance(spec.loader, importlib.machinery.NamespaceLoader):
            spec.loader = _PatchingLoader(spec.loader)
        return spec


def _ensure_finder_first() -> None:
    finder = _gate().finder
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
    if event in ("socket.connect", "socket.sendto"):
        sock, addr = args[0], args[1]
        if not isinstance(addr, tuple):  # AF_UNIX path or abstract name
            return
        fam = getattr(sock, "family", None)
        if fam is not None and fam not in (socket.AF_INET, socket.AF_INET6):
            return
        host = addr[0] if addr else None
        port = addr[1] if len(addr) > 1 else None
        _gate().refuse(_net_path(host), f"{event} {_host_str(host)}:{port}")
    elif event == "socket.bind":
        addr = args[1]
        if isinstance(addr, tuple) and addr and not _is_loopback(addr[0]):
            _gate().refuse(_net_path(addr[0]), f"socket.bind {_host_str(addr[0])}")
    elif event == "socket.getaddrinfo":
        host = args[0]
        if not _is_loopback(host):
            _gate().refuse(_net_path(host), f"getaddrinfo {_host_str(host)}:{args[1]}")
    elif event in ("socket.gethostbyname", "socket.gethostbyaddr"):
        host = args[0]
        if not _is_loopback(host):
            _gate().refuse(_net_path(host), f"{event} {_host_str(host)}")
    elif event == "socket.getnameinfo":
        sa = args[0]
        host = sa[0] if isinstance(sa, tuple) and sa else sa
        if not _is_loopback(host):
            _gate().refuse(_net_path(host), f"getnameinfo {_host_str(host)}")


def _check_open(args) -> None:
    p = args[0]
    if isinstance(p, int):
        return
    if isinstance(p, (bytes, bytearray)):
        p = bytes(p).decode("utf-8", "replace")
    elif not isinstance(p, str):
        try:
            p = os.fspath(p)
        except TypeError:
            return
        if isinstance(p, bytes):
            p = p.decode("utf-8", "replace")
    frags = _gate().forbid_reads
    if not frags:
        return
    hay = "/" + os.path.normpath(os.path.abspath(p)).strip("/") + "/"
    for frag in frags:
        if frag in hay:
            _gate().refuse("forbidden_read", f"open {p}")


def _check_spawn(event: str, args) -> None:
    exe = None
    if event == "subprocess.Popen":
        exe = args[0]
        argv = args[1]
        if exe is None and argv:
            exe = argv if isinstance(argv, (str, bytes)) else argv[0]
            if isinstance(exe, str) and isinstance(argv, str):
                exe = argv.split()[0] if argv.split() else argv
    elif event in ("os.exec", "os.posix_spawn"):
        exe = args[0]
    elif event == "os.spawn":
        exe = args[1]
    elif event == "os.system":
        cmd = _host_str(args[0]) or ""
        exe = cmd.split()[0] if cmd.split() else ""
    if exe is None:
        return
    try:
        base = os.path.basename(os.fsdecode(exe))
    except TypeError:
        return
    if base in _NET_TOOLS:
        _gate().refuse("other", f"{event} {base}")
    if base in _SHELLS or event == "os.system":
        argv = args[1] if event in ("subprocess.Popen", "os.exec", "os.posix_spawn") else args
        text = " ".join(_host_str(a) or "" for a in (argv if isinstance(argv, (list, tuple)) else [argv]))
        for sep in ";|&()`$\n":
            text = text.replace(sep, " ")
        for tok in text.split():
            if os.path.basename(tok) in _NET_TOOLS:
                _gate().refuse("other", f"{event} shell runs {os.path.basename(tok)}")


def _audit(event: str, args) -> None:
    if event.startswith("socket."):
        _check_socket(event, args)
    elif event == "open":
        # Imports read source through io.open_code, which fires "open".
        # importlib.import_module does not fire "import", so re-check here too.
        _ensure_finder_first()
        _check_open(args)
    elif event in ("import", "exec", "compile"):
        _ensure_finder_first()
    elif event in ("subprocess.Popen", "os.exec", "os.posix_spawn", "os.spawn", "os.system"):
        _check_spawn(event, args)


# ---------------------------------------------------------------- env


def _env_should_clear(name: str) -> bool:
    up = name.upper()
    if up == "LITELLM_LOCAL_MODEL_COST_MAP":
        return False
    return up.startswith(_ENV_PREFIXES) or up.endswith(_ENV_SUFFIXES) or up in _ENV_EXACT


def _clear_env(gate: Gate) -> None:
    for name in list(os.environ):
        if not _env_should_clear(name):
            continue
        value = os.environ.pop(name, "")
        gate.cleared_env.append(name)
        try:
            host = urllib.parse.urlsplit(value.strip()).hostname
        except ValueError:
            host = None
        if host:
            gate.marked_endpoints.add(host.lower())
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"


# ---------------------------------------------------------------- install


def install(*, forbid_reads=_FORBID_READS) -> Gate:
    """Install the guard once per process. Later calls return the same Gate."""
    state = sys.modules.get(_STATE_KEY)
    if state is not None:
        gate = state.gate
        _clear_env(gate)
        for frag in forbid_reads:
            needle = "/" + frag.strip("/") + "/"
            if needle not in gate.forbid_reads:
                gate.forbid_reads.append(needle)
        return gate

    gate = Gate()
    for frag in forbid_reads:
        gate.forbid_reads.append("/" + frag.strip("/") + "/")
    state = types.ModuleType(_STATE_KEY)
    state.gate = gate
    sys.modules[_STATE_KEY] = state

    _clear_env(gate)
    gate.finder = _GuardFinder()
    sys.meta_path.insert(0, gate.finder)
    for name, mod in list(sys.modules.items()):
        if mod is not None and (_wants_patch(name) or name in _REFUSE_IMPORT):
            _patch_module(mod)
    sys.addaudithook(_audit)  # cannot be removed; lives for the process
    return gate


# Install at conftest import, before pytest imports any test module.
install()


def pytest_configure(config) -> None:
    install()


@pytest.fixture(scope="session")
def paid_gate() -> Gate:
    return install()


def pytest_terminal_summary(terminalreporter, exitstatus, config) -> None:
    gate = install()
    by_path: dict[str, int] = {}
    for r in gate.refused():
        by_path[r.path] = by_path.get(r.path, 0) + 1
    detail = ", ".join(f"{k}={v}" for k, v in sorted(by_path.items())) or "none"
    terminalreporter.write_sep("-", "v5 $0 guard")
    terminalreporter.write_line(f"refused paid/network calls: {gate.total} (in log: {detail})")
