# Written with Claude (Anthropic). Main prompt: "Write tests/test_equivalence.py: for 5 run
# ids in fixed mode check that the Numba timetable gives every exam one slot, has no
# clashes and that full_score equals result.score; then check that the Python, NumPy and
# Numba versions give the same timetable, score and accepted moves for the same stream."
# Reviewed and owned by Nikolozi (Person 4).
"""Equivalence tests. Run with pytest, or without it on the cluster:

    /data/software/envs/ospc/bin/python tests/test_equivalence.py

The Python and NumPy versions are tested as soon as src/anneal_python.py and
src/anneal_numpy.py exist; until then that test only checks Numba against itself.
"""
import importlib
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from core import Params, count_clashes, full_score, initial_timetable, make_stream, toy_instance

RUN_IDS = range(5)
FIXED = Params(max_steps=200_000, patience=0)
PATIENCE = Params(max_steps=200_000, patience=5_000)

INST = toy_instance()
START = initial_timetable(INST)

# Written with Claude Code (Anthropic). Main prompt: "Extend tests/test_equivalence.py:
# sequential mode against the pool, Toronto (three versions on short runs and the anchor
# 1380595238, a clear skip line without the data) and threads against sequential."
# Reviewed and owned by Nikolozi (Person 4).
TORONTO_DIR = Path(__file__).resolve().parent.parent / "data" / "toronto"
TORONTO_ANCHOR = 1380595238  # 64 runs x 1,000,000 steps on uta-s-92, job 42254
BATCH = (Params(max_steps=20_000), Params(max_steps=100_000, patience=5_000))


def _toronto():
    from data import load_toronto
    try:
        return load_toronto(TORONTO_DIR)
    except FileNotFoundError:
        raise unittest.SkipTest(f"Toronto comparison skipped: data not found in {TORONTO_DIR}")


def _same(a, b):
    """Checksum of all final timetables and total steps of two batch summaries."""
    return (a["checksum"], a["steps_done_sum"]) == (b["checksum"], b["steps_done_sum"])


def _versions():
    """The solver modules that exist right now, Numba first."""
    found = {}
    for name in ("anneal_numba", "anneal_python", "anneal_numpy"):
        try:
            found[name] = importlib.import_module(name)
        except ModuleNotFoundError as err:
            if err.name != name:  # the module exists but one of its imports is missing
                raise
    return found


def _run(module, run_id, params, inst=INST, first=START):
    start = first.copy()
    result = module.anneal(inst, start, make_stream(inst, params, run_id), params)
    assert np.array_equal(start, first), f"{module.__name__} changed the timetable it was given"
    return result


def test_numba_fixed_mode_is_valid():
    import anneal_numba
    for run_id in RUN_IDS:
        r = _run(anneal_numba, run_id, FIXED)
        assert r.timetable.shape == (INST.n_exams,), "every exam needs exactly one slot"
        assert r.timetable.min() >= 0 and r.timetable.max() < INST.n_slots, "slot out of range"
        assert count_clashes(INST, r.timetable) == 0, f"run {run_id} has clashes"
        assert full_score(INST, r.timetable) == r.score, f"run {run_id}: running score drifted"
        assert r.best_score <= r.score
        assert r.steps_done == FIXED.max_steps, "fixed mode must run every step"


def test_versions_make_the_same_moves():
    versions = _versions()
    reference = versions.pop("anneal_numba")
    if not versions:
        print("only anneal_numba found: Python/NumPy comparison skipped")
    for params in (FIXED, PATIENCE):
        for run_id in RUN_IDS:
            want = _run(reference, run_id, params)
            for name, module in versions.items():
                got = _run(module, run_id, params)
                where = f"{name} vs anneal_numba, run {run_id}, patience {params.patience}"
                assert got.accepted == want.accepted, f"{where}: accepted moves differ"
                assert got.steps_done == want.steps_done, f"{where}: stopped at a different step"
                assert got.score == want.score and got.best_score == want.best_score, f"{where}: score differs"
                assert np.array_equal(got.timetable, want.timetable), f"{where}: timetable differs"


# Written with Claude Code (Anthropic), same prompt as above. Reviewed and owned by
# Nikolozi (Person 4).
def test_sequential_equals_pool():
    import runner
    for params in BATCH:
        seq, _ = runner.run_sequential(INST, params, range(12))
        pool, _ = runner.run_batch(INST, params, range(12), 2)
        assert _same(seq, pool), f"sequential vs pool, patience {params.patience}"
        if params.patience:
            assert seq["steps_done_sum"] < 12 * params.max_steps, "patience stopped no run early"


def test_toronto_versions_make_the_same_moves():
    inst = _toronto()
    first = initial_timetable(inst)
    versions = _versions()
    reference = versions.pop("anneal_numba")
    params = Params(max_steps=3_000)
    for run_id in range(2):
        want = _run(reference, run_id, params, inst, first)
        for name, module in versions.items():
            got = _run(module, run_id, params, inst, first)
            where = f"Toronto, {name} vs anneal_numba, run {run_id}"
            assert got.accepted == want.accepted, f"{where}: accepted moves differ"
            assert got.score == want.score, f"{where}: score differs"
            assert np.array_equal(got.timetable, want.timetable), f"{where}: timetable differs"


def test_toronto_anchor():
    import runner
    seq, _ = runner.run_sequential(_toronto(), Params(max_steps=1_000_000), range(64))
    assert seq["checksum"] == TORONTO_ANCHOR, f"checksum {seq['checksum']}, job 42254 had {TORONTO_ANCHOR}"


def test_threads_equal_sequential():
    import runner
    import run_threads
    for params in BATCH:
        seq, _ = runner.run_sequential(INST, params, range(12))
        threads, _ = run_threads.run_batch(INST, params, range(12), 2)
        assert _same(seq, threads), f"toy: threads vs sequential, patience {params.patience}"


def test_toronto_threads_equal_sequential():
    import runner
    import run_threads
    inst, params = _toronto(), Params(max_steps=20_000)
    seq, _ = runner.run_sequential(inst, params, range(8))
    threads, _ = run_threads.run_batch(inst, params, range(8), 2)
    assert _same(seq, threads), "Toronto: threads vs sequential"


if __name__ == "__main__":
    for test in (test_numba_fixed_mode_is_valid, test_versions_make_the_same_moves,
                 test_sequential_equals_pool, test_toronto_versions_make_the_same_moves,
                 test_toronto_anchor, test_threads_equal_sequential,
                 test_toronto_threads_equal_sequential):
        try:
            test()
        except unittest.SkipTest as skip:
            print("SKIPPED", test.__name__, "-", skip)
        else:
            print("ok", test.__name__)
