"""Unit tests for the Cairo Metro route finder.

Run from this folder:      python -m unittest discover -s tests -v
Run from the repo root:    python run_all_tests.py
"""

from __future__ import annotations

import itertools
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import metro  # noqa: E402


class NetworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.net = metro.load_network()

    def test_station_count(self) -> None:
        self.assertEqual(len(self.net.stations), 84)

    def test_line_sizes(self) -> None:
        # Line 3 has two segments that share Kit Kat, so count distinct stations.
        for line_id, expected in (("1", 35), ("2", 20), ("3", 34)):
            stations = {s for seg in self.net.lines[line_id]["segments"] for s in seg}
            self.assertEqual(len(stations), expected, f"line {line_id}")

    def test_segments_have_no_repeated_neighbour(self) -> None:
        for line in self.net.lines.values():
            for segment in line["segments"]:
                for a, b in zip(segment, segment[1:]):
                    self.assertNotEqual(a, b)

    def test_interchanges(self) -> None:
        expected = {
            "Al-Shohadaa": ["1", "2"],
            "Sadat": ["1", "2"],
            "Attaba": ["2", "3"],
            "Nasser": ["1", "3"],
            "Cairo University": ["2", "3"],
        }
        for station, lines in expected.items():
            self.assertEqual(self.net.lines_of(station), lines, station)

    def test_every_station_is_reachable_from_helwan(self) -> None:
        for station in self.net.stations:
            route = self.net.fastest_route("Helwan", station)
            self.assertEqual(route.stations[0], "Helwan")
            self.assertEqual(route.stations[-1], station)


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.net = metro.load_network()

    def assert_valid_route(self, route: metro.Route) -> None:
        self.assertEqual(route.stations[0], route.start)
        self.assertEqual(route.stations[-1], route.end)
        self.assertEqual(len(route.stations), len(set(route.stations)),
                         "a shortest route should never visit a station twice")
        for leg in route.legs:
            for a, b in zip(leg.stations, leg.stations[1:]):
                neighbours = dict()
                for segment in self.net.lines[leg.line_id]["segments"]:
                    for x, y in itertools.chain(zip(segment, segment[1:]),
                                                zip(segment[1:], segment)):
                        neighbours.setdefault(x, set()).add(y)
                self.assertIn(b, neighbours.get(a, set()),
                              f"{a} -> {b} is not a single stop on line {leg.line_id}")
        self.assertAlmostEqual(
            route.minutes,
            route.hops * self.net.hop_minutes + route.transfers * self.net.transfer_minutes,
            places=6,
        )

    def test_single_line_trip(self) -> None:
        route = self.net.fastest_route("Helwan", "Sadat")
        self.assertEqual(route.transfers, 0)
        self.assertEqual(len(route.legs), 1)
        self.assertEqual(route.hops, 18)
        self.assertAlmostEqual(route.minutes, 36.0)
        self.assert_valid_route(route)

    def test_known_cross_line_trip(self) -> None:
        route = self.net.fastest_route("Helwan", "Adly Mansour")
        self.assertEqual(route.transfers, 1)
        self.assertEqual(route.station_count, 39)
        self.assertEqual(route.hops, 38)
        self.assertAlmostEqual(route.minutes, 80.0)
        self.assertIn("Nasser", route.stations)
        self.assert_valid_route(route)

    def test_same_station(self) -> None:
        route = self.net.fastest_route("Sadat", "Sadat")
        self.assertEqual(route.hops, 0)
        self.assertEqual(route.stations, ["Sadat"])

    def test_unknown_station(self) -> None:
        with self.assertRaises(KeyError):
            self.net.fastest_route("Atlantis", "Sadat")

    def test_random_routes_are_valid(self) -> None:
        rng = random.Random(7)
        stations = self.net.stations
        for _ in range(40):
            a, b = rng.sample(stations, 2)
            self.assert_valid_route(self.net.fastest_route(a, b))

    def test_matches_independent_reference(self) -> None:
        """Bellman-Ford written straight from the raw data, as a second opinion."""
        reference = _bellman_ford(self.net)
        rng = random.Random(11)
        stations = self.net.stations
        for _ in range(25):
            a, b = rng.sample(stations, 2)
            best = min(reference[((a, la), (b, lb))]
                       for la in self.net.lines_of(a)
                       for lb in self.net.lines_of(b))
            self.assertAlmostEqual(self.net.fastest_route(a, b).minutes, best, places=6,
                                   msg=f"{a} -> {b}")

    def test_symmetry(self) -> None:
        rng = random.Random(3)
        stations = self.net.stations
        for _ in range(20):
            a, b = rng.sample(stations, 2)
            self.assertAlmostEqual(self.net.fastest_route(a, b).minutes,
                                   self.net.fastest_route(b, a).minutes, places=6)

    def test_fewest_stations_never_uses_more_stations(self) -> None:
        rng = random.Random(5)
        stations = self.net.stations
        for _ in range(20):
            a, b = rng.sample(stations, 2)
            few = self.net.fewest_stations_route(a, b)
            fast = self.net.fastest_route(a, b)
            self.assertLessEqual(few.station_count, fast.station_count)
            self.assert_valid_route(few)

    def test_every_ordered_pair_is_valid(self) -> None:
        """All 84 x 83 trips: each step must be one stop on the line it claims."""
        adjacency = {}
        for line_id, line in self.net.lines.items():
            pairs = set()
            for segment in line["segments"]:
                for a, b in zip(segment, segment[1:]):
                    pairs.add((a, b))
                    pairs.add((b, a))
            adjacency[line_id] = pairs
        checked = 0
        for start in self.net.stations:
            for end in self.net.stations:
                if start == end:
                    continue
                route = self.net.fastest_route(start, end)
                self.assertEqual(route.stations[0], start)
                self.assertEqual(route.stations[-1], end)
                for leg in route.legs:
                    for a, b in zip(leg.stations, leg.stations[1:]):
                        self.assertIn((a, b), adjacency[leg.line_id],
                                      f"{a} -> {b} on line {leg.line_id}")
                checked += 1
        self.assertEqual(checked, 84 * 83)

    def test_search_is_partial_and_case_insensitive(self) -> None:
        self.assertEqual(self.net.search("sadat"), ["Sadat"])
        self.assertEqual(self.net.search("NASSER"), ["Nasser"])
        self.assertEqual(self.net.search("kit"), ["Kit Kat"])
        self.assertEqual(self.net.search("zzzz"), [])


def _bellman_ford(net: metro.Network) -> dict:
    """Distance from every (station, line) state to every other state."""
    states = [(s, l) for s in net.stations for l in net.lines_of(s)]
    edges = []
    for line_id, line in net.lines.items():
        for segment in line["segments"]:
            for a, b in zip(segment, segment[1:]):
                edges.append(((a, line_id), (b, line_id), net.hop_minutes))
                edges.append(((b, line_id), (a, line_id), net.hop_minutes))
    for station in net.stations:
        lines = net.lines_of(station)
        for x, y in itertools.permutations(lines, 2):
            edges.append(((station, x), (station, y), net.transfer_minutes))

    result = {}
    for source in states:
        dist = {state: float("inf") for state in states}
        dist[source] = 0.0
        for _ in range(len(states) - 1):
            changed = False
            for u, v, w in edges:
                if dist[u] + w < dist[v] - 1e-12:
                    dist[v] = dist[u] + w
                    changed = True
            if not changed:
                break
        for target, value in dist.items():
            result[(source, target)] = value
    return result


if __name__ == "__main__":
    unittest.main()
