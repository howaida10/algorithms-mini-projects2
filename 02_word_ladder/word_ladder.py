"""Word ladder: the shortest chain between two words.

A word ladder changes exactly one letter at a time and every word on the way
must exist in the dictionary.  The shortest ladder is a shortest path in the
graph whose vertices are words and whose edges join words that differ in one
letter, so breadth-first search solves it.

Two implementations are provided:

* ``shortest_ladder``              - plain BFS from the start word.
* ``shortest_ladder_bidirectional``- BFS from both ends, expanding the smaller
  frontier each round.  It visits far fewer words on long ladders and returns a
  ladder of exactly the same length.

Neighbours are found with wildcard buckets (``c*at``), so expanding a word costs
O(L^2) string work instead of comparing it with every word in the dictionary.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"


@dataclass
class SearchStats:
    """What a single search did, for the report and the CLI."""

    nodes_visited: int = 0
    neighbours_scanned: int = 0
    seconds: float = 0.0


class WordGraph:
    """A dictionary of same-length words plus a wildcard index over it."""

    def __init__(self, words) -> None:
        cleaned = {w.strip().lower() for w in words if w.strip()}
        lengths = {len(w) for w in cleaned}
        if len(lengths) > 1:
            raise ValueError(f"all words must have the same length, got {sorted(lengths)}")
        self.words = frozenset(cleaned)
        self.word_length = lengths.pop() if lengths else 0
        self._buckets: dict[tuple[int, str], list[str]] = defaultdict(list)
        for word in self.words:
            for i in range(len(word)):
                self._buckets[(len(word), word[:i] + "*" + word[i + 1:])].append(word)

    def __len__(self) -> int:
        return len(self.words)

    def has(self, word: str) -> bool:
        return word in self.words

    def neighbours(self, word: str) -> list[str]:
        """Every dictionary word that differs from ``word`` in exactly one letter."""
        found: list[str] = []
        seen = set()
        for i in range(len(word)):
            for candidate in self._buckets.get((len(word), word[:i] + "*" + word[i + 1:]), ()):
                if candidate != word and candidate not in seen:
                    seen.add(candidate)
                    found.append(candidate)
        return found


def load_words(path: str | Path | None = None, length: int | None = None) -> list[str]:
    """Load a word list, optionally keeping only words of one length.

    Without ``path`` the bundled common-word list is used:
    ``data/words5_common.txt`` (3,088 words) or ``words4_common.txt``.
    Pass ``path`` for your own list, or ``data/words5_full.txt`` (15,921 words)
    to search the big dictionary.
    """
    target = Path(path) if path else DATA_DIR / f"words{length or 5}_common.txt"
    with open(target, encoding="utf-8") as handle:
        words = [line.strip().lower() for line in handle if line.strip()]
    if length:
        words = [w for w in words if len(w) == length]
    return words


def _check(begin: str, end: str, graph: WordGraph) -> str | None:
    if len(begin) != len(end):
        raise ValueError("both words must have the same length")
    if begin == end:
        return "same"
    if not graph.has(begin):
        return "begin-missing"
    if not graph.has(end):
        return "end-missing"
    return None


def shortest_ladder(begin: str, end: str, graph: WordGraph,
                    stats: SearchStats | None = None) -> list[str] | None:
    """Shortest ladder from ``begin`` to ``end`` with plain BFS, or None."""
    started = time.perf_counter()
    stats = stats if stats is not None else SearchStats()
    begin, end = begin.lower(), end.lower()
    problem = _check(begin, end, graph)
    if problem == "same":
        return [begin]
    if problem:
        stats.seconds = time.perf_counter() - started
        return None

    parents: dict[str, str | None] = {begin: None}
    queue = deque([begin])
    while queue:
        word = queue.popleft()
        for neighbour in graph.neighbours(word):
            stats.neighbours_scanned += 1
            if neighbour in parents:
                continue
            parents[neighbour] = word
            if neighbour == end:
                stats.nodes_visited = len(parents)
                stats.seconds = time.perf_counter() - started
                return _rebuild(parents, end)
            queue.append(neighbour)
    stats.nodes_visited = len(parents)
    stats.seconds = time.perf_counter() - started
    return None


def shortest_ladder_bidirectional(begin: str, end: str, graph: WordGraph,
                                  stats: SearchStats | None = None) -> list[str] | None:
    """Shortest ladder found by growing BFS trees from both ends."""
    started = time.perf_counter()
    stats = stats if stats is not None else SearchStats()
    begin, end = begin.lower(), end.lower()
    problem = _check(begin, end, graph)
    if problem == "same":
        return [begin]
    if problem:
        stats.seconds = time.perf_counter() - started
        return None

    sides = {
        "start": {"dist": {begin: 0}, "parent": {begin: None}, "frontier": {begin}},
        "end": {"dist": {end: 0}, "parent": {end: None}, "frontier": {end}},
    }
    best = float("inf")
    meet: str | None = None

    while sides["start"]["frontier"] and sides["end"]["frontier"]:
        key = "start" if len(sides["start"]["frontier"]) <= len(sides["end"]["frontier"]) else "end"
        other_key = "end" if key == "start" else "start"
        side, other = sides[key], sides[other_key]
        depth = side["dist"][next(iter(side["frontier"]))]
        other_depth = other["dist"][next(iter(other["frontier"]))]
        if depth + other_depth + 1 >= best:
            break  # no shorter ladder can be produced from here
        next_frontier: set[str] = set()
        for word in side["frontier"]:
            for neighbour in graph.neighbours(word):
                stats.neighbours_scanned += 1
                if neighbour in side["dist"]:
                    continue
                side["dist"][neighbour] = side["dist"][word] + 1
                side["parent"][neighbour] = word
                if neighbour in other["dist"]:
                    total = side["dist"][neighbour] + other["dist"][neighbour]
                    if total < best:
                        best, meet = total, neighbour
                else:
                    next_frontier.add(neighbour)
        side["frontier"] = next_frontier

    stats.nodes_visited = len(sides["start"]["dist"]) + len(sides["end"]["dist"])
    stats.seconds = time.perf_counter() - started
    if meet is None:
        return None

    head: list[str] = []
    node: str | None = meet
    while node is not None:
        head.append(node)
        node = sides["start"]["parent"].get(node)
    head.reverse()
    tail: list[str] = []
    node = sides["end"]["parent"].get(meet)
    while node is not None:
        tail.append(node)
        node = sides["end"]["parent"].get(node)
    return head + tail


def _rebuild(parents: dict[str, str | None], end: str) -> list[str]:
    path = [end]
    while parents[path[-1]] is not None:
        path.append(parents[path[-1]])  # type: ignore[arg-type]
    return list(reversed(path))


def validate_ladder(ladder: list[str] | None, begin: str, end: str, graph: WordGraph) -> bool:
    """True when ``ladder`` is a legal chain from begin to end inside the graph."""
    if ladder is None:
        return False
    if ladder[0] != begin or ladder[-1] != end:
        return False
    if len(set(ladder)) != len(ladder):
        return False
    for word in ladder:
        if not graph.has(word):
            return False
    for a, b in zip(ladder, ladder[1:]):
        if sum(x != y for x, y in zip(a, b)) != 1:
            return False
    return True
