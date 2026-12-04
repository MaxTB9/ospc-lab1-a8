#!/bin/bash
# Written with Claude (Anthropic). Main prompt: "Write job 1 of my Phase 2: on one node and
# in one job, strong and weak scaling of the process pool and of the threads version side
# by side for every worker count, with the sequential no-pool run as the baseline, on the
# toy or the Toronto instance, then both versions at 32 workers under /usr/bin/time -v; the
# one-core race only when asked (RACE=1)." Reviewed and owned by Maximiliano.
#
# Submit from the project/ folder:   sbatch jobs/threads.sbatch
# Small test on Toronto (a few minutes, 4 physical cores; data in project/data/toronto):
#   INSTANCE=toronto WORKERS="1 2 4" OSW=4 REPEATS=1 RUNS=64 PER_WORKER=8 STEPS=100000 sbatch -c 8 --time=00:20:00 jobs/threads.sbatch
# Full Toronto job: submit it with an honest --time, your estimate x 1.5. The 01:30:00
# below was sized for the toy instance and is too short for Toronto.
#   INSTANCE=toronto RUNS=1024 STEPS=1000000 PER_WORKER=128 sbatch --time=03:00:00 jobs/threads.sbatch
# Estimate (not measured): 0.147 s per Toronto run at 1,000,000 steps (job 42254, one
# repeat) gives about 1.5 h if threads scale like the pool and about 2 h if threads stop
# near 6x; 2 h x 1.5 = 3 h. If the small test shows threads far behind the pool at 4,
# ask for more (05:00:00).
#
# Checksums. Rule: in one job, the workers=0 line and every strong-scaling line, pool and
# threads, show ONE checksum; in weak scaling, pool and threads agree for each count.
# Known anchors:
#   toy, 256 runs x 100,000 steps:        3230756977
#   toy, 4,096 runs x 100,000 steps:      1499360352
#   Toronto uta-s-92, 64 runs x 1,000,000 steps: 1380595238 (Máté's job 42254)
# Other sizes have no anchor yet: use the rule. Rows in a full job: the strong pool file
# has 40 (the sequential run and 7 worker counts, x 5 repeats), the strong threads file 35.
#
# Why one job: pool and threads run on the same node in the same minutes, so they can be
# compared (Lecture 16, slide 6; Lecture 19, slide 27). 64 CPUs = 32 physical cores
# (Slurm counts each hardware thread as a CPU), so 1 to 32 workers sit on distinct cores
# and 64 shows the effect of hardware threads.
#SBATCH --job-name=ospc-threads
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=64
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --output=results/slurm-%j.out

set -euo pipefail

# Sizes, changeable from the command line (sbatch passes environment variables on).
WORKERS=${WORKERS:-"1 2 4 8 16 32 64"}   # worker (or thread) counts; never 0 (see part 1)
REPEATS=${REPEATS:-5}                     # brief 3.5: at least 5 repeats per configuration
RUNS=${RUNS:-4096}                        # strong scaling: annealing runs per batch
STEPS=${STEPS:-100000}                    # steps per run
PER_WORKER=${PER_WORKER:-128}             # weak scaling: runs = PER_WORKER x workers
OSW=${OSW:-32}                            # workers for the /usr/bin/time -v runs
INSTANCE=${INSTANCE:-toy}                 # toy | toronto (the same names as scaling.sbatch)
DATA_DIR=${DATA_DIR:-../data/toronto}     # seen from src/
TORONTO_NAME=${TORONTO_NAME:-uta-s-92}
RACE=${RACE:-0}                           # 1 = also run part 0 (the race is Zhenyang's job now)
RACE_RUNS=${RACE_RUNS:-5}                 # runs per version in the one-core race

# The same instance options for every runner.py, run_threads.py and bench_kernel.py call.
INSTANCE_ARGS=(--instance "$INSTANCE" --data-dir "$DATA_DIR" --toronto-name "$TORONTO_NAME")

cd "${SLURM_SUBMIT_DIR:-.}/src"
# shellcheck source=jobs/common.sh
. ../jobs/common.sh

JOB=${SLURM_JOB_ID:-local}
mkdir -p ../results
RACE_CSV="../results/threads-$JOB-race.csv"
STRONG_POOL="../results/threads-$JOB-strong-pool.csv"
STRONG_THREADS="../results/threads-$JOB-strong-threads.csv"
WEAK_POOL="../results/threads-$JOB-weak-pool.csv"
WEAK_THREADS="../results/threads-$JOB-weak-threads.csv"
SCRATCH=$(mktemp -d)                      # warm-up and /usr/bin/time CSVs, deleted at the end
trap 'rm -rf "$SCRATCH"' EXIT

echo "workers=$WORKERS repeats=$REPEATS runs=$RUNS steps=$STEPS per_worker=$PER_WORKER osw=$OSW race=$RACE race_runs=$RACE_RUNS"
echo "instance=$INSTANCE toronto_name=$TORONTO_NAME data_dir=$DATA_DIR"
for w in $WORKERS $OSW; do
    if [ "$w" -eq 0 ]; then echo "ERROR: 0 in WORKERS or OSW; the sequential run is its own line in part 1" >&2; exit 1; fi
    if [ "$w" -gt "$JOB_CPUS" ]; then echo "WARNING: $w workers but only $JOB_CPUS CPUs" >&2; fi
done

if [ "$RACE" = 1 ]; then
    echo "== part 0: one-core race, plain Python, NumPy and Numba, $REPEATS repeats of $RACE_RUNS runs =="
    for r in $(seq 0 $((REPEATS - 1))); do
        # An empty cache folder for each repeat, so Numba's first call includes compiling.
        mkdir "$SCRATCH/numba-cache-$r"
        NUMBA_CACHE_DIR="$SCRATCH/numba-cache-$r" python bench_kernel.py --versions python,numpy,numba \
            --runs "$RACE_RUNS" --steps "$STEPS" --repeat "$r" "${INSTANCE_ARGS[@]}" --out "$RACE_CSV"
    done
else
    echo "skipped part 0: the one-core race comes from Zhenyang's job (RACE=1 runs it here)"
fi

# One tiny run puts the compiled kernel into Numba's normal cache, so no worker compiles.
# The toy instance is enough: Toronto uses the same array types, so the same compiled code.
# Its output line is hidden, so every threads= line below belongs to a measurement.
python run_threads.py --threads 1 --repeats 1 --runs 1 --steps 1000 --out "$SCRATCH/warm.csv" > /dev/null

echo "== part 1: strong scaling, $RUNS runs: the sequential run, then pool and threads alternate for every count =="
# The baseline: the same runs in one process, no pool (runner.py --workers 0, Máté's).
# Its row goes into the strong pool file with workers=0. run_threads.py has no 0.
python runner.py --workers 0 --repeats "$REPEATS" --runs "$RUNS" --steps "$STEPS" "${INSTANCE_ARGS[@]}" --out "$STRONG_POOL"
for w in $WORKERS; do
    python runner.py --workers "$w" --repeats "$REPEATS" --runs "$RUNS" --steps "$STEPS" "${INSTANCE_ARGS[@]}" --out "$STRONG_POOL"
    python run_threads.py --threads "$w" --repeats "$REPEATS" --runs "$RUNS" --steps "$STEPS" "${INSTANCE_ARGS[@]}" --out "$STRONG_THREADS"
done

echo "== part 2: weak scaling, $PER_WORKER runs per worker =="
for w in $WORKERS; do
    python runner.py --workers "$w" --repeats "$REPEATS" --runs $((PER_WORKER * w)) --steps "$STEPS" "${INSTANCE_ARGS[@]}" --out "$WEAK_POOL"
    python run_threads.py --threads "$w" --repeats "$REPEATS" --runs $((PER_WORKER * w)) --steps "$STEPS" "${INSTANCE_ARGS[@]}" --out "$WEAK_THREADS"
done

echo "== part 3: operating-system counters at $OSW workers (system time, context switches, page faults, peak memory) =="
if [ -x /usr/bin/time ]; then
    echo "-- /usr/bin/time -v, pool, $OSW workers --"
    /usr/bin/time -v python runner.py --workers "$OSW" --repeats 1 --runs "$RUNS" --steps "$STEPS" "${INSTANCE_ARGS[@]}" --out "$SCRATCH/os-pool.csv"
    echo "-- /usr/bin/time -v, threads, $OSW threads --"
    /usr/bin/time -v python run_threads.py --threads "$OSW" --repeats 1 --runs "$RUNS" --steps "$STEPS" "${INSTANCE_ARGS[@]}" --out "$SCRATCH/os-threads.csv"
else
    echo "skipped part 3: /usr/bin/time not found"
fi

echo "node load at the end: $(cut -d' ' -f1-3 /proc/loadavg)"
echo "done: ../results/threads-$JOB-*.csv"
