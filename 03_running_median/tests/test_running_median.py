"""Unit tests for the running median project.

Run from this folder:      python -m unittest discover -s tests -v
Run from the repo root:    python run_all_tests.py
"""

from __future__ import annotations

import math
import random
import statistics
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from running_median import (  # noqa: E402
    RunningMedian,
    benchmark,
    insort_medians,
    naive_medians,
    running_medians,
)


class BasicTests(unittest.TestCase):
    def test_empty_stream_has_no_median(self) -> None:
        with self.assertRaises(IndexError):
            RunningMedian().median

    def test_single_value(self) -> None:
        tracker = RunningMedian()
        tracker.add(7)
        self.assertEqual(tracker.median, 7.0)
        self.assertEqual(len(tracker), 1)

    def test_known_sequence(self) -> None:
        self.assertEqual(list(running_medians([1, 2, 3])), [1.0, 1.5, 2.0])
        self.assertEqual(list(running_medians([5, 3, 8, 1, 9])), [5.0, 4.0, 5.0, 4.0, 5.0])

    def test_even_count_averages_the_two_middles(self) -> None:
        self.assertEqual(list(running_medians([4, 1])), [4.0, 2.5])

    def test_negatives_floats_and_duplicates(self) -> None:
        values = [-5.5, -5.5, 0, 3.25, -1, 3.25]
        expected = naive_medians(values)
        self.assertEqual(list(running_medians(values)), expected)

    def test_all_values_equal(self) -> None:
        self.assertEqual(list(running_medians([2] * 5)), [2.0] * 5)

    def test_bad_input(self) -> None:
        tracker = RunningMedian()
        with self.assertRaises(TypeError):
            tracker.add("12")
        with self.assertRaises(TypeError):
            tracker.add(True)
        with self.assertRaises(ValueError):
            tracker.add(float("nan"))

    def test_median_matches_statistics_module(self) -> None:
        values = [random.Random(2).gauss(0, 1) for _ in range(50)]
        tracker = RunningMedian()
        for index, value in enumerate(values, start=1):
            tracker.add(value)
            self.assertAlmostEqual(tracker.median, statistics.median(values[:index]), places=9)


class InvariantTests(unittest.TestCase):
    def test_invariants_hold_after_every_insert(self) -> None:
        tracker = RunningMedian()
        rng = random.Random(9)
        for _ in range(300):
            tracker.add(rng.randint(-50, 50))
            self.assertTrue(tracker.check())
            self.assertLessEqual(abs(len(tracker._low) - len(tracker._high)), 1)

    def test_random_stream_matches_naive(self) -> None:
        rng = random.Random(21)
        values = [rng.uniform(-100, 100) for _ in range(1000)]
        fast = list(running_medians(values))
        self.assertEqual(fast, naive_medians(values))
        self.assertEqual(fast, insort_medians(values))

    def test_result_does_not_depend_on_arrival_order(self) -> None:
        rng = random.Random(5)
        values = [rng.randint(0, 100) for _ in range(60)]
        shuffled = values[:]
        rng.shuffle(shuffled)
        self.assertAlmostEqual(list(running_medians(values))[-1],
                               list(running_medians(shuffled))[-1], places=9)

    def test_benchmark_agrees_with_simple_versions(self) -> None:
        rows = benchmark([500], seed=1)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["same_result"])
        self.assertEqual(rows[0]["n"], 500)
        self.assertTrue(math.isfinite(rows[0]["heaps_ms"]))


if __name__ == "__main__":
    unittest.main()
