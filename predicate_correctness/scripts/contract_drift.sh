#!/usr/bin/env bash
# Usage: predicate_correctness/scripts/contract_drift.sh [base]
# Checks each commit in base..HEAD that changes predicate_correctness/v5/.
# Silent if it also changes RB/contracts/ or RB/amendments.md.
# DECLARED <sha> <subject>: no contract change, message has "No-contract:".
# MISSING <sha> <subject>: no contract change, no declaration.
# Exit 1 if any MISSING. Exit 2 if the base is missing or bad.
# Default base: the sha in RB/session_c/spec_audit/drift_base.txt.
# Merges are skipped. Tests live in predicate_correctness/tests/, so they are out.
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2
RB=v5_architechture/rule_building/rebuild
base="${1:-$(head -n 1 "$RB/session_c/spec_audit/drift_base.txt" 2>/dev/null)}"
[ -n "$base" ] || { echo "no base: pass one or write $RB/session_c/spec_audit/drift_base.txt" >&2; exit 2; }
git rev-parse -q --verify "$base^{commit}" >/dev/null || { echo "bad base: $base" >&2; exit 2; }
miss=0
for sha in $(git rev-list --reverse --no-merges --full-history "$base..HEAD" -- predicate_correctness/v5/); do
  subj=$(git log -1 --format=%s "$sha")
  if git diff-tree --no-commit-id --name-only -r "$sha" -- "$RB/contracts/" "$RB/amendments.md" | grep -q .; then
    continue
  elif git log -1 --format=%B "$sha" | grep -q 'No-contract:'; then
    echo "DECLARED ${sha:0:7} $subj"
  else
    echo "MISSING ${sha:0:7} $subj"; miss=1
  fi
done
exit "$miss"
