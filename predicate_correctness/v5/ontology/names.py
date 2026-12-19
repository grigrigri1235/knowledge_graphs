"""Naming rules for O. Contract: ontology.md."""
from __future__ import annotations

import keyword
import re

RESERVED: frozenset[str] = frozenset(
    "args today db db_all shown shown_all events date len sum any all min max abs round exists hours_since"
    " item get self this".split()
) | frozenset(keyword.kwlist) | frozenset({"AND", "OR", "NOT"})


_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def is_name(s: str) -> bool:
    """^[a-z][a-z0-9_]*$ and not reserved."""
    return isinstance(s, str) and bool(_NAME_RE.match(s)) and s not in RESERVED


def safe_name(s: str) -> str:
    """Make a safe name from raw text."""
    s = re.sub(r"[^A-Za-z0-9]", "_", s)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    s = s.lower()
    if not re.match(r"[a-z]", s):
        s = "n_" + s
    return s


def singular(s: str) -> str:
    """Singular form of a name."""
    if s.endswith("ies"):
        return s[:-3] + "y"
    if s.endswith("sses"):
        return s[:-2]
    if s.endswith(("xes", "ches", "shes")):
        return s[:-2]
    if s.endswith(("ss", "us", "is")):
        return s
    if s.endswith("s") and len(s) > 1:
        return s[:-1]
    return s


def _suffix_clash(base: str, taken) -> str:
    if base not in taken:
        return base
    n = 2
    while f"{base}_{n}" in taken:
        n += 1
    return f"{base}_{n}"


def tool_names(real_names: list[str]) -> dict[str, str]:
    """Real -> safe, schema order."""
    taken: set[str] = set(real_names)
    out: dict[str, str] = {}
    for real in real_names:
        if real in out:
            continue
        base = safe_name(real)
        if base in RESERVED or base == "respond":
            base += "_tool"
        if base == real:
            out[real] = base
            continue
        cand = _suffix_clash(base, taken)
        taken.add(cand)
        out[real] = cand
    return out


def type_name(raw: str, taken: set[str], *, parent: str | None = None) -> str:
    """Type name from raw text."""
    base = singular(safe_name(raw))
    if base in RESERVED or base in taken:
        base = f"{parent}_{base}" if parent else f"t_{base}"
    return _suffix_clash(base, taken)


def item_name(prefix: str, path: str, taken: set[str]) -> str:
    """Item name from prefix and path."""
    parts = []
    for part in path.split("."):
        part = part.replace("[]", "")
        if part:
            parts.append(safe_name(part))
    base = "__".join([prefix] + parts)
    return _suffix_clash(base, taken)
