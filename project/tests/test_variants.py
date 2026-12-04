# Written with Claude (Anthropic). Main prompt: "Write tests/test_variants.py: the int64
# graph and the private copies (spawn) must give the same results as the shared int32
# graph (fork)." Reviewed and owned by Maximiliano.
"""Equivalence of the cache experiment's variants. Run with pytest or as a script."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import anneal_numba
import runner
from cache_experiment import graph_as
from core import Params, initial_timetable, make_stream, toy_instance

INST = toy_instance()
PARAMS = Params(max_steps=20_000)


def test_int64_graph_same_result():
    wide = graph_as(INST, np.int64)
    assert wide.ptr.dtype == np.int64 and wide.nbr.dtype == np.int64 and wide.wt.dtype == np.int64
    for run_id in range(3):
        stream = make_stream(INST, PARAMS, run_id)
        want = anneal_numba.anneal(INST, initial_timetable(INST), stream, PARAMS)
        got = anneal_numba.anneal(wide, initial_timetable(INST), stream, PARAMS)
        assert got.score == want.score and got.best_score == want.best_score
        assert got.accepted == want.accepted
        assert np.array_equal(got.timetable, want.timetable)


def test_private_copies_same_result():
    checksums = set()
    for method in ("fork", "spawn"):
        for dtype in (np.int32, np.int64):
            graph = graph_as(INST, dtype)
            s, _ = runner.run_batch(graph, PARAMS, range(8), 2, "dynamic", 1, method)
            checksums.add(s["checksum"])
    assert len(checksums) == 1, f"the variants differ: {checksums}"


if __name__ == "__main__":
    for test in (test_int64_graph_same_result, test_private_copies_same_result):
        test()
        print("ok", test.__name__)
