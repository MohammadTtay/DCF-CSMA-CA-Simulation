"""Part 2: random-mode experiment grid over N and CWmin."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .config import Config
from .simulator import Simulator
from .station import Station
from .traffic import RandomTraffic

DEFAULT_NS = (5, 10, 20)
DEFAULT_CWS = (4, 8, 16, 32)


@dataclass
class ExperimentResult:
    n: int
    cw_min: int
    success: int
    collision_events: int
    attempts: int
    p_collision: float
    avg_delay: float
    avg_retransmissions: float
    success_pct: float
    collision_pct: float
    idle_pct: float


def run_experiment(n: int, cw_min: int, *, target_packets: int = 1000,
                   mean_interarrival: float = 25.0, seed: int = 0,
                   difs: int = 2, t_data: int = 4, t_ack: int = 1
                   ) -> ExperimentResult:
    """Run one (N, CWmin) configuration and return aggregate metrics."""
    config = Config(difs=difs, t_data=t_data, t_ack=t_ack, cw_min=cw_min)
    stations = [Station(sid=f"S{i}") for i in range(n)]
    traffic = RandomTraffic(random.Random(seed), mean_interarrival, target_packets)
    sim = Simulator(config, stations, traffic)
    sim.run()

    delivered = [p for p in sim.packets if not p.dropped]
    delays = [p.delay for p in delivered]
    retx = [p.collisions for p in sim.packets]
    u = sim.utilization()
    total = u["total_time"] or 1

    return ExperimentResult(
        n=n, cw_min=cw_min,
        success=sim.success_count,
        collision_events=sim.collision_events,
        attempts=sim.attempts,
        p_collision=sim.p_collision,
        avg_delay=sum(delays) / len(delays) if delays else 0.0,
        avg_retransmissions=sum(retx) / len(retx) if retx else 0.0,
        success_pct=100 * u["success_busy"] / total,
        collision_pct=100 * u["collision_busy"] / total,
        idle_pct=100 * u["idle"] / total,
    )


def run_experiment_grid(ns=DEFAULT_NS, cws=DEFAULT_CWS, *,
                        target_packets: int = 1000, mean_interarrival: float = 25.0,
                        seed: int | None = None) -> list[ExperimentResult]:
    """Run the full N x CWmin grid and print a results table."""
    if seed is None:
        seed = random.randrange(1_000_000)     # fresh seed -> results vary each run

    print("=" * 100)
    print("PART 2  ---  RANDOM-MODE EXPERIMENTS  "
          f"(>= {target_packets} packets each, binary-exponential backoff)")
    print(f"base seed = {seed}   "
          f"(re-run with --seed {seed} to reproduce this exact grid)")
    print("=" * 100)

    header = (f"{'N':>3} {'CWmin':>6} {'Success':>8} {'CollEv':>7} {'Attempts':>9} "
              f"{'P_coll':>7} {'AvgDelay':>9} {'AvgReTx':>8} "
              f"{'Succ%':>6} {'Coll%':>6} {'Idle%':>6}")
    print(header)
    print("-" * len(header))

    results: list[ExperimentResult] = []
    for n in ns:
        for cw in cws:
            r = run_experiment(n, cw, target_packets=target_packets,
                               mean_interarrival=mean_interarrival, seed=seed)
            results.append(r)
            print(f"{r.n:>3} {r.cw_min:>6} {r.success:>8} {r.collision_events:>7} "
                  f"{r.attempts:>9} {r.p_collision:>7.3f} {r.avg_delay:>9.2f} "
                  f"{r.avg_retransmissions:>8.2f} {r.success_pct:>6.1f} "
                  f"{r.collision_pct:>6.1f} {r.idle_pct:>6.1f}")
        print("-" * len(header))
    return results
