"""Station state and per-packet result records."""

from __future__ import annotations

from dataclasses import dataclass, field

INF = float("inf")


@dataclass
class Station:
    """A contending station.

    A station owns at most one packet at a time. The contention fields below
    describe the packet it is currently trying to send.
    """

    sid: str
    arrival_time: float = 0.0           # deterministic single-packet arrival
    backoffs: list[int] = field(default_factory=list)   # deterministic backoff source

    # --- scheduling: time of this station's next packet (INF = none pending) ---
    next_arrival: float = INF

    # --- contention state for the current packet ---
    pending: bool = False
    difs_remaining: int = 0
    backoff_remaining: int | None = None   # None: not drawn yet | 0: ready to transmit
    needs_backoff: bool = False            # True once the station has had to defer
    attempt: int = 0                       # collisions suffered by the current packet
    backoff_index: int = 0                 # next index into `backoffs` (deterministic)

    # --- per-packet bookkeeping ---
    pkt_arrival: float = 0.0
    collisions_for_pkt: int = 0
    residuals: list[tuple[float, int]] = field(default_factory=list)  # (time, residual)

    def start_packet(self, t: float, difs: int) -> None:
        """Begin contending for a freshly arrived packet at time ``t``."""
        self.pending = True
        self.difs_remaining = difs
        self.backoff_remaining = None
        self.needs_backoff = False
        self.attempt = 0
        self.backoff_index = 0
        self.pkt_arrival = t
        self.collisions_for_pkt = 0
        self.residuals = []

    def freeze(self, t: float, difs: int) -> None:
        """Medium just went busy: restart DIFS and freeze any residual backoff."""
        if self.backoff_remaining is not None and self.difs_remaining == 0:
            self.residuals.append((t, self.backoff_remaining))
        self.needs_backoff = True
        self.difs_remaining = difs           # DIFS must be re-done after the busy period
        # backoff_remaining is kept as-is (the residual / "bo_r")


@dataclass
class PacketResult:
    """Outcome of a single packet, used for delay/retransmission statistics."""

    sid: str
    arrival: float
    data_start: float | None = None   # start of the successful DATA frame
    success_time: float | None = None # end of DATA (data delivered)
    ack_time: float | None = None     # end of ACK (ACK received)
    delay: float | None = None        # ack_time - arrival
    collisions: int = 0               # retransmissions before success
    dropped: bool = False
