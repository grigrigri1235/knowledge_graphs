"""draft_checks: check rounds, stub/drop to fixpoint. Contract: draft_checks B1-B50."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from v5.draft import Applied
from v5.draft_checks.field_check import FieldResult, RecType, Unchecked, field_check, item_record_type

if TYPE_CHECKING:
    from v5.draft import Rule
    from v5.ontology import O
    from v5.splitter import Chunk

PartKind = Literal["rule", "code", "question", "subtype", "helper"]


@dataclass(frozen=True)
class PartRef:
    kind: PartKind
    name: str


@dataclass(frozen=True)
class StubRecord:
    part: PartRef
    reason: str


@dataclass(frozen=True)
class DropRecord:
    part: PartRef
    reason: str
    global_id: str | None
    action: str | None
    sentences: list[str]
    problems: list[str]


@dataclass(frozen=True)
class ClearedSkip:
    item: str
    skip_value: bool


@dataclass(frozen=True)
class CheckWarning:
    kind: str
    part: str
    detail: str

    def to_dict(self, chunk: str) -> dict:
        """{"stage": "stage1", "chunk", "part", "kind", "detail"} [S38]"""
        raise NotImplementedError("draft_checks.CheckWarning.to_dict: contract B46")


@dataclass
class Outcome:
    draft: dict
    applied: Applied | None
    stubs: list[StubRecord]
    dropped: list[DropRecord]
    cleared_skips: list[ClearedSkip]
    warnings: list[CheckWarning]
    unchecked_reads: int
    rules_reaching_stub: list[str]
    rounds: int
    lost: str | None


class DraftCheckError(Exception):
    """Internal error: round cap hit, or the fixed draft failed to apply."""


def check_and_fix(raw: dict, o: "O", rules: list["Rule"], chunk: "Chunk") -> Outcome:
    """[S29] `raw` is the parsed model JSON object. Runs strip_runner_keys, from_dict, normalize_draft, then the check rounds to a fixpoint; stub or drop failed parts; never mutate inputs."""
    raise NotImplementedError("draft_checks.check_and_fix: contract B1")
