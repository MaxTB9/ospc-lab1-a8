# Task files: what is left, who does it, by when (Fri 4 Dec 2026)

Prepared by Max for Group 8 (OSPC, Prof. Turilli). One file per person. Each file is written so that you, or your own AI assistant, can act on it without any other context: give it your file and the repo.

| File | Person | Role |
|---|---|---|
| [max.md](max.md) | Max (Maximiliano Biatturi) | Numba and optimisation: threads version, cache experiment, Numba teaching part, holds the deck |
| [mate.md](mate.md) | Máté Antal | Runner and Slurm jobs: final strong scaling and scheduling runs on Toronto |
| [zhenyang.md](zhenyang.md) | Zhenyang Rao Xu | Baseline and profiling: Python vs NumPy vs Numba race, profile, load-balancing test |
| [abdelaziz.md](abdelaziz.md) | Abdelaziz Moumen | Data and business case, report editor |
| [niko.md](niko.md) | Niko (Nikolozi Jorbenadze) | Correctness, OS evidence, README run guide |
| [renata.md](renata.md) | Renata Kovács | Plots and scaling analysis |

**Before anything else: Máté shares Turilli's feedback list; check your tasks against it** (in the group chat, today). Máté's 4 Dec commits cite "professor feedback, points 1 and 3", but the full list is not in the repo or in any shared file. Until we have it, these task files may miss a point.

## Timeline

| When | What | Who |
|---|---|---|
| Fri 4 Dec (today) | Máté posts Turilli's feedback list. Everyone pulls `main` and reads their task file | Máté, all |
| Sat 5 Dec | Abdelaziz tells Zhenyang the small and the large Toronto instance for the mixed test. Máté submits the final strong-scaling job (after a small test) | Abdelaziz, Máté |
| **Sun 6 Dec** | **Report sections (about 250 words each) to Abdelaziz.** Max pushes `instances.py` (with Toronto) and `bench_kernel.py`, so Zhenyang and Niko can start | All, Max |
| Mon 7 to Tue 8 Dec | Remaining cluster jobs submitted (Max: threads and cache; Zhenyang: race, baseline, profile, mixed test; Máté: schedule). Niko adds node evidence as each job finishes | Max, Zhenyang, Máté, Niko |
| **Wed 9 Dec** | **All cluster jobs finished and their CSVs, `slurm-<job>.out` and `sacct` lines pushed.** The queue gets crowded before deadlines: submit early | All job owners |
| **Thu 10 Dec** | **Numbers frozen.** Abdelaziz sends round the 1,500-word draft. Renata sends the final PNGs to Max. Max fills the deck. Code freeze (proposed): after this only README, report and deck change | All |
| Fri 11 or Sat 12 Dec | Code walkthrough call (about 5 min per person: explain your own code) plus one timed rehearsal of the full talk | All |
| Sat 12 Dec | Target: slides uploaded on Blackboard by Max | Max |
| **Sun 13 Dec, 23:59** | **Hard deadline for the slides** ("Presentation slides", PDF or PowerPoint, one per group). Late is not accepted: no slides means we do not present, no Q&A, 0 for Presentation and Teaching | Max |
| Mon 14 Dec | Final fresh-clone test of the whole README on the cluster (Niko). Final report PDF ready (Abdelaziz) | Niko, Abdelaziz |
| **Tue 15 Dec** | **Talk** (assumed, not on Blackboard: to be confirmed), 12 min + 3 min Q&A, everyone speaks. **Repo and report PDF due 23:59** ("Group Project" on Blackboard) | All |

## Who waits for whom

| Waits | For | What exactly | Needed by |
|---|---|---|---|
| Everyone | Máté | Turilli's feedback list | Fri 4 |
| Zhenyang | Abdelaziz | Names of the small and the large Toronto instance for the mixed test | Sat 5 |
| Zhenyang | Max | `src/instances.py` with `--instance toronto` and `src/bench_kernel.py` on `main` (the race and the Toronto profile use them) | Sun 6 |
| Niko | Max | `src/run_threads.py` and `tests/test_threads.py` on `main` (to extend the equivalence tests to threads) | Sun 6 to Mon 7 |
| Máté | Max | Max's thread code on `main` (Máté checks it still matches the runner: same CSV columns) | Mon 7 |
| Renata | Máté | `results/scaling-<job>.csv` (strong, Toronto, workers 0 to 64) and `results/schedule-<job>.csv` | Wed 9 at the latest |
| Renata | Max | `results/threads-<job>-strong-pool.csv`, `-strong-threads.csv`, `-weak-pool.csv`, `-weak-threads.csv`, `results/cache-<job>.csv` | Wed 9 at the latest |
| Renata, Max | Zhenyang | `results/race-<job>.csv` (ns per move: Python, NumPy, Numba; Numba first call) and the profile result | Wed 9 at the latest |
| Renata | Zhenyang | Serial fraction from profiling (to compare with Amdahl and Karp-Flatt from the speedups) | Wed 9 |
| Niko | Every job owner | Job IDs of every final job (for `sacct` and node evidence) | as each job ends |
| Abdelaziz | Máté, Max | Final one-worker and 32-worker times on Toronto (business slide) | Thu 10 |
| Max (deck) | Renata | Final PNGs, one per slide, `dpi=200` | Thu 10 |
| Max (deck) | Everyone | Your final numbers with their source file and job ID | Thu 10 |
| Abdelaziz (report) | Everyone | Your section (Sun 6, with `[pending, job X]` where a number is not measured yet), then the numbers (Thu 10) | Sun 6, Thu 10 |
| Niko (final README test) | Everyone | All code, jobs and README changes pushed (code freeze) | Thu 10 |

## Shared rules (they are graded)

1. **Pull before you work, push small.** `git pull` before every work session. Commit your own work from your own GitHub account, in small commits with clear messages, spread over several days. Commit spread per person is graded (brief section 7: commit history is the evidence; very unequal commits can lead to individual grading). Current counts: Niko 28, Renata 25, Máté 24, Max about 10 (none since 15 Nov), Abdelaziz about 9, Zhenyang 7.
2. **AI acknowledgement.** Every block of code written with an AI tool gets a comment above it naming the tool and the main prompt (see the top of `src/runner.py` for the format). Every file you add or change gets a row in `project/report/ai-log.md`: `| Date | Who | Tool | File | Main prompt | Checked how |`. Add rows in an editor at the end of the table, never by overwriting the file.
3. **Timings only from `sbatch` jobs on the cluster**, never from JupyterLab, a laptop or a notebook. Tests and plots may run in JupyterLab.
4. **Every timing row records node, Slurm job ID and node load** (the runner CSV does this: `node`, `job_id`, `load_before`, `load_after`).
5. **At least 5 repeats per configuration; report the median and the spread (min and max).** Explain outliers, never delete them.
6. **Compare only runs on the same node, ideally in the same job.** Nodes differ (haskell, julia, fortran).
7. **Thread variables in every job script**: `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMBA_NUM_THREADS` set to 1 and printed in the output (Lecture 17). `runner.py` sets them in Python; Max's `jobs/common.sh` exports and prints them for job scripts.
8. **64 CPUs = 32 physical cores.** Slurm counts each hardware thread as a CPU. `-c 2K` gives K cores. Per student: at most 64 CPUs, 4 running and 8 submitted jobs. The whole class shares 256 CPUs, so jobs can wait: submit early, small test first.
9. **Correctness before speed.** A version whose checksum differs from the baseline gets no credit for its performance results (brief 3.4).
10. **Know your part.** In the Q&A Turilli picks who answers. Everyone must be able to explain the design, the measurements, the results and their own code.
11. **Do not commit**: test output of small runs, the Toronto data files (`project/data/`), virtual environments.

## Talk: 12:00 total, 3:00 Q&A, overrunning loses points

Deck: `OSPC Group 8 deck v1.pptx` (11 slides + 2 backup), with `script.md` (speaker text). Max holds the deck file and uploads it. Split A of the script: Max gives the whole Numba teaching part (3 to 4 min, required by the brief). Spoken targets add up to 11:00; the remaining minute is for handovers and slide changes. Each other speaker therefore gets about 1:45 on average including the handover.

| Slides | Title (script v1) | Speaker | Spoken target |
|---|---|---|---|
| 1 | Exam timetables, faster: simulated annealing on 32 cores | Abdelaziz | 0:10 |
| 2 | No clashes, exams spread out, and many options to compare | Abdelaziz | 0:55 |
| 3 | Baseline: one core, three versions, and a surprise in the profile | Zhenyang | 1:25 |
| 4 | Parallel design: one queue of runs, two kinds of workers | Máté | 1:25 |
| 5 | Correct first: every version makes the same moves | Niko | 1:15 |
| 6 | Strong scaling: 30.7 times faster on 32 cores (title changes with the Toronto numbers) | Renata | 1:05 |
| 7 | Where it stops, and what did not work | Renata | 0:45 |
| 8 | Numba in one slide: compile the loop you already wrote | Max | 0:50 |
| 9 | When it helps, and when it does not: our own measurements | Max | 1:10 |
| 10 | How to start, and three traps | Max | 1:15 |
| 11 | What it is worth to an exam office | Abdelaziz | 0:45 |
| B1, B2 | Backup: numbers register, job details | (Max keeps them current) | not spoken |

Per speaker: Abdelaziz 1:50, Zhenyang 1:25, Máté 1:25, Niko 1:15, Renata 1:50, Max 3:15. Rewrite your own slide text in your own words; do not add time. **The numbers in deck v1 come from the toy instance (job 30974). They are replaced by the final Toronto numbers on Thu 10.**

## Report (Abdelaziz edits)

PDF, at most 1,500 words excluding tables, diagrams, plots and references. Each person sends about 250 words on Sun 6. Section owners: Abdelaziz (question, data, workload, practical value, collaboration), Zhenyang (baseline and profiling), Máté (parallel design and justification), Niko (correctness and OS behaviour, `report/section-person4.md` exists), Renata (scaling results and Amdahl), Max (Numba, threads, cache experiment). Put your section in the repo as `project/report/section-<yourname>.md` (one more commit of your own).

## Open questions

1. **Talk day.** Not on Blackboard. We assume Tue 15 Dec. Proposed: Max asks Turilli on the group board; until confirmed, plan for Tue 15.
2. **Turilli's feedback list.** Máté shares it (see top). Each person checks their tasks against it and tells the group if something is missing.
3. **Final size of the strong-scaling job.** `RUNS=4096 STEPS=1000000` gives about 10 minutes on one worker (estimate from job 42254, one repeat, loaded node). Máté's own ai-log suggests `STEPS=1500000` (about 15 minutes) for margin. Máté decides by Sat 5 and tells the group; everyone uses the same instance (uta-s-92) and the same `STEPS`.
4. **Where the run guide lives.** The brief wants it in `README.md` in the **root** directory; today the run guide is in `project/README.md` and the root README is a short index. Niko decides with Max (see niko.md).
5. **One Python environment or two.** Máté's jobs use `module load numba/0.58.1-foss-2023a`; tests and Max's jobs use the course environment `/data/software/envs/ospc`, which is what Turilli uses to reproduce. Máté and Max agree before the final runs (see mate.md).
