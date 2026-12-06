#!/bin/bash -l
# Written with help of Claude (Anthropic). Main prompt: "Write jobs/race.sbatch: one pinned core,
# run bench_kernel.py for python, numpy and numba on Toronto with an empty Numba cache for
# each repeat, 5 repeats, one CSV." Reviewed and owned by Zhenyang.
#SBATCH --job-name=ospc-race
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=02:00:00
#SBATCH --output=results/slurm-%j.out
set -euo pipefail
REPEATS=${REPEATS:-5}; RUNS=${RUNS:-5}; STEPS=${STEPS:-1500000}
INSTANCE=${INSTANCE:-toronto}; DATA_DIR=${DATA_DIR:-../data/toronto}; TORONTO_NAME=${TORONTO_NAME:-uta-s-92}
cd "${SLURM_SUBMIT_DIR:-.}/src"
. ../jobs/common.sh
OUT="../results/race-${SLURM_JOB_ID:-local}.csv"
SCRATCH=$(mktemp -d); trap 'rm -rf "$SCRATCH"' EXIT
for r in $(seq 0 $((REPEATS - 1))); do
  mkdir "$SCRATCH/numba-cache-$r"
  NUMBA_CACHE_DIR="$SCRATCH/numba-cache-$r" python bench_kernel.py --versions python,numpy,numba \
    --runs "$RUNS" --steps "$STEPS" --repeat "$r" --instance "$INSTANCE" \
    --data-dir "$DATA_DIR" --toronto-name "$TORONTO_NAME" --out "$OUT"
done
echo "done: $OUT"
