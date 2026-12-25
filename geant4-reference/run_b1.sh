#!/bin/bash
# The 10 Geant4 runs of a later attempt at B1 (1, 2, ...), one after the other. Uses all 12 threads.
#   bash geant4-reference/run_b1.sh <attempt>
# Stopped in the middle? Start it again with the same attempt: it only does the missing runs.
# The runs of attempt 0 are finished (results/b1/geant4/run_50.json to run_59.json). This script never touches them.
set -eo pipefail   # no -u: the Geant4 startup file uses unset variables
attempt=$1
if ! [[ "$attempt" =~ ^[1-9][0-9]*$ ]]; then
  echo "give the attempt, a whole number from 1 up (attempt 0 is finished): bash geant4-reference/run_b1.sh <attempt>"; exit 1
fi
cd "$(dirname "$0")/.."
changed=$(git status --porcelain --untracked-files=all -- geant4-reference B1_TEST.md)   # only run committed code
if [ -n "$changed" ]; then echo "not committed, stopping:"; echo "$changed"; exit 1; fi
source ~/geant4/env.sh > /dev/null
set -x
cmake -S geant4-reference -B build/geant4-reference -DCMAKE_BUILD_TYPE=Release > /dev/null
cmake --build build/geant4-reference > /dev/null
set +x
out=results/b1/geant4/attempt_$attempt
mkdir -p "$out"
{ echo "commit $(git rev-parse HEAD)"; echo "program $(sha256sum build/geant4-reference/b1ref | cut -d' ' -f1)"; echo "started $(date -Is)"; } >> "$out/info.txt"
for run in 50 51 52 53 54 55 56 57 58 59; do
  file="$out/run_$run.json"
  if [ -e "$file" ]; then echo "$file is finished, skipping"; continue; fi
  ./build/geant4-reference/b1ref run 14000000 $((1000000 + 100 * attempt + run)) "$file.part" 12 | tail -1
  mv "$file.part" "$file"
done
echo "finished $(date -Is)" >> "$out/info.txt"
python3 geant4-reference/check_runs.py "$out"/run_5[0-9].json
