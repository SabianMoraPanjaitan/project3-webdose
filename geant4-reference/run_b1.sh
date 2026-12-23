#!/bin/bash
# The 10 final Geant4 runs of B1, one after the other. Uses all 12 threads.
#   bash geant4-reference/run_b1.sh
set -eo pipefail   # no -u: the Geant4 startup file uses unset variables
cd "$(dirname "$0")/.."
source ~/geant4/env.sh > /dev/null
set -x
[ -z "$(git status --porcelain -- geant4-reference/b1ref.cc B1_TEST.md)" ]   # only run committed code
cmake -S geant4-reference -B build/geant4-reference -DCMAKE_BUILD_TYPE=Release > /dev/null
cmake --build build/geant4-reference > /dev/null
set +x
out=results/b1/geant4
mkdir -p "$out"
if ls "$out"/run_*.json > /dev/null 2>&1; then echo "there are already runs in $out, stopping"; exit 1; fi
{ echo "commit $(git rev-parse HEAD)"; echo "program $(sha256sum build/geant4-reference/b1ref | cut -d' ' -f1)"; echo "started $(date -Is)"; } > "$out/info.txt"
for run in 50 51 52 53 54 55 56 57 58 59; do
  ./build/geant4-reference/b1ref run 14000000 $((1000000 + run)) "$out/run_$run.json" 12 | tail -1
done
echo "finished $(date -Is)" >> "$out/info.txt"
python3 geant4-reference/check_runs.py "$out"/run_*.json
