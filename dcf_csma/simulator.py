"""Slot-stepped DCF / CSMA-CA contention engine.

The engine advances one slot at a time and follows the standard DCF flowchart:

    medium idle? --yes--> wait DIFS --still idle?--yes--> transmit (fresh, no backoff)
                  --no-->  wait until current transmission ends --> wait DIFS
                          --still idle?--yes--> exponential backoff --> transmit

Backoff counters freeze (residual backoff) while the medium is busy and resume
after the next idle DIFS. Two or more stations transmitting in the same slot
collide; a lone transmitter succeeds and receives an ACK.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import Config
from .station import INF, PacketResult, Station
from .traffic import TrafficModel


@dataclass
class Transmission:
    """A frame currently occupying the medium."""

    start: int
    stations: list[Station]
    collision: bool
    data_end: int
    ack_end: int | None
    end: int


@dataclass
class Event:
    """A logged transmission attempt (matches the required event-list format)."""

    time: int
    stations: list[str]
    result: str           # "success" | "collision"


class Simulator:
    def __init__(self, config: Config, stations: list[Station],
                 traffic: TrafficModel):
        self.config = config
        self.stations = stations
        self.traffic = traffic

        self.tx: Transmission | None = None

        # outputs
        self.events: list[Event] = []
        self.collisions: list[tuple[int, list[str]]] = []
        self.packets: list[PacketResult] = []

        # statistics
        self.attempts = 0
        self.success_count = 0
        self.collided_attempts = 0
        self.collision_events = 0
        self.success_busy = 0
        self.collision_busy = 0
        self.last_activity_end = 0
        self.total_time = 0

    # ------------------------------------------------------------------ #
    #  Main loop
    # ------------------------------------------------------------------ #
    def run(self, max_time: int = 50_000_000) -> int:
        self.traffic.schedule_initial(self.stations)
        t = 0
        while not self.traffic.finished(self) and t <= max_time:
            self._handle_arrivals(t)
            self._handle_completions(t)

            if self.tx is None:
                ready = [s for s in self.stations
                         if s.pending and s.difs_remaining == 0
                         and s.backoff_remaining == 0]
                if ready:
                    self._start_transmission(t, ready)
                elif not any(s.pending for s in self.stations):
                    nxt = min((s.next_arrival for s in self.stations), default=INF)
                    if nxt == INF:
                        break                       # nothing left to do
                    t = int(nxt)                    # fast-forward over idle gap
                    continue
                else:
                    for s in self.stations:
                        if s.pending:
                            self._advance_slot(s)
            t += 1

        self.total_time = max(t, self.last_activity_end)
        return self.total_time

    # ------------------------------------------------------------------ #
    #  Medium helpers
    # ------------------------------------------------------------------ #
    def medium_busy_at(self, t: int) -> bool:
        return self.tx is not None and t < self.tx.end

    # ------------------------------------------------------------------ #
    #  Arrivals
    # ------------------------------------------------------------------ #
    def _handle_arrivals(self, t: int) -> None:
        for s in self.stations:
            if not s.pending and s.next_arrival <= t:
                s.start_packet(t, self.config.difs)
                s.next_arrival = INF
                if self.medium_busy_at(t):          # arrived to a busy medium
                    s.needs_backoff = True

    # ------------------------------------------------------------------ #
    #  Per-slot contention countdown
    # ------------------------------------------------------------------ #
    def _advance_slot(self, s: Station) -> None:
        if s.difs_remaining > 0:
            s.difs_remaining -= 1
            if s.difs_remaining == 0:               # DIFS just completed
                if s.needs_backoff:
                    if s.backoff_remaining is None:
                        s.backoff_remaining = self.traffic.draw_backoff(s, self.config)
                    # else: keep the frozen residual
                else:
                    s.backoff_remaining = 0         # fresh packet -> transmit at once
        elif s.backoff_remaining is not None and s.backoff_remaining > 0:
            s.backoff_remaining -= 1

    # ------------------------------------------------------------------ #
    #  Transmission lifecycle
    # ------------------------------------------------------------------ #
    def _start_transmission(self, t: int, ready: list[Station]) -> None:
        cfg = self.config
        collision = len(ready) > 1
        data_end = t + cfg.t_data
        if collision:
            ack_end, end = None, data_end
            self.collision_busy += cfg.t_data
        else:
            ack_end = data_end + cfg.t_ack
            end = ack_end
            self.success_busy += cfg.t_data + cfg.t_ack

        self.tx = Transmission(t, list(ready), collision, data_end, ack_end, end)
        self.last_activity_end = max(self.last_activity_end, end)
        self.attempts += len(ready)
        self.events.append(
            Event(t, [s.sid for s in ready], "collision" if collision else "success")
        )

        # every other contending station now senses a busy medium and freezes
        for s in self.stations:
            if s.pending and s not in ready:
                s.freeze(t, cfg.difs)

    def _handle_completions(self, t: int) -> None:
        if self.tx is None:
            return
        if self.tx.collision and t == self.tx.data_end:
            self._resolve_collision(t)
        elif not self.tx.collision and t == self.tx.end:
            self._resolve_success(t)

    def _resolve_collision(self, t: int) -> None:
        tx = self.tx
        self.collisions.append((tx.start, [s.sid for s in tx.stations]))
        self.collision_events += 1
        self.collided_attempts += len(tx.stations)
        self.tx = None
        for s in tx.stations:
            s.attempt += 1
            s.collisions_for_pkt += 1
            s.needs_backoff = True
            s.backoff_remaining = None              # draw the next backoff value
            s.difs_remaining = self.config.difs
            if s.attempt > self.config.retry_limit:
                self._drop_packet(s, t)

    def _resolve_success(self, t: int) -> None:
        tx = self.tx
        s = tx.stations[0]
        self.packets.append(PacketResult(
            sid=s.sid,
            arrival=s.pkt_arrival,
            data_start=tx.start,
            success_time=tx.data_end,
            ack_time=tx.ack_end,
            delay=tx.ack_end - s.pkt_arrival,
            collisions=s.collisions_for_pkt,
        ))
        self.success_count += 1
        self.tx = None
        self._finish_packet(s, t)

    def _drop_packet(self, s: Station, t: int) -> None:
        self.packets.append(PacketResult(
            sid=s.sid, arrival=s.pkt_arrival,
            collisions=s.collisions_for_pkt, dropped=True,
        ))
        self._finish_packet(s, t)

    def _finish_packet(self, s: Station, t: int) -> None:
        s.pending = False
        self.traffic.reschedule(s, t)

    # ------------------------------------------------------------------ #
    #  Derived metrics
    # ------------------------------------------------------------------ #
    def utilization(self) -> dict[str, int]:
        total = self.total_time or self.last_activity_end
        return {
            "total_time": total,
            "success_busy": self.success_busy,
            "collision_busy": self.collision_busy,
            "idle": total - self.success_busy - self.collision_busy,
        }

    @property
    def p_collision(self) -> float:
        return self.collided_attempts / self.attempts if self.attempts else 0.0
