<!-- Written with Claude Code (Anthropic). Main prompt: "Write the run guide for the Numba teaching example of the talk: what it shows, how to run it, the output from the cluster run, what each part teaches and which slide uses it." Reviewed and owned by Maximiliano. -->

# Numba teaching example for the talk

`numba_example.py` teaches Numba on our own solver, not on a toy function. It is the worked example of the teaching part (page 7 of the final deck, "four steps and one trap"; its output is on backup page 20). It uses only existing code from `src/` and changes nothing there.

It runs one annealing run (the toy instance from `core.py`: 200 exams, 1,000 students, 20 slots; run 0, 200,000 moves) three times on the same random-number stream:

1. with the plain Python version (`anneal_python.anneal`),
2. with our Numba version (`anneal_numba.anneal`), first call,
3. with the Numba version again, second call.

It prints one table row per call (time, nanoseconds per move, score, accepted moves, CRC32 checksum of the final timetable) and exits with code 0 only if all three give the same answer.

## Run it

From the `project/` folder of a clone, in a cluster terminal (JupyterHub, File > New > Terminal), with the course environment:

```bash
/data/software/envs/ospc/bin/python talk/numba_example.py
```

Run it a second time to see the cache at work. It takes a few seconds.

Locally, any Python with NumPy and Numba works, also from `project/`:

```bash
python talk/numba_example.py
```

This is a short demonstration inside the Jupyter session, not a measurement: the timings in the report come from batch jobs (`jobs/race.sbatch`, job 43407).

## Example output

Example output from one interactive run in the course environment on node julia (Python 3.12.15, Numba 0.68.0); your numbers will differ.

First run (nothing compiled yet):

```
toy-200-1000-0: 200 exams, 1000 students, 20 slots; run 0, 200,000 moves

version            time (s)   ns/move    score  accepted    checksum
plain Python         0.6985      3492     9509      3176  3527219779
Numba, 1st call      2.0828     10414     9509      3176  3527219779
Numba, 2nd call      0.0194        97     9509      3176  3527219779

Numba (2nd call) is 36x faster than plain Python.
1st call: compiled now, and saved to the cache for the next run; it cost 2.06 s more than the 2nd call.
Same timetable, score and accepted moves in all three: yes
Score checked from scratch, no clashes: yes
```

Second run (a new process, same command):

```
version            time (s)   ns/move    score  accepted    checksum
plain Python         0.7088      3544     9509      3176  3527219779
Numba, 1st call      0.1808       904     9509      3176  3527219779
Numba, 2nd call      0.0192        96     9509      3176  3527219779

Numba (2nd call) is 37x faster than plain Python.
1st call: loaded from the cache (cache=True), no compiling; it cost 0.16 s more than the 2nd call.
Same timetable, score and accepted moves in all three: yes
Score checked from scratch, no clashes: yes
```

## What each part teaches

| Part | What to look at | The lesson |
|---|---|---|
| Plain Python against the 2nd Numba call | `ns/move` of the two rows | `_anneal` in `src/anneal_numba.py` is the same loop as in `src/anneal_python.py`, with `@njit` on top. Numba compiles it to machine code, so the interpreter no longer runs every line of every move. |
| 1st call against 2nd call | the `Numba, 1st call` row and the line under the table | The 1st call compiles the function for these argument types, so it is slower than the 2nd call. Time Numba only after a warm-up call. |
| Run 1 against run 2 | the `1st call:` line | With `cache=True` the machine code is saved in `src/__pycache__/`. In run 1 the 1st call compiles; in run 2, a new process, it loads the code from the cache and skips compiling. If `src/__pycache__/` already holds the cache (for example after the tests), run 1 loads from the cache too. To see the compiling again, run with an empty cache folder: `NUMBA_CACHE_DIR=$(mktemp -d) /data/software/envs/ospc/bin/python talk/numba_example.py`. |
| The same answer | `score`, `accepted`, `checksum` and the two last lines | Speed only counts if the answer does not change. No solver draws random numbers (`make_stream` in `src/core.py` makes them once), and scores are integers, so the versions are compared exactly, with no tolerance. The score is also recomputed from scratch with `full_score` and the timetable has no clashes. |
