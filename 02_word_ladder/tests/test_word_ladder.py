"""Unit tests for the word ladder project.

Run from this folder:      python -m unittest discover -s tests -v
Run from the repo root:    python run_all_tests.py
"""

from __future__ import annotations

import random
import sys
import unittest
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import word_ladder as wl  # noqa: E402

TINY = ["cat", "cot", "cog", "dog", "dot", "bat", "bad", "bed", "red"]


class GraphTests(unittest.TestCase):
    def test_neighbours_match_brute_force(self) -> None:
        graph = wl.WordGraph(TINY)
        for word in TINY:
            brute = {other for other in TINY
                     if other != word and sum(a != b for a, b in zip(word, other)) == 1}
            self.assertEqual(set(graph.neighbours(word)), brute, word)

    def test_duplicates_and_case_are_normalised(self) -> None:
        graph = wl.WordGraph(["Cat", "cat", "COT", "dog"])
        self.assertEqual(len(graph), 3)
        self.assertTrue(graph.has("cat"))
        self.assertTrue(graph.has("cot"))

    def test_mixed_lengths_rejected(self) -> None:
        with self.assertRaises(ValueError):
            wl.WordGraph(["cat", "house"])

    def test_bundled_dictionary_loads(self) -> None:
        words = wl.load_words()
        self.assertEqual(len(words), 3088)
        self.assertTrue(all(len(w) == 5 for w in words))


class LadderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.small = wl.WordGraph(TINY)
        cls.common = wl.WordGraph(wl.load_words())

    def test_simple_ladder(self) -> None:
        ladder = wl.shortest_ladder("cat", "dog", self.small)
        # cat -> cot -> dot -> dog is one of several shortest chains, so check
        # the length and the legality of every step instead of one exact list.
        self.assertEqual(len(ladder) - 1, 3)
        self.assertTrue(wl.validate_ladder(ladder, "cat", "dog", self.small))

    def test_same_word(self) -> None:
        self.assertEqual(wl.shortest_ladder("cat", "cat", self.small), ["cat"])
        self.assertEqual(wl.shortest_ladder_bidirectional("cat", "cat", self.small), ["cat"])

    def test_no_ladder(self) -> None:
        graph = wl.WordGraph(["cat", "dog", "zzz"])
        self.assertIsNone(wl.shortest_ladder("cat", "dog", graph))
        self.assertIsNone(wl.shortest_ladder_bidirectional("cat", "dog", graph))

    def test_word_missing_from_dictionary(self) -> None:
        self.assertIsNone(wl.shortest_ladder("cat", "zoo", self.small))
        self.assertIsNone(wl.shortest_ladder("zoo", "cat", self.small))

    def test_length_mismatch(self) -> None:
        with self.assertRaises(ValueError):
            wl.shortest_ladder("cat", "dogs", self.small)

    def test_validate_rejects_broken_ladders(self) -> None:
        self.assertFalse(wl.validate_ladder(["cat", "dog"], "cat", "dog", self.small))
        self.assertFalse(wl.validate_ladder(["cat", "cot", "zzz"], "cat", "zzz", self.small))
        self.assertFalse(wl.validate_ladder(["cat", "cat", "cot"], "cat", "cot", self.small))
        self.assertFalse(wl.validate_ladder(None, "cat", "cot", self.small))

    def test_real_ladders_are_valid(self) -> None:
        for begin, end in [("stone", "money"), ("black", "white"), ("green", "brown")]:
            ladder = wl.shortest_ladder(begin, end, self.common)
            self.assertIsNotNone(ladder)
            self.assertTrue(wl.validate_ladder(ladder, begin, end, self.common))

    def test_bidirectional_matches_bfs(self) -> None:
        pairs = [("stone", "money"), ("black", "white"), ("green", "brown"),
                 ("sword", "words"), ("paper", "stone"), ("crown", "clown")]
        for begin, end in pairs:
            bfs = wl.shortest_ladder(begin, end, self.common)
            bi = wl.shortest_ladder_bidirectional(begin, end, self.common)
            self.assertEqual(len(bfs), len(bi), f"{begin} -> {end}")

    def test_optimal_against_independent_bfs(self) -> None:
        """Recompute the answer with a naive O(N^2) BFS on a random subset."""
        rng = random.Random(4)
        words = rng.sample(wl.load_words(), 250)
        graph = wl.WordGraph(words)
        naive_graph = _naive_graph(words)
        for _ in range(6):
            begin, end = rng.sample(words, 2)
            expected = _naive_bfs(begin, end, naive_graph)
            got = wl.shortest_ladder(begin, end, graph)
            self.assertEqual(None if got is None else len(got) - 1, expected,
                             f"{begin} -> {end}")

    def test_stats_are_filled(self) -> None:
        stats = wl.SearchStats()
        wl.shortest_ladder("black", "white", self.common, stats)
        self.assertGreater(stats.nodes_visited, 0)
        self.assertGreater(stats.neighbours_scanned, 0)
        self.assertGreater(stats.seconds, 0.0)

    def test_bidirectional_visits_fewer_words_on_a_long_ladder(self) -> None:
        stats_bfs = wl.SearchStats()
        stats_bi = wl.SearchStats()
        wl.shortest_ladder("paper", "stone", self.common, stats_bfs)
        wl.shortest_ladder_bidirectional("paper", "stone", self.common, stats_bi)
        self.assertLess(stats_bi.nodes_visited, stats_bfs.nodes_visited)


def _naive_graph(words: list[str]) -> dict[str, list[str]]:
    graph = {w: [] for w in words}
    for i, a in enumerate(words):
        for b in words[i + 1:]:
            if sum(x != y for x, y in zip(a, b)) == 1:
                graph[a].append(b)
                graph[b].append(a)
    return graph


def _naive_bfs(begin: str, end: str, graph: dict[str, list[str]]) -> int | None:
    if begin == end:
        return 0
    dist = {begin: 0}
    queue = deque([begin])
    while queue:
        word = queue.popleft()
        for neighbour in graph[word]:
            if neighbour in dist:
                continue
            dist[neighbour] = dist[word] + 1
            if neighbour == end:
                return dist[neighbour]
            queue.append(neighbour)
    return None


if __name__ == "__main__":
    unittest.main()
