#!/bin/bash -l
# Written with Claude (Anthropic). Main prompt: "Write the Slurm job that runs the cProfile
# of the sequential baseline on the cluster, one CPU, node and job ID in the output."
# Reviewed and owned by Máté.
#
# Run from the project/ folder:   sbatch jobs/profile.sbatch
# One CPU is enough: this is a SEQUENTIAL profile (one process, one core). Slurm still
# allocates a whole physical core (2 CPUs), so it fits next to the Jupyter session.
# Change the experiment with env vars, e.g.   STEPS=200000 RUNS=4 sbatch jobs/profile.sbatch
#SBATCH --job-name=ospc-profile
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:15:00
#SBATCH --output=results/slurm-%j.out

set -euo pipefail
module load numba/0.58.1-foss-2023a

# Count the allowed CPUs BEFORE OMP_NUM_THREADS is set: GNU nproc obeys that variable
# and would print 1.
NCPU=$(nproc)
# One level of parallelism only (lecture 17): the workers are processes, so every library
# runs with one thread. runner.py also sets these in Python; here they are printed too.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
echo "thread variables: OMP_NUM_THREADS=$OMP_NUM_THREADS OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS MKL_NUM_THREADS=$MKL_NUM_THREADS NUMBA_NUM_THREADS=$NUMBA_NUM_THREADS"

STEPS=${STEPS:-100000}
RUNS=${RUNS:-8}

cd "${SLURM_SUBMIT_DIR:-.}/src"
OUT="../results/profile-${SLURM_JOB_ID:-local}.txt"

echo "job=${SLURM_JOB_ID:-none} node=$(hostname) date=$(date -Is)"
echo "python=$(python3 --version 2>&1) numpy=$(python3 -c 'import numpy; print(numpy.__version__)')"
echo "allowed CPUs: $NCPU"
lscpu | grep -E "Model name"
echo "node load: $(cut -d' ' -f1-3 /proc/loadavg)"
echo "steps=$STEPS runs=$RUNS"

python3 ../profiling/profile_baseline.py --steps "$STEPS" --runs "$RUNS" | tee "$OUT"
echo "done: $OUT"
