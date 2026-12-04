# Written with Claude (Anthropic). Main prompt: "Write jobs/common.sh, sourced by every job
# script: the course environment, the four thread variables set to 1, and a header that
# prints node, CPUs, job ID, memory asked, Python and library versions, the thread
# variables, threadpool_info(), lscpu and the caches of the first CPU." Reviewed and owned
# by Maximiliano.
#
# Sourced, never submitted on its own:
#   from src/:      . ../jobs/common.sh     (what threads.sbatch and cache.sbatch do)
#   from project/:  . jobs/common.sh        (for one-line `sbatch --wrap` jobs)
# Plain sh on purpose, because `sbatch --wrap` commands run in sh. Lines that only print
# end in `|| true`, so a missing tool can never stop a job.

# CPUs this job may use, counted BEFORE the thread variables below: GNU nproc also obeys
# OMP_NUM_THREADS, so after `export OMP_NUM_THREADS=1` a plain `nproc` would print 1.
JOB_CPUS=$(env -u OMP_NUM_THREADS -u OMP_THREAD_LIMIT nproc)
export JOB_CPUS

# The course environment (cluster student guide, section 5). The instructor reproduces
# our results with it, so every job of ours runs in it instead of `module load`.
export PATH="/data/software/envs/ospc/bin:$PATH"

# Lecture 17: parallelise one level (our workers or threads) and set the other to 1.
# Exported before Python starts, because a thread variable set after `import numpy`
# does nothing.
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMBA_NUM_THREADS=1     # only parallel=True code uses Numba's threads; ours does not

# Lecture 16: node, CPUs and job ID on the first line of every output.
echo "# node $(uname -n), $JOB_CPUS CPUs, job ${SLURM_JOB_ID:-none}" || true
echo "date: $(date -Is)" || true
echo "asked: ${SLURM_CPUS_PER_TASK:-?} CPUs, ${SLURM_MEM_PER_NODE:-?} MB memory, partition ${SLURM_JOB_PARTITION:-none}" || true
echo "thread variables: OMP_NUM_THREADS=$OMP_NUM_THREADS OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS MKL_NUM_THREADS=$MKL_NUM_THREADS NUMBA_NUM_THREADS=$NUMBA_NUM_THREADS" || true

# Which Python and libraries, which CPUs this job may use, and which threads the
# libraries really use (Lecture 17, slide 24: check it inside the job).
python - <<'EOF' || true
import os
import sys
print("python:", sys.executable, sys.version.split()[0])
import numpy
print("numpy:", numpy.__version__)
try:
    import numba
    print("numba:", numba.__version__)
except ImportError:
    print("numba: not installed")
if hasattr(os, "sched_getaffinity"):
    cpus = sorted(os.sched_getaffinity(0))
    print("allowed CPUs:", len(cpus), "->", ",".join(str(c) for c in cpus))
try:
    from threadpoolctl import threadpool_info
    for pool in threadpool_info():
        print("threadpool:", pool["user_api"], pool["internal_api"], pool["num_threads"], "threads")
except ImportError:
    print("threadpool: threadpoolctl not installed")
EOF

# The CPU and its caches: are the CPUs real cores or hardware threads, and which CPUs
# share each cache (used to read the cache experiment).
lscpu | grep -E '^(Model name|Socket\(s\)|Core\(s\) per socket|Thread\(s\) per core|L1d cache|L2 cache|L3 cache|NUMA node\(s\))' || true
first_cpu=$(python -c 'import os; print(min(os.sched_getaffinity(0)))' 2>/dev/null || echo 0)
for cache_dir in /sys/devices/system/cpu/cpu"$first_cpu"/cache/index*; do
    [ -d "$cache_dir" ] || continue
    echo "cache of CPU $first_cpu: L$(cat "$cache_dir/level") $(cat "$cache_dir/type") $(cat "$cache_dir/size"), shared by CPUs $(cat "$cache_dir/shared_cpu_list")" || true
done

# Other jobs can share the node (brief, section 4), so the load goes in the output too.
echo "node load: $(cut -d' ' -f1-3 /proc/loadavg)" || true
