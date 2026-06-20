"""Traffic models: arrival, backoff and stop policies.

A ``TrafficModel`` decouples *what* packets arrive and *how* backoff values are
chosen from the contention engine in :mod:`dcf_csma.simulator`. The same engine
therefore drives both the deterministic scenario and the random experiments.
"""

from __future__ import annotations

import random

from .config import Config
from .station import INF, Station


class TrafficModel:
    """Interface for arrival generation, backoff selection and stop condition."""

    def schedule_initial(self, stations: list[Station]) -> None:
        """Set ``next_arrival`` for each station's first packet."""
        raise NotImplementedError

    def reschedule(self, station: Station, t: float) -> None:
        """Schedule a station's next packet after one completes (or INF = none)."""
        raise NotImplementedError

    def draw_backoff(self, station: Station, config: Config) -> int:
        """Return the backoff value the station should count down next."""
        raise NotImplementedError

    def finished(self, sim) -> bool:
        """Return ``True`` when the simulation should stop."""
        raise NotImplementedError


class DeterministicTraffic(TrafficModel):
    """One packet per station, arrivals and backoff values fixed in advance."""

    def schedule_initial(self, stations: list[Station]) -> None:
        for s in stations:
            s.next_arrival = s.arrival_time

    def reschedule(self, station: Station, t: float) -> None:
        station.next_arrival = INF                 # a single packet per station

    def draw_backoff(self, station: Station, config: Config) -> int:
        if station.backoff_index < len(station.backoffs):
            value = station.backoffs[station.backoff_index]
        else:                                       # list exhausted -> transmit asap
            value = 0
        station.backoff_index += 1
        return value

    def finished(self, sim) -> bool:
        return (
            sim.tx is None
            and all(not s.pending for s in sim.stations)
            and all(s.next_arrival == INF for s in sim.stations)
        )


class RandomTraffic(TrafficModel):
    """Poisson arrivals and binary-exponential backoff based on ``cw_min``.

    Each station has at most one outstanding packet; a new one is scheduled a
    random think-time after the previous packet completes. The run stops once
    ``target_packets`` have been delivered or dropped.
    """

    def __init__(self, rng: random.Random, mean_interarrival: float,
                 target_packets: int):
        self.rng = rng
        self.mean_interarrival = mean_interarrival
        self.target_packets = target_packets

    def _gap(self) -> int:
        return max(1, round(self.rng.expovariate(1.0 / self.mean_interarrival)))

    def schedule_initial(self, stations: list[Station]) -> None:
        for s in stations:
            s.next_arrival = self._gap()

    def reschedule(self, station: Station, t: float) -> None:
        station.next_arrival = t + self._gap()

    def draw_backoff(self, station: Station, config: Config) -> int:
        cw = min(config.cw_min * (2 ** station.attempt), config.cw_max)
        return self.rng.randint(0, cw - 1)

    def finished(self, sim) -> bool:
        return len(sim.packets) >= self.target_packets
