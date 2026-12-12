<!-- Claude (Anthropic) drafted these captions from our result files; Renáta read them, edited them and checked the numbers against her notebook output. Main prompt: "Write one short caption per figure, with job number, node and only numbers from our results." Owned by Renáta. -->

# Figure captions (Renáta)

**time.png.** Strong scaling on Toronto (uta-s-92, 4,096 runs x 1.5 M steps), node fortran, job 43290: total time against workers, median of 5 repeats with min/max. The dotted line is the sequential run without a pool (915.7 s), the dashed line the ideal time. Blue includes pool start, orange is compute only.

**strong.png.** Speedup against the sequential run, same job (43290). At 32 workers the speedup is 31.95 including pool start and 31.99 for compute only. The Amdahl line (s = 0.03 %) stops at 32 workers, because 64 workers = 32 cores x 2 hyperthreads.

**efficiency.png.** Efficiency (speedup / workers), same job (43290). It stays close to 1.0 up to 32 workers and drops to 0.57 at 64 workers, where two workers share each physical core. The axis starts at 0.

**schedule.png.** Static against dynamic scheduling with 16 workers, node fortran, job 43412: compute time, median of 5 repeats with min/max. Dynamic with chunk 1 is fastest (about 2.30 s); static takes about 2.66 s, the same as dynamic with chunk 32.

**imbalance.png.** Load imbalance (busiest worker divided by the average) for the same job (43412). It rises from about 1.04 for dynamic with chunk 1 to about 1.21 for static and for dynamic with chunk 32. The dashed line is perfect balance.

**race.png.** One-core race, node fortran, job 43407: time per annealing step on a log scale, median of 5 repeats. Python takes about 5,700 ns, NumPy about 5,300 ns and Numba about 146 ns per step.

**cache.png.** Cache experiment, node fortran, job 42328: milliseconds per run against workers for four variants (shared or private graph, int32 or int64), one panel per instance size. With 5,000 exams and 64 workers the shared int32 variant takes about 95 ms per run and the private int64 variant about 217 ms.

**weak.png.** Weak scaling with 128 runs per worker, node fortran, job 42327 (fortran rows only; the haskell rows ran under heavy node load and were cut off). Efficiency T(1)/T(n) is 0.97 at 32 workers and about 0.55 at 64 for both processes and threads.

**threads_vs_processes.png.** Strong scaling of processes and threads on node fortran, measured in job 42327 (2 workers and more) against the sequential baseline of job 42455 (160.6 s), because the baseline in 42327 ran under heavy node load. At 32 workers the speedup is 30.0 for processes and 30.1 for threads, at 64 workers 32.3 and 33.3.
