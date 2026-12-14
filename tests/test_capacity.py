"""
test_capacity.py
----------------
Verification and validation tests for the multi-server extension.

Run from the project root with:
    python -m pytest tests/test_capacity.py -v

Covered
-------
C1 : Capacity limit is respected (no more than c concurrent requests).
C2 : Adding servers reduces waiting time under overload.
C3 : Utilization is computed against total capacity (c * duration).
T3 : M/M/2 theoretical validation (Erlang-C formulas).
"""

import math
import os
import random
import sys

import pytest
import simpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from simulation.metrics import Metrics
from simulation.request_generator import generate_requests

THEORY_TOLERANCE = 0.15


def _run(avg_arrival_interval, avg_service_time, sim_duration, seed,
         num_servers=1):
    random.seed(seed)
    env = simpy.Environment()
    metrics = Metrics(sim_duration=sim_duration, num_servers=num_servers)
    server = simpy.Resource(env, capacity=num_servers)
    env.process(generate_requests(env, server, avg_arrival_interval,
                                  avg_service_time, metrics, verbose=False))
    env.run(until=sim_duration)
    return metrics


class TestC1CapacityLimit:
    def test_no_more_than_c_concurrent_requests(self):
        metrics = _run(4, 20, 1000, seed=11, num_servers=3)

        events = []
        for r in metrics.request_records:
            events.append((r["service_start_time"], 1))
            events.append((r["completion_time"], -1))
        events.sort(key=lambda e: (e[0], e[1]))  # exits before entries at ties

        concurrent = 0
        max_concurrent = 0
        for _, delta in events:
            concurrent += delta
            max_concurrent = max(max_concurrent, concurrent)

        assert max_concurrent <= 3, (
            f"Detected {max_concurrent} concurrent requests with capacity 3."
        )

    def test_all_records_are_consistent(self):
        metrics = _run(5, 8, 900, seed=12, num_servers=2)
        for r in metrics.request_records:
            assert r["arrival_time"] <= r["service_start_time"] + 1e-9
            assert r["service_start_time"] <= r["completion_time"] + 1e-9
            assert abs(
                r["waiting_time"] + r["service_time"] - r["response_time"]
            ) < 0.001


class TestC2CapacityImprovesPerformance:
    def test_two_servers_reduce_waiting_time(self):
        m1 = _run(60 / 7, 10, 3000, seed=21, num_servers=1)
        m2 = _run(60 / 7, 10, 3000, seed=21, num_servers=2)

        w1 = m1.get_results()["avg_waiting_time"]
        w2 = m2.get_results()["avg_waiting_time"]
        assert w2 < w1, (
            f"Two servers should reduce waiting time, but Wq(1)={w1:.2f}s "
            f"and Wq(2)={w2:.2f}s."
        )

    def test_three_servers_reduce_waiting_time_further(self):
        m2 = _run(60 / 7, 10, 3000, seed=21, num_servers=2)
        m3 = _run(60 / 7, 10, 3000, seed=21, num_servers=3)

        w2 = m2.get_results()["avg_waiting_time"]
        w3 = m3.get_results()["avg_waiting_time"]
        assert w3 < w2, (
            f"Three servers should reduce waiting time further, but "
            f"Wq(2)={w2:.2f}s and Wq(3)={w3:.2f}s."
        )


class TestC3Utilization:
    def test_utilization_uses_total_capacity(self):
        metrics = Metrics(sim_duration=100, num_servers=2)
        for i in range(2):
            metrics.record_arrival(now=0, queue_length=0)
            metrics.record_service_start(now=0, queue_length=0)
            metrics.record_completion(now=20)
            metrics.record_request_detail(
                request_id=i + 1,
                arrival_time=0,
                service_start_time=0,
                completion_time=20,
            )
        # Two requests * 20 s busy = 40 s; total capacity = 100 s * 2.
        assert abs(metrics.get_results()["server_utilization"] - 20.0) < 1e-9


class TestT3MM2Theory:
    """
    M/M/2 validation for lambda = 7/60, mu = 0.1 (rho = 0.583).

    Erlang-C results:
        Wq = 5.157 s, W = 15.157 s, U = 58.33 %, Lq = 0.602
    """

    @classmethod
    def setup_class(cls):
        cls.lam = 7 / 60
        cls.mu = 1 / 10
        cls.c = 2
        cls.rho = cls.lam / (cls.c * cls.mu)

        a = cls.lam / cls.mu
        p0 = 1.0 / (
            sum(a ** n / math.factorial(n) for n in range(cls.c))
            + (a ** cls.c / math.factorial(cls.c)) / (1 - cls.rho)
        )
        cls.theory_lq = (
            p0 * a ** cls.c * cls.rho
            / (math.factorial(cls.c) * (1 - cls.rho) ** 2)
        )
        cls.theory_wq = cls.theory_lq / cls.lam
        cls.theory_w = cls.theory_wq + 1 / cls.mu
        cls.theory_u = cls.rho * 100

        cls.metrics = _run(60 / 7, 10, 50_000, seed=99, num_servers=2)
        cls.results = cls.metrics.get_results()

    def _within_tolerance(self, simulated, theoretical, label):
        rel_error = abs(simulated - theoretical) / theoretical
        assert rel_error <= THEORY_TOLERANCE, (
            f"[M/M/2] {label}: simulated={simulated:.4f}, "
            f"theoretical={theoretical:.4f}, "
            f"relative error={rel_error * 100:.1f}% > "
            f"{THEORY_TOLERANCE * 100:.0f}%"
        )

    def test_avg_waiting_time_vs_theory(self):
        self._within_tolerance(
            self.results["avg_waiting_time"], self.theory_wq,
            "avg_waiting_time",
        )

    def test_avg_response_time_vs_theory(self):
        self._within_tolerance(
            self.results["avg_response_time"], self.theory_w,
            "avg_response_time",
        )

    def test_server_utilization_vs_theory(self):
        self._within_tolerance(
            self.results["server_utilization"], self.theory_u,
            "server_utilization",
        )
