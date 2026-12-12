"""Command line demo for the running median project.

Examples
--------
    python main.py 5 3 8 1 9
    python main.py --demo
    python main.py --random 15 --seed 4
    python main.py --file scores.txt
    python main.py --benchmark 10000 50000 100000
"""

from __future__ import annotations

import argparse
import random
import sys

from running_median import RunningMedian, benchmark, running_medians


def show_stream(values: list[float], title: str) -> None:
    print("=" * 56)
    print(f" {title}")
    print("=" * 56)
    print(f" {'#':>3}  {'value':>10}  {'median so far':>14}")
    print("-" * 56)
    tracker = RunningMedian()
    for index, value in enumerate(values, start=1):
        tracker.add(value)
        print(f" {index:>3}  {value:>10.2f}  {tracker.median:>14.2f}")
    print("-" * 56)
    print(f" Final median after {len(values)} numbers: {tracker.median:.2f}")
    print(f" Heap invariants hold: {tracker.check()}")
    print("=" * 56)


def demo() -> None:
    print("Story: exam scores arrive one student at a time, and the teacher wants")
    print("the median of everything graded so far after every single paper.\n")
    scores = [72, 88, 65, 90, 79, 95, 60, 84, 77, 100]
    show_stream([float(s) for s in scores], "Exam scores, paper by paper")
    print()
    print("The same ten numbers in a different order give the same median at the")
    print("end, because the median depends on the values and not on arrival order:")
    shuffled = scores[:]
    random.Random(1).shuffle(shuffled)
    print("  order A:", scores)
    print("  order B:", shuffled)
    print(f"  final median: {list(running_medians(scores))[-1]:.2f} and "
          f"{list(running_medians(shuffled))[-1]:.2f}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report the median after every number of a stream.")
    parser.add_argument("numbers", nargs="*", type=float, help="numbers of the stream")
    parser.add_argument("--file", help="read the stream from a text file (one number per line)")
    parser.add_argument("--random", type=int, metavar="N", help="generate N random numbers")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--benchmark", nargs="*", type=int, metavar="N",
                        help="time the two-heap version against simpler ones for sizes N")
    args = parser.parse_args(argv)

    if args.demo:
        demo()
        return 0

    if args.benchmark is not None:
        sizes = args.benchmark or [10000, 50000, 100000]
        rows = benchmark(sizes, seed=args.seed)
        header = f"{'n':>9}{'two heaps (ms)':>16}{'insort (ms)':>14}{'same answer':>13}"
        print(header)
        print("-" * len(header))
        for row in rows:
            print(f"{row['n']:>9}{row['heaps_ms']:>16.1f}{row['insort_ms']:>14.1f}"
                  f"{str(row['same_result']):>13}")
        return 0

    values: list[float] = list(args.numbers)
    if args.file:
        with open(args.file, encoding="utf-8") as handle:
            values.extend(float(line) for line in handle if line.strip())
    if args.random:
        rng = random.Random(args.seed)
        values.extend(round(rng.uniform(0, 100), 1) for _ in range(args.random))
    if not values:
        parser.print_help()
        return 2

    show_stream(values, "Running median of the stream")
    return 0


if __name__ == "__main__":
    sys.exit(main())
