"""Human-readable report for Part 1 (single deterministic run)."""

from __future__ import annotations

from .simulator import Simulator

_RULE = "=" * 70


def print_part1_report(sim: Simulator) -> None:
    """Print the full Part-1 output for a finished deterministic run."""
    cfg = sim.config
    print(_RULE)
    print("CSMA/CA DCF SIMULATION  ---  PART 1")
    print(_RULE)
    print(f"DIFS={cfg.difs}  T_DATA={cfg.t_data}  T_ACK={cfg.t_ack}\n")

    _print_event_list(sim)
    _print_collisions(sim)
    _print_success_and_ack(sim)
    _print_delays(sim)
    _print_residuals(sim)
    _print_utilization(sim)
    print(_RULE)


def _print_event_list(sim: Simulator) -> None:
    print("1) EVENT LIST")
    print(f"   {'Time':>4}  {'Event':<9} {'Stations':<10} Result")
    for e in sim.events:
        print(f"   {e.time:>4}  {'transmit':<9} {','.join(e.stations):<10} {e.result}")
    print()


def _print_collisions(sim: Simulator) -> None:
    print("2) COLLISION ANALYSIS")
    if not sim.collisions:
        print("   (no collisions)")
    for t, sids in sim.collisions:
        end = t + sim.config.t_data
        print(f"   t={t:<3} collision between {', '.join(sids)} "
              f"(channel busy {t}..{end}, no ACK)")
    print()


def _print_success_and_ack(sim: Simulator) -> None:
    print("3) SUCCESS TIMES  &  4) ACK TIMES")
    print(f"   {'Stn':<4} {'Arrival':>7} {'DATA start':>11} "
          f"{'DATA end':>9} {'ACK recv':>9}")
    for rec in sorted(sim.packets, key=lambda r: r.sid):
        if rec.dropped:
            print(f"   {rec.sid:<4} {rec.arrival:>7} {'-':>11} {'DROPPED':>9} {'-':>9}")
        else:
            print(f"   {rec.sid:<4} {rec.arrival:>7} {rec.data_start:>11} "
                  f"{rec.success_time:>9} {rec.ack_time:>9}")
    print()


def _print_delays(sim: Simulator) -> None:
    print("5) PACKET DELAY   (delay = ACK_received - arrival)")
    for rec in sorted(sim.packets, key=lambda r: r.sid):
        if rec.dropped:
            print(f"   {rec.sid}: dropped")
        else:
            print(f"   {rec.sid}: {rec.ack_time} - {rec.arrival} = {rec.delay}")
    delays = [r.delay for r in sim.packets if not r.dropped]
    if delays:
        print(f"   average delay = {sum(delays) / len(delays):.2f}")
    print()


def _print_residuals(sim: Simulator) -> None:
    print("6) RESIDUAL BACKOFF  (remaining backoff when the channel became busy)")
    found = False
    for s in sim.stations:
        for t, val in s.residuals:
            found = True
            print(f"   {s.sid}: froze with residual={val} at t={t}")
    if not found:
        print("   (no backoff was frozen)")
    print()


def _print_utilization(sim: Simulator) -> None:
    u = sim.utilization()
    total = u["total_time"] or 1
    print("7) CHANNEL UTILIZATION")
    print(f"   total simulated time         : {u['total_time']}")
    print(f"   successful transmission time : {u['success_busy']:>4}  "
          f"({100 * u['success_busy'] / total:5.1f} %)   [DATA+ACK]")
    print(f"   time wasted in collisions    : {u['collision_busy']:>4}  "
          f"({100 * u['collision_busy'] / total:5.1f} %)   [DATA only]")
    print(f"   idle time (DIFS+backoff)      : {u['idle']:>4}  "
          f"({100 * u['idle'] / total:5.1f} %)")
    print()
    print(f"   transmission attempts        : {sim.attempts} "
          f"(successful {sim.success_count}, collided {sim.collided_attempts})")
    print(f"   collision events             : {sim.collision_events}")
    if sim.attempts:
        print(f"   P_collision = collided/attempts = "
              f"{sim.collided_attempts}/{sim.attempts} = {sim.p_collision:.3f}")
