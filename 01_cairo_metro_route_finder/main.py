"""Command line demo for the Cairo Metro route finder.

Examples
--------
    python main.py --list
    python main.py Helwan "Adly Mansour"
    python main.py --from Maadi --to Dokki --mode stations
    python main.py --demo
"""

from __future__ import annotations

import argparse
import sys

import metro

DEMO_TRIPS = [
    ("Helwan", "Adly Mansour"),
    ("Shubra Al Khaimah", "Cairo University"),
    ("El-Marg", "Giza"),
    ("Maadi", "Dokki"),
]


def fmt_route(route: metro.Route, network: metro.Network, mode: str) -> str:
    label = "fastest route (Dijkstra)" if mode == "time" else "fewest stations (0-1 BFS)"
    out = []
    out.append("=" * 62)
    out.append(f" Cairo Metro route finder - {label}")
    out.append("=" * 62)
    out.append(f" From : {route.start}")
    out.append(f" To   : {route.end}")
    out.append("")
    for leg in route.legs:
        out.append(f" {leg.line_name}")
        for station in leg.stations:
            out.append(f"   {station}")
        out.append("")
    out.append("-" * 62)
    out.append(f" Stations passed : {route.station_count} ({route.hops} stops)")
    out.append(f" Line changes    : {route.transfers}")
    out.append(f" Travel time     : {route.minutes:.0f} min (estimated)")
    out.append(f" Graph states    : {route.states_visited} visited")
    out.append("=" * 62)
    return "\n".join(out)


def print_stations(network: metro.Network) -> None:
    print(f"{len(network.stations)} stations in the network\n")
    for station in network.stations:
        lines = ", ".join("Line " + lid for lid in network.lines_of(station))
        print(f"  {station:<26} {lines}")


def print_lines(network: metro.Network) -> None:
    for line_id, line in network.lines.items():
        total = sum(len(seg) for seg in line["segments"])
        print(f"Line {line_id}: {line['name']} - {total} stations in {len(line['segments'])} segment(s)")
        for seg in line["segments"]:
            print(f"   {seg[0]}  ...  {seg[-1]}")


def resolve(network: metro.Network, text: str, role: str) -> str:
    if network.is_station(text):
        return text
    matches = network.search(text)
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise SystemExit(f"error: no {role} station matches {text!r}. Try: python main.py --list")
    listed = "\n  ".join(matches)
    raise SystemExit(f"error: {role} {text!r} is ambiguous, did you mean:\n  {listed}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Find the best Cairo Metro route between two stations.")
    parser.add_argument("start", nargs="?", help="start station name")
    parser.add_argument("end", nargs="?", help="end station name")
    parser.add_argument("--from", dest="start_opt", help="start station name")
    parser.add_argument("--to", dest="end_opt", help="end station name")
    parser.add_argument("--mode", choices=("time", "stations"), default="time",
                        help="time = fastest route (Dijkstra, default); stations = fewest stations (0-1 BFS)")
    parser.add_argument("--list", action="store_true", help="list every station and its line(s)")
    parser.add_argument("--lines", action="store_true", help="list the lines in the data file")
    parser.add_argument("--demo", action="store_true", help="run four example trips")
    args = parser.parse_args(argv)

    network = metro.load_network()

    if args.list:
        print_stations(network)
        return 0
    if args.lines:
        print_lines(network)
        return 0

    solver = network.fastest_route if args.mode == "time" else network.fewest_stations_route

    if args.demo:
        for start, end in DEMO_TRIPS:
            print(fmt_route(solver(start, end), network, args.mode))
            print()
        return 0

    start = args.start_opt or args.start
    end = args.end_opt or args.end
    if not start or not end:
        parser.print_help()
        return 2
    start = resolve(network, start, "start")
    end = resolve(network, end, "end")
    print(fmt_route(solver(start, end), network, args.mode))
    return 0


if __name__ == "__main__":
    sys.exit(main())
