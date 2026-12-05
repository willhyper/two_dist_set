"""Run the optional Lean presolver before the two_dist_set Python search."""

import argparse
import subprocess
from pathlib import Path


def solve(quest, presolver=None):
    if presolver is not None:
        decision = subprocess.check_output(
            [str(presolver), *map(str, quest)], text=True
        ).strip()
        if decision == "infeasible":
            return []
        if decision != "search":
            raise ValueError(f"Unexpected presolver decision {decision!r}")

    from srg import solver
    from srg.model import PartialSRG

    seed = PartialSRG(solver._seed(*quest))
    return list(solver.solve(seed, max_solutions=None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quest", nargs=4, type=int, metavar="N")
    parser.add_argument(
        "--presolver", type=Path,
        default=Path(__file__).resolve().parent / ".lake" / "build" / "bin" / "srg_presolve",
    )
    parser.add_argument("--baseline", action="store_true", help="Run the original search")
    args = parser.parse_args()
    if min(args.quest) < 0:
        parser.error("All parameters must be nonnegative")
    presolver = None if args.baseline else args.presolver.resolve()
    graphs = solve(tuple(args.quest), presolver)
    print(f"Found {len(graphs)} graph(s) for {tuple(args.quest)}")


if __name__ == "__main__":
    main()
