"""Builders for deterministic scenarios (the Question-1 case and input files)."""

from __future__ import annotations

from .config import Config
from .simulator import Simulator
from .station import Station
from .traffic import DeterministicTraffic

# The exact "Question 1" scenario: (id, arrival, backoff list).
SCENARIO1_STATIONS = [
    ("A", 0, [2, 3, 3]),
    ("B", 1, [1, 1, 4]),
    ("C", 3, [1, 3]),
    ("D", 12, [2, 4]),
]
SCENARIO1_CONFIG = Config(difs=2, t_data=4, t_ack=1)


def build_scenario1() -> Simulator:
    """Return a simulator primed with the Question-1 scenario."""
    stations = [Station(sid=sid, arrival_time=arr, backoffs=bo)
                for sid, arr, bo in SCENARIO1_STATIONS]
    return Simulator(SCENARIO1_CONFIG, stations, DeterministicTraffic())


def load_deterministic(path: str) -> Simulator:
    """Build a simulator from a deterministic input file.

    File format (``#`` starts a comment)::

        DIFS   2
        T_DATA 4
        T_ACK  1
        # id  arrival  backoff1 backoff2 ...
        A   0   2 3 3
    """
    cfg = {"DIFS": 2, "T_DATA": 4, "T_ACK": 1}
    rows: list[tuple[str, int, list[int]]] = []

    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            key = parts[0].upper()
            if key in cfg and len(parts) == 2:
                cfg[key] = int(parts[1])
            else:
                rows.append((parts[0], int(parts[1]), [int(x) for x in parts[2:]]))

    config = Config(difs=cfg["DIFS"], t_data=cfg["T_DATA"], t_ack=cfg["T_ACK"])
    stations = [Station(sid=sid, arrival_time=arr, backoffs=bo)
                for sid, arr, bo in rows]
    return Simulator(config, stations, DeterministicTraffic())
