#!/usr/bin/env bash
# Usage: scripts/new_failures.sh [path]  (default tests/v5)
# Prints counts, then failures not in tests/v5/known_failures.txt. Exit 1 if any.
cd "$(dirname "$0")/.." || exit 2
target="${1:-tests/v5}"
out=$(~/.venvs/v5/bin/python -m pytest "$target" -q -rf 2>&1)
echo "$out" | tail -n 1
for k in passed skipped failed error; do
  n=$(echo "$out" | tail -n 1 | grep -oE "[0-9]+ $k" | grep -oE '^[0-9]+'); echo "$k: ${n:-0}"
done
known=$(grep -vE '^\s*(#|$)' tests/v5/known_failures.txt)
new=$(echo "$out" | grep -E '^(FAILED|ERROR) ' | sed -E 's/^(FAILED|ERROR) //; s/ - .*$//' | sort -u | grep -vxF -f <(echo "$known") )
if [ -n "$new" ]; then echo "NEW FAILURES:"; echo "$new"; exit 1; fi
echo "no new failures"
