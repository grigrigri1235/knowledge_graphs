"""Sandbox / dry-run seams: no model client, network block and recorder, stdout target check."""
from __future__ import annotations

import os
import sys
from typing import List, Optional

from tracker.runner.common import DRYRUN_ROOT


_SANDBOX = {"installed": False}


def install_sandbox() -> None:
    """Sandbox runs: no network (questions.block_network), and no write outside output/eval_v4/dryrun/."""
    from tracker.questions import questions as Q
    Q.block_network()
    if _SANDBOX["installed"]:
        return
    root = os.path.realpath(DRYRUN_ROOT)
    events = {"os.mkdir": 0, "os.rename": 1, "os.replace": 1, "os.remove": 0, "os.rmdir": 0, "os.link": 1,
              "shutil.rmtree": 0}

    def hook(event, args):
        p = None
        if event == "open" and len(args) >= 3:
            mode, flags = args[1], args[2]
            writes = (isinstance(mode, str) and any(c in mode for c in "wax+")) or \
                (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC))
            if writes and isinstance(args[0], (str, bytes, os.PathLike)):
                p = os.fsdecode(args[0])
        elif event in events and len(args) > events[event] and isinstance(args[events[event]],
                                                                         (str, bytes, os.PathLike)):
            p = os.fsdecode(args[events[event]])
        if p is not None and not p.startswith("/dev/"):
            rp = os.path.realpath(p)
            if not (rp == root or rp.startswith(root + os.sep)):
                raise PermissionError(f"sandbox run: write outside {DRYRUN_ROOT} refused ({event} {p})")

    sys.addaudithook(hook)
    _SANDBOX["installed"] = True


def preload_urllib3_without_probe() -> None:
    """Sandbox / dry run only, after the network block: import urllib3 with socket.has_ipv6 False for the import, so
    its import-time check urllib3.util.connection._has_ipv6("::1") makes no socket (the block would refuse it and the
    dry run would report 1 network attempt). Only urllib3.util.connection.HAS_IPV6 (False) changes; the block stays."""
    import socket as _s
    old = _s.has_ipv6
    _s.has_ipv6 = False
    try:
        import urllib3.util.connection  # noqa: F401
    except ImportError:
        pass
    finally:
        _s.has_ipv6 = old


class _NoClient:
    """Stands in for the Azure client in a sandbox or dry run without a fake: any use fails (no real client)."""

    def with_options(self, **_):
        return self

    def __getattr__(self, name):
        raise RuntimeError(f"no LLM client in this sandbox / dry run (attribute {name!r})")


def stdout_target() -> Optional[str]:
    try:
        return os.path.realpath(os.readlink("/proc/self/fd/1"))
    except OSError:
        return None


# ---- what the network block refused (audit B #10): a recorder hook added before the block, so it sees each attempt
_NET_SEEN: List[str] = []
_NET_REC = {"installed": False}
_NET_WATCH = ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr",
              "socket.getnameinfo", "socket.sendto", "socket.sendmsg", "urllib.Request", "http.client.connect",
              "http.client.send", "socket.__new__")


def _net_recorder(event: str, args: tuple) -> None:
    if not event.startswith(("socket.", "urllib.", "http.client.")) or event not in _NET_WATCH:
        return
    try:
        import socket as _s
        if event == "socket.__new__":
            fam = int(args[1]) if len(args) > 1 else -1
            if fam not in (-1, int(_s.AF_INET), int(getattr(_s, "AF_INET6", _s.AF_INET))):
                return
            what = "AF_INET6" if fam == int(getattr(_s, "AF_INET6", -2)) else ("AF_INET" if fam == int(_s.AF_INET)
                                                                              else "family -1")
        elif event in ("socket.connect", "socket.sendto"):
            what = repr(args[1])[:120] if len(args) > 1 else "?"
        elif event == "http.client.connect":
            what = f"{args[1]}:{args[2]}" if len(args) > 2 else "?"
        else:
            what = repr(args[0])[:120] if args else "?"
        _NET_SEEN.append(f"{event} ({what})")
    except Exception:  # noqa: BLE001 - the recorder never raises
        _NET_SEEN.append(f"{event} (?)")


def install_net_recorder() -> None:
    """Install before questions.block_network (audit hooks run in order; the block raises, so a later hook would not
    see the attempt). If the block is already on, the recorder sees nothing and network_events() is the fallback."""
    if not _NET_REC["installed"]:
        sys.addaudithook(_net_recorder)
        _NET_REC["installed"] = True


def net_seen() -> List[str]:
    return list(_NET_SEEN)
