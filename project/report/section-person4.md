<!-- Written with Claude Code (Anthropic). Main prompt: "My report section exists already; update it with the new jobs and send it to Abdelaziz by Sun 6." Reviewed and owned by Nikolozi (Person 4). -->

## Correctness, reproducibility and OS behaviour (Person 4)

**Testing.** Speed counts only if every version makes the same moves. No solver draws random numbers: each run reads one pre-made stream chosen by its run number, never by the worker, and all scores are integers, so we compare exactly, with no tolerance. `tests/test_equivalence.py` checks that Python, NumPy and Numba end with the same timetable, score and accepted moves, for fixed length and with patience; a deliberately broken solver fails it. On Toronto (uta-s-92) the checksum is identical for the sequential baseline, the process pool and the threads version at every worker count (2360736627, jobs 42327 and 42455). The tests also cover the sequential mode, Toronto and threads, and all pass on the cluster (job 43831).

**Cores.** Slurm counts hardware threads, so 64 CPUs are 32 physical cores. On fortran, 32 workers took 5.35 s and 64 workers 4.98 s (job 42327), because 64 puts two workers on each core. Earlier, `-c 4` gave only 2 cores: 4 workers took 16.9 s, against 10.3 s with `-c 8` (jobs 31049 and 31061).

**CPU-bound.** At 32 workers on Toronto, `/usr/bin/time -v` reports 2,868 % CPU for the pool and 2,775 % for threads, with system time only 2 % and 1 % of the CPU time (job 42327). In `strace -c`, 87 % of system-call time is `futex` and `wait4`, which are waits (job 31056). Other users' jobs on the same node slowed 2 workers by about 20 % (97.2 s against 80.8 s, jobs 42455 and 42327), so every time is recorded with its node load.

**Reproducibility.** The README passed a fresh-clone test on the cluster (job 31059); on 14 Dec the updated guide passed again, with all 13 tests and small runs of every job script (jobs 45744–45750).
