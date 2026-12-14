<!-- Written with Claude Code (Anthropic). Main prompt: "I'm Niko, Person 4 (tests, OS evidence, README run guide)... Read project/tasks/niko.md and give me my task list and the first step." Reviewed and owned by Nikolozi. -->

# OSPC team 8 (Operating Systems and Parallel Computing, IE, Fall 2026)

| Folder | What |
|---|---|
| [`lab1/`](lab1/) | Lab 1, "The Nightly Report" (finished 2 Nov 2026). Run it from inside `lab1/`: `./run_report.sh`. |
| [`project/`](project/) | Group project: parallel exam timetabling on the HPC cluster. Plan, rules and code contract: [`project/README.md`](project/README.md). |

Team: Máté Antal, Maximiliano Biatturi, Nikolozi Jorbenadze, Renata Kovács, Abdelaziz Moumen, Zhenyang Rao Xu.

# Run guide for the project (fresh clone, on the cluster)

All commands run in a terminal on the cluster: JupyterHub (https://jupyter.iesci.tech:8085), then File > New > Terminal. Timings come only from batch jobs (`sbatch`), never from a notebook.

## 1. Clone

```bash
git clone https://github.com/MaxTB9/ospc-lab1-a8.git
```
```bash
cd ospc-lab1-a8/project
```

All later commands run from this `project/` folder.

## 2. Get the Toronto data

The benchmark files are downloaded, never committed (`project/data/` is in `.gitignore`).

```bash
mkdir -p data/toronto
```
```bash
curl -L -o data/toronto/Toronto.zip https://people.cs.nott.ac.uk/pszrq/files/II.zip
```
```bash
/data/software/envs/ospc/bin/python -m zipfile -e data/toronto/Toronto.zip data/toronto
```

## 3. Check that every version gives the same answer

```bash
/data/software/envs/ospc/bin/python tests/test_equivalence.py
```
```bash
/data/software/envs/ospc/bin/python tests/test_threads.py
```
```bash
/data/software/envs/ospc/bin/python tests/test_variants.py
```

Expected: 13 lines starting with `ok` (7, 4 and 2), as in `results/tests-43831.out`. Without the Toronto data the Toronto tests print `SKIPPED` instead.

## 4. Small run (under 5 minutes)

At most 4 workers, 256 runs of 100,000 steps, 2 repeats, on the built-in toy instance. `-c 8` is 4 physical cores.

```bash
WORKERS="1 2 4" REPEATS=2 RUNS=256 STEPS=100000 sbatch -c 8 --time=00:10:00 jobs/scaling.sbatch
```

`sbatch` prints `Submitted batch job N`. Check with `squeue -u $(whoami)`; when N is no longer listed, replace N with your job number:

```bash
cat results/slurm-N.out
```

Expected: a header (thread variables, node, CPU list, `lscpu` lines, node load), six lines `workers=... checksum=3230756977`, and `done: ../results/scaling-N.csv` (6 rows). The checksum is the same on every line: the timetables do not depend on the number of workers.

The same on Toronto, with the sequential run (`0`) as the first line; all three lines must show one checksum:

```bash
INSTANCE=toronto WORKERS="0 1 2" REPEATS=1 RUNS=64 STEPS=100000 sbatch -c 4 --time=00:10:00 jobs/scaling.sbatch
```

Output of small runs is test output: do not commit it.

## 5. The full experiments

The commands for the group's final jobs (Toronto uta-s-92 unless stated), with the time each one took. Slurm allows one student 64 CPUs, 4 running and 8 submitted jobs, so the large ones run one at a time. The `--time` values here are limits that leave room above the measured time.

| Experiment | Command (from `project/`) | Job | Elapsed |
|---|---|---|---|
| Strong scaling, sequential and 1 to 64 workers | `INSTANCE=toronto RUNS=4096 STEPS=1500000 sbatch --time=05:00:00 jobs/scaling.sbatch` | 43290 | 03:47:16 |
| Static vs dynamic scheduling, chunks 1 to 32 | `INSTANCE=toronto sbatch -c 32 jobs/schedule.sbatch` | 43412 | 00:01:37 |
| Process pool vs threads, strong and weak scaling | `INSTANCE=toronto RUNS=1024 STEPS=1000000 PER_WORKER=128 sbatch --time=03:00:00 jobs/threads.sbatch` | 42327 | 01:43:34 |
| Clean baseline rerun (1 and 2 workers) | `INSTANCE=toronto WORKERS="1 2" OSW=2 RUNS=1024 STEPS=1000000 PER_WORKER=128 sbatch --time=02:00:00 jobs/threads.sbatch` | 42455 | 01:09:15 |
| Cache: shared or private graph, int32 or int64 (generated instances) | `sbatch jobs/cache.sbatch` | 42328 | 00:20:08 |
| One core: Python vs NumPy vs Numba | `RUNS=20 sbatch jobs/race.sbatch` | 43407 | 00:28:06 |
| Plain Python baseline, 128 runs | `sbatch -p cpu -c 2 --mem=4G --time=03:00:00 -o results/slurm-%j.out --wrap '. jobs/common.sh && cd src && /usr/bin/time -v python bench_kernel.py --versions python,numba --runs 128 --steps 1500000 --instance toronto --out ../results/baseline-python-$SLURM_JOB_ID.csv'` | 43408 | 00:19:07 |
| cProfile of the plain Python solver | `sbatch -p cpu -c 2 --mem=4G --time=00:30:00 -o results/profile-toronto-%j.txt --wrap '. jobs/common.sh && cd src && python -m cProfile -s tottime bench_kernel.py --versions python --runs 1 --steps 100000 --instance toronto --out /dev/null'` | 43433 | 00:00:04 |

Job 42327 was preempted once and rerun by Slurm, and its CSVs hold both attempts: use the rows with `node = fortran` ([`results/NOTES-42327-42328.md`](project/results/NOTES-42327-42328.md)). An earlier profile of the sequential baseline runs with `sbatch jobs/profile.sbatch` (job 42234). Node, CPU list and efficiency of each final job are in `project/results/node-<job>.txt`.

**Plots and tables:** open `analysis/scaling.ipynb` in JupyterLab and run all cells. It reads the committed result files of the jobs above and writes the PNGs into `analysis/`.

**Instance table:** the 13 Toronto instances (slots, exams, students, enrolments, conflict density, clash-free start) are in `project/results/toronto-instances.csv`, made by `src/instance_table.py` from the Toronto data.

To make it again. Step 2 gets only 6 of the 13 instances (`II.zip`), so first take the other 7 from the full archive, then run the script (it rewrites the CSV). Use `unzip`: Python's `zipfile` cannot read this old archive. Extract only these 7, so that uta-s-92 stays the `II.zip` version.

```bash
curl -L -o data/toronto/Toronto-all.zip https://people.cs.nott.ac.uk/pszrq/files/Toronto.zip
```
```bash
unzip -n data/toronto/Toronto-all.zip 'car-*' 'kfu-*' 'lse-*' 'rye-*' 'tre-*' 'ute-*' -d data/toronto
```
```bash
/data/software/envs/ospc/bin/python src/instance_table.py
```

**Report:** the members' sections are in `project/report/` (`section-*.md`, figure captions in `captions-renata.md`), and the AI-use log is `project/report/ai-log.md`.

## 6. Options

`src/runner.py` (process pool): `--workers 1,2,4` (`0` = sequential run, no pool), `--repeats`, `--runs`, `--steps`, `--patience`, `--schedule static|dynamic`, `--chunk`, `--instance toy|generated|toronto`, `--exams`, `--students`, `--slots` (generated), `--data-dir`, `--toronto-name` (default `uta-s-92`), `--download` (fetches the Toronto data, needs internet), `--out`. `src/run_threads.py` takes `--threads` instead of `--workers`.

The job scripts take the same settings as environment variables in front of `sbatch`:

| Script | Variables |
|---|---|
| `jobs/scaling.sbatch` | `WORKERS REPEATS RUNS STEPS SCHEDULE CHUNK INSTANCE DATA_DIR TORONTO_NAME EXAMS STUDENTS SLOTS` |
| `jobs/schedule.sbatch` | `WORKERS CHUNKS REPEATS RUNS STEPS PATIENCE INSTANCE DATA_DIR TORONTO_NAME EXAMS STUDENTS SLOTS` |
| `jobs/threads.sbatch` | `WORKERS REPEATS RUNS STEPS PER_WORKER OSW INSTANCE DATA_DIR TORONTO_NAME RACE RACE_RUNS` |
| `jobs/cache.sbatch` | `WORKERS PER_WORKER STEPS REPEATS SIZES` |
| `jobs/race.sbatch` | `REPEATS RUNS STEPS INSTANCE DATA_DIR TORONTO_NAME` |
| `jobs/profile.sbatch` | `STEPS RUNS` |

## 7. Operating-system measurements

The group's results are in `project/results/os-*.txt`; the Toronto figures are in `os-toronto.txt`. To repeat the CPU-bound check on 4 workers:

```bash
sbatch --wait -p cpu -n 1 -c 8 -t 10 -o ~/time-v.out --wrap "cd src && /usr/bin/time -v /data/software/envs/ospc/bin/python runner.py --workers 4 --repeats 1 --runs 4096 --steps 100000 --out ~/time-v.csv"
```
```bash
cat ~/time-v.out
```

Look at `Percent of CPU this job got` (about 390 % for 4 busy workers), `Swaps` and the page faults. For system calls, replace `/usr/bin/time -v` with `strace -c -f -o ~/strace-4w.txt` and use `--runs 256`. For a finished job:

```bash
sacct -j N --format=JobID,NodeList,AllocCPUS,ReqMem,Elapsed,TotalCPU,MaxRSS,State
```

## 8. Environments and thread variables

| Used by | Python and Numba |
|---|---|
| `scaling.sbatch`, `schedule.sbatch`, `profile.sbatch` | `module load numba/0.58.1-foss-2023a` (Python 3.11.3, Numba 0.58.1) |
| `threads.sbatch`, `cache.sbatch`, `race.sbatch`, the two `--wrap` jobs, the tests | course environment `/data/software/envs/ospc` (Python 3.12, Numba 0.68.0) |

Compare timings only within one environment. Every job sets `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` and `NUMBA_NUM_THREADS` to 1 and prints them, so the only parallelism is our workers or threads.

## 9. Cluster notes

- Slurm counts every hardware thread as a CPU: `-c 2K` is K physical cores. With `-c 4`, 4 workers share 2 cores and run much slower (job 31049, `project/results/os-time-v-31049.txt`).
- Your JupyterLab terminal runs inside a Slurm job, so use `sbatch`, not `srun`, to reach other nodes.
- An output file read right after `sbatch` may be an old one: wait for the job, or use `sbatch --wait`.
- Other users share the nodes, which changes timings; every result records the node and its load.

## 10. The Numba example of the talk

`talk/numba_example.py` runs one annealing run of our solver in plain Python and with Numba on the toy instance, shows the first (compiling) and the second Numba call, and checks that all give the same timetable. It takes a few seconds:

```bash
/data/software/envs/ospc/bin/python talk/numba_example.py
```

What it shows and an example output: [`project/talk/README.md`](project/talk/README.md).
