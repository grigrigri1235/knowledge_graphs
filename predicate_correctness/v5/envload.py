"""Read DB tables, tool schemas, policy and env tool code. Contract: envload.md."""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import sys
import types
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_DOMAIN_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_POLICY_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"
_STUBBED = ("tau_bench", "tau_bench.envs", "tau_bench.envs.tool")


class EnvLoadError(Exception):
    """Any load error except "no package"."""


@dataclass(frozen=True)
class DomainInputs:
    domain: str
    policy_text: str  # file text, unchanged
    has_package: bool  # False only when envs/<domain>/ does not exist
    tables: dict[str, dict[str, Any]]  # stem -> {key: record}; {} when no package
    tool_schemas: list[dict[str, Any]]  # get_info() dicts; [] when no package
    _tools: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def fresh_db(self) -> dict[str, dict[str, Any]]:
        """New deep copy of the start data each call; the caller owns it."""
        return copy.deepcopy(self.tables)

    def run_tool(self, db: dict, real_name: str, args: dict) -> Any:
        """Run the named tool on db in place; return the output text; never raises for a bad tool."""
        cls = self._tools.get(real_name)
        if cls is None:
            return f"Unknown action {real_name}"
        try:
            return cls.invoke(data=db, **args)
        except Exception as e:  # noqa: BLE001 - the env reports any tool failure as text
            return f"Error: {e}"


def _make_stubs() -> dict[str, types.ModuleType]:
    pkg = types.ModuleType("tau_bench")
    envs = types.ModuleType("tau_bench.envs")
    tool = types.ModuleType("tau_bench.envs.tool")

    class Tool:  # base class only
        pass

    tool.Tool = Tool
    pkg.envs = envs
    envs.tool = tool
    return {"tau_bench": pkg, "tau_bench.envs": envs, "tau_bench.envs.tool": tool}


def _check_info(info: Any, path: Path) -> None:
    ok = isinstance(info, dict) and info.get("type") == "function"
    if ok:
        fn = info.get("function")
        ok = (isinstance(fn, dict) and isinstance(fn.get("name"), str)
              and bool(fn["name"])
              and "description" in fn and isinstance(fn.get("parameters"), dict))
    if not ok:
        raise EnvLoadError(f"bad get_info() shape in {path}")


def _load_tool_file(path: Path, idx: int) -> tuple[dict[str, Any], Any]:
    modname = f"_v5_envtool_{idx}_{path.stem}"
    try:
        spec = importlib.util.spec_from_file_location(modname, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except (Exception, SystemExit) as e:
        raise EnvLoadError(f"cannot load tool file {path}: {e}") from e
    classes = [v for v in vars(mod).values()
               if isinstance(v, type) and v.__module__ == modname
               and callable(getattr(v, "get_info", None)) and callable(getattr(v, "invoke", None))]
    if len(classes) != 1:
        raise EnvLoadError(f"{path}: expected exactly one Tool class, found {len(classes)}")
    cls = classes[0]
    try:
        info = cls.get_info()
    except Exception as e:  # noqa: BLE001
        raise EnvLoadError(f"get_info() failed in {path}: {e}") from e
    _check_info(info, path)
    return info, cls


def _load_tools(tools_dir: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not tools_dir.is_dir():
        raise EnvLoadError(f"tools dir missing: {tools_dir}")
    files = sorted((p for p in tools_dir.glob("*.py") if p.is_file() and p.name != "__init__.py"),
                   key=lambda p: p.stem)
    if not files:
        raise EnvLoadError(f"no tool files in {tools_dir}")
    saved = {k: sys.modules.get(k) for k in _STUBBED}
    schemas: list[dict[str, Any]] = []
    tools: dict[str, Any] = {}
    try:
        sys.modules.update(_make_stubs())
        for i, p in enumerate(files):
            info, cls = _load_tool_file(p, i)
            name = info["function"]["name"]
            if name in tools:
                raise EnvLoadError(f"duplicate tool name {name!r} in {p}")
            schemas.append(info)
            tools[name] = cls
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return schemas, tools


def _load_tables(data_dir: Path) -> dict[str, dict[str, Any]]:
    if not data_dir.is_dir():
        raise EnvLoadError(f"data dir missing: {data_dir}")
    files = sorted((p for p in data_dir.glob("*.json") if p.is_file()), key=lambda p: p.stem)
    if not files:
        raise EnvLoadError(f"no json files in {data_dir}")
    tables: dict[str, dict[str, Any]] = {}
    for p in files:
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise EnvLoadError(f"cannot read {p}: {e}") from e
        if not isinstance(obj, dict):
            raise EnvLoadError(f"top level is not an object: {p}")
        tables[p.stem] = obj
    return tables


def load_domain(domain: str, *, env_root: Path | None = None,
                policy_path: Path | None = None) -> DomainInputs:
    """Read policy, tables, tool schemas and tool code once; return everything frozen."""
    if not isinstance(domain, str) or not _DOMAIN_RE.fullmatch(domain):
        raise EnvLoadError(f"bad domain name: {domain!r}")
    pp = Path(policy_path) if policy_path is not None else _POLICY_DIR / f"{domain}_wiki.txt"
    try:
        with open(pp, "r", encoding="utf-8", newline="") as f:
            policy_text = f.read()
    except (OSError, ValueError) as e:
        raise EnvLoadError(f"cannot read policy {pp}: {e}") from e

    if env_root is None:
        env = os.environ.get("TAU_BENCH_DIR")
        if not env:
            raise EnvLoadError("TAU_BENCH_DIR not set")
        env_root = Path(env)
    env_root = Path(env_root)
    if not env_root.is_dir():
        raise EnvLoadError(f"env root is not a directory: {env_root}")

    pkg = env_root / domain
    if not os.path.lexists(pkg):
        return DomainInputs(domain, policy_text, False, {}, [])
    if not pkg.is_dir():
        raise EnvLoadError(f"not a directory: {pkg}")
    tables = _load_tables(pkg / "data")
    schemas, tools = _load_tools(pkg / "tools")
    return DomainInputs(domain, policy_text, True, tables, schemas, tools)
