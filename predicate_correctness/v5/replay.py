"""Offline driver over saved conversations (python -m v5.replay)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v5.envload import DomainInputs
    from v5.guard import Guard
    from v5.ontology import O
    from v5.state import StateSource


class ReplayError(Exception): ...


@dataclass(frozen=True)
class SavedConv:
    id: str
    domain: str
    task_index: int | None
    messages: list[dict]


@dataclass(frozen=True)
class Select:
    limit: int | None = None
    tasks: tuple[int, ...] | None = None
    arms: tuple[str, ...] = ("none",)


@dataclass
class ReplayResult:
    out_dir: str
    conversations: int
    checks: int
    decisions: dict[str, int]
    pending_keys: list[str]
    error_rows: int
    mismatches: list[str]
    exit_code: int


def load_saved(path: str, *, select: Select | None = None) -> list[SavedConv]:
    """Read episodes.jsonl files."""
    raise NotImplementedError("replay.load_saved: contract Interface")


def replay(convs: list[SavedConv], guard: "Guard", *, out_dir: str,
           expect: dict | None = None) -> ReplayResult:
    """Run every check, write files."""
    raise NotImplementedError("replay.replay: contract Interface")


def check_expectations(rows: list[dict], expect: dict) -> list[str]:
    """[] = all met."""
    raise NotImplementedError("replay.check_expectations: contract Interface")


def bind_live(inputs: "DomainInputs", o: "O", env: object) -> "StateSource":
    """Online seam: live-DB state source."""
    raise NotImplementedError("replay.bind_live: contract S48")


def main(argv: list[str] | None = None) -> int:
    """CLI, returns exit code."""
    raise NotImplementedError("replay.main: contract CLI")


if __name__ == "__main__":
    raise NotImplementedError("replay.__main__: contract CLI")
