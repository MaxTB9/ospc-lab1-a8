# Máté: your tasks to Tue 15 Dec (runner and Slurm jobs, final Toronto runs)

Prepared by Max, Fri 4 Dec 2026. Read the whole file once, then work through the numbered tasks. Everything here was checked against the repo at `6d0e0f7`.

## Who you are on the team

- **Máté Antal** (Person 3). Role: the parallel runner and the Slurm job scripts. Your results are the headline of the talk (strong scaling) and one of Turilli's explicit points (static vs dynamic scheduling with runs of different length).
- **Done, in the repo:** process-pool runner `src/runner.py` (`76631d9`, 14 Nov), patience and load imbalance (`7afe0d3`), separate timers for load, prepare and write (`38f8f3b`), `jobs/scaling.sbatch` (`2263173`, lscpu `3ac6f8e`), `jobs/schedule.sbatch` (`c52785a`), strong scaling jobs 30212 (1 to 16 workers, `e4b944e`) and 30974 (1 to 64, toy, `3915ce1`). **Today, 4 Dec:** cProfile of the sequential baseline and `jobs/profile.sbatch` (`9b57d81`, job 42234 `3f9f315`), the sequential no-pool baseline `--workers 0` (`8bf88d2`, cluster check job 42247 `fe10ed2`), `--instance toronto` in the runner and the job scripts (`304e82f`), Toronto timing job 42254 (`6d0e0f7`). 24 commits.
- **What is still yours:** the final strong-scaling job on Toronto, the scheduling job on Toronto, Turilli's feedback list, a check that Max's thread code matches your runner, the parallel-design slide and report section.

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

### T1. Share Turilli's feedback list (today, Fri 4)

Your ai-log rows cite "professor feedback, points 1 and 3", but nobody else has the list. Post the full list in the group chat today, numbered as Turilli wrote it, with one line per point on who covers it (use the task files in `project/tasks/` to map points to people). Every task file tells people to check against it. Keep Turilli's words out of the public repo unless the group agrees.

### T2. Decide the final size and the environment (Sat 5, tell the group)

1. **Size.** `RUNS=4096 STEPS=1000000` gives about 604 s (10.1 min) for the sequential row (job 42254, one repeat, 2 CPUs, node load about 59). Your ai-log suggests `STEPS=1500000` (about 15 min) for margin against the brief's "at least 10 minutes on one core". Choose one, post it, and keep it: Max uses the same `STEPS` in his threads job, Zhenyang in his race.
2. **Environment.** Your jobs use `module load numba/0.58.1-foss-2023a` (Python 3.11.3, Numba 0.58.1) and `python3`. Tests and Max's jobs use the course environment `/data/software/envs/ospc/bin/python`, which Turilli uses to reproduce. Agree with Max which one the final runs use. If you switch, a job script needs `export PATH="/data/software/envs/ospc/bin:$PATH"` instead of `module load`, and `python` (whether `python3` exists in that folder: UNKNOWN, check with `ls /data/software/envs/ospc/bin/python3`).
3. **Thread variables in every job script** (Lecture 17: set them in the job script and print them with the results). `runner.py` sets them in Python, but `scaling.sbatch`, `schedule.sbatch` and `profile.sbatch` do not export or print them. Add, before the first `python3` line of each script:
   ```bash
   export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
   echo "thread variables: OMP_NUM_THREADS=$OMP_NUM_THREADS OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS MKL_NUM_THREADS=$MKL_NUM_THREADS NUMBA_NUM_THREADS=$NUMBA_NUM_THREADS"
   ```
   Or, once Max's `jobs/common.sh` is on `main`, source it from `src/` with `. ../jobs/common.sh` (it also switches to the course environment and prints node, CPUs, memory, versions, `threadpool_info()`, caches and node load). One commit, ai-log row.
4. **Data on the cluster.** The jobs read `../data/toronto` from `src/`, so the files must be in `project/data/toronto` of the clone that submits. Write down for Niko exactly how you got them there for job 42254 (the `--download` flag, curl, or a copy). Make sure `project/data/` is not committed (it is not in `.gitignore` today: tell Niko).

### T3. Final strong-scaling job on Toronto (submit Sat 5, results pushed by Tue 8, Wed 9 at the latest)

Small test first (a few minutes, 2 physical cores):

```bash
INSTANCE=toronto WORKERS="0 1 2" REPEATS=1 RUNS=64 STEPS=100000 sbatch -c 4 --time=00:10:00 jobs/scaling.sbatch
```

Acceptance of the test: `instance=toronto` in the header, three lines `workers=0`, `workers=1`, `workers=2` with one checksum, `done: ...`. Delete its output. Then the full job (64 CPUs = 32 physical cores, the script's default):

```bash
INSTANCE=toronto WORKERS="0 1 2 4 8 16 32 64" REPEATS=5 RUNS=4096 STEPS=1000000 sbatch --time=05:00:00 jobs/scaling.sbatch
```

- With `STEPS=1500000` use `--time=07:00:00`.
- The time limits are judgements: about 2.5 h expected at 1,000,000 steps (workers 0 and 1 about 50 min each over 5 repeats, the rest about 50 min together if it scales like job 30974), doubled for safety. If `sacct` shows `TIMEOUT`, resubmit with more time.

Acceptance (job N):

```bash
sacct -j N --format=JobID,NodeList,AllocCPUS,ReqMem,Elapsed,TotalCPU,MaxRSS,State | tee results/sacct-N.txt
tail -n +2 results/scaling-N.csv | cut -d, -f11,15,27 | sort | uniq -c
```

Expected: `COMPLETED`; 40 rows (8 worker counts x 5 repeats); one checksum in every row; `pinned` 1 in every row; `cores_used` equal to the worker count up to 32 and 32 at 64 workers (column 17); `load_before` and `load_after` recorded. If the sequential median is under 600 s, say so in the report and the README rather than hiding it. Commit `results/scaling-N.csv`, `results/slurm-N.out`, `results/sacct-N.txt` with a message giving node, job ID, size and checksum, plus an ai-log row. Send Niko the job ID and Renata the file name.

### T4. Static vs dynamic scheduling on Toronto (submit Sun 6 or Mon 7, pushed by Wed 9)

`schedule.sbatch` defaults: `WORKERS=16`, `CHUNKS="1 2 4 8 16 32"`, `REPEATS=5`, `RUNS=512`, `STEPS=1000000`, `PATIENCE=20000`, 32 CPUs (16 cores). Load balancing only shows if the runs differ in length (Turilli's point c), and whether patience 20000 makes Toronto runs stop early is UNKNOWN. So test first:

```bash
INSTANCE=toronto WORKERS=16 CHUNKS="1 8" REPEATS=1 RUNS=64 sbatch -c 32 --time=00:30:00 jobs/schedule.sbatch
tail -n +2 results/schedule-N.csv | cut -d, -f6,7,9,10,12,13
```

Look at `steps_done_sum` against `runs x steps`: if it equals `runs x steps`, no run stopped early; lower `PATIENCE` (try a few values in small tests) until the runs clearly differ in length. Your choice of `PATIENCE` is a judgement: write it and why in the commit message. Then the full job:

```bash
INSTANCE=toronto PATIENCE=<chosen> sbatch -c 32 --time=02:00:00 jobs/schedule.sbatch
```

(Upper bound if no run stopped early: 7 configurations x 5 repeats x 512 runs x 0.147 s / 16 workers, about 3 min; `--time=02:00:00` is generous on purpose.) Acceptance: one checksum in all 35 rows (static and every chunk size do the same runs); `imbalance` (column 10) and `compute_wall_s` (column 23) per schedule and chunk. **Your number M1** for slide 4: median `compute_wall_s` and `imbalance`, static vs dynamic, and the best chunk size. Commit CSV, `slurm-N.out`, `sacct-N.txt`, ai-log row. Send Niko the job ID, Renata the file name.

### T5. Check Max's thread code against your runner (Mon 7, after Max pushes)

Max's `src/run_threads.py` imports `runner.CSV_COLUMNS`, `runner.pin_order` and `runner._core_of`, and `src/cache_experiment.py` calls `runner.run_batch(...)` positionally. A static check on 4 Dec found that all of these still match your 4 Dec runner (same 33 columns, same names and signatures). Confirm it on the cluster:

```bash
git pull
/data/software/envs/ospc/bin/python tests/test_threads.py      # four ok lines
head -1 results/threads-<Max's job>-strong-threads.csv > /tmp/a; head -1 results/scaling-<your job>.csv > /tmp/b; diff /tmp/a /tmp/b && echo "same columns"
```

Also read `run_threads.run_batch` next to your `run_batch`: same timers (`pool_start_s`, `compute_wall_s`), same checksum formula, same row format. Post "checked, same columns" or the difference in the group chat. If you change `runner.py` after this, tell Max the same day.

### T6. Help Niko and Zhenyang (as they ask)

- Niko updates the README run guide: give him the exact commands of T3 and T4, the data step (T2.4), the environment decision.
- Zhenyang uses your cProfile job 42234 (`results/profile-42234.txt`) for the profile findings. `profiling/profile_baseline.py` is yours and uses only the toy instance; if he adds a Toronto option to it, review his change.
- Renata: your new CSV has a `workers=0` row; her notebook divides by the worker count, so she must use the `workers=0` row as the baseline and compute efficiency only for workers of 1 or more. Point her to it.

## Dependencies

| You wait for | What | By |
|---|---|---|
| Max | Thread code on `main` (for T5); his `jobs/common.sh` if you source it | Sun 6 to Mon 7 |
| Nobody else | Your strong job can start today | |

| Waits for you | What | By |
|---|---|---|
| Everyone | Turilli's feedback list | Fri 4 |
| Max, Zhenyang | Final `STEPS`; environment decision | Sat 5 |
| Renata | `results/scaling-N.csv` (Toronto, workers 0 to 64), `results/schedule-N.csv` | Tue 8, Wed 9 at the latest |
| Niko | Job IDs; data download step; new options for the README | as each job ends |
| Abdelaziz | Sequential and 32-worker times (business slide); your report section | Sun 6, Thu 10 |
| Max (deck) | M1 and the strong-scaling numbers with file and job ID | Thu 10 |

## Your talk part: slide 4, about 1:25 (plus handover)

Slide 4, "Parallel design: one queue of runs, two kinds of workers". Content (script v1, rewrite in your own words): runs are independent, so workers share nothing and results combine at the end; one queue of run ids, a free worker takes the next; a run is long compared with the cost of the queue; first approach = process pool, because the Python around each run holds the GIL; each worker is its own process, inherits the graph through fork, is pinned (one busy worker per physical core); pool start measured directly; thread variables set to 1 (one level of parallelism); second approach (Max) = threads in one process sharing one graph and calling the `nogil` kernel; static vs dynamic result [M1]. **The deck v1 numbers (9 ms per run, pool start 0.11 to 0.16 s) are toy numbers: replace them with your Toronto ones.**

**Q&A: be ready to answer**
- Why processes and not threads for the pool (GIL); what fork gives you (the graph is inherited, nothing is pickled per run); what spawn would change (`--start-method`).
- How `pin_order` puts one worker per physical core before any hardware-thread sibling, and what `cores_used` shows; why 64 workers on 32 cores gain little.
- How `pool_start_s` is measured and why it is the overhead the brief asks for; the difference between the `workers=0` row and the 1-worker pool row.
- Static vs dynamic, chunk size, why patience is needed to see a difference, what `imbalance` means (max busy time / mean busy time).
- Why the result never depends on the number of workers (run id seeds, results sorted by run id, the checksum).
- Every line of `scaling.sbatch`: `--cpus-per-task=64`, `--mem`, `--time`, `%j`, why one job runs all worker counts on one node.

## Your report section (about 250 words, Sun 6 to Abdelaziz)

Title: "Parallel design and justification". Covers the brief's **parallel design and justification** (at least two approaches at different levels, each justified by the workload and the hardware; pitfalls handled: nested parallelism, chunk size, data movement) and the **directly measured overhead** (pool start).
1. Workload shape: many independent runs, so a queue of run ids (about 50 words).
2. Process pool: GIL, fork, pinning to physical cores, thread variables = 1, the sequential baseline vs the 1-worker pool (pure cost of the pool), pool start measured (about 100 words).
3. Scheduling: static vs dynamic with runs of different length, chunk size, result [M1] (about 70 words).
4. One sentence linking to Max's second approach (threads) and one on the data movement: only run ids travel through the queue (about 30 words).
Put it in `project/report/section-mate.md` (commit and ai-log row). Numbers still to come: `[pending, job X]` until Thu 10.

## Rules for your work (the same block is in every task file)

1. **Pull first.** `git pull` on `main` before every work session (others push every day). If you work on a branch, merge `main` into it before you push.
2. **Your own commits, small, over several days.** Commit from your own GitHub account (check `git config user.name` and `git config user.email` on every machine you use, including the cluster). One logical change per commit, a clear message. Commit spread per person is graded (brief section 7).
3. **AI comment above every generated block.** Format, as at the top of `src/runner.py`: `# Written with <tool> (<company>). Main prompt: "<the main prompt>". Reviewed and owned by <name>.` Also for job scripts and notebook cells.
4. **An ai-log row for every file you add or change.** In `project/report/ai-log.md`, at the end of the table: `| <date> | <who> | <tool> | <file> | <main prompt> | <how you checked it> |`. Only claim checks you really ran. Edit the file in an editor; never overwrite it.
5. **Never commit**: small-run test output, `project/data/` (Toronto files), virtual environments, anything you cannot explain line by line.
6. **Numbers.** Every number you send to Max (deck) or Abdelaziz (report) comes with its file and job ID, for example "median 1.200 s, `results/scaling-30974.csv`, job 30974". Never an estimate presented as a measurement.
