# Abdelaziz: your tasks to Tue 15 Dec (data, business case, report editor)

Prepared by Max, Fri 4 Dec 2026. Read the whole file once, then work through the numbered tasks. Everything here was checked against the repo at `6d0e0f7`.

## Who you are on the team

- **Abdelaziz Moumen** (Person 1). Roles: the data (Toronto benchmark and our generator), the business case for a non-technical audience, the opening of the talk, and **report editor** (you collect everyone's section, edit them into one report of at most 1,500 words and produce the final PDF).
- **Done, in the repo:** `src/generator.py`, synthetic instances (`0a3829f`, 13 Nov; an earlier version `bac4ec5` was committed from the cluster under the name "Parallel Computing pc35", which GitHub does not link to your account), `src/data.py`, Toronto download and loader (`fee50f1`, 16 Nov; uta-s-92 loads with 638 exams and 21,329 students and gets a clash-free start). Máté wired your loader into the runner on 4 Dec (`--instance toronto`, your file unchanged).
- **Commits:** about 9, among the fewest. Commit spread is graded: the instance table, the ai-log fix, your section and the report files are commits of your own.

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

### T1. Git identity and the ai-log format (Fri 4 or Sat 5, two small commits)

1. On every machine you commit from, including the cluster: `git config --global user.name "<name on your GitHub account>"` and `git config --global user.email "<email of your GitHub account>"`. Check with `git log --format='%an <%ae>' -1` after your next commit. Commits under `pc35` do not count for you.
2. Your two ai-log entries (data loader, generator) sit **above** the `# AI-use log` header of `project/report/ai-log.md`, in a different format. Move them into rows of the table: `| 16 Nov 2026 | Abdelaziz | ChatGPT (OpenAI) | src/data.py | <your prompt> | <how you checked> |` and the same for `src/generator.py` (13 Nov). One commit.

### T2. Table of the Toronto instances (Sat 5 to Sun 6, pushed by Sun 6)

Goal: one table of the instances we can use, checked on the real files, for slide 11 ([A1]: which real exam sets need the cluster) and the report's data section.

Write `src/instance_table.py` (your file, AI comment at the top if a tool helped). For every name in `data.SLOTS` (car-s-91, car-f-92, ear-f-83, hec-s-92, kfu-s-93, lse-f-91, pur-s-93, rye-s-93, sta-f-83, tre-s-92, uta-s-92, ute-s-92, yor-f-83):

| Column | How |
|---|---|
| `name`, `slots` | `data.SLOTS` |
| `exams`, `students` | `inst.n_exams`, `inst.n_students` from `load_toronto` |
| `enrolments` | number of (student, exam) pairs: count the exam ids per line of the `.stu` file, after removing duplicates on a line as `load_toronto` does (`dict.fromkeys`) |
| `conflict_density` | pairs of exams that share a student, divided by all pairs: `len(inst.nbr) / inst.n_exams ** 2` (the CSR stores each pair in both directions, see `core.instance_from_students`) |
| `clash_free_start` | `yes` if `core.initial_timetable(inst)` works, `no` if it raises `ValueError` (DSatur cannot fit the exams into the slots) |
| `load_s` (optional) | time of `load_toronto` for that instance; label it "measured in JupyterLab, not a result" unless you run the script as an `sbatch` job |

Output: `results/toronto-instances.csv` and the same table printed as Markdown (for the report). Run from `src/`: `python instance_table.py` (in JupyterLab this is fine; it is not a timing). The data must be in `project/data/toronto` (not committed).

Acceptance:
- uta-s-92 gives 638 exams, 21,329 students, 35 slots (as your loader log and job 42254 say).
- Compare every row with the published Toronto benchmark table (Carter, Laporte and Lee 1996, or a later survey listing version II) and note each difference in a footnote. Our data is version II (`II.zip`), which differs from version I for some instances. Do not copy values from a paper into the table: the table holds what our files give.
- Every instance that will be used in a job has `clash_free_start = yes`.

Commit the script, then the CSV (two commits), ai-log row. Send the table to Max (slide 11) and Zhenyang.

### T3. Pick the small and the large instance for Zhenyang's mixed test (Sat 5)

Zhenyang's load-balancing test needs one small and one large Toronto instance in the same batch (runs of very different length). Criteria: both have a clash-free start; their per-run time differs clearly (more exams and more conflicts per exam mean a longer run; `uta-s-92` is the large one we already know: about 0.147 s per run at 1,000,000 steps, job 42254). Tell Zhenyang the two names by Sat 5, even before the full table is done (load and `initial_timetable` are enough to check the two).

### T4. Business slide and the opening (draft Wed 9, final numbers Thu 10)

Slides 1, 2 and 11 are yours. Slide 11, "What it is worth to an exam office", is the brief's required **business slide for a non-technical audience**. Draft (script v1, toy numbers, to rewrite in your own words): someone who does not program can compare thousands of complete timetables in about a second instead of about half a minute, for almost the same computer time; advice: ask for 32 cores, one worker per core, because the second hardware thread adds little; honest limit: at the toy size a laptop with Numba is enough, the cluster pays off for larger exam sets and many more options [A1].

For the final version you need, from Máté's final strong job on Toronto (`results/scaling-<job>.csv`): median `compute_wall_s` at `workers=0` (sequential) and at `workers=32`, the speedup, and core-seconds (workers x time) at 1 and 32; from your table: which Toronto instances are larger than uta-s-92. Say plainly when a laptop is enough. Every number on the slide with its job ID in your notes for Max.

Slide 2 needs Z1 (plain Python time of the full workload) from Zhenyang and the final size (runs x steps) from Máté.

### T5. Report editor (Sun 6, Thu 10, Mon 14)

**Sun 6: collect.** Each person puts about 250 words in `project/report/section-<name>.md` (Niko's is `section-person4.md`) and tells you. Check each against the list below, count with `wc -w project/report/section-*.md`, and tell people the same day what is missing. Numbers not measured yet stay as `[pending, job X]`.

**Required contents** (brief p.6, item 4), and who supplies them:

| Brief item | Section owner |
|---|---|
| Title, team names, GitHub URL (`https://github.com/MaxTB9/ospc-lab1-a8`) | You |
| Question, data, workload characterisation (size parameter, CPU-bound shown with OS measurements) | You, with Niko (OS) and Zhenyang |
| Baseline and profiling findings | Zhenyang |
| Parallel design and justification | Máté (process pool, scheduling), Max (second approach: threads) |
| Correctness validation | Niko |
| Scaling results (tables, plots), Amdahl analysis, interpretation incl. negative results | Renata (strong, weak, Amdahl and Karp-Flatt), Max (threads vs processes, cache) |
| The additional technique (Numba) vs the other versions | Max, with Zhenyang's race |
| Practical value, limitations | You (business case), everyone's limitations |
| Group collaboration and task division | You (who did what, tools, what we would change) |
| Generative AI acknowledgement in the syllabus format: where it helped, where we corrected it | You, from everyone's lines and `report/ai-log.md` |
| References (libraries, docs, papers) | You: Python `multiprocessing`, NumPy, Numba docs, the Toronto benchmark paper, the course lectures used |

**Word budget** (a proposal; the limit is 1,500 words excluding tables, diagrams, plots and references): question, data and workload 180; baseline and profiling 220; parallel design 230; correctness 180; scaling and Amdahl 300; Numba, threads and cache 230; practical value, limitations, collaboration, AI 160. Six sections of 250 words add up to 1,500 before any introduction, so every section gets cut a little.

**Thu 10: the draft.** Merge into one file, `project/report/report.md` (or a shared Google Doc; versioned edits also count as contribution evidence), fill the numbers frozen that day, cut to 1,500 words, send round with a deadline for comments (Sat 12).

**Mon 14: the final PDF.** Export to PDF from the editor you use, name it clearly (for example `OSPC-Group8-report.pdf`), commit it to `project/report/` and send it to the group. Check: at most 1,500 words outside tables, plots and references; every number matches the CSVs in `results/` (job IDs in captions); every plot comes from `analysis/scaling.ipynb`. The Blackboard item "Group Project" (repo and report PDF, one submission per group) is due **Tue 15 Dec 23:59**: agree in the walkthrough call who submits, and submit a day early.

## Dependencies

| You wait for | What | By |
|---|---|---|
| Everyone | Report sections | Sun 6 |
| Máté | Final strong-scaling CSV (business numbers), final size | Tue 8 to Wed 9 |
| Zhenyang | Z1 (plain Python time) | Wed 9 |
| Renata | Final plots and the Amdahl table for the report | Thu 10 |
| Max | Numbers register (the deck's numbers, so report and slides agree) | Thu 10 |

| Waits for you | What | By |
|---|---|---|
| Zhenyang | Small and large instance names | Sat 5 |
| Max (deck) | Instance table [A1], business numbers, your rewritten slides 1, 2, 11 | Sun 6 (table), Thu 10 (slides) |
| Everyone | Draft report for comments | Thu 10 |
| Everyone | Final PDF | Mon 14 |

## Your talk part: slides 1, 2 and 11, about 1:50 (plus handover)

| Slide | Title | Target | Content |
|---|---|---|---|
| 1 | Exam timetables, faster: simulated annealing on 32 cores | 0:10 | Greeting, group, one-line claim |
| 2 | No clashes, exams spread out, and many options to compare | 0:55 | The exam office's problem; the two rules (no clashes; close exams cost 16, 8, 4, 2, 1); simulated annealing in one sentence; one run depends on luck, so we do thousands and keep the best; size parameters (runs, moves, instance); the full workload and the plain Python time [Z1]. Handover to Zhenyang |
| 11 | What it is worth to an exam office | 0:45 | The business slide (T4); end with "Thank you. We are happy to take your questions." |

**Q&A: be ready to answer**
- The analytical question and who needs the answer; why many runs (SA depends on its random numbers).
- The data: Toronto benchmark (what `.crs` and `.stu` hold, version II), why uta-s-92, your instance table, conflict density; the generator and its parameters; why IE enrolment data was not used (Turilli advised the public benchmark plus our generator).
- The size parameter for weak scaling and quick tests (runs, steps, instance size).
- Your two files line by line: how `load_toronto` maps exam ids to indices and builds the `Instance`; how `generate_instance` makes reproducible instances.
- The business numbers: what core-seconds means, why 32 cores and not 64, when a laptop is enough.

## Your report section (about 250 words, Sun 6, to yourself as editor)

Title: "Question, data and workload". Covers the brief's **question, data and workload characterisation** and the start of **practical value**:
1. The question and who needs it (about 50 words).
2. Data: Toronto (version II, instance table, uta-s-92 as the main instance) and the generator; size parameters (about 90 words).
3. Workload characterisation: one run is a chain of dependent steps; many independent runs; CPU-bound (Niko's OS measurements), sequential baseline at least 10 minutes (Máté's sequential row, Zhenyang's plain Python run) (about 70 words).
4. Practical value in two sentences (about 40 words); the full business case is on slide 11.
Put it in `project/report/section-abdelaziz.md` (commit and ai-log row).

## Rules for your work (the same block is in every task file)

1. **Pull first.** `git pull` on `main` before every work session (others push every day). If you work on a branch, merge `main` into it before you push.
2. **Your own commits, small, over several days.** Commit from your own GitHub account (check `git config user.name` and `git config user.email` on every machine you use, including the cluster). One logical change per commit, a clear message. Commit spread per person is graded (brief section 7).
3. **AI comment above every generated block.** Format, as at the top of `src/runner.py`: `# Written with <tool> (<company>). Main prompt: "<the main prompt>". Reviewed and owned by <name>.` Also for job scripts and notebook cells.
4. **An ai-log row for every file you add or change.** In `project/report/ai-log.md`, at the end of the table: `| <date> | <who> | <tool> | <file> | <main prompt> | <how you checked it> |`. Only claim checks you really ran. Edit the file in an editor; never overwrite it.
5. **Never commit**: small-run test output, `project/data/` (Toronto files), virtual environments, anything you cannot explain line by line.
6. **Numbers.** Every number you send to Max (deck) or Abdelaziz (report) comes with its file and job ID, for example "median 1.200 s, `results/scaling-30974.csv`, job 30974". Never an estimate presented as a measurement.
