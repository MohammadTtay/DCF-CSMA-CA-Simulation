"""Protocol and simulation parameters."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    """Timing (in slots) and backoff parameters for the DCF/CSMA-CA model.

    Attributes:
        difs:        Distributed Inter-Frame Space duration.
        t_data:      DATA frame duration.
        t_ack:       ACK frame duration.
        cw_min:      Minimum contention window (random mode).
        cw_max:      Maximum contention window for binary exponential backoff.
        retry_limit: Collisions allowed before a packet is dropped.
    """

    difs: int = 2
    t_data: int = 4
    t_ack: int = 1
    cw_min: int = 4
    cw_max: int = 1024
    retry_limit: int = 7
