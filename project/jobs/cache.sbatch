#!/bin/bash
# Written with Claude (Anthropic). Main prompt: "Write job 2 of my Phase 2: the cache
# experiment of Lecture 16 (one run alone, then among all the workers) for shared and
# private copies of the graph, int32 and int64, on two generated sizes larger than one
# core's L2 cache, 1 to 64 workers, in one job on one node." Reviewed and owned by
# Maximiliano.
#
# Submit from the project/ folder:   sbatch jobs/cache.sbatch
# Small test (a few minutes, 4 physical cores):
#   WORKERS="1 4" PER_WORKER=8 REPEATS=1 SIZES="2419:30029:42" sbatch -c 8 --time=00:10:00 jobs/cache.sbatch
#   cache_experiment.py stops with an error if the four variants do not end with the
#   same timetables, so a run that reaches the "done" line has passed that check.
#
# A size is exams:students:slots for src/generator.py ("toy" also works).
#   2419:30029:42    the size of the largest Toronto case: graph 1.8 MiB (int32), more than a core's 1 MiB L2
#   5000:100000:42   stress size: graph 6 MiB (int32), 12 MiB (int64); a few private int64 copies pass one 32 MiB L3
# Every worker does PER_WORKER runs at every count, so "alone" and "among n" are the
# same task (Lecture 16, slides 16 and 17).
#
# Time: always submit with an honest --time, your estimate x 1.5. The default run (two
# generated sizes, 4 variants, 1 to 64 workers, 32 runs per worker, 5 repeats) is
# estimated, not measured, at 10 to 25 min, so the 01:30:00 below covers it. Bigger
# sizes or more steps: scale the estimate and pass --time on the sbatch line.
#SBATCH --job-name=ospc-cache
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=64
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --output=results/slurm-%j.out

set -euo pipefail

WORKERS=${WORKERS:-"1 2 4 8 16 32 64"}
PER_WORKER=${PER_WORKER:-32}              # runs per worker
STEPS=${STEPS:-100000}                    # steps per run
REPEATS=${REPEATS:-5}                     # brief 3.5: at least 5 repeats per configuration
SIZES=${SIZES:-"2419:30029:42 5000:100000:42"}

cd "${SLURM_SUBMIT_DIR:-.}/src"
# shellcheck source=jobs/common.sh
. ../jobs/common.sh

JOB=${SLURM_JOB_ID:-local}
mkdir -p ../results
OUT="../results/cache-$JOB.csv"
WLIST=$(echo "$WORKERS" | tr ' ' ',')

echo "workers=$WLIST per_worker=$PER_WORKER steps=$STEPS repeats=$REPEATS sizes=$SIZES"
for w in $WORKERS; do
    if [ "$w" -gt "$JOB_CPUS" ]; then echo "WARNING: $w workers but only $JOB_CPUS CPUs" >&2; fi
done

for size in $SIZES; do
    if [ "$size" = "toy" ]; then
        echo "== cache experiment: toy instance =="
        python cache_experiment.py --workers "$WLIST" --per-worker "$PER_WORKER" --steps "$STEPS" \
            --repeats "$REPEATS" --instance toy --out "$OUT"
    else
        exams=$(echo "$size" | cut -d: -f1)
        students=$(echo "$size" | cut -d: -f2)
        slots=$(echo "$size" | cut -d: -f3)
        echo "== cache experiment: generated, $exams exams, $students students, $slots slots =="
        python cache_experiment.py --workers "$WLIST" --per-worker "$PER_WORKER" --steps "$STEPS" \
            --repeats "$REPEATS" --instance generated --exams "$exams" --students "$students" \
            --slots "$slots" --out "$OUT"
    fi
done

echo "node load at the end: $(cut -d' ' -f1-3 /proc/loadavg)"
echo "done: $OUT"
