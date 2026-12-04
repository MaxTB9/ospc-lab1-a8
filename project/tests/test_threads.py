# Written with Claude (Anthropic). Main prompt: "Write tests/test_threads.py: the threads
# version must give the same checksum and step total as a serial loop and as the process
# pool, also with patience, and the cluster checksum 3230756977 for 256 runs."
# Reviewed and owned by Maximiliano.
"""Equivalence of the threads version. Run with pytest, or on the cluster with
/data/software/envs/ospc/bin/python tests/test_threads.py"""
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import anneal_numba
import run_threads
import runner
from core import Params, initial_timetable, make_stream, toy_instance

INST = toy_instance()
FIXED = Params(max_steps=20_000)
PATIENCE = Params(max_steps=100_000, patience=5_000)  # runs stop at different steps


def serial(params, run_ids):
    """Reference without threads: (checksum with runner.py's formula, total steps)."""
    start = initial_timetable(INST)
    crcs = []
    steps = 0
    for run_id in run_ids:
        result = anneal_numba.anneal(INST, start, make_stream(INST, params, run_id), params)
        crcs.append(zlib.crc32(result.timetable.tobytes()))
        steps += result.steps_done
    return zlib.crc32(np.array(crcs, dtype=np.uint32).tobytes()), steps


def test_threads_equal_serial():
    want = serial(FIXED, range(12))
    for threads in (1, 3, 8):
        s, rows = run_threads.run_batch(INST, FIXED, range(12), threads)
        assert (s["checksum"], s["steps_done_sum"]) == want, f"{threads} threads"
        assert [row[0] for row in rows] == list(range(12)), "one row per run id, in order"


def test_threads_equal_pool():
    s, _ = run_threads.run_batch(INST, FIXED, range(12), 3)
    pool, _ = runner.run_batch(INST, FIXED, range(12), 2)
    assert s["checksum"] == pool["checksum"]


def test_cluster_anchor():
    s, _ = run_threads.run_batch(INST, Params(max_steps=100_000), range(256), 4)
    assert s["checksum"] == 3230756977, "the README small run (cluster jobs 31056, 31059)"


def test_patience():
    s, _ = run_threads.run_batch(INST, PATIENCE, range(12), 4)
    want = serial(PATIENCE, range(12))
    assert want[1] < 12 * 100_000, "patience must make some runs stop early"
    assert (s["checksum"], s["steps_done_sum"]) == want


if __name__ == "__main__":
    for test in (test_threads_equal_serial, test_threads_equal_pool,
                 test_cluster_anchor, test_patience):
        test()
        print("ok", test.__name__)
