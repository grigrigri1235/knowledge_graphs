#!/bin/bash
B=/home/azureuser/code_projects/predicate_correctness/output/refactor_baseline
for spec in "saved run1" "count yes run1" "fake yes run1" "fake unclear run1" "standin run2" "saved run2" "count yes run2" "fake yes run2" "fake unclear run2"; do
  $B/g1.sh $spec
done
echo CHAIN_DONE > $B/g1_chain.done
