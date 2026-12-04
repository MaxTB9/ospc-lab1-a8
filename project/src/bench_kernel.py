# Written with Claude (Anthropic). Main prompt: "Write a one-core benchmark that runs the
# same annealing runs with each solver version (plain Python, NumPy, Numba), times each
# run and the first Numba call, and checks that all versions end with the same
# timetables." Reviewed and owned by Maximiliano.
"""One-core race: the same runs with plain Python, NumPy and Numba, timed the same way.
One call is one repeat, pinned to one CPU. With an empty NUMBA_CACHE_DIR the first Numba
call includes compiling. All versions must end with the same checksum, or it stops."""
import argparse
import csv
import importlib
import os
import socket
import sys
import time
import zlib

import numpy as np

import instances
from core import Params, initial_timetable, make_stream

VERSIONS = {"python": "anneal_python", "numpy": "anneal_numpy", "numba": "anneal_numba"}
COLUMNS = ["version", "instance", "n_exams", "n_students", "n_slots", "runs", "steps",
           "repeat", "workers", "first_call_s", "second_call_s", "stream_s", "anneal_s",
           "accepted", "steps_done", "checksum", "node", "job_id", "date"]


def time_version(module, inst, start, params, runs):
    """Times the first and the second short call, then every run of this version."""
    warm = Params(max_steps=1000)
    warm_stream = make_stream(inst, warm, 0)
    t0 = time.perf_counter()
    module.anneal(inst, start, warm_stream, warm)
    t1 = time.perf_counter()
    module.anneal(inst, start, warm_stream, warm)
    t2 = time.perf_counter()
    stream_s = 0.0
    anneal_s = 0.0
    results = []
    for run_id in range(runs):
        a = time.perf_counter()
        stream = make_stream(inst, params, run_id)
        b = time.perf_counter()
        results.append(module.anneal(inst, start, stream, params))
        anneal_s += time.perf_counter() - b
        stream_s += b - a
    crcs = np.array([zlib.crc32(r.timetable.tobytes()) for r in results], dtype=np.uint32)
    return dict(first_call_s=t1 - t0, second_call_s=t2 - t1, stream_s=stream_s,
                anneal_s=anneal_s, accepted=sum(r.accepted for r in results),
                steps_done=sum(r.steps_done for r in results),
                checksum=zlib.crc32(crcs.tobytes()))  # runner.py's formula


def main():
    parser = argparse.ArgumentParser(description="One-core race of the solver versions")
    parser.add_argument("--versions", default="python,numpy,numba")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--steps", type=int, default=100_000)
    parser.add_argument("--repeat", type=int, default=0)
    instances.add_arguments(parser)
    parser.add_argument("--out", default="../results/race.csv")
    args = parser.parse_args()
    if hasattr(os, "sched_setaffinity"):  # Linux only: stay on the first allowed CPU
        os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    inst = instances.build(args)
    start = initial_timetable(inst)
    checksums = set()
    new_file = not os.path.exists(args.out)
    with open(args.out, "a", newline="") as f:
        writer = csv.DictWriter(f, COLUMNS)
        if new_file:
            writer.writeheader()
        for version in args.versions.split(","):
            module = importlib.import_module(VERSIONS[version])
            row = time_version(module, inst, start, Params(max_steps=args.steps), args.runs)
            row.update(version=version, instance=inst.name, n_exams=inst.n_exams,
                       n_students=inst.n_students, n_slots=inst.n_slots, runs=args.runs,
                       steps=args.steps, repeat=args.repeat, workers=1,
                       node=socket.gethostname(), job_id=os.environ.get("SLURM_JOB_ID", ""),
                       date=time.strftime("%Y-%m-%dT%H:%M:%S"))
            writer.writerow(row)
            f.flush()
            ns_per_step = 1e9 * row["anneal_s"] / row["steps_done"]
            print(f"{version}: {ns_per_step:.1f} ns per step, "
                  f"first call {row['first_call_s']:.3f}s, second {row['second_call_s']:.3f}s, "
                  f"checksum={row['checksum']}", flush=True)
            checksums.add(row["checksum"])
    if len(checksums) > 1:
        sys.exit(f"the versions end with different timetables: checksums {checksums}")


if __name__ == "__main__":
    main()
