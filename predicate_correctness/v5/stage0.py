"""Stage 0: build O from DB tables, tool schemas and tags. Contract: stage0.md."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v5.envload import DomainInputs
    from v5.ontology import O
    from v5.tagger import TagResult

FALLBACK_EVENTS: frozenset[str] = frozenset(
    {"row_ignored", "table_key_ignored", "tool_unclear", "answer_unusable"}
)


class Stage0Error(ValueError):
    problems: list[str]


def build_o(inputs: DomainInputs, tags: TagResult) -> tuple[O, list[str]]:
    """Make O and the Stage 0 log lines (tagger lines first). Deterministic. Raises Stage0Error on bad inputs."""
    raise NotImplementedError("stage0.build_o: contract B1")
