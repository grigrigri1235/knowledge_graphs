#!/bin/bash
# G2: online metrics + independent recompute + compare-points + report, for B1v4 B2v4 B3v4 Hv4, into output/refactor_baseline/g2_<RUN>/
# Usage: g2.sh RUNTAG   (reads existing run folders under output/eval_v4/, writes only under the baseline dir)
cd /home/azureuser/code_projects/predicate_correctness || exit 1
O=output/refactor_baseline/g2_$1; mkdir -p $O
PY=$HOME/venvs/tau-bench/bin/python
E=output/eval_v4
declare -A RUN=([B1v4]=B1v4_20261024T101513Z_733d6495 [B2v4]=B2v4_20261024T084752Z_bc5a159d [B3v4]=B3v4_20261024T084809Z_7a13130e [Hv4]=Hv4_20261024T084820Z_e597371c)
declare -A BASE=([B2v4]=output/eval_v3/B2/B2_20261023T155537Z_c842d895 [B3v4]=output/eval_v3/B3/B3_20261023T190740Z_9bf882c0)
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
for s in B1v4 B2v4 B3v4 Hv4; do
  r=${RUN[$s]}; b=${BASE[$s]:+--baseline ${BASE[$s]}}
  t0=$(date +%s)
  $PY -B -m v4.scoring.v4_online_metrics run --run-dir $E/$s/$r $b --out $O/${s}_metrics.json --out-md $O/${s}_metrics.md > $O/${s}_metrics.log 2>&1; echo "metrics rc $? $(( $(date +%s)-t0 ))s" >> $O/${s}_metrics.log
  t0=$(date +%s)
  $PY -B -m v4.tests.audit_v4_online_recompute --run-dir $E/$s/$r --out $O/${s}_recompute.json > $O/${s}_recompute.log 2>&1; echo "recompute rc $? $(( $(date +%s)-t0 ))s" >> $O/${s}_recompute.log
  $PY -B -m v4.scoring.v4_online_metrics compare-points --metrics $O/${s}_metrics.json --recompute $O/${s}_recompute.json --out $O/${s}_points.json > $O/${s}_points.log 2>&1; echo "points rc $?" >> $O/${s}_points.log
done
t0=$(date +%s)
$PY -B -m v4.scoring.v4_report --metrics $O/B2v4_metrics.json --metrics $O/B3v4_metrics.json --metrics $O/Hv4_metrics.json \
  --recompute B2v4=$O/B2v4_recompute.json --recompute B3v4=$O/B3v4_recompute.json --recompute Hv4=$O/Hv4_recompute.json \
  --out-dir $O/report --overwrite > $O/report.log 2>&1; echo "report rc $? $(( $(date +%s)-t0 ))s" >> $O/report.log
