"""draft: lenient read, shape/field problems, apply to O, render question. Contract: draft B1-B45."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from v5.ontology import O
    from v5.splitter import Chunk


@dataclass(frozen=True)
class Draft:
    chunk_id: str | None
    no_rule_reason: str | None
    rules: list[dict]
    code_items: list[dict]
    question_items: list[dict]
    subtypes: list[dict]
    helper_items: list[dict]

    def to_dict(self) -> dict:
        """JSON form, top keys in the order of B1."""
        raise NotImplementedError("draft.Draft.to_dict: contract B1")


@dataclass(frozen=True)
class Rule:
    id: str
    chunk: str
    action: str
    condition: str
    sentences: list[str]
    description: str | None
    exception_of: str | None
    exception_subtype: str | None

    def to_dict(self) -> dict:
        raise NotImplementedError("draft.Rule.to_dict: contract B1")

    @classmethod
    def from_dict(cls, d: dict) -> "Rule":
        raise NotImplementedError("draft.Rule.from_dict: contract B1")


@dataclass(frozen=True)
class DraftProblem:
    part: str
    kind: str
    detail: str
    structural: bool


@dataclass(frozen=True)
class DraftWarning:
    chunk: str | None
    part: str
    kind: str
    detail: str

    def to_dict(self) -> dict:
        """{"stage": "stage1", "chunk", "part", "kind", "detail"} (a warnings.jsonl line)."""
        raise NotImplementedError("draft.DraftWarning.to_dict: contract B46")


@dataclass(frozen=True)
class Applied:
    o: "O"
    rules: list[Rule]
    warnings: list[DraftWarning]


class DraftError(Exception):
    problems: list[DraftProblem]

    def __init__(self, message: str = "", problems: list[DraftProblem] | None = None) -> None:
        super().__init__(message)
        self.problems = list(problems or [])


class DraftFormatError(DraftError):
    """Bad shape: the whole chunk is lost."""


def schema() -> dict:
    """The strict structured-output JSON schema of a draft (no chunk_id, every key required)."""
    raise NotImplementedError("draft.schema: contract B1")


def strip_runner_keys(d: dict) -> dict:
    """Copy of a raw draft with `broken` and `broken_reason` removed from every part."""
    raise NotImplementedError("draft.strip_runner_keys: contract B2")


def from_dict(obj: Any) -> Draft:
    """Lenient read; raises DraftFormatError on a bad shape."""
    raise NotImplementedError("draft.from_dict: contract B3")


def normalize_draft(draft: Draft, o: "O", rules: list[Rule] | None, chunk_id: str | None = None) -> tuple[Draft, list[DraftWarning]]:
    """The logged fix-ups of B38-B45. Never raises."""
    raise NotImplementedError("draft.normalize_draft: contract B38")


def validate_draft(obj: Any, o: "O", chunk: "Chunk | None", rules: list[Rule] | None) -> list[DraftProblem]:
    """Field problems of a raw draft: draft-format rules 1-6 and 8 only [S30]; [] when fine; never raises; rules=None skips cross-chunk checks."""
    raise NotImplementedError("draft.validate_draft: contract B9")


def merge(draft: Draft, o: "O", rules: list[Rule], chunk_id: str) -> Applied:
    """[S30] No checks. Grown copy of O and the rule list; writes the O stub record for a part with broken/broken_reason."""
    raise NotImplementedError("draft.merge: contract B36")


def apply_draft(draft: Draft, o: "O", rules: list[Rule], chunk_id: str) -> Applied:
    """[S30] normalize, validate, merge, ontology.validate; a new problem -> DraftError. Inputs are left unchanged. [A2-X7]"""
    raise NotImplementedError("draft.apply_draft: contract B37")


def render_question(item: Mapping) -> str:
    """The question text of a question item (B31)."""
    raise NotImplementedError("draft.render_question: contract B31")
