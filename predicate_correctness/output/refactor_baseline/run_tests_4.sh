#!/bin/bash
# Same as v4/scripts/v4_run_tests_parallel.sh but 4 parallel and logs in a chosen dir. Usage: run_tests_4.sh OUTDIR
set -u
cd /home/azureuser/code_projects/predicate_correctness || exit 1
OUT=$1; mkdir -p "$OUT"; export OUT
PY=$HOME/venvs/tau-bench/bin/python; export PY
MODS=$(ls v4/tests/test_v4_*.py v3/tests/test_v3_*.py | sort -u | sed 's#/#.#g; s#\.py$##')
# also the no-gold test in v3
MODS="$MODS
v3.tests.test_no_gold_import"
MODS=$(echo "$MODS" | sort -u)
echo "$MODS" | xargs -P 4 -I{} bash -c '
  t0=$(date +%s)
  PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 timeout 3000 "$PY" -B -m unittest -v {} > "$OUT/{}.txt" 2>&1
  echo "{} exit $? $(( $(date +%s) - t0 ))s" >> "$OUT/summary.txt"'
sort -o "$OUT/summary.txt" "$OUT/summary.txt"
