"""Tag intake (table, tagger, none), tagger prompt, strict answer parse. Contract: tagger.md."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v5.backends import Backend

TAGGER_SYSTEM: str = (
    "Tag each tool by what its call does.\n"
    "Answer with one JSON object {\"tools\": [...]}, one row per tool. "
    "Each row has exactly the five keys tool, tag, target_arg, target_type, reason. "
    "tag is one of read, update, create, unclear.\n"
    "Adding a record under a parent is `create`, even if the parent's id is an argument.\n"
    "Give target_type as the kind of row the call changes.\n"
    "A call that sends, notifies or pays outside the system is a change, not a read.\n"
)


@dataclass(frozen=True)
class Tag:
    tag: str | None  # tagger path: "read"|"update"|"create"|"unclear". Table path: text as given, or None
    target_arg: object
    target_type: object
    reason: object


@dataclass
class TagResult:
    source: str  # "table" | "tagger" | "none"
    tags: dict[str, Tag]  # key = REAL tool name
    log: list[str]
    request: dict | None = None  # tagger path only
    answer: str | None = None  # tagger path only


class TaggerError(ValueError):
    """Malformed tool_schemas only."""


def get_tags(domain: str, tool_schemas: list[dict], *, table: dict | None = None,
             backend: Backend | None = None) -> TagResult:
    """Table if given, else one backend call with key 'tag_<domain>', else no tags."""
    raise NotImplementedError("tagger.get_tags: contract B1")


def tagger_request(tool_schemas: list[dict]) -> dict:
    """Build the request dict {"system": TAGGER_SYSTEM, "user": <tool list JSON text>}; deterministic."""
    raise NotImplementedError("tagger.tagger_request: contract B12")


def parse_answer(answer: str, tool_names: list[str]) -> tuple[dict[str, Tag], list[str]]:
    """Strict parse of one tagger answer into complete tags and log lines. Never raises on bad content."""
    raise NotImplementedError("tagger.parse_answer: contract B16")
