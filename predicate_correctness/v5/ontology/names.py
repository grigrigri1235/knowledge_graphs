"""Naming rules for O. Contract: ontology.md."""
from __future__ import annotations

import keyword

RESERVED: frozenset[str] = frozenset(
    "args today db db_all shown shown_all events date len sum any all item get self this".split()
) | frozenset(keyword.kwlist) | frozenset({"AND", "OR", "NOT"})


def is_name(s: str) -> bool:
    """^[a-z][a-z0-9_]*$ and not reserved."""
    raise NotImplementedError("ontology.names.is_name: contract B14")


def safe_name(s: str) -> str:
    """Make a safe name from raw text."""
    raise NotImplementedError("ontology.names.safe_name: contract B14")


def singular(s: str) -> str:
    """Singular form of a name."""
    raise NotImplementedError("ontology.names.singular: contract B14")


def tool_names(real_names: list[str]) -> dict[str, str]:
    """Real -> safe, schema order."""
    raise NotImplementedError("ontology.names.tool_names: contract B20")


def type_name(raw: str, taken: set[str], *, parent: str | None = None) -> str:
    """Type name from raw text."""
    raise NotImplementedError("ontology.names.type_name: contract B25")


def item_name(prefix: str, path: str, taken: set[str]) -> str:
    """Item name from prefix and path."""
    raise NotImplementedError("ontology.names.item_name: contract B25")
