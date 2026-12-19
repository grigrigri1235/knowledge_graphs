"""Build driver: python -m v5.build."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class BuildConfig:
    domain: str
    out_dir: Path
    policy_path: Path | None = None
    env_root: Path | None = None
    tags_path: Path | None = None
    backend: str = "file"  # "file" | "canned" | "real"
    drafts_dir: Path | None = None
    max_stub_rate: float = 10.0  # percent
    smoke: bool = False


@dataclass(frozen=True)
class BuildResult:
    exit_code: int  # 0, 1, 2, 3, 5 or 6
    summary: dict


class BuildArgError(ValueError):
    """Bad command-line value."""


def run_build(cfg: BuildConfig) -> BuildResult:
    """Run the whole build; never raises for build faults, returns the exit code."""
    raise NotImplementedError("build.run_build: contract B1")


def parse_args(argv: Sequence[str]) -> BuildConfig:
    """Parse and check flags; raise BuildArgError on any bad value."""
    raise NotImplementedError("build.parse_args: contract B1")


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry: parse_args, run_build, print the report lines, return the exit code."""
    raise NotImplementedError("build.main: contract B1")


if __name__ == "__main__":
    raise NotImplementedError("build.__main__: contract B1")
