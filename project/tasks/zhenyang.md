# Zhenyang: your tasks to Tue 15 Dec (baseline, race, profiling, load balancing)

Prepared by Max, Fri 4 Dec 2026. Read the whole file once, then work through the numbered tasks. Everything here was checked against the repo at `6d0e0f7`.

## Who you are on the team

- **Zhenyang Rao Xu** (Person 2). Role: the sequential baseline and its characterisation. This is the rubric criterion "Sequential baseline and profiling", **15 of the 100 points**: a correct, tested baseline; profiling that finds the real bottleneck; the parallelisable fraction estimated and justified. Turilli also asked explicitly to **measure** plain Python and NumPy on one core (not extrapolate from Numba), to report the Python : NumPy : Numba ratio as a result, and to measure Numba's compile time on its own.
- **Done, in the repo:** `src/anneal_python.py` (`cdaed4b`, 15 Nov), `src/anneal_numpy.py` (`aa53cce`, 15 Nov), their ai-log rows (`9b60aef`). Both make exactly the same moves as the Numba solver (Niko's `tests/test_equivalence.py` checks it).
- **Commits:** 7, the fewest in the team. Commit spread is graded: this week you need several small commits of your own (a job script, results, a script, your report section).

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

### T1. Read what exists, agree the instances (Fri 4 to Sat 5)

1. `git pull`, then read `results/profile-42234.txt` and `results/slurm-42234.out` (Máté's cProfile job, toy instance, node julia): one plain Python run of 100,000 steps took 1.78 s with the profiler and 0.444 s without; `_anneal` 1.41 s own time, `abs` 0.36 s, `make_stream` 0.004 s; for a batch of 8 runs, serial 0.030 s vs parallel 3.554 s, s = 0.85%.
2. Read `results/scaling-42254.csv` (Toronto, workers 0 and 1, 64 runs x 1,000,000 steps): at `workers=0`, `anneal_sum_s` 8.790 s, `stream_sum_s` 0.643 s, `load_s` 0.798 s, `prepare_s` 0.007 s. These columns are where the Numba time goes; cProfile cannot see inside a Numba function.
3. Ask Abdelaziz (by Sat 5) for the small and the large Toronto instance for the mixed test (T5).
4. Wait for Max to push `src/instances.py` with `--instance toronto` and `src/bench_kernel.py` (promised by Sun 6). Your race (T2) and Toronto profile (T4) use them. If they are not on `main` by Mon 7 morning, tell Max in the group chat.

### T2. The one-core race on Toronto: Python vs NumPy vs Numba (job script Sun 6 or Mon 7, results pushed by Wed 9)

`src/bench_kernel.py` (Max) runs the same runs with each version on one pinned CPU, times each run and the first and second Numba call, and stops with an error if the versions end with different timetables. Its CSV columns: `version, instance, n_exams, n_students, n_slots, runs, steps, repeat, workers, first_call_s, second_call_s, stream_s, anneal_s, accepted, steps_done, checksum, node, job_id, date`.

Write your own job script `jobs/race.sbatch` (your file, your commit, AI comment at the top if a tool helped). It should do what this sketch does:

```bash
#!/bin/bash -l
#SBATCH --job-name=ospc-race
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2          # one physical core (two hardware threads)
#SBATCH --mem=4G
#SBATCH --time=02:00:00
#SBATCH --output=results/slurm-%j.out
set -euo pipefail
REPEATS=${REPEATS:-5}; RUNS=${RUNS:-5}; STEPS=${STEPS:-1000000}
INSTANCE=${INSTANCE:-toronto}; DATA_DIR=${DATA_DIR:-../data/toronto}; TORONTO_NAME=${TORONTO_NAME:-uta-s-92}
cd "${SLURM_SUBMIT_DIR:-.}/src"
. ../jobs/common.sh                # course environment, thread variables = 1, header with node and load
OUT="../results/race-${SLURM_JOB_ID:-local}.csv"
SCRATCH=$(mktemp -d); trap 'rm -rf "$SCRATCH"' EXIT
for r in $(seq 0 $((REPEATS - 1))); do
  mkdir "$SCRATCH/numba-cache-$r"   # empty cache: Numba's first call includes compiling
  NUMBA_CACHE_DIR="$SCRATCH/numba-cache-$r" python bench_kernel.py --versions python,numpy,numba \
    --runs "$RUNS" --steps "$STEPS" --repeat "$r" --instance "$INSTANCE" \
    --data-dir "$DATA_DIR" --toronto-name "$TORONTO_NAME" --out "$OUT"
done
echo "done: $OUT"
```

(`jobs/common.sh` and the `--instance toronto` option of `bench_kernel.py` exist only after Max's push.) Sizes: the plain Python speed on Toronto is UNKNOWN, so test first, then size:

```bash
REPEATS=1 RUNS=1 STEPS=100000 sbatch --time=00:15:00 jobs/race.sbatch
```

Read the three `... ns per step` lines in `results/slurm-N.out`. Choose `RUNS` and `STEPS` so that the plain Python part of one repeat takes a few minutes (a judgement; `STEPS` equal to Máté's final value is nicest, `RUNS=5` is the default). Then submit the full race with 5 repeats and a `--time` about twice your estimate.

Acceptance: `COMPLETED` in `sacct`; 15 rows (3 versions x 5 repeats); one checksum per repeat across the three versions (the script stops otherwise); the numba `first_call_s` clearly larger than `second_call_s`. Your numbers:
- **P1**, ns per move for each version: median over the 5 repeats of `1e9 * anneal_s / steps_done`.
- **P2**, Numba compile cost: median of `first_call_s - second_call_s` for the numba rows; and that time divided by the plain Python time per move = how many plain Python moves the compile costs.

Commit `jobs/race.sbatch` (one commit), then `results/race-N.csv`, `results/slurm-N.out`, `results/sacct-N.txt` (another commit), ai-log rows. Send the numbers with file and job ID to Max (slides 3 and 9) and the file name to Renata (bar chart, log scale).

### T3. The plain Python baseline of at least 10 minutes (Mon 7, pushed by Wed 9)

The brief (3.1) wants the sequential baseline at full size to run at least 10 minutes on one core. Show it in plain Python, with the Numba time of the same runs next to it, in one job on one core:

```bash
sbatch -p cpu -c 2 --mem=4G --time=03:00:00 -o results/slurm-%j.out --wrap '. jobs/common.sh && cd src && /usr/bin/time -v python bench_kernel.py --versions python,numba --runs 64 --steps 1000000 --instance toronto --out ../results/baseline-python-$SLURM_JOB_ID.csv'
```

- 64 runs x 1,000,000 steps on uta-s-92 is the size of Máté's job 42254, so the checksum **must be 1380595238**. That is your correctness anchor.
- Whether 64 runs reach 10 minutes in plain Python depends on the ns per step from T2. If not, raise `--runs` (then there is no known anchor, but the script still checks Python against Numba). Size and `--time` are judgements from T2.
- `/usr/bin/time -v` adds the OS view of the serial run (percent CPU, maximum resident memory, context switches) for the workload characterisation.

Acceptance: `COMPLETED`; two rows (python, numba) with the same checksum; the python row's `anneal_s + stream_s` at least 600 s. **Z1** (slide 2) = that plain Python time; the ratio Python / Numba at this size is a result for the report. Commit CSV, `slurm-N.out`, `sacct-N.txt`, ai-log row.

### T4. Profile findings: where the time goes and the serial fraction (Mon 7 to Tue 8)

1. **Toronto profile of plain Python** (one run, so the profiler's overhead stays small):
   ```bash
   sbatch -p cpu -c 2 --mem=4G --time=00:30:00 -o results/profile-toronto-%j.txt --wrap '. jobs/common.sh && cd src && python -m cProfile -s tottime bench_kernel.py --versions python --runs 1 --steps 100000 --instance toronto --out /dev/null'
   ```
   Read: share of time in `_anneal` and `abs`, `make_stream`, and the one-off parts (`load_toronto`, `instance_from_students`, `initial_timetable`). Compare with the toy profile of job 42234. (Optional: add a Toronto option to `profiling/profile_baseline.py`; it is Máté's file, so agree with him first.)
2. **Numba side** (cProfile sees a Numba call as one block): use the columns of Máté's final strong job (`results/scaling-<job>.csv`, `workers=0` rows): `anneal_sum_s` (compute), `stream_sum_s` (random numbers, NumPy), `load_s` and `prepare_s` (serial, once per job), `compute_wall_s`.
3. **Serial fraction from profiling.** Serial = work done once before the runs can be shared (`load_s + prepare_s`, plus `write_s`); parallel = the runs (`compute_wall_s`). s = serial / (serial + parallel), at the full size. **Agree the exact definition with Renata** before you send it: her notebook currently uses serial = `pool_start_s + load_s + prepare_s + write_s` over `total_s`. She compares your s with Amdahl and Karp-Flatt from the measured speedups (the brief asks for this comparison).
4. Write the findings in 5 to 8 lines for Max and Renata, every number with file and job ID. Commit the profile output and an ai-log row.

### T5. Load-balancing test: a mixed small and large instance, static vs dynamic (Tue 8; time-box it)

Idea (team list of 4 Dec): runs of very different length in one batch, so a static split leaves workers idle while a dynamic queue keeps them busy. **There is no option for this today**: `runner.py` runs one instance per batch. It needs a small new script of yours, for example `src/mixed_runs.py`:
- loads the small and the large instance (Abdelaziz's choice) and their `initial_timetable` once; starts a pool of `--workers` processes (fork) that hold both;
- the queue items are `(instance, run_id)`; one fixed task order (for example all large runs first) written in the docstring;
- `--schedule static` = contiguous blocks per worker (as `runner.run_batch`), `--schedule dynamic --chunk c` = one shared queue;
- reuses `runner.pin_order` for pinning; times `compute_wall_s` and busy time per worker; writes one CSV row per (schedule, chunk, repeat) with `imbalance` = max busy / mean busy, and one checksum per instance;
- correctness check: the checksum of the small runs must equal `runner.py --instance toronto --toronto-name <small> --runs <same number>` (and the same for the large runs).
Add a job script `jobs/mixed.sbatch` (5 repeats, thread variables set, `-c 32` = 16 cores as in `schedule.sbatch`). Ask Máté to review the pool part (it mirrors his runner).

**Time-box:** if it does not run correctly by Tue 8 evening, stop, and say in your report section that load balancing is shown by Máté's static vs dynamic job with patience. A clear negative or partial result is fine; a half-working script in the repo is not (do not commit code that fails).

### T6. Report section (Sun 6) and talk (from Mon 7)

See below. Your section goes to Abdelaziz on Sun 6 with `[pending, job X]` for numbers not measured yet; final numbers by Thu 10.

## Dependencies

| You wait for | What | By |
|---|---|---|
| Max | `src/instances.py` with Toronto, `src/bench_kernel.py`, `jobs/common.sh` on `main` | Sun 6 (Mon 7 at the latest) |
| Abdelaziz | Small and large instance names for T5 | Sat 5 |
| Máté | Final `STEPS`; his final strong CSV (for T4 step 2) | Sat 5; Tue 8 |
| Renata | Agreement on the serial-fraction definition | Tue 8 |

| Waits for you | What | By |
|---|---|---|
| Max (slides 3 and 9, report) | P1, P2 (race), Z1 (plain Python baseline), with file and job ID | Wed 9 |
| Renata | `results/race-N.csv` (bar chart) and your serial fraction s | Wed 9 |
| Niko | Job IDs of your jobs (node evidence) | as each job ends |
| Abdelaziz | Your report section | Sun 6 |

## Your talk part: slide 3, about 1:25 (plus handover)

Slide 3, "Baseline: one core, three versions, and a surprise in the profile". Content (script v1, rewrite in your own words): what kind of work this is (compute-bound: about 392% CPU for 4 workers, 2% system time, no swapping; system-call time mostly waiting, reading and writing about 1%; these are Niko's toy jobs 31049 and 31056); the profile found the real bottleneck, building the random numbers (38 of 71 s before the seed fix, job 30212; 4 of 37 s after, job 30974); the race: ns per move in plain Python and NumPy [P1], Numba about 80 ns on the toy instance (replace with your Toronto race); what cannot run in parallel: the timed serial part. **Replace the toy numbers with your Toronto ones where they exist; say which instance each number is from.** End with the handover: "Máté shows how we split it."

**Q&A: be ready to answer**
- Your two solvers line by line: how `anneal_python.py` and `anneal_numpy.py` do the contract step, why NumPy only vectorises over the neighbours of one exam and still pays Python overhead every step.
- Why the three versions make identical moves (pre-made stream, integer delta, same accept test) and how that is tested.
- How cProfile works and why it slows code (1.78 s with vs 0.444 s without, job 42234); why it cannot see inside Numba and which CSV columns you used instead.
- The serial fraction: what is serial, how you measured it, how it compares with Amdahl and Karp-Flatt from the speedups (Renata).
- Why the baseline must be at least 10 minutes and how T3 shows it; the compile cost [P2] and when Numba does not pay off.
- The mixed test: what static and dynamic do with runs of different length, and what you found (or why it was dropped).

## Your report section (about 250 words, Sun 6 to Abdelaziz)

Title: "Sequential baseline and profiling". Covers the brief's **baseline and profiling findings** and part of **workload characterisation**:
1. The baseline: plain Python version, tested on a small input with a checkable answer (same moves as NumPy and Numba, exact integer comparison); full size at least 10 minutes on one core [Z1] (about 60 words).
2. The race: ns per move Python : NumPy : Numba on one core, same job and node [P1]; Numba compile time [P2] (about 60 words).
3. Profiling: where the time goes (toy and Toronto), the bottleneck found and fixed (random-number building, the seed fix), what cProfile cannot see and how you measured the Numba side (about 80 words).
4. Serial fraction from profiling and its justification, to be compared with the measured speedups in Renata's section (about 50 words).
Put it in `project/report/section-zhenyang.md` (commit and ai-log row).

## Rules for your work (the same block is in every task file)

1. **Pull first.** `git pull` on `main` before every work session (others push every day). If you work on a branch, merge `main` into it before you push.
2. **Your own commits, small, over several days.** Commit from your own GitHub account (check `git config user.name` and `git config user.email` on every machine you use, including the cluster). One logical change per commit, a clear message. Commit spread per person is graded (brief section 7).
3. **AI comment above every generated block.** Format, as at the top of `src/runner.py`: `# Written with <tool> (<company>). Main prompt: "<the main prompt>". Reviewed and owned by <name>.` Also for job scripts and notebook cells.
4. **An ai-log row for every file you add or change.** In `project/report/ai-log.md`, at the end of the table: `| <date> | <who> | <tool> | <file> | <main prompt> | <how you checked it> |`. Only claim checks you really ran. Edit the file in an editor; never overwrite it.
5. **Never commit**: small-run test output, `project/data/` (Toronto files), virtual environments, anything you cannot explain line by line.
6. **Numbers.** Every number you send to Max (deck) or Abdelaziz (report) comes with its file and job ID, for example "median 1.200 s, `results/scaling-30974.csv`, job 30974". Never an estimate presented as a measurement.
