#!/bin/bash
# G1: offline dev check, one backend, one run. Usage: g1.sh BACKEND [POLICY] RUNTAG   (from anywhere)
cd /home/azureuser/code_projects/predicate_correctness || exit 1
B=output/refactor_baseline
be=$1; if [ "$be" = fake ] || [ "$be" = count ]; then pol=$2; tag=$3; name=${be}_${pol}; extra="--policy $pol"; else tag=$2; name=$be; extra=""; fi
out=$B/g1_${name}_$tag
mkdir -p $out
s=$(date +%s)
PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 $HOME/venvs/tau-bench/bin/python -B -m v4.scoring.v4_offline_eval --backend $be $extra --workers 4 --out-dir $out > $out/stdout.log 2>&1
echo "rc $? $(( $(date +%s) - s ))s" >> $out/stdout.log
