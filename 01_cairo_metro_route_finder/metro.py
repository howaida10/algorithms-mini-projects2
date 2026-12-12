"""Cairo Metro route finder.

The metro network is modelled as a weighted graph and the best route between two
stations is found with Dijkstra's algorithm (fastest route) or 0-1 BFS (fewest
stations).  Only the Python standard library is used.

Graph model
-----------
A *state* is a pair ``(station, line)``.  Riding one stop costs ``hop_minutes``;
changing line inside a station costs ``transfer_minutes``.  Keeping the line in
the state is what makes a line change a real, counted cost instead of a free
jump between two stations that happen to share a name.
"""

from __future__ import annotations

import heapq
import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data" / "metro_cairo.json"


# --------------------------------------------------------------------------- #
# Data model
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Leg:
    """One continuous ride on a single line."""

    line_id: str
    line_name: str
    stations: tuple[str, ...]


@dataclass
class Route:
    """A complete trip between two stations."""

    start: str
    end: str
    stations: list[str]
    legs: list[Leg]
    minutes: float
    transfers: int
    hops: int
    states_visited: int = 0

    @property
    def station_count(self) -> int:
        return len(self.stations)


@dataclass
class Network:
    """The whole metro network plus its cost model."""

    lines: dict[str, dict] = field(default_factory=dict)
    hop_minutes: float = 2.0
    transfer_minutes: float = 4.0

    # ------------------------------------------------------------------ #
    # Construction
    # ------------------------------------------------------------------ #
    def __post_init__(self) -> None:
        self._adj: dict[tuple[str, str], list[tuple[str, str, float]]] = {}
        self._station_lines: dict[str, set[str]] = {}
        self._line_names: dict[str, str] = {}
        for line_id, line in self.lines.items():
            self._line_names[line_id] = line.get("name", f"Line {line_id}")
            for segment in line["segments"]:
                if len(segment) < 2:
                    raise ValueError(f"line {line_id} has a segment with <2 stations")
                for station in segment:
                    self._station_lines.setdefault(station, set()).add(line_id)
                for a, b in zip(segment, segment[1:]):
                    self._add_ride(a, line_id, b)
                    self._add_ride(b, line_id, a)

    def _add_ride(self, src: str, line_id: str, dst: str) -> None:
        self._adj.setdefault((src, line_id), []).append((dst, line_id, self.hop_minutes))

    # ------------------------------------------------------------------ #
    # Lookups
    # ------------------------------------------------------------------ #
    @property
    def stations(self) -> list[str]:
        return sorted(self._station_lines)

    def lines_of(self, station: str) -> list[str]:
        return sorted(self._station_lines.get(station, set()))

    def line_name(self, line_id: str) -> str:
        return self._line_names[line_id]

    def is_station(self, name: str) -> bool:
        return name in self._station_lines

    def search(self, query: str) -> list[str]:
        """Case-insensitive partial search over station names."""
        needle = "".join(ch for ch in query.lower() if ch.isalnum())
        if not needle:
            return []
        exact = [s for s in self._station_lines if _norm(s) == needle]
        if exact:
            return sorted(exact)
        return sorted(s for s in self._station_lines if needle in _norm(s))

    # ------------------------------------------------------------------ #
    # Graph helpers
    # ------------------------------------------------------------------ #
    def _neighbours(self, state: tuple[str, str]):
        """Yield (next_state, cost) for rides and line changes."""
        station, line_id = state
        for nxt, nxt_line, cost in self._adj.get(state, ()):  # ride one stop
            yield (nxt, nxt_line), cost
        for other in self._station_lines[station]:  # change line, same station
            if other != line_id:
                yield (station, other), self.transfer_minutes

    def _build_route(self, start: str, end: str, path: list[tuple[str, str]], cost: float,
                     states_visited: int) -> Route:
        stations = [start]
        for station, _line in path[1:]:
            if station != stations[-1]:
                stations.append(station)
        legs: list[Leg] = []
        for station, line_id in path:
            if legs and legs[-1].line_id == line_id:
                if station != legs[-1].stations[-1]:
                    legs[-1] = Leg(line_id, legs[-1].line_name,
                                   legs[-1].stations + (station,))
            else:
                legs.append(Leg(line_id, self.line_name(line_id), (station,)))
        return Route(
            start=start,
            end=end,
            stations=stations,
            legs=legs,
            minutes=round(cost, 2),
            transfers=max(len(legs) - 1, 0),
            hops=len(stations) - 1,
            states_visited=states_visited,
        )

    # ------------------------------------------------------------------ #
    # Algorithms
    # ------------------------------------------------------------------ #
    def fastest_route(self, start: str, end: str) -> Route:
        """Dijkstra over (station, line) states, minimising travel minutes."""
        self._require(start, end)
        if start == end:
            return Route(start, end, [start], [], 0.0, 0, 0, 1)

        dist: dict[tuple[str, str], float] = {}
        prev: dict[tuple[str, str], tuple[str, str]] = {}
        heap: list[tuple[float, int, tuple[str, str]]] = []
        counter = 0
        for line_id in self.lines_of(start):
            state = (start, line_id)
            dist[state] = 0.0
            heapq.heappush(heap, (0.0, counter, state))
            counter += 1

        target: tuple[str, str] | None = None
        while heap:
            cost, _, state = heapq.heappop(heap)
            if cost > dist.get(state, float("inf")):
                continue
            if state[0] == end:
                target = state
                break
            for nxt, step_cost in self._neighbours(state):
                new_cost = cost + step_cost
                if new_cost < dist.get(nxt, float("inf")) - 1e-12:
                    dist[nxt] = new_cost
                    prev[nxt] = state
                    heapq.heappush(heap, (new_cost, counter, nxt))
                    counter += 1

        if target is None:  # the network is disconnected
            raise ValueError(f"no route between {start!r} and {end!r}")
        return self._build_route(start, end, _unwind(prev, target), dist[target], len(dist))

    def fewest_stations_route(self, start: str, end: str) -> Route:
        """0-1 BFS: rides cost 1 station, line changes cost 0 stations."""
        self._require(start, end)
        if start == end:
            return Route(start, end, [start], [], 0.0, 0, 0, 1)

        dist: dict[tuple[str, str], int] = {}
        prev: dict[tuple[str, str], tuple[str, str]] = {}
        queue: deque[tuple[str, str]] = deque()
        for line_id in self.lines_of(start):
            state = (start, line_id)
            dist[state] = 0
            queue.append(state)

        target: tuple[str, str] | None = None
        while queue:
            state = queue.popleft()
            if state[0] == end:
                target = state
                break
            for nxt, step_cost in self._neighbours(state):
                weight = 0 if nxt[0] == state[0] else 1  # a line change moves no station
                if dist.get(nxt, 10**9) > dist[state] + weight:
                    dist[nxt] = dist[state] + weight
                    prev[nxt] = state
                    if weight == 0:
                        queue.appendleft(nxt)
                    else:
                        queue.append(nxt)

        if target is None:
            raise ValueError(f"no route between {start!r} and {end!r}")
        path = _unwind(prev, target)
        route = self._build_route(start, end, path, 0.0, len(dist))
        route.minutes = self.time_of(route)
        return route

    def time_of(self, route: Route) -> float:
        """Recompute the travel time of a route from the network costs."""
        return round(route.hops * self.hop_minutes + route.transfers * self.transfer_minutes, 2)

    def _require(self, start: str, end: str) -> None:
        for name in (start, end):
            if not self.is_station(name):
                raise KeyError(f"unknown station: {name!r}")


def _norm(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def _unwind(prev: dict, last: tuple[str, str]) -> list[tuple[str, str]]:
    path = [last]
    while path[-1] in prev:
        path.append(prev[path[-1]])
    return list(reversed(path))


def load_network(path: str | Path | None = None) -> Network:
    """Load the metro network from its JSON data file."""
    with open(path or DATA_FILE, encoding="utf-8") as handle:
        raw = json.load(handle)
    return Network(
        lines=raw["lines"],
        hop_minutes=float(raw["hop_minutes"]),
        transfer_minutes=float(raw["transfer_minutes"]),
    )
