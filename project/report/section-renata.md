<!-- Claude (Anthropic) drafted this section from our result files; Renáta read it, edited it and checked every number against the files named. Main prompt: "Draft my report section (about 250 words): scaling results and Amdahl analysis, using only numbers from our result files." Owned by Renáta. -->

## Scaling results and Amdahl analysis (Renáta)

**Method.** Each curve is one Slurm job on one node (fortran), 5 repeats per worker count, median with min/max; node load is recorded before each run. Strong scaling uses Toronto uta-s-92, 4,096 runs x 1.5 M steps (`results/scaling-43290.csv`), against a sequential run without a pool (workers = 0).

**Strong scaling.** The sequential run took 915.7 s. With 32 workers the job took 28.7 s: speedup 31.95, efficiency 1.00. With 64 workers: speedup 36.5, efficiency 0.57. Pool start grows from 0.004 s to 0.061 s, negligible here. The one-worker pool (901.3 s) is not slower than the sequential run, so the pool overhead is below the baseline's 4 % spread and cannot be measured.

**Weak scaling** (128 runs per worker, `results/threads-42327-weak-pool.csv`, fortran rows only): 20.1 s with 1 worker, 20.8 s with 32 (efficiency 0.97), 36.6 s with 64 (0.55).

**Serial fraction.** Load, prepare and write took 0.305 s, so s = 0.03 % and Amdahl's limit is about 3,000; Amdahl predicts 63 at 64 workers, we measured 36.5. Karp-Flatt gives e from -0.009 to 0.004 for 2 to 32 workers, zero within the baseline noise, and 0.012 at 64. A serial part is not what limits us.

**Where it stops.** The node has 32 cores with 2 hardware threads each, so 64 workers share cores; on the toy instance the work inside the workers grew by 66 % from 32 to 64 workers (`results/scaling-30974.csv`). Negative result: speedups above n at 2 and 4 workers (2.02, 4.06) are baseline noise, not real gains. 
