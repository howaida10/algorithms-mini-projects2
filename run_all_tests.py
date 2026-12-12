"""Run the unit tests of all three mini projects and print one summary.

    python run_all_tests.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PROJECTS = [
    ("01_cairo_metro_route_finder", "Cairo Metro route finder (Dijkstra)"),
    ("02_word_ladder", "Word ladder (BFS)"),
    ("03_running_median", "Running median (two heaps)"),
]


def run_project(root: Path, folder: str) -> tuple[bool, int, str]:
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=root / folder,
        capture_output=True,
        text=True,
    )
    output = result.stdout + result.stderr
    match = re.search(r"Ran (\d+) tests?", output)
    count = int(match.group(1)) if match else 0
    ok = result.returncode == 0
    if not ok:
        print(output)
    return ok, count, output


def main() -> int:
    root = Path(__file__).resolve().parent
    print("=" * 62)
    print(" Running the tests of all three mini projects")
    print("=" * 62)
    total = 0
    failures = 0
    rows = []
    for index, (folder, title) in enumerate(PROJECTS, start=1):
        print(f"\n[{index}/{len(PROJECTS)}] {folder}  -  {title}")
        ok, count, _output = run_project(root, folder)
        total += count
        if not ok:
            failures += 1
        rows.append((folder, ok, count))
        print(f"      {count} tests: {'OK' if ok else 'FAILED'}")

    print("\n" + "=" * 62)
    print(" Summary")
    for folder, ok, count in rows:
        print(f"   {folder:<30} {'OK' if ok else 'FAILED':<8} {count:>3} tests")
    print(f"   {'TOTAL':<30} {total:>3} tests, {failures} failing project(s)")
    print("=" * 62)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
