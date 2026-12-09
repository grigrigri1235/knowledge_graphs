#!/bin/bash
# G1b: message check (all development checks), outputs in OUTDIR. Usage: g1b.sh RUNTAG
cd /home/azureuser/code_projects/predicate_correctness || exit 1
out=output/refactor_baseline/g1b_$1; mkdir -p $out; s=$(date +%s)
PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 $HOME/venvs/tau-bench/bin/python -B output/refactor_baseline/g1b_wrapper.py $out --all > $out/stdout.log 2>&1
echo "rc $? $(( $(date +%s) - s ))s" >> $out/stdout.log
