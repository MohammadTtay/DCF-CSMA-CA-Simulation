"""Slot-stepped IEEE 802.11 DCF / CSMA-CA simulator.

Public API::

    from dcf_csma import Simulator, Config, Station
    from dcf_csma import build_scenario1, load_deterministic
    from dcf_csma import run_experiment, run_experiment_grid
"""

from __future__ import annotations

from .config import Config
from .experiments import (ExperimentResult, run_experiment,
                          run_experiment_grid)
from .reporting import print_part1_report
from .scenarios import build_scenario1, load_deterministic
from .simulator import Simulator
from .station import PacketResult, Station
from .traffic import DeterministicTraffic, RandomTraffic, TrafficModel

__all__ = [
    "Config",
    "Station",
    "PacketResult",
    "Simulator",
    "TrafficModel",
    "DeterministicTraffic",
    "RandomTraffic",
    "build_scenario1",
    "load_deterministic",
    "print_part1_report",
    "run_experiment",
    "run_experiment_grid",
    "ExperimentResult",
]
