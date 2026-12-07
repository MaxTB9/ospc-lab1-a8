<!-- Claude (Anthropic) helped us draft this section from our result files; Zhenyang read it, edited it and checked every number against the files named. Main prompt: "Draft my report section (about 250 words): sequential baseline and profiling, using only numbers from our result files." Owned by Zhenyang. -->

## Sequential baseline and profiling (Zhenyang)

**Baseline.** The plain Python solver makes exactly the same moves as the NumPy and Numba versions: all three read the same pre-made random stream, compute integer cost changes and use the same accept test, so their final timetables can be compared exactly. At full size on Toronto (uta-s-92, 128 runs x 1.5 M steps), plain Python ran 1,113 s (18.6 min) on one core at 99 % CPU and 230 MB of memory; Numba did the same runs in 28 s with the same checksum (job 43408).

**Race.** On one core, in one job, with 5 repeats (job 43407), the median time per step was 5,702 ns for Python, 5,304 ns for NumPy and 146 ns for Numba. NumPy gains only 8 %: each step depends on the one before, so NumPy can only vectorise the sum over one exam's neighbours and still pays Python overhead every step. Numba is 39x faster; its first call costs 0.28 s of compiling, about 49,000 plain Python steps, which is negligible for runs of 1.5 M steps.

**Profiling.** cProfile of one Toronto run (job 43433) puts 75 % of the time in the annealing loop, including 15.8 million calls to abs() (24 % of the total); loading the data takes 21 % and the random numbers under 1 %. Before the seed fix, building the random numbers took 38 of 71 s (job 30212); after it, 4 of 37 s (job 30974). cProfile slows the code 3.4x and cannot see inside Numba, so for Numba we used the runner's timers.

**Serial fraction.** The work done once before the runs can be shared (loading, preparing, writing) took 0.305 s against 915.7 s of runs in the sequential Toronto run (job 43290), so s ≈ 0.03 %. Renata compares this with Amdahl and Karp-Flatt from the measured speedups.
