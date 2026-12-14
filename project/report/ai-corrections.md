# Where AI helped and where we corrected it

This file expands the AI line in the report (brief 3.7). The prompts and checks for every AI-assisted file are in `ai-log.md`; this file collects the places where AI output was wrong or not good enough, how we found out, and what we changed. Each item points to a job, test or log row that can be checked.

## Where AI helped
- Code: the Numba kernel and solver versions (`src/core.py`, `src/anneal_*.py`), the runner and job scripts (`src/runner.py`, `jobs/`), the threads and cache experiments, the tests, the data loader and the instance generator.
- Analysis: parts of the plotting notebook (`analysis/scaling.ipynb`).
- Presentation and report: first drafts of the slides, the talk script and some report sections.

Tools: Claude and Claude Code (Anthropic), ChatGPT (OpenAI).

## Where we corrected it

| # | Who | What the AI got wrong | How we found it | What we did | Evidence |
|---|---|---|---|---|---|
| 1 | Máté | After the AI set the thread variables to 1 in the job scripts, `nproc` printed 1 CPU and the scripts gave a false warning | Output of test job 43287 (allowed CPUs 1, affinity 35, 36, 291, 292) | Count the CPUs before setting the thread variables | Test job 43289; `ai-log.md` rows of 6 and 14 Dec |
| 2 | Máté | The AI planned a whole-node job (`--exclusive`) with 128 workers | Checked against the course brief: at most 64 CPUs per student | Explicit CPUs and at most 64 workers | `jobs/`; `ai-log.md` row of 14 Dec |
| 3 | Máté, Maximiliano | The AI-written seeding spawned run_id + 1 child seeds for every run, so building the random numbers was slow | Máté saw the cost in job 30212 | Seed each run directly with `SeedSequence(master_seed, spawn_key=(run_id,))`; same streams | Streams identical for run ids 0, 1, 5, 999, 4095; seeding 4,096 runs went from about 33 s to 15 ms; building the random numbers fell from 38 of 71 s (job 30212) to 4 of 37 s (job 30974); `ai-log.md` row of 15 Nov |
| 4 | Máté | Speedup was first measured against a one-worker pool, not a true sequential run | Professor feedback, point 3 | Added a sequential run with no pool (`--workers 0`); the one-worker pool is now reported as overhead | Job 43290 (sequential 915.7 s, one-worker pool 901.3 s); `ai-log.md` row of 4 Dec |
| 5 | Renáta | The compute-only speedup formula in the plotting code | Writing and debugging the notebook herself | Fixed the formula | Job 30974: compute-only speedup 30.7 at 32 workers, total 26.9; `ai-log.md` row of 16 Nov |
| 6 | Maximiliano | The AI's serial-fraction model predicted that threads would stall near 9.9x at 32 workers (s = 0.072) | Jobs 42455 and 42327 measured 30.1x for threads | Reported the model as wrong (negative result) in the talk and report, instead of keeping it | Numbers register D8 and D13; `ai-log.md` row of 5 Dec |
| 7 | Maximiliano | The AI's slide drafts were too dense, and one key sentence (Máté's scheduling result) was marked as optional | Review of deck v4.1 | Cut about a third of the slide text, shortened the titles, cleaned the cover; made the scheduling sentence compulsory | Deck v5; `ai-log.md` row of 13 Dec |
| 8 | Maximiliano | An AI draft of a report section said "Our job of 128 runs" | Checked against `results/scaling-43290.csv` (runs = 4,096) | Corrected to 4,096 runs and added three missing sentences (who needs it, the generator, CPU-bound) | `ai-log.md` row of 14 Dec (Abdelaziz) |
| 9 | Nikolozi, Abdelaziz | `download_toronto` in `src/data.py` crashed on the full Toronto archive ("Implode" compression, which Python's zipfile cannot read) | Fresh-clone test | Unpack with the system `unzip`; tested on an empty folder on the cluster, all 13 datasets load with the exam counts of `results/toronto-instances.csv` | Commit abd42df; `ai-log.md` row of 14 Dec |

## Checks we ran on all AI output
- Every solver version is tested for identical timetables, scores and accepted moves (`tests/test_equivalence.py`); a deliberately broken solver fails the test.
- Every timing comes from a Slurm job on the cluster, with node, job ID and node load recorded; one checksum per job shows the parallel versions give the same answers.
- Every number in the slides and the report was checked against `results/` before submission.
