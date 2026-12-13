# Written with Claude Code (Anthropic). Main prompt: "Write a short, runnable Numba
# teaching example for the talk on our own solver: the same annealing run in plain Python
# and with our @njit kernel, timed; first call (compiles) against second call, and
# cache=True; the same checksum in both. Use our existing functions, change no src file."
# Reviewed and owned by Maximiliano.
"""Numba, taught on our own solver (slide 8 of the talk).

Run from project/ (takes a few seconds):

    /data/software/envs/ospc/bin/python talk/numba_example.py

Run it twice: the second time the first Numba call is fast too, because cache=True
saved the machine code next to src/anneal_numba.py (in src/__pycache__/).
"""
import sys
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))  # our solver

import anneal_numba    # the step from core.py as loops, with @njit(cache=True, nogil=True)
import anneal_python   # the same loops, line by line, as plain Python
from core import Params, count_clashes, full_score, initial_timetable, make_stream, toy_instance

STEPS = 200_000  # moves in the run: few enough for plain Python to finish in seconds


def timed(anneal, inst, start, stream, params):
    """One call of a solver version and its wall time in seconds."""
    t0 = time.perf_counter()
    result = anneal(inst, start, stream, params)
    return time.perf_counter() - t0, result


# 1. A small problem from our own code: the toy instance (200 exams, 1,000 students,
#    20 slots), the clash-free start, and the random numbers of run 0, made ONCE.
#    No solver draws random numbers, so both versions make exactly the same moves.
inst = toy_instance()
start = initial_timetable(inst)
params = Params(max_steps=STEPS)
stream = make_stream(inst, params, run_id=0)

# 2. Plain Python: the interpreter runs every line of every move, every time.
python_s, python_result = timed(anneal_python.anneal, inst, start, stream, params)

# 3. Numba: @njit compiles the loop to machine code the FIRST time it is called, for
#    these argument types (int32 arrays, int64 score). That call pays the compiling
#    (or, with cache=True, only loading it from disk). The SECOND call just runs.
kernel = anneal_numba._anneal
cache_hits_before = sum(kernel.stats.cache_hits.values())
first_s, first_result = timed(anneal_numba.anneal, inst, start, stream, params)
from_cache = sum(kernel.stats.cache_hits.values()) > cache_hits_before
second_s, second_result = timed(anneal_numba.anneal, inst, start, stream, params)

# 4. Same answer? Scores are whole numbers, so we compare exactly. The checksum is the
#    CRC32 of the final timetable, the same fingerprint runner.py prints.
rows = [("plain Python", python_s, python_result),
        ("Numba, 1st call", first_s, first_result),
        ("Numba, 2nd call", second_s, second_result)]
print(f"{inst.name}: {inst.n_exams} exams, {inst.n_students} students, "
      f"{inst.n_slots} slots; run 0, {STEPS:,} moves\n")
print(f"{'version':<17}{'time (s)':>10}{'ns/move':>10}{'score':>9}{'accepted':>10}{'checksum':>12}")
for name, seconds, r in rows:
    print(f"{name:<17}{seconds:>10.4f}{seconds / STEPS * 1e9:>10.0f}{r.score:>9}"
          f"{r.accepted:>10}{zlib.crc32(r.timetable.tobytes()):>12}")

same = all((r.score, r.best_score, r.accepted, r.steps_done) ==
           (python_result.score, python_result.best_score, python_result.accepted,
            python_result.steps_done) and (r.timetable == python_result.timetable).all()
           for _, _, r in rows)
valid = full_score(inst, python_result.timetable) == python_result.score \
    and count_clashes(inst, python_result.timetable) == 0
print(f"\nNumba (2nd call) is {python_s / second_s:.0f}x faster than plain Python.")
print(f"1st call: {'loaded from the cache (cache=True), no compiling' if from_cache else 'compiled now, and saved to the cache for the next run'}"
      f"; it cost {first_s - second_s:.2f} s more than the 2nd call.")
print(f"Same timetable, score and accepted moves in all three: {'yes' if same else 'NO'}")
print(f"Score checked from scratch, no clashes: {'yes' if valid else 'NO'}")
sys.exit(0 if same and valid else 1)
