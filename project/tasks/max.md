# Max: your tasks to Tue 15 Dec (Numba, threads, cache, deck)

Prepared by Max, Fri 4 Dec 2026. Read the whole file once, then work through the numbered tasks. Everything here was checked against the repo at `6d0e0f7`.

## Who you are on the team

- **Max** (Maximiliano Biatturi, GitHub `MaxTB9`, owner of the repo). Role: optimisation and Numba. You give the Numba teaching part of the talk (3 to 4 minutes, required by the brief), you hold the deck file, you collect everyone's final numbers and you upload the slides.
- **Done, in the repo:** `project/` layout (`2f2ccb6`, 10 Nov), `src/core.py` and `src/anneal_numba.py` (`42df002`, 12 Nov), `make_stream` made O(1) with `spawn_key` (`b4580ba`, 15 Nov; this is the "seed fix" that cut random-number time from 38.3 of 71.1 s to 4.08 of 36.9 s at 1 worker, jobs 30212 and 30974).
- **Done, but NOT in the repo (only on Max's PC, folder `03 v1` of the planning folder):** the MUST code built and tested on 19 Nov in a Linux container, never run on the cluster: `src/instances.py`, `src/bench_kernel.py`, `src/run_threads.py`, `src/cache_experiment.py`, `jobs/common.sh`, `jobs/threads.sbatch`, `jobs/cache.sbatch`, `tests/test_threads.py`, `tests/test_variants.py`. With it: `RUNBOOK for Max.md` (commit plan M1 to M10, cluster steps, acceptance checks, formulas P1 to P9 in its section C5), `WALKTHROUGH for Max.md` (every file line by line, 10 likely questions from Turilli), `ai-log rows for Max.md` (one row per file, ready to paste), `report section draft (Max).md`. Deck v1 and its script are in `04 presentation v1` (`OSPC Group 8 deck v1.pptx`, `script.md`, `numbers register.md`, `FILL after jobs.md`).
- **Why it matters now:** the brief needs **two parallel approaches at different levels**; only the process pool is in the repo. Your threads version is the second one (20-point criterion). Your commit count is about 10, none since 15 Nov: you need several small commits this week.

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

## Compatibility check: 03 v1 code against today's `runner.py` (static, 4 Dec)

**Method.** The 03 v1 code was built against the repo at `108b6aa` (19 Nov). I read today's `runner.py` (HEAD `6d0e0f7`), the diff `108b6aa..6d0e0f7` (Máté changed `runner.py`, `scaling.sbatch`, `schedule.sbatch`, added `profile.sbatch`; `core.py`, the solvers, `generator.py` and `data.py` did not change), and compared every name, signature and CSV column the 03 v1 files use. Nothing was run. Confirm on the cluster with task T3.

**Still fits, no change needed**

| What the 03 v1 code uses | Today | Result |
|---|---|---|
| `runner.CSV_COLUMNS` (in `run_threads.py`, `cache_experiment.py`) | Unchanged: the same 33 columns. The row that `run_threads.py` writes has exactly these 33 keys (checked key by key), so `csv.DictWriter` accepts it | Fits |
| `runner.pin_order(cpus)`, `runner._core_of(cpu)` | Same names, same signatures, same behaviour | Fits |
| `runner.run_batch(inst, params, run_ids, workers, schedule="dynamic", chunk=1, start_method=None)`, called positionally by `cache_experiment.py` | Unchanged | Fits |
| `import runner` sets the four thread variables to "1" before NumPy | Unchanged | Fits |
| `core.py` (`Params`, `initial_timetable`, `make_stream`, `toy_instance`), `anneal_python/numpy/numba.anneal(inst, timetable, stream, params)` | Unchanged since 19 Nov, so the toy anchors 3230756977 and 1499360352 in `tests/test_threads.py` and the RUNBOOK still hold | Fits |
| `generator.generate_instance(n_exams, n_students, n_slots, ...)` (cache sizes) | Unchanged | Fits; `cache.sbatch` runs as is |
| Float format: `run_threads.py` writes raw floats, `runner.py` writes 6 decimals | Cosmetic; pandas reads both | No change |

**Must change before the final runs**

1. **`src/instances.py` has no Toronto option** (`choices=("toy", "generated")`). `run_threads.py` and `bench_kernel.py` (and `cache_experiment.py`) cannot load uta-s-92 without it: argparse rejects `--instance toronto`. Add it with the same names and defaults as `runner.py`: `--instance toronto`, `--data-dir` (default `../data/toronto`), `--toronto-name` (default `uta-s-92`), `--download` (flag), and in `build()`: `from data import download_toronto, load_toronto`; download only if `args.download`; `return load_toronto(args.data_dir, args.toronto_name)`. Zhenyang needs this for his race and profile.
2. **`jobs/threads.sbatch` never passes an instance**, so every `runner.py` and `run_threads.py` call runs the toy instance, and its echo line hard-codes `instance=toy`. Add `INSTANCE=${INSTANCE:-toy}`, `DATA_DIR=${DATA_DIR:-../data/toronto}`, `TORONTO_NAME=${TORONTO_NAME:-uta-s-92}` (the names `scaling.sbatch` uses), pass `--instance "$INSTANCE" --data-dir "$DATA_DIR" --toronto-name "$TORONTO_NAME"` to every `runner.py` and `run_threads.py` call of parts 1, 2 and 3, and print `instance=$INSTANCE`.
3. **No sequential baseline in `threads.sbatch`.** Máté's runner now has `--workers 0`. Add one line before the part 1 loop: `python runner.py --workers 0 --repeats "$REPEATS" --runs "$RUNS" --steps "$STEPS" <instance options> --out "$STRONG_POOL"`. **Never pass 0 to `run_threads.py`**: `run_batch` with 0 threads fails (`max()` of an empty list), so do not put 0 into `WORKERS`.
4. **Part 0 (the one-core race) belongs to Zhenyang now** (team list of 4 Dec). Delete part 0 from `threads.sbatch`, or wrap it in `if [ "${RACE:-0}" = 1 ]; then ... fi`, so the plain Python race does not run twice and lengthen your job. Keep `bench_kernel.py`: Zhenyang's job calls it.
5. **The default `--time=01:30:00` was sized for the toy instance.** A Toronto run at 1,000,000 steps takes about 0.147 s (job 42254), about 16 times a toy run at 100,000 steps (about 9 ms, job 30974). Submit with a longer `--time` (task T4).
6. **The checksum anchors in the comments of `threads.sbatch` and in the RUNBOOK (3230756977, 1499360352, the race value 180352621, "35 rows") are toy values.** For Toronto the only known anchor is 1380595238 for 64 runs x 1,000,000 steps (job 42254). For other sizes the rule is: one checksum for all strong rows of pool, threads and the sequential row of the same job. With the `--workers 0` line, the strong pool file has 40 rows (8 counts x 5), the threads file 35.
7. **RUNBOOK commit M1 (root README) now clashes with Niko's run guide** in `project/README.md`. Skip M1. Offer Niko the 03 v1 `code/README.md` as raw material; he owns the run guide.
8. **Two Python environments.** Your jobs use the course environment (`jobs/common.sh` puts `/data/software/envs/ospc/bin` first and calls `python`); Máté's use `module load numba/0.58.1-foss-2023a` and `python3`. Not a break: compare times only inside one job. Agree with Máté which one the final runs use (Turilli reproduces with the course environment).

**Verdict.** The 03 v1 code is compatible with today's runner for the toy and generated instances (columns, names and signatures all match; `cache.sbatch` needs no change). To produce the final Toronto numbers, changes 1 to 3 are required, 4 to 6 are strongly recommended, 7 and 8 are coordination.

## Your tasks

### T1. Pull and branch (Fri 4 or Sat 5)

```bash
cd ~/ospc-group-project          # your local clone; any clone works
git switch main && git pull
git log --oneline -1             # 6d0e0f7 or later
git switch -c max-phase2-toronto
git config user.name; git config user.email   # must be your GitHub identity
```

Copy files from `03 v1/code/project/...` as the RUNBOOK's table "Where the files are" says (`V1` variable in its step 4). The RUNBOOK and WALKTHROUGH are on your PC, not in the repo.

### T2. Commit the MUST code in small steps, with the changes above (Sat 5 to Mon 7)

Follow RUNBOOK steps M2 to M6, with these differences. Each commit adds its ai-log rows from `ai-log rows for Max.md` (fill the date; claim only checks you ran).

| Commit | Files | Change before committing | When |
|---|---|---|---|
| M1 | root `README.md` | **Skip** (Niko owns the run guide) | |
| M2 | `src/instances.py`, `src/bench_kernel.py` | Change 1 (Toronto option). Then push this commit to `main` early: Zhenyang waits for it | Sat 5, on `main` by Sun 6 |
| M3 | `src/run_threads.py`, `tests/test_threads.py` | None | Sat 5 or Sun 6 |
| M4 | `jobs/common.sh`, `jobs/threads.sbatch` | Changes 2 to 6 | Sun 6 |
| M5 | `src/cache_experiment.py`, `tests/test_variants.py` | None | Mon 7 |
| M6 | `jobs/cache.sbatch` | None | Mon 7 |
| results | CSVs, `slurm-<job>.out`, `sacct-<job>.txt` | | Wed 9 |
| section | `report/section-max.md` | Your own words | Sun 6 |

Acceptance: `git log --author="Max" --oneline` shows each step as its own commit on different days; every new file has an AI comment at the top and an ai-log row.

### T3. Test on the cluster before the full jobs (Sun 6)

In a JupyterLab terminal, in `project/` of your cluster clone (tests are not timings, so the terminal is fine):

```bash
git pull   # or: git fetch && git checkout max-phase2-toronto
/data/software/envs/ospc/bin/python tests/test_equivalence.py
/data/software/envs/ospc/bin/python tests/test_threads.py
/data/software/envs/ospc/bin/python tests/test_variants.py
```

Expected: eight `ok` lines (`test_numba_fixed_mode_is_valid`, `test_versions_make_the_same_moves`, `test_threads_equal_serial`, `test_threads_equal_pool`, `test_cluster_anchor`, `test_patience`, `test_int64_graph_same_result`, `test_private_copies_same_result`) and nothing that looks like an error. If one fails: stop, keep the output, do not submit jobs.

The Toronto files must be in `project/data/toronto` of your cluster clone (ask Máté how he got them there for job 42254; the runner's `--download` flag is the scripted way, it needs internet). Then two small runs (a few minutes each; 4 physical cores):

```bash
INSTANCE=toronto WORKERS="1 2 4" OSW=4 REPEATS=1 RUNS=64 PER_WORKER=8 STEPS=100000 sbatch -c 8 --time=00:20:00 jobs/threads.sbatch
WORKERS="1 4" PER_WORKER=8 REPEATS=1 SIZES="2419:30029:42" sbatch -c 8 --time=00:10:00 jobs/cache.sbatch
```

(`INSTANCE` exists only after change 2.) Acceptance, threads job: header shows the node, `8 CPUs`, the four thread variables `=1`, `instance=toronto`; every part 1 line (`workers=0`, `workers=1`, `threads=1`, `workers=2`, `threads=2`, `workers=4`, `threads=4`) shows **one** checksum, and `pinned=1` on every `threads=` line; part 2 gives the same checksum for `workers=n` and `threads=n`; last line `done: ...`. Cache job: four variants with one checksum per worker count, no `checksum mismatch`, last line `done: ...`. Then delete the small-run files (`results/slurm-N.out`, `results/*-N*.csv`), merge into `main`, push, and tell Zhenyang, Niko and Máté in the group chat that the code is on `main`.

### T4. The two full jobs (submit Mon 7, finished by Wed 9)

```bash
git switch main && git pull
INSTANCE=toronto RUNS=1024 STEPS=1000000 PER_WORKER=128 sbatch --time=05:00:00 jobs/threads.sbatch
sbatch jobs/cache.sbatch
squeue -u $(whoami)
```

- `STEPS`: use the same value Máté uses for his final strong job (1,000,000 or 1,500,000; ask him on Sat 5).
- `RUNS=1024` and `--time=05:00:00` are judgements, not measurements. Reason: threads vs processes is compared inside this job, and the 10-minute one-worker baseline is shown by Máté's 4,096-run job. Rough estimate from 0.147 s per run (job 42254): strong pool about 1 h, strong threads about 1 h if threads scale worse, weak (128 runs per worker) under 1 h, part 3 a few minutes. Threads speed on Toronto is UNKNOWN. If `sacct` shows `TIMEOUT`, resubmit with a longer `--time`; rows written so far stay in the CSVs but use a complete rerun.
- Cache job: defaults (sizes `2419:30029:42` and `5000:100000:42`, workers 1 to 64, 32 runs per worker, 100,000 steps, 5 repeats, 1 h 30 limit). The RUNBOOK's 15 to 25 minutes is a planning estimate, not measured.
- Both ask 64 CPUs, your whole per-student limit, so the second waits for the first. If one stays pending with a CPU-limit reason, stop your JupyterLab server (it holds 2 CPUs); queued jobs stay queued.

### T5. Check and push the results (as each job ends; all by Wed 9)

```bash
sacct -j N --format=JobID,NodeList,AllocCPUS,ReqMem,Elapsed,TotalCPU,MaxRSS,State | tee results/sacct-N.txt
tail -3 results/slurm-N.out
for f in results/threads-N-strong-pool.csv results/threads-N-strong-threads.csv; do echo "$f"; tail -n +2 "$f" | cut -d, -f15,27 | sort | uniq -c; done
grep -c "checksum mismatch" results/slurm-N2.out     # cache job: must print 0
```

Acceptance: `State` `COMPLETED`; last line starts `done`; both strong files show a single `1,<checksum>` line with the **same** checksum (pool 40 rows, threads 35 rows); weak files: for each worker count the pool and threads checksums agree; cache CSV has 280 rows (4 variants x 7 worker counts x 5 repeats x 2 sizes). If a checksum differs, the performance numbers of that version cannot be used (brief 3.4): keep the output and tell the group, do not rerun blindly.

Commit (two commits, one per job): `git add results/threads-N1-*.csv results/slurm-N1.out results/sacct-N1.txt`, then the cache files. Message: node, job ID, what it measured, the checksum. Then send Niko both job IDs (node evidence) and Renata the file names.

### T6. Your numbers (Wed 9 to Thu 10)

Use the formulas of RUNBOOK section C5, with two updates:

| Code | What | Now from |
|---|---|---|
| P1, P2 | ns per move (Python, NumPy, Numba) and Numba's first-call cost | Zhenyang's `results/race-<job>.csv` (same `bench_kernel.py` columns), no longer part 0 of your job |
| P3 | Speedup of pool and threads at 2 to 64 workers, and e for each n | Your `threads-N1-strong-*.csv`; speedup against the `workers=0` row of the same job (S(n) = median `compute_wall_s` at 0 / median at n) |
| P4, P5 | Random-number time per run alone vs among 32; thread start vs pool start | Same files (`stream_sum_s / runs`, `pool_start_s`) |
| P6 | System time, voluntary context switches, page faults, peak memory at 32: threads vs pool | `slurm-N1.out`, part 3 (`/usr/bin/time -v` blocks) |
| P7 | Weak scaling, pool and threads | `threads-N1-weak-*.csv` |
| P8 | ms per run against busy workers, 4 variants, 2 sizes | `cache-N2.csv` |
| P9 | Measured threads speedup vs the Amdahl model | The model in deck v1 (4.5, 6.0, 7.2 at 8, 16, 32; limit 9.0) used s = 0.111, the toy share of random-number building. **Recompute s for Toronto** from your 1-worker rows: s = `stream_sum_s / (stream_sum_s + anneal_sum_s)`, then S(n) = 1 / (s + (1 - s) / n). Do not reuse 7.2 |

### T7. Hold the deck and upload it (Thu 10 to Sat 12; hard Sun 13 23:59)

1. By Thu 10, collect from each person their final numbers **with file and job ID**: Máté (strong Toronto, schedule M1), Zhenyang (race P1, P2, plain Python baseline Z1, profile), Abdelaziz (instance table A1, business numbers), Niko (correctness and OS lines), Renata (final PNGs, Amdahl and Karp-Flatt table). Keep them in a new numbers register (B1).
2. Replace the toy numbers of deck v1 (register codes E1 to E15, job 30974) wherever a slide talks about the headline result; keep a toy number only where the slide says it is the toy run (for example the seed-fix story on slide 3). Fill every placeholder of `FILL after jobs.md` (P1 to P9, Z1, M1, A1); delete NICE lines (Q1, Q3, Q5) unless that work was done. Update slide 6's title with the real speedup.
3. Recount words per speaker (`FILL after jobs.md`, "After filling", step 3). The full talk must stay under 12:00.
4. Export a PDF, send it to the group for a last look (Fri 11 or Sat 12), upload on Blackboard, assignment **"Presentation slides"**, PDF or PowerPoint, one per group, **target Sat 12, hard Sun 13 23:59, late not accepted** (no slides = no talk, no Q&A, 0 for Presentation and Teaching). Submit it yourself and tell the group when it is in, with a screenshot of the confirmation.

### T8. Report section, about 250 words (Sun 6 to Abdelaziz)

Start from `report section draft (Max).md` (03 v1) and reword it in your own voice. Put it in `project/report/section-max.md` (commit with an ai-log row). Numbers still to come stay as `[pending, job X]` until Thu 10. See "Your report section" below.

### T9. Teaching part rehearsal (from Mon 7) and walkthrough call (Fri 11 or Sat 12)

Rehearse slides 8 to 10 aloud to 3:15. In the walkthrough call, explain `core.py`, `anneal_numba.py`, `run_threads.py` and `cache_experiment.py` in about 5 minutes; the `WALKTHROUGH for Max.md` has the line-by-line notes and 10 likely questions.

### T10. Ask Turilli the talk day (proposed, Sat 5)

The talk day is not on Blackboard; we assume Tue 15 Dec. Post one short question on the group board (draft in plan A5, "Dear Professor, ..."). Tell the group the answer.

## Dependencies

| You wait for | What | By |
|---|---|---|
| Máté | Turilli's feedback list; final `STEPS`; how the Toronto data got onto the cluster | Fri 4 to Sat 5 |
| Zhenyang | `results/race-<job>.csv` and the plain Python baseline (P1, P2, Z1) | Wed 9 |
| Renata | Final PNGs (`dpi=200`) and the Amdahl and Karp-Flatt table | Thu 10 |
| Everyone | Final numbers with file and job ID | Thu 10 |

| Waits for you | What | By |
|---|---|---|
| Zhenyang | `instances.py` with Toronto + `bench_kernel.py` on `main` | Sun 6 |
| Niko | `run_threads.py` + `tests/test_threads.py` on `main`; job IDs of your two full jobs | Sun 6 to Mon 7; Wed 9 |
| Máté | Your thread code on `main` to check against the runner | Mon 7 |
| Renata | Your five CSV files | Wed 9 |
| Abdelaziz | Your report section | Sun 6 |
| Everyone | The final deck PDF | Sat 12 |

## Your talk part: slides 8 to 10, 3:15 (teaching part, 3 to 4 min required)

| Slide | Title | Target | Content |
|---|---|---|---|
| 8 | Numba in one slide: compile the loop you already wrote | 0:50 | What Numba is; why it fits SA (each move depends on the one before, NumPy cannot vectorise the chain, a Python loop pays the interpreter every step); the complete example (longest rising run in ten million numbers); in our solver the change was one line |
| 9 | When it helps, and when it does not: our own measurements | 1:10 | ns per move Python vs NumPy vs Numba [P1], same method, one core; compile cost [P2]; does not help for code NumPy already runs compiled, tiny jobs, non-numeric code; rule: profile first, compile only the dominant numeric loop |
| 10 | How to start, and three traps | 1:15 | Numba is in the course environment; `njit` above an array function, test against Python; traps: compile on first call (warm up, `cache=True`), `nogil=True` frees only the compiled function, `parallel=True` brings its own threads (workers x threads at most the CPUs; no fastmath); the threads result [P3, P4, P6] against the model [P9] |

**Q&A: be ready to answer (Turilli picks who answers)**
- What `@njit(cache=True, nogil=True)` does, word by word; why no `fastmath` (results must match exactly).
- How you measured compile time (empty `NUMBA_CACHE_DIR`, first call minus second call).
- Why the process pool is the first approach and threads the second; what holds the GIL in a run (the Python and NumPy code around the kernel, including building the random numbers); why threads scale as they did [P3].
- Why one level of parallelism (thread variables = 1); why one worker or thread per physical core; what 64 workers on 32 cores shows.
- The cache experiment: Lecture 16 method (one run alone, then among n), shared (fork) vs private (spawn) graph, int32 vs int64, what the result means.
- The core contract: why no solver draws random numbers; why `make_stream` uses `spawn_key` (the seed fix); how the checksum proves equivalence.
- Any number on slides 8 to 10: which job, which file, which node.

## Your report section (about 250 words, Sun 6 to Abdelaziz)

Title: "Numba, a second parallel approach and the cache experiment". Covers these brief items: **the additional technique compared with the other versions using the same measurement method**, part of **parallel design and justification** (the second approach at a different level), part of **scaling results and interpretation** (caches, negative results).
1. Numba (about 75 words): what was compiled and why NumPy cannot vectorise it; ns per move of the three versions [P1]; compile cost and break-even [P2]; equivalence proven by tests.
2. Threads (about 95 words): same queue, threads in one process sharing one graph, `nogil` kernel; speedup vs the pool in the same job [P3]; the Amdahl model with the Toronto s and the measurement [P9]; why (random numbers alone vs among 32 threads [P4], context switches [P6]); what threads do better (start time [P5], memory). Conclusion for this workload.
3. Cache (about 80 words): the method, the 2 x 2 variants, per-run time alone vs among 32 [P8], one sentence of reading.
Two lines for Abdelaziz's GenAI paragraph: where AI wrote first versions of your files and where you corrected them.

## Rules for your work (the same block is in every task file)

1. **Pull first.** `git pull` on `main` before every work session (others push every day). If you work on a branch, merge `main` into it before you push.
2. **Your own commits, small, over several days.** Commit from your own GitHub account (check `git config user.name` and `git config user.email` on every machine you use, including the cluster). One logical change per commit, a clear message. Commit spread per person is graded (brief section 7).
3. **AI comment above every generated block.** Format, as at the top of `src/runner.py`: `# Written with <tool> (<company>). Main prompt: "<the main prompt>". Reviewed and owned by <name>.` Also for job scripts and notebook cells.
4. **An ai-log row for every file you add or change.** In `project/report/ai-log.md`, at the end of the table: `| <date> | <who> | <tool> | <file> | <main prompt> | <how you checked it> |`. Only claim checks you really ran. Edit the file in an editor; never overwrite it.
5. **Never commit**: small-run test output, `project/data/` (Toronto files), virtual environments, anything you cannot explain line by line.
6. **Numbers.** Every number you send to Max (deck) or Abdelaziz (report) comes with its file and job ID, for example "median 1.200 s, `results/scaling-30974.csv`, job 30974". Never an estimate presented as a measurement.
