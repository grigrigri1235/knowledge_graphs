"""draft_checks.field_check: check literal key reads against O's field paths. Contract: draft_checks B24-B28."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Mapping

if TYPE_CHECKING:
    from v5.ontology import O

RecType = tuple[str, str]  # (type_name, field path); "" = the record itself


@dataclass(frozen=True)
class Unchecked:
    shape: Literal["helper_arg", "unknown_loop"]
    site: str


@dataclass(frozen=True)
class FieldResult:
    problems: list[str]
    unchecked: list[Unchecked]


def field_check(expr: str, o: "O", *, item_types: Mapping[str, RecType] | None = None) -> FieldResult:
    """Check every literal key read after db/db_all/shown/shown_all against O's field paths."""
    raise NotImplementedError("draft_checks.field_check: contract B24")


def item_record_type(expr: str, o: "O", *, item_types: Mapping[str, RecType] | None = None) -> RecType | None:
    """Type an expression that yields one record by walking it once; None when it does not."""
    raise NotImplementedError("draft_checks.item_record_type: contract B25")
