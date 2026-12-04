# Written with Claude (Anthropic). Main prompt: "Write the second parallel version: Python
# threads that each take run ids from one shared queue and call the nogil Numba kernel on
# the one shared graph, each thread pinned to its own core, with the same timers, checksum
# and CSV columns as runner.py." Reviewed and owned by Maximiliano.
"""Second parallel version: threads in ONE process, all reading the one shared graph.
The kernel is nogil, so several threads can run it at once on different cores.
NUMBA_NUM_THREADS only sizes Numba's own pool (parallel=True), which we do not use;
`import runner` also sets the thread variables to "1" (it would slow a prange version)."""
import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[name] = "1"  # one parallel level, our threads; set before numpy (Lecture 17)

import argparse
import csv
import queue
import sys
import threading
import zlib
from time import perf_counter, strftime

import numpy as np

import instances
import runner
from anneal_numba import anneal
from core import Params, initial_timetable, make_stream

VERSION = "numba-threads"
WARMUP_STEPS = 1000


def _thread(rank, cpu, inst, start, params, inbox, ready, results):
    t0 = perf_counter()
    if cpu is not None and hasattr(os, "sched_setaffinity"):  # Linux only
        os.sched_setaffinity(0, {cpu})  # 0 = the calling thread, so only this thread moves
    cpus_seen = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else 0
    warm = params._replace(max_steps=WARMUP_STEPS, patience=0)
    anneal(inst, start, make_stream(inst, warm, 0), warm)
    ready.put((rank, threading.get_native_id(), cpus_seen, perf_counter() - t0))
    while True:
        run_id = inbox.get()
        if run_id is None:
            break
        a = perf_counter()
        stream = make_stream(inst, params, run_id)
        b = perf_counter()
        r = anneal(inst, start, stream, params)  # the GIL is free inside the kernel only
        c = perf_counter()
        results.append((run_id, rank, b - a, c - b, r.score, r.best_score,
                        r.accepted, r.steps_done, zlib.crc32(r.timetable.tobytes())))


def run_batch(inst, params, run_ids, threads):
    """Run `run_ids` on `threads` new threads. Returns (summary, rows) like runner.run_batch."""
    t_prep = perf_counter()
    start = initial_timetable(inst)  # same clash-free start for every run
    prepare_s = perf_counter() - t_prep
    cpus = runner.pin_order(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
    cores_used = len({runner._core_of(c) for c in cpus[:threads]})  # main thread: never pinned
    load_before = os.getloadavg()[0]
    inbox = queue.SimpleQueue()  # one shared queue: a free thread takes the next run
    ready = queue.SimpleQueue()
    results = []
    workers = []
    for rank in range(threads):
        results.append([])  # each thread appends to its own list only
        cpu = cpus[rank % len(cpus)] if cpus else None
        args = (rank, cpu, inst, start, params, inbox, ready, results[rank])
        workers.append(threading.Thread(target=_thread, args=args, daemon=True))
    t_pool = perf_counter()
    for worker in workers:
        worker.start()
    infos = [ready.get(timeout=600) for _ in workers]  # a dead thread never reports: fail
    pool_start_s = perf_counter() - t_pool
    t_run = perf_counter()
    for run_id in run_ids:
        inbox.put(int(run_id))
    for _ in workers:
        inbox.put(None)  # one stop signal per thread
    for worker in workers:
        worker.join()  # a run lost by a failed thread shows as a wrong checksum
    wall_s = perf_counter() - t_run
    rows = []
    for own in results:
        rows.extend(own)
    rows.sort()  # by run id, so the finishing order cannot change the checksum
    crcs = np.array([row[8] for row in rows], dtype=np.uint32)
    busy = np.zeros(threads)  # anneal seconds per thread
    for row in rows:
        busy[row[1]] += row[3]
    imbalance = float(busy.max() / busy.mean()) if busy.mean() > 0 else 1.0
    pinned = int(all(info[2] == 1 for info in infos))  # every thread saw exactly one CPU
    summary = dict(
        workers=threads, schedule="dynamic", chunk=1, start_method="thread", pinned=pinned,
        pool_start_s=pool_start_s, init_max_s=max(info[3] for info in infos),
        prepare_s=prepare_s, compute_wall_s=wall_s, total_s=perf_counter() - t_pool,
        anneal_sum_s=sum(row[3] for row in rows), stream_sum_s=sum(row[2] for row in rows),
        checksum=zlib.crc32(crcs.tobytes()), imbalance=imbalance, cores_used=cores_used,
        steps_done_sum=sum(row[7] for row in rows), cpus_available=len(cpus),
        load_before=load_before, load_after=os.getloadavg()[0])
    return summary, rows


def main():
    parser = argparse.ArgumentParser(description="Threads calling the nogil Numba kernel")
    parser.add_argument("--threads", default="1,2,4", help="comma list, e.g. 1,2,4,8")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--runs", type=int, default=32, help="annealing runs per batch")
    parser.add_argument("--steps", type=int, default=200_000)
    parser.add_argument("--patience", type=int, default=0)
    instances.add_arguments(parser)
    parser.add_argument("--out", default="../results/threads.csv")
    args = parser.parse_args()
    t_load = perf_counter()
    inst = instances.build(args)
    load_s = perf_counter() - t_load
    params = Params(max_steps=args.steps, patience=args.patience)
    t_warm = perf_counter()
    warm = params._replace(max_steps=WARMUP_STEPS, patience=0)
    anneal(inst, initial_timetable(inst), make_stream(inst, warm, 0), warm)  # no thread compiles
    print(f"kernel ready in {perf_counter() - t_warm:.3f}s (compiled or from cache)", flush=True)
    thread_counts = [int(n) for n in args.threads.split(",")]
    if hasattr(os, "sched_getaffinity") and max(thread_counts) > len(os.sched_getaffinity(0)):
        print("warning: more threads than CPUs in this job", file=sys.stderr)
    write_s = 0.0
    new_file = not os.path.exists(args.out)
    with open(args.out, "a", newline="") as f:
        writer = csv.DictWriter(f, runner.CSV_COLUMNS)
        if new_file:
            writer.writeheader()
        for threads in thread_counts:
            for repeat in range(args.repeats):
                s, _ = run_batch(inst, params, range(args.runs), threads)
                row = dict(s, version=VERSION, instance=inst.name, n_exams=inst.n_exams,
                           n_students=inst.n_students, n_slots=inst.n_slots, runs=args.runs,
                           steps=args.steps, patience=args.patience, repeat=repeat,
                           node=os.uname().nodename, job_id=os.environ.get("SLURM_JOB_ID", ""),
                           load_s=load_s, write_s=write_s, date=strftime("%Y-%m-%dT%H:%M:%S"))
                t_write = perf_counter()
                writer.writerow(row)
                f.flush()
                write_s = perf_counter() - t_write
                print(f"threads={threads} repeat={repeat} pool_start={s['pool_start_s']:.3f}s "
                      f"wall={s['compute_wall_s']:.3f}s checksum={s['checksum']} "
                      f"pinned={s['pinned']}", flush=True)


if __name__ == "__main__":
    main()
