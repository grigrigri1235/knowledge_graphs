"""O: the type tree of one domain. Contract: ontology.md."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from v5.ontology import names  # noqa: F401


class OntologyFormatError(Exception):
    problems: list[str]  # shape problems, one line each


@dataclass(frozen=True)
class OProblem:
    record: str | None
    field: str | None
    code: str
    text: str

    def __str__(self) -> str:
        raise NotImplementedError("ontology.OProblem.__str__: contract B70")


@dataclass
class Arg:
    path: str
    value_type: str
    owner: bool = False
    enum: list | None = None
    refers_to: str | None = None


@dataclass
class Field:
    path: str
    value_type: str
    enum: list | None = None


@dataclass
class Type:
    name: str
    id_field: str
    fields: list[Field]
    foreign_keys: dict[str, str]
    nested_in: dict | None = None
    about: str | None = None
    original: str | None = None


@dataclass
class Subtype:
    name: str
    parent: str
    test: dict
    provenance: str
    sentences: list[str]
    broken: bool = False
    broken_reason: str | None = None
    about: str | None = None


@dataclass
class Tool:
    name: str
    writes: bool
    kind: str
    args: list[Arg]
    original: str | None = None
    effect: str | None = None
    target_type: str | None = None
    target_arg: str | None = None
    target_source: str | None = None
    about: str | None = None


@dataclass
class Item:
    name: str
    kind: str
    provenance: str
    sentences: list[str]
    derived_from: list[str]
    about: str | None = None
    # kind-specific keys (db_field, call_arg, target_id, log_event, code, non_code, helper)
    extra: dict[str, Any] = field(default_factory=dict)


class O:
    schema_version: int
    domain: str
    about: str | None
    types: list[Type]
    subtypes: list[Subtype]
    tools: list[Tool]
    items: list[Item]

    def tool(self, name: str) -> Tool | None:
        """By safe name."""
        raise NotImplementedError("ontology.O.tool: contract B1")

    def tool_by_real(self, real: str) -> Tool | None:
        """By `original`, else `name`."""
        raise NotImplementedError("ontology.O.tool_by_real: contract B1")

    def item(self, name: str) -> Item | None:
        raise NotImplementedError("ontology.O.item: contract B1")

    def type(self, name: str) -> Type | None:
        raise NotImplementedError("ontology.O.type: contract B1")

    def subtype(self, name: str) -> Subtype | None:
        raise NotImplementedError("ontology.O.subtype: contract B1")

    def kind(self, name: str) -> str | None:
        """'type'|'subtype'|'db_field'|'call_arg'|'target_id'|'log_event'|'code'|'non_code'|'helper'|None; tools are not in the namespace."""
        raise NotImplementedError("ontology.O.kind: contract B1")

    def edges(self) -> list[tuple[str, str, str]]:
        """(edge kind, from, to)."""
        raise NotImplementedError("ontology.O.edges: contract B1")

    def value_type(self, name: str) -> str | None:
        """None for a helper or unknown name."""
        raise NotImplementedError("ontology.O.value_type: contract B1")

    def actions(self) -> list[Tool]:
        """Every tool, read and write, plus respond."""
        raise NotImplementedError("ontology.O.actions: contract B1")

    def unknown_effect_tools(self) -> list[str]:
        """Real names of write tools with effect null, in `tools` order."""
        raise NotImplementedError("ontology.O.unknown_effect_tools: contract S13")

    def to_dict(self) -> dict:
        """Fixed key order, nulls kept for kind keys."""
        raise NotImplementedError("ontology.O.to_dict: contract S14")


def from_dict(d: dict) -> O:
    """Strict shape; raises OntologyFormatError."""
    raise NotImplementedError("ontology.from_dict: contract B1")


def load(path: str | Path) -> O:
    """Read JSON, then from_dict."""
    raise NotImplementedError("ontology.load: contract B1")


def save(o: O, path: str | Path) -> None:
    """Stable text: indent 2, trailing newline."""
    raise NotImplementedError("ontology.save: contract B1")


def validate(o: O, *, content_check: Callable[[O], list[OProblem]] | None) -> list[OProblem]:
    """Meaning problems of one O."""
    raise NotImplementedError("ontology.validate: contract B70")


def validate_dict(d: dict, *, content_check: Callable[[O], list[OProblem]] | None) -> list[OProblem]:
    """Shape + meaning on parsed JSON; never raises."""
    raise NotImplementedError("ontology.validate_dict: contract B70")


def wording_warnings(o: O) -> list[OProblem]:
    """`second` equal to or not shorter than `question`; field="second"."""
    raise NotImplementedError("ontology.wording_warnings: contract B70")
