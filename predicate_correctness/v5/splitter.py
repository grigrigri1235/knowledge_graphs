"""Chunks and global sentence ids. Contract: splitter.md."""
from __future__ import annotations

from dataclasses import dataclass

_MAX_HEADING_WORDS = 10


@dataclass(frozen=True)
class Sentence:
    id: str  # "S1", "S2", ... over the whole policy
    text: str


@dataclass(frozen=True)
class Chunk:
    index: int  # 0-based, in policy order
    title: str  # heading text without `#`; "" for a chunk with no heading
    sentences: tuple[Sentence, ...]

    @property
    def id(self) -> str:
        """"C" + str(index + 1), e.g. "C7"."""
        raise NotImplementedError("splitter.Chunk.id: contract B1")

    @property
    def sentence_ids(self) -> tuple[str, ...]:
        """Ids of `sentences`, policy order."""
        raise NotImplementedError("splitter.Chunk.sentence_ids: contract B1")


def split(policy_text: str) -> list[Chunk]:
    """Policy text -> chunks with global sentence ids."""
    raise NotImplementedError("splitter.split: contract B1")


def numbered(chunks: list[Chunk]) -> str:
    """Chunks -> the text of policy.txt and of the Stage 1 user part."""
    raise NotImplementedError("splitter.numbered: contract B1")
