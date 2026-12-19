#!/usr/bin/env bash
# PreToolUse hook (Bash): block pytest run outside ~/.venvs/v5. Added 2026-12-19, Session C part 3 retro fix C3.
cmd=$(jq -r '.tool_input.command // ""')
if printf '%s' "$cmd" | grep -Eq '(^|[;&|(]|\$\()[[:space:]]*(pytest|python3?[[:space:]]+-m[[:space:]]+pytest)([[:space:]]|$)'; then
  echo "Blocked: pytest exists only in ~/.venvs/v5. Run: cd /home/azureuser/code_projects/predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/<file> -q" >&2
  exit 2
fi
exit 0
