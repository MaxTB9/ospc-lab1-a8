# Written with Claude (Anthropic). Main prompt: "Profile the sequential baseline of our exam
# timetabling project with cProfile: where does the time go in one run, and what share of a
# batch is serial (set-up) vs parallelisable (the independent annealing runs)?" Reviewed and
# owned by Máté.
"""cProfile of the sequential baseline, plus the serial/parallel split of a batch.

Run from project/src:   python3 ../profiling/profile_baseline.py [--steps 100000] [--runs 4]

Part 1: cProfile of ONE complete run with the plain-Python solver (make_stream + anneal).
        cProfile works per function, so it shows which function the time is in, not which
        line. That is enough to answer "is the time in the annealing loop?".
Part 2: a batch the way runner.py does it, timed with perf_counter, split into
        serial work (build instance, clash-free start: done once, cannot be shared between
        workers) and parallelisable work (the independent runs). The ratio gives the
        parallel fraction p of lecture 16 (Amdahl).
"""
import argparse
import cProfile
import io
import pstats
import sys
from time import perf_counter

sys.path.insert(0, ".")
from core import Params, initial_timetable, make_stream, toy_instance  # noqa: E402
import anneal_python  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=100_000)
    ap.add_argument("--runs", type=int, default=4)
    args = ap.parse_args()
    params = Params(max_steps=args.steps)

    t0 = perf_counter()
    inst = toy_instance()
    load_s = perf_counter() - t0
    t0 = perf_counter()
    start = initial_timetable(inst)
    prepare_s = perf_counter() - t0

    print(f"== Part 1: cProfile of one run ({args.steps} steps, plain Python) ==")
    prof = cProfile.Profile()
    prof.enable()
    stream = make_stream(inst, params, 0)
    anneal_python.anneal(inst, start, stream, params)
    prof.disable()
    buf = io.StringIO()
    pstats.Stats(prof, stream=buf).sort_stats("tottime").print_stats(8)
    print(buf.getvalue())

    print(f"== Part 2: serial vs parallelisable share of a batch of {args.runs} runs ==")
    stream_s = anneal_s = 0.0
    for run_id in range(args.runs):
        a = perf_counter()
        stream = make_stream(inst, params, run_id)
        b = perf_counter()
        anneal_python.anneal(inst, start, stream, params)
        c = perf_counter()
        stream_s += b - a
        anneal_s += c - b
    serial = load_s + prepare_s
    parallel = stream_s + anneal_s
    total = serial + parallel
    print(f"serial   : load {load_s:.4f} s + clash-free start {prepare_s:.4f} s = {serial:.4f} s")
    print(f"parallel : streams {stream_s:.4f} s + anneal {anneal_s:.4f} s = {parallel:.4f} s")
    print(f"serial fraction s = {serial / total:.6f}   parallel fraction p = {parallel / total:.6f}")
    print(f"(one run: {parallel / args.runs:.3f} s; the serial part is paid once per batch, "
          f"so s shrinks as runs grow)")


if __name__ == "__main__":
    main()
