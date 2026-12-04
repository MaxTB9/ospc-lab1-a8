# Niko: your tasks to Tue 15 Dec (correctness, OS evidence, README)

Prepared by Max, Fri 4 Dec 2026. Read the whole file once, then work through the numbered tasks. Everything here was checked against the repo at `6d0e0f7`.

## Who you are on the team

- **Niko** (Nikolozi Jorbenadze, Person 4, GitHub `JorbenaN`). Role: correctness validation, OS evidence, and the README run guide. Two rubric rules make your part critical: a parallel version whose results do not match the baseline gets **no credit for its performance** (brief 3.4), and **code that fails to run following the README counts 0 for the whole grade** (brief p.6).
- **Done, in the repo (28 commits, the most in the team):** `tests/test_equivalence.py` (`571ed4c`, 15 Nov: Python, NumPy and Numba make the same moves, fixed length and patience, a broken solver fails it); README run guide (`803e18c`) and its fresh-clone test (job 31059, `d706251`); OS evidence: `/usr/bin/time -v` job 31049 (`f4e101b`), `strace -c` job 31056 (`170f478`), 4-core run job 31061 (`0e83a83`), node evidence for job 30974 (`53054d4`), `sacct` lines (`c6c063d`, `55930c2`); report section `report/section-person4.md` (`2afd98f`, `549b365`).
- **What changed since:** Máté added `--workers 0` (sequential, no pool) and `--instance toronto` on 4 Dec; Max is adding a threads version and a cache experiment. None of these is in the equivalence tests or the README yet.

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

### T1. Extend the equivalence tests (Sat 5 to Mon 7; threads part after Max's push)

Add to `tests/test_equivalence.py` (your file; keep the `ok <name>` output style). Tests run in the JupyterLab terminal with 2 CPUs, so keep each one to seconds.

1. **Sequential mode.** `runner.run_sequential(inst, params, range(k))` and `runner.run_batch(inst, params, range(k), 2)` give the same `checksum` and `steps_done_sum`, on the toy instance, for fixed length (`patience=0`) and with patience.
2. **Toronto.** If `project/data/toronto` holds the files: load uta-s-92 with `data.load_toronto`; Python, NumPy and Numba end with the same timetable, score and accepted moves for two short runs (a few thousand steps; plain Python is slow on Toronto); and the Numba runner checksum for 64 runs x 1,000,000 steps equals **1380595238** (job 42254; about 10 s with Numba). If the data is missing, print a clear `Toronto comparison skipped: data not found in ...` line, never a silent pass.
3. **Threads** (after Max pushes `src/run_threads.py`, promised Sun 6): `run_threads.run_batch(inst, params, range(k), 2)` gives the same checksum as `runner.run_sequential` on toy and on a short Toronto batch. Max's own `tests/test_threads.py` covers toy against a serial loop, the pool, patience and the toy anchor 3230756977; yours adds the sequential mode and Toronto. Do not duplicate his tests.

Acceptance: all `ok` lines; deliberately break one thing (for example change one step count) and see the test fail, then undo. Then run the whole test set as a Slurm job, so the record is on the cluster:

```bash
sbatch -p cpu -c 4 --time=00:20:00 -o results/tests-%j.out --wrap "/data/software/envs/ospc/bin/python tests/test_equivalence.py && /data/software/envs/ospc/bin/python tests/test_threads.py && /data/software/envs/ospc/bin/python tests/test_variants.py"
```

(The last two files exist only after Max's push.) Commit the test changes in two or three small commits (sequential, Toronto, threads), then `results/tests-N.out`, ai-log rows.

### T2. Node evidence for every final job (as each job ends, by Thu 10)

Final jobs to cover (job IDs come from their owners): Máté's strong scaling and scheduling on Toronto, Max's threads job and cache job, Zhenyang's race, plain Python baseline and profile (and the mixed test if it runs). For each job N, as you did for job 30974:

```bash
sacct -j N --format=JobID,NodeList,AllocCPUS,ReqMem,Elapsed,TotalCPU,MaxRSS,State
head -20 results/slurm-N.out      # node, allowed CPUs (affinity), lscpu lines, node load, thread variables
```

Write `results/node-N.txt` (same layout as `results/node-30974.txt`: sacct block, allowed CPUs, lscpu, physical cores vs hardware threads, CPU efficiency = TotalCPU / (Elapsed x AllocCPUS) with a one-line reading), and add the sacct lines to `results/os-sacct-jobs.txt`. Check that every job printed its node, job ID, node load and thread variables; tell the owner the same day if one did not. One commit per job or per pair of jobs.

### T3. OS evidence on Toronto (Wed 9, small)

The workload characterisation (CPU-bound) rests on toy jobs 31049 and 31056. On Toronto you get, without new jobs: Max's threads job, part 3 (`/usr/bin/time -v` of pool and threads at 32 workers, in `results/slurm-<job>.out`), and Zhenyang's plain Python baseline (run under `/usr/bin/time -v`). Read them and add a short Toronto block to `results/node-<job>.txt` or a new `results/os-toronto.txt`: percent of CPU, system vs user time, voluntary context switches, maximum resident memory. Optional, your judgement: repeat `strace -c` on Toronto with the README's command plus `--instance toronto` (runs from `src/`, 4 workers, `-c 8`).

### T4. Update the README run guide and decide where it lives (draft Tue 8, final Thu 10)

1. **Root README.** The brief wants `README.md` **in the root directory** with how to run everything on the cluster, including a small configuration under 5 minutes. Today the run guide is in `project/README.md` and the root `README.md` is a short index. Decide with Max by Sun 6: safest is to put the full run guide in the root `README.md` and keep the plan, rules and contract in `project/README.md`. Max has a full root-README draft from 19 Nov (made for the old repo state) that you may use as raw material; you own the result.
2. **New content:**
   - Toronto data: the exact step to get the files into `project/data/toronto` on the cluster (ask Máté how he did it for job 42254; the runner's `--download` flag needs internet), and that they are not committed.
   - New options: `--workers 0` (sequential, no pool), `--instance toronto`, `--data-dir`, `--toronto-name`, `--download`; the environment variables `INSTANCE`, `DATA_DIR`, `TORONTO_NAME` of the job scripts.
   - New files and jobs: `tests/test_threads.py`, `tests/test_variants.py`, `jobs/common.sh`, `jobs/threads.sbatch`, `jobs/cache.sbatch` (Max), `jobs/race.sbatch` and the baseline and profile commands (Zhenyang), the final commands of `scaling.sbatch` and `schedule.sbatch` with their sizes (Máté), `jobs/profile.sbatch`.
   - Experiments table: one row per final job with its exact command, job ID and duration (`Elapsed` from sacct).
   - The environment(s) used (course environment and/or `module load numba/0.58.1-foss-2023a`, as Máté and Max decide) and the thread variables.
3. **Remove stale text:** section 6 "the runner does not use it yet"; the Dates table (Mon 30 Nov, Wed 2 Dec); anything still naming "Person N" without a name.
4. **`.gitignore`:** add `project/data/` so nobody commits the Toronto files (it is not ignored today). One commit.

### T5. Final fresh-clone test (Mon 14, after the code freeze of Thu 10)

In a new folder on the cluster, clone the repo and follow the root README **literally**, nothing from memory: the tests, the small run (under 5 minutes), one small run of each job script, and the notebook. Record the job IDs and the result in an ai-log row ("fresh-clone test of the README"). If any step fails, fix the README the same day and tell the owner of the failing part. Repeat only the failing part after the fix.

### T6. Report section (update, Sun 6) and talk

Your section exists. Update it for the new jobs (sequential mode, Toronto, threads, the new node evidence) and keep it at about 250 words. Send it to Abdelaziz on Sun 6; numbers still to come as `[pending, job X]`.

## Dependencies

| You wait for | What | By |
|---|---|---|
| Max | `src/run_threads.py`, `tests/test_threads.py`, `tests/test_variants.py`, `jobs/common.sh` on `main`; job IDs of his two full jobs | Sun 6 to Mon 7; Wed 9 |
| Máté | Job IDs; how the Toronto data got onto the cluster; final commands and the environment decision | Sat 5 to Wed 9 |
| Zhenyang | Job IDs of the race, baseline and profile | Wed 9 |
| Everyone | Code freeze (all code, job and README changes pushed) | Thu 10 |

| Waits for you | What | By |
|---|---|---|
| Everyone | Extended tests passing on the cluster (no performance number counts without them) | Mon 7 to Tue 8 |
| Abdelaziz | Updated section; OS lines for the workload part | Sun 6; Wed 9 |
| Max (deck) | Correctness and OS lines for slides 3 and 5, with job IDs | Thu 10 |
| The grade | README that works from a fresh clone | Mon 14 |

## Your talk part: slide 5, about 1:15 (plus handover)

Slide 5, "Correct first: every version makes the same moves". Content (script v1, rewrite in your own words): speed means nothing if the answers change; no solver draws random numbers, each run reads its own pre-made list chosen by run number, never by worker, so worker and finishing order do not matter; integer scores and no reordering of arithmetic, so the comparison is exact, no tolerance; the automated test (same timetable, score, accepted moves; a broken solver fails it); at full size one checksum for every worker count, node and environment; the threads version and cache variants pass the same check. **Add the Toronto anchor and the sequential mode** once T1 passes. Handover: "Renata, how does it scale?"

**Q&A: be ready to answer**
- Why exact comparison and no tolerance is justified (integers, no fastmath, same accept test), and what tolerance you would use for floats.
- How nondeterminism is handled: seed per run via `SeedSequence` and `spawn_key`, results sorted by run id, checksum.
- What `test_equivalence.py` does step by step, and how you know it can fail (the broken solver).
- The OS evidence: `/usr/bin/time -v` (percent CPU, system time, swaps), `strace -c` (futex and wait4 are waiting), `sacct` CPU efficiency and why whole-job efficiency is low (worker counts run one after another).
- Why `-c 4` gave 2 physical cores (Slurm counts hardware threads) and what that did to the 4-worker time (16.9 s vs 10.3 s, jobs 31049 and 31061).
- How someone reproduces everything from the README, and the small run under 5 minutes.

## Your report section (about 250 words, update of `report/section-person4.md`)

Title: "Correctness, reproducibility and OS behaviour". Covers the brief's **correctness validation** (automated checks, justified tolerance, nondeterminism handled) and part of **workload characterisation** (CPU-bound shown with OS measurements) and **reproducibility**:
1. Testing: what is compared, exact because integers, the broken-solver check, now also sequential mode, Toronto and threads (about 90 words).
2. Cores vs hardware threads: what `-c` gives, the 2-core lesson (about 60 words).
3. CPU-bound: `/usr/bin/time -v`, `strace -c`, `sacct`, with the Toronto additions (about 70 words).
4. Reproducibility: README tested from a fresh clone (about 30 words).

## Rules for your work (the same block is in every task file)

1. **Pull first.** `git pull` on `main` before every work session (others push every day). If you work on a branch, merge `main` into it before you push.
2. **Your own commits, small, over several days.** Commit from your own GitHub account (check `git config user.name` and `git config user.email` on every machine you use, including the cluster). One logical change per commit, a clear message. Commit spread per person is graded (brief section 7).
3. **AI comment above every generated block.** Format, as at the top of `src/runner.py`: `# Written with <tool> (<company>). Main prompt: "<the main prompt>". Reviewed and owned by <name>.` Also for job scripts and notebook cells.
4. **An ai-log row for every file you add or change.** In `project/report/ai-log.md`, at the end of the table: `| <date> | <who> | <tool> | <file> | <main prompt> | <how you checked it> |`. Only claim checks you really ran. Edit the file in an editor; never overwrite it.
5. **Never commit**: small-run test output, `project/data/` (Toronto files), virtual environments, anything you cannot explain line by line.
6. **Numbers.** Every number you send to Max (deck) or Abdelaziz (report) comes with its file and job ID, for example "median 1.200 s, `results/scaling-30974.csv`, job 30974". Never an estimate presented as a measurement.
