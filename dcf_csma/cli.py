"""Command-line interface for the DCF/CSMA-CA simulator."""

from __future__ import annotations

import argparse

from .experiments import DEFAULT_CWS, DEFAULT_NS, run_experiment_grid
from .reporting import print_part1_report
from .scenarios import build_scenario1, load_deterministic


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dcf_csma",
        description="Slot-stepped IEEE 802.11 DCF / CSMA-CA simulator.",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("scenario", help="reproduce the Question-1 scenario (Part 1)")

    det = sub.add_parser("deterministic", help="run from a deterministic input file")
    det.add_argument("file", help="path to the input file")

    rnd = sub.add_parser("random", help="run the random N x CWmin grid (Part 2)")
    rnd.add_argument("--packets", type=int, default=1000,
                     help="minimum packets per configuration (default: 1000)")
    rnd.add_argument("--interarrival", type=float, default=25.0,
                     help="mean per-station inter-arrival in slots (default: 25)")
    rnd.add_argument("--seed", type=int, default=None,
                     help="fix the RNG seed for reproducible output "
                          "(default: a fresh random seed each run)")
    rnd.add_argument("--N", type=int, nargs="*", default=list(DEFAULT_NS),
                     help="station counts to test")
    rnd.add_argument("--cw", type=int, nargs="*", default=list(DEFAULT_CWS),
                     help="CWmin values to test")

    ana = sub.add_parser("analyze",
                         help="run the grid over several seeds, save CSVs + charts")
    ana.add_argument("--out", default="results", help="output directory")
    ana.add_argument("--seeds", type=int, default=5,
                     help="number of seeds to average (default: 5)")
    ana.add_argument("--packets", type=int, default=1000)
    ana.add_argument("--interarrival", type=float, default=25.0)
    ana.add_argument("--N", type=int, nargs="*", default=list(DEFAULT_NS))
    ana.add_argument("--cw", type=int, nargs="*", default=list(DEFAULT_CWS))
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    if args.command == "deterministic":
        sim = load_deterministic(args.file)
        sim.run()
        print_part1_report(sim)
    elif args.command == "random":
        run_experiment_grid(tuple(args.N), tuple(args.cw),
                            target_packets=args.packets,
                            mean_interarrival=args.interarrival, seed=args.seed)
    elif args.command == "analyze":
        from .analysis import run_analysis
        run_analysis(out_dir=args.out, ns=tuple(args.N), cws=tuple(args.cw),
                     n_seeds=args.seeds, target_packets=args.packets,
                     mean_interarrival=args.interarrival)
    else:                                   # default: Part 1 scenario
        sim = build_scenario1()
        sim.run()
        print_part1_report(sim)


if __name__ == "__main__":
    main()
