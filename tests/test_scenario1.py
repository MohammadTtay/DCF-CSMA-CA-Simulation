"""Regression test: the engine must reproduce the Question-1 hand analysis exactly.

Runs standalone (``py tests/test_scenario1.py``) or under pytest.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dcf_csma import build_scenario1   # noqa: E402


def _run():
    sim = build_scenario1()
    sim.run()
    return sim


def test_event_timeline():
    sim = _run()
    timeline = [(e.time, tuple(e.stations), e.result) for e in sim.events]
    assert timeline == [
        (2, ("A",), "success"),
        (10, ("B", "C"), "collision"),
        (17, ("B",), "success"),
        (25, ("D",), "success"),
        (33, ("C",), "success"),
    ]


def test_collisions():
    sim = _run()
    assert sim.collisions == [(10, ["B", "C"])]
    assert sim.collision_events == 1


def test_delays():
    sim = _run()
    delay = {p.sid: p.delay for p in sim.packets}
    assert delay == {"A": 7, "B": 21, "C": 35, "D": 18}


def test_ack_times():
    sim = _run()
    ack = {p.sid: p.ack_time for p in sim.packets}
    assert ack == {"A": 7, "B": 22, "C": 38, "D": 30}


def test_residual_backoff():
    sim = _run()
    residuals = {s.sid: s.residuals for s in sim.stations if s.residuals}
    assert residuals == {"C": [(17, 2), (25, 1)], "D": [(17, 1)]}


def test_utilization():
    sim = _run()
    u = sim.utilization()
    assert u == {"total_time": 38, "success_busy": 20,
                 "collision_busy": 4, "idle": 14}


def test_attempts_and_pcollision():
    sim = _run()
    assert sim.attempts == 6
    assert sim.success_count == 4
    assert sim.collided_attempts == 2
    assert abs(sim.p_collision - 2 / 6) < 1e-9


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print(f"PASS  {fn.__name__}")
    print(f"\nAll {len(tests)} tests passed.")
