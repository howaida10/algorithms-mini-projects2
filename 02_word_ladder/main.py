"""Command line demo for the word ladder project.

Examples
--------
    python main.py stone money
    python main.py --algo bidirectional stone money
    python main.py --dict data/words5_full.txt paper stone
    python main.py --demo
    python main.py --benchmark
"""

from __future__ import annotations

import argparse
import sys

import word_ladder as wl

DEMO_PAIRS = [
    ("crown", "clown"),
    ("green", "brown"),
    ("black", "white"),
    ("paper", "stone"),
]

BENCH_PAIRS = [
    ("crown", "clown"),
    ("stone", "money"),
    ("black", "white"),
    ("green", "brown"),
    ("sword", "words"),
    ("paper", "stone"),
]


def print_ladder(ladder: list[str], begin: str, end: str, stats: wl.SearchStats, label: str) -> None:
    print("=" * 58)
    print(f" Word ladder: {begin} -> {end}   [{label}]")
    print("=" * 58)
    width = len(str(len(ladder)))
    for step, word in enumerate(ladder, start=1):
        print(f" {step:>{width}}. {word}")
    print("-" * 58)
    print(f" Steps      : {len(ladder) - 1}   (words in chain: {len(ladder)})")
    print(f" Visited    : {stats.nodes_visited} words")
    print(f" Time       : {stats.seconds * 1000:.1f} ms")
    print("=" * 58)


def run_benchmark(graph: wl.WordGraph, repeats: int = 3) -> None:
    print(f"Dictionary: {len(graph)} words of {graph.word_length} letters, {repeats} runs per pair")
    header = f"{'pair':<22}{'steps':>6}{'BFS visited':>13}{'BFS ms':>9}{'Bi visited':>12}{'Bi ms':>8}{'speed-up':>10}"
    print(header)
    print("-" * len(header))
    totals = {"bfs_nodes": 0, "bi_nodes": 0, "bfs_ms": 0.0, "bi_ms": 0.0, "pairs": 0}
    for begin, end in BENCH_PAIRS:
        best_bfs = None
        best_bi = None
        for _ in range(repeats):
            stats = wl.SearchStats()
            ladder = wl.shortest_ladder(begin, end, graph, stats)
            if ladder and (best_bfs is None or stats.seconds < best_bfs.seconds):
                best_bfs = stats
            stats2 = wl.SearchStats()
            ladder2 = wl.shortest_ladder_bidirectional(begin, end, graph, stats2)
            if ladder2 and (best_bi is None or stats2.seconds < best_bi.seconds):
                best_bi = stats2
        if not best_bfs or not best_bi:
            print(f"{begin + ' -> ' + end:<22}{'no ladder':>6}")
            continue
        steps = len(ladder) - 1
        speed = best_bfs.seconds / best_bi.seconds if best_bi.seconds else 0.0
        print(f"{begin + ' -> ' + end:<22}{steps:>6}{best_bfs.nodes_visited:>13}"
              f"{best_bfs.seconds * 1000:>9.1f}{best_bi.nodes_visited:>12}"
              f"{best_bi.seconds * 1000:>8.1f}{speed:>9.1f}x")
        totals["bfs_nodes"] += best_bfs.nodes_visited
        totals["bi_nodes"] += best_bi.nodes_visited
        totals["bfs_ms"] += best_bfs.seconds * 1000
        totals["bi_ms"] += best_bi.seconds * 1000
        totals["pairs"] += 1
    if totals["pairs"]:
        print("-" * len(header))
        print(f"{'average':<22}{'':>6}{totals['bfs_nodes'] / totals['pairs']:>13.0f}"
              f"{totals['bfs_ms'] / totals['pairs']:>9.1f}"
              f"{totals['bi_nodes'] / totals['pairs']:>12.0f}"
              f"{totals['bi_ms'] / totals['pairs']:>8.1f}"
              f"{totals['bfs_nodes'] / totals['bi_nodes']:>9.1f}x")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Find the shortest word ladder between two words.")
    parser.add_argument("begin", nargs="?", help="start word")
    parser.add_argument("end", nargs="?", help="end word")
    parser.add_argument("--algo", choices=("bfs", "bidirectional"), default="bfs")
    parser.add_argument("--dict", dest="dictionary", help="path to your own word list")
    parser.add_argument("--full", action="store_true", help="use the bundled 15,921 word list")
    parser.add_argument("--demo", action="store_true", help="run four example ladders")
    parser.add_argument("--benchmark", action="store_true", help="compare BFS and bidirectional BFS")
    args = parser.parse_args(argv)

    path = args.dictionary or (wl.DATA_DIR / "words5_full.txt" if args.full else None)
    words = wl.load_words(path)
    graph = wl.WordGraph(words)
    solver = wl.shortest_ladder if args.algo == "bfs" else wl.shortest_ladder_bidirectional

    if args.benchmark:
        run_benchmark(graph)
        return 0

    if args.demo:
        for begin, end in DEMO_PAIRS:
            stats = wl.SearchStats()
            ladder = solver(begin, end, graph, stats)
            if ladder is None:
                print(f"no ladder between {begin} and {end}")
            else:
                print_ladder(ladder, begin, end, stats, args.algo)
            print()
        return 0

    if not args.begin or not args.end:
        parser.print_help()
        return 2

    stats = wl.SearchStats()
    try:
        ladder = solver(args.begin, args.end, graph, stats)
    except ValueError as error:
        print(f"Cannot search: {error}")
        return 2
    if ladder is None:
        reason = ""
        if not graph.has(args.begin.lower()) or not graph.has(args.end.lower()):
            reason = " (one of the words is not in the dictionary)"
        print(f"No ladder between {args.begin!r} and {args.end!r}{reason}")
        return 1
    print_ladder(ladder, args.begin.lower(), args.end.lower(), stats, args.algo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
