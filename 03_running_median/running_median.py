"""Running median of a stream, kept with two heaps.

The lower half of the numbers lives in a max-heap (stored negated, because
``heapq`` is a min-heap) and the upper half in a min-heap.  Both halves stay
within one element of each other, so the median is either the top of the lower
heap (odd count) or the average of the two tops (even count).

    add(value)   O(log n)
    median       O(1)
    memory       O(n)

``naive_medians`` re-sorts on every step and is only here to check the fast
version and to time it against it.
"""

from __future__ import annotations

import bisect
import heapq
import math
import time
from typing import Iterable, Iterator


class RunningMedian:
    """Median of everything added so far, updated in O(log n) per number."""

    __slots__ = ("_low", "_high")

    def __init__(self) -> None:
        self._low: list[float] = []   # max-heap of the lower half, negated
        self._high: list[float] = []  # min-heap of the upper half

    def __len__(self) -> int:
        return len(self._low) + len(self._high)

    def add(self, value: float) -> None:
        """Add one number to the stream."""
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise TypeError(f"only numbers can be added, got {type(value).__name__}")
        if math.isnan(value):
            raise ValueError("NaN has no place in a median")
        value = float(value)
        if self._low and value <= -self._low[0]:
            heapq.heappush(self._low, -value)
        else:
            heapq.heappush(self._high, value)
        self._rebalance()

    def _rebalance(self) -> None:
        if len(self._low) > len(self._high) + 1:
            heapq.heappush(self._high, -heapq.heappop(self._low))
        elif len(self._high) > len(self._low):
            heapq.heappush(self._low, -heapq.heappop(self._high))

    @property
    def median(self) -> float:
        """Median of the stream so far. Raises IndexError when it is empty."""
        if not self._low:
            raise IndexError("median of an empty stream")
        if len(self._low) > len(self._high):
            return -self._low[0]
        return (-self._low[0] + self._high[0]) / 2.0

    def check(self) -> bool:
        """True when both heap invariants still hold (used by the tests)."""
        if len(self._low) - len(self._high) not in (0, 1):
            return False
        if self._low and self._high and -self._low[0] > self._high[0]:
            return False
        return all(self._low[i] >= self._low[(i - 1) // 2] for i in range(1, len(self._low))) and \
            all(self._high[i] >= self._high[(i - 1) // 2] for i in range(1, len(self._high)))


def running_medians(stream: Iterable[float]) -> Iterator[float]:
    """Yield the median after every number of ``stream``."""
    tracker = RunningMedian()
    for value in stream:
        tracker.add(value)
        yield tracker.median


def naive_medians(stream: Iterable[float]) -> list[float]:
    """Re-sort on every step: the obvious O(n^2 log n) solution, for comparison."""
    seen: list[float] = []
    result: list[float] = []
    for value in stream:
        seen.append(value)
        seen.sort()
        size = len(seen)
        result.append(seen[size // 2] if size % 2 else (seen[size // 2 - 1] + seen[size // 2]) / 2.0)
    return result


def insort_medians(stream: Iterable[float]) -> list[float]:
    """Keep one sorted list with ``bisect.insort``: O(n) memory moves per insert."""
    seen: list[float] = []
    result: list[float] = []
    for value in stream:
        bisect.insort(seen, value)
        size = len(seen)
        result.append(seen[size // 2] if size % 2 else (seen[size // 2 - 1] + seen[size // 2]) / 2.0)
    return result


def benchmark(sizes: Iterable[int], seed: int = 0) -> list[dict]:
    """Time the two-heap version against the two simpler versions."""
    import random

    rows = []
    for size in sizes:
        rng = random.Random(seed + size)
        stream = [rng.uniform(-1000, 1000) for _ in range(size)]

        started = time.perf_counter()
        fast = list(running_medians(stream))
        fast_seconds = time.perf_counter() - started

        started = time.perf_counter()
        slow = insort_medians(stream)
        insort_seconds = time.perf_counter() - started

        rows.append({
            "n": size,
            "heaps_ms": fast_seconds * 1000,
            "insort_ms": insort_seconds * 1000,
            "same_result": fast == slow,
        })
    return rows
