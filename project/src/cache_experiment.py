# Written with Claude (Anthropic). Main prompt: "Write the cache experiment of Lecture 16
# (time one run alone, then with all the workers running) on top of runner.run_batch:
# shared graph (fork) against private copies (spawn), int32 against int64 graph arrays,
# same CSV columns." Reviewed and owned by Maximiliano.
"""Cache experiment (Lecture 16): time one run alone, then among n busy workers.

If the time per run (anneal_sum_s / runs, timed inside the workers) grows with n, the
workers compete for something they share. runs = per_worker x workers, so every worker
does the same work at every n. Variants of runner.py's pool: shared (fork, one copy of
the graph) or private (spawn, one copy per worker), graph stored as int32 or int64.
"""
import argparse
import csv
import datetime
import os
import socket
import sys
from time import perf_counter

import numpy as np

import instances
import runner
from anneal_numba import anneal
from core import Params, initial_timetable, make_stream

VARIANTS = (("shared", "fork", np.int32), ("shared", "fork", np.int64),
            ("private", "spawn", np.int32), ("private", "spawn", np.int64))


def graph_as(inst, dtype):
    """The same instance with ptr, nbr and wt stored as dtype (name unchanged)."""
    return inst._replace(ptr=inst.ptr.astype(dtype), nbr=inst.nbr.astype(dtype),
                         wt=inst.wt.astype(dtype))


def main():
    parser = argparse.ArgumentParser(description="Lecture 16 cache experiment, 2 x 2 variants")
    parser.add_argument("--workers", default="1,2,4,8,16,32,64", help="comma list")
    parser.add_argument("--per-worker", type=int, default=32, help="runs per worker")
    parser.add_argument("--steps", type=int, default=100_000)
    parser.add_argument("--repeats", type=int, default=5)
    instances.add_arguments(parser)
    parser.add_argument("--out", default="../results/cache.csv")
    args = parser.parse_args()

    t_load = perf_counter()
    inst = instances.build(args)
    load_s = perf_counter() - t_load
    graphs = {np.int32: inst, np.int64: graph_as(inst, np.int64)}
    params = Params(max_steps=args.steps)
    warm = Params(max_steps=1000)
    start = initial_timetable(inst)
    for graph in graphs.values():  # compile both kernels here, so no worker compiles
        anneal(graph, start, make_stream(graph, warm, 0), warm)

    expected = {}  # the checksum of each worker count: every variant must give it
    write_s = 0.0
    node, job_id = socket.gethostname(), os.environ.get("SLURM_JOB_ID", "")
    new_file = not os.path.exists(args.out)
    with open(args.out, "a", newline="") as f:
        writer = csv.DictWriter(f, runner.CSV_COLUMNS)
        if new_file:
            writer.writeheader()
        for repeat in range(args.repeats):  # outermost: node load drifts during a job
            for copies, method, dtype in VARIANTS:
                version = f"pool-{copies}-{np.dtype(dtype).name}"
                for workers in [int(w) for w in args.workers.split(",")]:
                    runs = args.per_worker * workers
                    s, _ = runner.run_batch(graphs[dtype], params, range(runs), workers,
                                            "dynamic", 1, method)
                    row = dict(s, version=version, instance=inst.name, n_exams=inst.n_exams,
                               n_students=inst.n_students, n_slots=inst.n_slots, runs=runs,
                               steps=args.steps, patience=0, repeat=repeat, node=node,
                               job_id=job_id, load_s=load_s, write_s=write_s,
                               date=datetime.datetime.now().isoformat(timespec="seconds"))
                    t_write = perf_counter()
                    for key, value in row.items():
                        if isinstance(value, float):
                            row[key] = f"{value:.6f}"  # same format as runner.py
                    writer.writerow(row)
                    f.flush()
                    write_s = perf_counter() - t_write
                    print(f"{version} workers={workers} repeat={repeat} "
                          f"anneal_per_run={1000 * s['anneal_sum_s'] / runs:.3f}ms "
                          f"stream_per_run={1000 * s['stream_sum_s'] / runs:.3f}ms "
                          f"checksum={s['checksum']}", flush=True)
                    if workers not in expected:
                        expected[workers] = s["checksum"]
                    if s["checksum"] != expected[workers]:
                        sys.exit(f"checksum mismatch: {version} with {workers} workers")


if __name__ == "__main__":  # needed: spawn starts every worker by importing this file
    main()
