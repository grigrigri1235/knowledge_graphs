# Brief: code skeleton, step 1f (Sonnet low)

Read `briefs/common.md` first. Paths: contracts in `RB/rebuild/contracts/`; code in `/home/azureuser/code_projects/predicate_correctness/v5/`.
Contracts v1 are frozen. Do not edit them. If one is unclear, report it.
The lead already wrote `v5/__init__.py` and `pyproject.toml`. Do not touch them.

## Do
For each module in your prompt, read its contract's `## Interface` (and `## Errors` for exception classes). Create the files `module_map.md` section 2 lists for it.
- Copy every public name: functions and methods with full type hints and the contract's docstring line, dataclasses, enums/Literals, exception classes, module constants with their values.
- Dataclasses, exception classes and constants are real code. Every function or method body is `raise NotImplementedError("<module>.<name>: contract B<n>")`.
- Imports: stdlib and other `v5.` modules only. Never import `vendor/`, `third_party/`, network or LLM libraries. Use `from __future__ import annotations` and `typing.TYPE_CHECKING` for cross-module types to avoid import cycles.
- No `__main__` logic beyond `raise NotImplementedError` (build, replay).
- Package dirs get an `__init__.py` that re-exports the Interface names.
## Check
Run `cd /home/azureuser/code_projects/predicate_correctness && ~/.venvs/v5/bin/python -c "import v5.<module>"` for each of your modules (stdlib-only imports, so this is $0). Fix import errors.
Budget under 60k tokens, under 6 minutes. Do not commit.
Reply in 3 lines: files written, import check result, contract lines you could not turn into a signature.
