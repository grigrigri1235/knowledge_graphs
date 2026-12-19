"""Stage 2: compile rules, facts, questions and the rule table (no model calls)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v5.draft import Rule
    from v5.ontology import O
    from v5.splitter import Chunk


@dataclass(frozen=True)
class Drop:
    rule_id: str  # readable id, e.g. "C3.r5"
    chunk: str
    reason: str  # one of REASONS


@dataclass(frozen=True)
class Stub:
    name: str
    reason: str
    counts_in_rate: bool


@dataclass
class Compiled:
    o: "O"
    policy_text: str
    rule_set: dict
    facts: dict
    questions: dict
    rule_table: dict
    drops: list[Drop]
    stubs: list[Stub]
    warnings: list[dict]


@dataclass(frozen=True)
class Bind:
    via: str  # "arg" | "fk"
    arg: str
    field: str | None


REASONS = ("unknown sentence id", "broken exception", "unknown action",
           "respond rule names a Stage 2 stub", "respond rule names a stub")


class Stage2Error(Exception):
    """Fixpoint cap hit, or input broken beyond a drop."""


class CompiledFormatError(Exception):
    """Missing file, bad JSON, wrong top shape."""

    problems: list[str]


def compile(o: "O", rules: "list[Rule]", chunks: "list[Chunk]", *,
            warnings: list[dict] | None = None) -> Compiled:
    """Fold, drop, compile, fill bookkeeping. Never evaluates, never calls a model. Raises Stage2Error on an internal fault."""
    raise NotImplementedError("stage2.compile: contract B1")


def check(c: Compiled) -> list[str]:
    """Cross-file consistency problems; [] when fine. Never raises."""
    raise NotImplementedError("stage2.check: contract B1")


def write(c: Compiled, out_dir: Path) -> list[Path]:
    """Write the six files (also when check() has problems). Does not delete other files."""
    raise NotImplementedError("stage2.write: contract B1")


def load(out_dir: Path) -> Compiled:
    """Read the six files into a Compiled (drops/stubs/warnings empty). Raises CompiledFormatError."""
    raise NotImplementedError("stage2.load: contract B1")


def bind_sources(o: "O", action: str, type_name: str) -> list[Bind]:
    """The rows a bare db_field/subtype of type_name can bind to at action: [] none, 1 ok, 2+ ambiguous."""
    raise NotImplementedError("stage2.bind_sources: contract B1")


__all__ = ["Drop", "Stub", "Compiled", "Bind", "REASONS", "Stage2Error",
           "CompiledFormatError", "compile", "check", "write", "load", "bind_sources"]
