# Renata: your tasks to Tue 15 Dec (plots and scaling analysis)

Prepared by Max, Fri 4 Dec 2026. Read the whole file once, then work through the numbered tasks. Everything here was checked against the repo at `6d0e0f7`.

## Who you are on the team

- **Renata Kovács** (Person 5). Role: the analysis notebook, every plot and table, and the scaling interpretation. This is the biggest rubric criterion, "Performance and scaling analysis", **25 of the 100 points**: strong AND weak scaling on the cluster; speedup, efficiency and overhead with repetitions and spread; serial fraction estimated and compared with profiling; clear plots; anomalies and negative results explained. The brief also requires that **a notebook or script produces every table and plot of the report from the CSVs**.
- **Done, in the repo (25 commits):** `analysis/scaling.ipynb` (`4162ab6`, 16 Nov, adapted from Turilli's template), min/max bars, node and job ID in the title (`7cb2c42`), time and efficiency plots (`f6a48aa`, `3fb72cb`, `108b6aa`), serial fraction and Karp-Flatt (`8214e4f`, `29a56ec`), `analysis/strong.png`, `time.png`, `efficiency.png`, all from job 30974 (toy instance, 1 to 64 workers).
- **What changed:** the final runs move to the Toronto instance (uta-s-92), the runner now writes a **`workers=0` row** (sequential, no pool) that is the new speedup baseline, and four more experiments are coming (weak scaling, threads vs processes, static vs dynamic, cache), plus the one-core race.

## Project context (the same block is in every task file)

**Question.** How do we find a clash-free exam timetable with the lowest proximity cost (students with exams close together cost 16, 8, 4, 2, 1 for 1 to 5 slots apart), fast enough to compare many options? Method: simulated annealing (SA). One run moves one exam per step; many independent runs with different random numbers, keep the best. The runs are independent, so they parallelise well. Data: the public Toronto benchmark plus our own generator. Technique given to us by Turilli: Numba. Repo: `github.com/MaxTB9/ospc-lab1-a8`, everything in `project/`. HEAD on 4 Dec: `6d0e0f7`.

**Key files**

| File | What | Owner |
|---|---|---|
| `src/core.py` | The contract: instance format, clash-free start, cost, per-run random stream | Max |
| `src/anneal_numba.py` | Numba solver (`@njit(cache=True, nogil=True)`, integers, no fastmath) | Max |
| `src/anneal_python.py`, `src/anneal_numpy.py` | Plain Python and NumPy solvers, same moves | Zhenyang |
| `src/generator.py`, `src/data.py` | Synthetic instances; Toronto download and loader | Abdelaziz |
| `src/runner.py` | Process pool, one worker pinned per core, static or dynamic schedule, `--workers 0` = sequential baseline, `--instance toy/generated/toronto`, one CSV row per (workers, repeat) | Máté |
| `jobs/scaling.sbatch`, `jobs/schedule.sbatch`, `jobs/profile.sbatch` | Slurm jobs, sizes set with environment variables | Máté |
| `profiling/profile_baseline.py` | cProfile of one plain Python run and serial vs parallel share (toy instance only) | Máté |
| `tests/test_equivalence.py` | Python, NumPy and Numba make the same moves | Niko |
| `analysis/scaling.ipynb` | Tables and plots from the CSVs | Renata |
| `results/` | CSVs, `slurm-<job>.out`, node and OS evidence | job owners, Niko |
| `report/ai-log.md`, `report/section-person4.md` | AI-use log; Niko's report section | all; Niko |
| Not in the repo yet: `src/run_threads.py`, `src/cache_experiment.py`, `src/bench_kernel.py`, `src/instances.py`, `jobs/common.sh`, `jobs/threads.sbatch`, `jobs/cache.sbatch`, `tests/test_threads.py`, `tests/test_variants.py` | Threads version, cache experiment, one-core race | Max |

**The contract (`src/core.py`) in short.**
- `Instance(name, n_exams, n_slots, n_students, ptr, nbr, wt)`: the conflict graph as int32 CSR arrays; neighbours of exam `e` are `nbr[ptr[e]:ptr[e+1]]`, `wt` = students the two exams share (each pair stored in both directions).
- `initial_timetable(inst)`: clash-free DSatur start, the same for every run (raises `ValueError` if it cannot fit the slots).
- `Params(max_steps, t_start, t_end, patience)`: `patience=0` runs exactly `max_steps`; `patience=K` stops after K steps without improvement (runs of different length).
- `make_stream(inst, params, run_id, master_seed=2026)`: all random numbers of one run, made from the run id only, never from the worker. No solver draws random numbers.
- `anneal(inst, timetable, stream, params) -> Result(timetable, score, best_score, accepted, steps_done)`: every version does the same integer step, so every version ends with the same timetable.
- Checksum: CRC32 of each run's final timetable, combined in run-id order. It must be identical across versions, worker counts, schedules and chunk sizes for the same runs. Known anchors: toy, 256 runs x 100,000 steps = 3230756977; toy, 4096 x 100,000 = 1499360352; Toronto uta-s-92, 64 runs x 1,000,000 steps = 1380595238 (job 42254).

**Instances.** `toy` (200 exams, 1,000 students, 20 slots), `generated` (`--exams --students --slots`), `toronto` (`--toronto-name`, default `uta-s-92`: 638 exams, 21,329 students, 35 slots; `--data-dir`, default `../data/toronto` seen from `src/`; the data is not in Git). The runner's `--download` flag fetches the Toronto zip into `--data-dir` (needs internet). Máté downloaded it on his Mac with curl because Python failed the SSL check there; how the data got onto the cluster for job 42254: UNKNOWN, ask Máté.

**What we know about Toronto timing.** Job 42254 (node fortran, 2 CPUs, node load about 59, one repeat): 64 runs x 1,000,000 steps on uta-s-92, sequential 9.433 s, 1-worker pool 9.452 s, pool start 0.005 s, same checksum. So about 0.147 s per run, and 4,096 runs take about 604 s (10.1 min) on one worker. One repeat on a loaded node: a sizing estimate, not a result.

**Runner CSV columns** (one row per workers x repeat): `version, instance, n_exams, n_students, n_slots, runs, steps, patience, steps_done_sum, imbalance, workers, schedule, chunk, start_method, pinned, cpus_available, cores_used, load_before, load_after, repeat, pool_start_s, init_max_s, compute_wall_s, total_s, anneal_sum_s, stream_sum_s, checksum, node, job_id, date, load_s, prepare_s, write_s`. `workers=0` is the sequential baseline (no pool). `compute_wall_s` = the runs only; `pool_start_s` = the measured overhead; `load_s`, `prepare_s`, `write_s` = serial phases.

**Cluster rules.**
- JupyterHub `https://jupyter.iesci.tech:8085`, File, New, Terminal. Work from `project/`. Course Python: `/data/software/envs/ospc/bin/python`.
- Timings only from `sbatch` batch jobs, never JupyterLab or a laptop. Record node, job ID and node load (the CSV does; also keep `slurm-<job>.out`).
- At least 5 repeats per configuration; report median and spread (min and max).
- Thread variables (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMBA_NUM_THREADS`) set to 1 in every job script and printed in the output.
- Compare only runs on the same node, ideally in the same job.
- 64 CPUs = 32 physical cores (Slurm counts hardware threads); `-c 2K` = K cores. Per student: 64 CPUs, 4 running and 8 submitted jobs. The class shares 256 CPUs, so submit early, small test first.
- `squeue -u $(whoami)` to watch; after a job: `sacct -j N --format=JobID,NodeList,AllocCPUS,ReqMem,Elapsed,TotalCPU,MaxRSS,State`.
- The cluster account and its files are deleted on Thu 31 Dec: everything that matters goes to GitHub.

**Turilli's feedback list.** Máté's 4 Dec commits cite "professor feedback, points 1 and 3" (point 1: a one-worker baseline of about 10 minutes; point 3: a true sequential run with no pool). The full list is not in our files. **Máté shares Turilli's feedback list; check your tasks against it.**

## Your tasks

### T1. Make the notebook ready for the new CSVs (Sat 5 to Mon 7, before the final data)

Use `results/scaling-42247.csv` (toy, workers 0, 1 and 2, 2 repeats, node julia at load about 200) and `results/scaling-42254.csv` (Toronto, workers 0 and 1, 1 repeat) as **test input only**: they are correctness checks, not results.

1. **The `workers=0` baseline.** `results()` takes `iloc[0]` as the baseline and divides by `table.index`. With a `workers=0` row first, efficiency becomes speedup / 0 and Karp-Flatt at n = 1 divides by zero. Change it to: baseline = median of the `workers=0` rows if present, else `workers=1`; speedup S(n) = baseline / median at n, for n of 1 or more; efficiency S(n) / n for n of 1 or more; Karp-Flatt e(n) = (1/S(n) - 1/n) / (1 - 1/n) for n of 2 or more. Report the **pool overhead** separately: median at `workers=1` minus median at `workers=0`, and `pool_start_s`.
2. **Log axis.** `workers=0` cannot sit on a log2 axis: draw the sequential time as a horizontal reference line (labelled "sequential, no pool") on the time plot, and start the speedup and efficiency plots at 1.
3. **`chart()` reads the global `runs`** for its title. Pass the data in as an argument, so each plot names its own node and job ID.
4. **Hard-coded annotation positions** (`xy=(64, 2)`, `xy=(64, 36.5)`) fit job 30974 only. Compute them from the data or drop them.
5. **Read each CSV by name in one cell at the top** (one variable per file), so swapping in the final job IDs is a one-line change.
6. Your ai-log row on line 38 of `report/ai-log.md` has Niko's row glued to its end (`||`). Split it into two lines.

Commit in small steps (one per change), with ai-log rows.

### T2. The final plots (as each CSV lands; all by Thu 10)

One cell per plot, each saved as PNG with `dpi=200` in `analysis/`, file name = what it shows. Medians over the 5 repeats with min and max bars; node and job ID in every title; ideal line where it applies.

| # | Plot | Input (owner) | What to show |
|---|---|---|---|
| 1 | Strong scaling, Toronto: time, speedup, efficiency | `results/scaling-<job>.csv` (Máté) | Total and compute-only (`compute_wall_s`), against the `workers=0` baseline; ideal; Amdahl line with s from Zhenyang's profiling; mark 32 = all physical cores, 64 = hardware threads |
| 2 | Weak scaling, pool and threads | `results/threads-<job>-weak-pool.csv`, `-weak-threads.csv` (Max) | `compute_wall_s` against workers (runs = 128 per worker); ideal is flat; weak efficiency T(1) / T(n) |
| 3 | Threads vs processes, strong | `results/threads-<job>-strong-pool.csv`, `-strong-threads.csv` (Max) | Both speedups on one chart against the `workers=0` row of the same job; Max's Amdahl model line for threads (he sends the Toronto s) |
| 4 | Static vs dynamic scheduling | `results/schedule-<job>.csv` (Máté) | `compute_wall_s` and `imbalance` for static and each dynamic chunk size, bars with min and max |
| 5 | One-core race | `results/race-<job>.csv` (Zhenyang) | ns per move = `1e9 * anneal_s / steps_done` for python, numpy, numba; bar chart, log scale |
| 6 | Cache experiment | `results/cache-<job>.csv` (Max) | ms per run `1000 * anneal_sum_s / runs` against workers for the 4 variants (`version`: shared or private, int32 or int64), one panel per size (`n_exams`) |
| 7 | Mixed instance test (only if Zhenyang runs it) | his CSV | static vs dynamic, `imbalance` |

Filter each file by its `version` column where needed (`numba-pool`, `numba-threads`, `pool-shared-int32`, ...). If a file has more than one checksum for the same runs, do not plot it: tell its owner.

### T3. Amdahl and Karp-Flatt table against the new baseline (Wed 9 to Thu 10)

One table (in the notebook, exported for the report): n, median time, S(n), E(n), Karp-Flatt e(n), Amdahl prediction with the profiled s (from Zhenyang; agree the definition with him: your notebook uses serial = `pool_start_s + load_s + prepare_s + write_s` over `total_s`), Amdahl prediction with the timed serial part. Then 3 to 5 sentences: does e stay flat (a fixed serial part) or rise (overhead growing with workers, such as pool start, or hardware threads at 64)? Do the profiled and measured fractions agree? This comparison is required by the brief.

### T4. Hand over (Thu 10)

- Send Max the PNGs for the deck (one per slide: strong, weak or threads vs processes, race, cache, schedule) and the table, with the job IDs.
- Send Abdelaziz the plots and table for the report, with one-line captions naming the job.
- Final check: **Kernel, Restart and Run All** on a fresh clone gives every plot and table without errors, reading only committed CSVs. Commit the notebook and the PNGs.

## Dependencies

| You wait for | What | By |
|---|---|---|
| Máté | `results/scaling-<job>.csv` (Toronto strong), `results/schedule-<job>.csv` | Tue 8, Wed 9 at the latest |
| Max | `results/threads-<job>-strong-pool.csv`, `-strong-threads.csv`, `-weak-pool.csv`, `-weak-threads.csv`, `results/cache-<job>.csv`; the Toronto s for the threads model | Wed 9 |
| Zhenyang | `results/race-<job>.csv`; the profiled serial fraction | Wed 9 |

| Waits for you | What | By |
|---|---|---|
| Max (deck) | Final PNGs (`dpi=200`) and the Amdahl table | Thu 10 |
| Abdelaziz (report) | Plots, table, captions; your section | Sun 6 (section), Thu 10 (plots) |
| Niko (final README test) | Notebook that runs top to bottom from committed CSVs | Thu 10 |

## Your talk part: slides 6 and 7, about 1:50 (plus handover)

| Slide | Title (script v1) | Target | Content |
|---|---|---|---|
| 6 | Strong scaling: 30.7 times faster on 32 cores (the title changes with the Toronto result) | 1:05 | Same runs, 1 to 64 workers, one job on one node, 5 repeats, medians with min and max; time at sequential and at 32, speedup and efficiency, with and without pool start; serial fraction two ways (timed serial part with Amdahl, Karp-Flatt from the speedups) and what the trend of e means |
| 7 | Where it stops, and what did not work | 0:45 | 64 workers on 32 cores add little (hardware threads share a core); the Lecture 16 cache test (one run alone vs among 32 busy workers), shared vs private graph [P8]; weak scaling [P7]; negative results said plainly. Handover: "Now Max teaches the tool behind these numbers." |

**All numbers in deck v1 for these slides are toy numbers (job 30974): replace them with the Toronto results.**

**Q&A: be ready to answer**
- Strong vs weak scaling, and how each was run (sizes, one job, one node, 5 repeats).
- How speedup, efficiency and Karp-Flatt are computed, and why the baseline is the `workers=0` row of the same job.
- Median and min/max instead of the mean; what an outlier would mean and why we keep it.
- Why compute-only and total speedup differ (pool start, measured directly).
- Why the speedup flattens past 32 workers (32 physical cores; hardware threads share a core) and what the cache test says about memory.
- Amdahl: what s is, the two estimates, and whether they agree.
- Any plot: which CSV, which job, which node; that every plot comes from the notebook.

## Your report section (about 250 words, Sun 6 to Abdelaziz)

Title: "Scaling results and Amdahl analysis". Covers the brief's **scaling results (tables, plots), Amdahl analysis, interpretation including negative results**:
1. Method: one job, one node, 5 repeats, median and spread, compute timed apart from load and write, node load recorded (about 40 words).
2. Strong scaling on Toronto: time, speedup, efficiency at key worker counts, with and without pool start (about 70 words).
3. Weak scaling: how time changes as size grows with workers (about 40 words).
4. Serial fraction: profiled vs Karp-Flatt, the trend of e, Amdahl's limit (about 60 words).
5. Where it stops and why: hardware threads, overhead, memory; negative results (about 40 words).
Threads vs processes and the cache test are in Max's section; refer to them in one line. Put it in `project/report/section-renata.md` (commit and ai-log row); numbers as `[pending, job X]` until Thu 10.

## Rules for your work (the same block is in every task file)

1. **Pull first.** `git pull` on `main` before every work session (others push every day). If you work on a branch, merge `main` into it before you push.
2. **Your own commits, small, over several days.** Commit from your own GitHub account (check `git config user.name` and `git config user.email` on every machine you use, including the cluster). One logical change per commit, a clear message. Commit spread per person is graded (brief section 7).
3. **AI comment above every generated block.** Format, as at the top of `src/runner.py`: `# Written with <tool> (<company>). Main prompt: "<the main prompt>". Reviewed and owned by <name>.` Also for job scripts and notebook cells.
4. **An ai-log row for every file you add or change.** In `project/report/ai-log.md`, at the end of the table: `| <date> | <who> | <tool> | <file> | <main prompt> | <how you checked it> |`. Only claim checks you really ran. Edit the file in an editor; never overwrite it.
5. **Never commit**: small-run test output, `project/data/` (Toronto files), virtual environments, anything you cannot explain line by line.
6. **Numbers.** Every number you send to Max (deck) or Abdelaziz (report) comes with its file and job ID, for example "median 1.200 s, `results/scaling-30974.csv`, job 30974". Never an estimate presented as a measurement.
