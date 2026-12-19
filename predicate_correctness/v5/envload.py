"""Read DB tables, tool schemas, policy and env tool code. Contract: envload.md."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


class EnvLoadError(Exception):
    """Any load error except "no package"."""


@dataclass(frozen=True)
class DomainInputs:
    domain: str
    policy_text: str  # file text, unchanged
    has_package: bool  # False only when envs/<domain>/ does not exist
    tables: dict[str, dict[str, Any]]  # stem -> {key: record}; {} when no package
    tool_schemas: list[dict[str, Any]]  # get_info() dicts; [] when no package

    def fresh_db(self) -> dict[str, dict[str, Any]]:
        """New deep copy of the start data each call; the caller owns it."""
        raise NotImplementedError("envload.DomainInputs.fresh_db: contract B3")

    def run_tool(self, db: dict, real_name: str, args: dict) -> Any:
        """Run the named tool on db in place; return the output text; never raises for a bad tool."""
        raise NotImplementedError("envload.DomainInputs.run_tool: contract B3")


def load_domain(domain: str, *, env_root: Path | None = None,
                policy_path: Path | None = None) -> DomainInputs:
    """Read policy, tables, tool schemas and tool code once; return everything frozen."""
    raise NotImplementedError("envload.load_domain: contract B3")
