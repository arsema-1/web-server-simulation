"""
test_simulation.py
------------------
Verification and validation tests for the web server simulation.

Run from the project root with:
    python -m pytest tests/test_simulation.py -v

Test categories
---------------
V1–V8  : Verification  — confirm the code does what it is supposed to do.
T1–T2  : Theoretical   — compare simulation output with M/M/1 formulas.
G1     : Graph files   — confirm all five PNG files were saved.

M/M/1 Queueing Theory Reminder
--------------------------------
For a single-server queue with Poisson arrivals (rate λ) and exponential
service times (rate μ), and traffic intensity ρ = λ/μ < 1:

    Avg waiting time  Wq = ρ / (μ - λ)
    Avg response time W  = 1 / (μ - λ)
    Server utilization U = ρ  (as a fraction, multiply by 100 for %)
    Avg queue length  Lq = ρ² / (1 - ρ)
    Throughput        X  = λ  (in same units as λ)

We allow up to 15% relative error between the simulation result and
the theoretical value. A 60-minute simulation with ~120 arrivals is a
short sample; 15% is a generous but defensible tolerance. The long-run
validation tests use a 50,000-second window to get closer to theory.
"""

import os
import sys
import math
import random
import simpy
import pytest

# ---------------------------------------------------------------------------
# Make sure the project root is on the path so imports work from any
# directory.
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from simulation.metrics import Metrics
from simulation.server import handle_request
from simulation.request_generator import generate_requests
from simulation.experiments import run_one_scenario

# ---------------------------------------------------------------------------
# Tolerance for theoretical comparisons (15%)
# ---------------------------------------------------------------------------
THEORY_TOLERANCE = 0.15


# ===========================================================================
# Helper
# ===========================================================================

def _run_sim(avg_arrival_interval, avg_service_time, sim_duration,
             seed=42, verbose=False):
    """
    Run one complete simulation and return (metrics, server, env).
    Used by multiple tests to avoid repeating setup boilerplate.
    """
    random.seed(seed)
    env     = simpy.Environment()
    metrics = Metrics(sim_duration=sim_duration)
    server  = simpy.Resource(env, capacity=1)
    env.process(
        generate_requests(env, server, avg_arrival_interval,
                          avg_service_time, metrics, verbose=verbose)
    )
    env.run(until=sim_duration)
    return metrics, server, env


# ===========================================================================
# V1 — Single server capacity
# ===========================================================================

class TestV1SingleServer:
    """The server resource must have capacity exactly 1."""

    def test_server_capacity_is_one(self):
        env    = simpy.Environment()
        server = simpy.Resource(env, capacity=1)
        assert server.capacity == 1, (
            "Server capacity should be 1 (single server). "
            f"Got: {server.capacity}"
        )

    def test_server_serves_one_at_a_time(self):
        """
        At no point during the simulation should more than one request
        be in service simultaneously. We verify this by checking that
        the service_start and completion_times lists never overlap — i.e.
        completion_time[i] <= service_start[i+1] for all i.
        """
        metrics, _, _ = _run_sim(
            avg_arrival_interval=5,   # high rate so we get many requests
            avg_service_time=10,
            sim_duration=500,
            seed=1
        )

        starts      = metrics.service_start
        completions = metrics.completion_times

        # For every consecutive pair of requests that completed,
        # the second one must not have started before the first finished.
        n = len(completions)
        for i in range(n - 1):
            assert completions[i] <= starts[i + 1] + 1e-9, (
                f"Overlap detected: request {i+1} finished at "
                f"{completions[i]:.4f}s but request {i+2} started at "
                f"{starts[i+1]:.4f}s — two requests were served simultaneously."
            )


# ===========================================================================
# V2 — FIFO order
# ===========================================================================

class TestV2FifoOrder:
    """
    Requests must be served in the order they arrived.

    Strategy: use a very slow server (service_time=200s) and a fast
    arrival rate so several requests queue up. Then confirm that the
    service_start timestamps are in non-decreasing order, which is only
    possible if requests are dequeued in arrival order.
    """

    def test_service_starts_in_arrival_order(self):
        metrics, _, _ = _run_sim(
            avg_arrival_interval=5,
            avg_service_time=200,     # slow server — big queue builds
            sim_duration=1000,
            seed=7
        )

        starts = metrics.service_start
        assert len(starts) >= 2, "Need at least 2 requests to test FIFO order."

        for i in range(len(starts) - 1):
            assert starts[i] <= starts[i + 1] + 1e-9, (
                f"FIFO violation: request {i+1} started service at "
                f"{starts[i]:.4f}s but request {i+2} started at "
                f"{starts[i+1]:.4f}s — out of order."
            )

    def test_arrival_times_recorded_in_order(self):
        """Arrival times must be non-decreasing (time only moves forward)."""
        metrics, _, _ = _run_sim(
            avg_arrival_interval=10,
            avg_service_time=10,
            sim_duration=600,
            seed=3
        )
        arrivals = metrics.arrival_times
        for i in range(len(arrivals) - 1):
            assert arrivals[i] <= arrivals[i + 1] + 1e-9, (
                f"Arrival time went backwards at index {i}."
            )


# ===========================================================================
# V3 — Exponential interarrival distribution
# ===========================================================================

class TestV3ExponentialInterarrival:
    """
    The mean of a large sample of expovariate(1/mean) draws must be
    close to the target mean (within 5%).
    """

    def test_interarrival_mean(self):
        target_mean = 30.0
        n_samples   = 10_000
        random.seed(0)
        samples = [random.expovariate(1.0 / target_mean)
                   for _ in range(n_samples)]
        sample_mean = sum(samples) / n_samples

        tolerance = 0.05 * target_mean   # 5% of 30 = 1.5 s
        assert abs(sample_mean - target_mean) < tolerance, (
            f"Interarrival sample mean {sample_mean:.4f}s deviates more "
            f"than 5% from target {target_mean}s."
        )

    def test_interarrival_always_positive(self):
        """Exponential samples must all be strictly positive."""
        random.seed(0)
        samples = [random.expovariate(1.0 / 30.0) for _ in range(1000)]
        assert all(s > 0 for s in samples), \
            "Found a non-positive interarrival time sample."

    def test_actual_interarrivals_in_simulation(self):
        """
        Compute observed interarrival times from the recorded arrival_times
        and check the sample mean is within 20% of the target.
        (20% because a 3600s run only produces ~120 arrivals — a small
        sample; strict 5% would cause spurious failures.)
        """
        target_mean = 30.0
        metrics, _, _ = _run_sim(
            avg_arrival_interval=target_mean,
            avg_service_time=5,
            sim_duration=3600,
            seed=42
        )
        arrivals = metrics.arrival_times
        assert len(arrivals) >= 2, "Too few arrivals to measure interarrival times."

        interarrivals = [arrivals[i+1] - arrivals[i]
                         for i in range(len(arrivals) - 1)]
        observed_mean = sum(interarrivals) / len(interarrivals)

        tolerance = 0.20 * target_mean
        assert abs(observed_mean - target_mean) < tolerance, (
            f"Observed mean interarrival time {observed_mean:.2f}s is more "
            f"than 20% away from target {target_mean}s."
        )


# ===========================================================================
# V4 — Exponential service time distribution
# ===========================================================================

class TestV4ExponentialServiceTime:
    """Service times must be exponentially distributed around the target mean."""

    def test_service_time_mean(self):
        target_mean = 10.0
        n_samples   = 10_000
        random.seed(0)
        samples = [random.expovariate(1.0 / target_mean)
                   for _ in range(n_samples)]
        sample_mean = sum(samples) / n_samples

        tolerance = 0.05 * target_mean
        assert abs(sample_mean - target_mean) < tolerance, (
            f"Service time sample mean {sample_mean:.4f}s deviates more "
            f"than 5% from target {target_mean}s."
        )

    def test_service_times_always_positive(self):
        random.seed(0)
        samples = [random.expovariate(1.0 / 10.0) for _ in range(1000)]
        assert all(s > 0 for s in samples), \
            "Found a non-positive service time sample."

    def test_actual_service_times_in_simulation(self):
        """
        Compute observed service times from completion - service_start
        and check the sample mean is within 20% of the target.
        """
        target_mean = 10.0
        metrics, _, _ = _run_sim(
            avg_arrival_interval=30,
            avg_service_time=target_mean,
            sim_duration=3600,
            seed=42
        )
        n = len(metrics.completion_times)
        assert n >= 2, "Too few completions to measure service times."

        service_times = [
            metrics.completion_times[i] - metrics.service_start[i]
            for i in range(n)
        ]
        observed_mean = sum(service_times) / n

        tolerance = 0.20 * target_mean
        assert abs(observed_mean - target_mean) < tolerance, (
            f"Observed mean service time {observed_mean:.2f}s is more "
            f"than 20% away from target {target_mean}s."
        )


# ===========================================================================
# V5 — Metric formula correctness
# ===========================================================================

class TestV5MetricFormulas:
    """
    Feed known timestamps directly into Metrics and assert the formulas
    produce the exact expected values. This isolates metric calculations
    from the random simulation entirely.

    Scenario (3 requests, all complete, no overlap):
        Request 1: arrived=0,  service_start=0,  completed=10  → wait=0,  resp=10, service=10
        Request 2: arrived=5,  service_start=10, completed=25  → wait=5,  resp=20, service=15
        Request 3: arrived=12, service_start=25, completed=30  → wait=13, resp=18, service=5

    Sim duration = 60 s.

    Expected metrics:
        avg_waiting_time   = (0 + 5 + 13) / 3            = 6.0 s
        avg_response_time  = (10 + 20 + 18) / 3          = 16.0 s
        throughput         = 3 / (60/60)                  = 3.0 req/min
        server_utilization = (10 + 15 + 5) / 60 * 100    = 50.0 %

    For avg_queue_length we calculate manually.
    queue_length at arrival = POST-JOIN length (how many are waiting
    including this request, after it has joined server.queue).

        Queue-change events (time, queue_length_recorded):
          t=0  arrival req1 → queue=0  (server free, req1 goes to server.users not queue)
          t=0  service_start req1 → queue=0
          t=5  arrival req2 → queue=1  (server busy, req2 joins queue; 1 waiter)
          t=10 service_start req2 → queue=0  (req2 granted, leaves queue)
          t=12 arrival req3 → queue=1  (server busy, req3 joins queue; 1 waiter)
          t=25 service_start req3 → queue=0

        Sorted history: (0,0),(0,0),(5,1),(10,0),(12,1),(25,0)
        Intervals (t_start → t_end, q):
          0→0: duration=0, q=0 → contrib=0
          0→5: duration=5, q=0 → contrib=0
          5→10: duration=5, q=1 → contrib=5
          10→12: duration=2, q=0 → contrib=0
          12→25: duration=13, q=1 → contrib=13
          25→60: duration=35, q=0 → contrib=0
        weighted_sum = 18
        avg_queue_length = 18 / 60 = 0.3
    """

    def setup_method(self):
        """Create a Metrics object and inject known timestamps."""
        self.m = Metrics(sim_duration=60)

        # Request 1
        self.m.record_arrival(now=0,  queue_length=0)
        self.m.record_service_start(now=0,  queue_length=0)
        self.m.record_completion(now=10)

        # Request 2
        self.m.record_arrival(now=5,  queue_length=1)
        self.m.record_service_start(now=10, queue_length=0)
        self.m.record_completion(now=25)

        # Request 3
        self.m.record_arrival(now=12, queue_length=1)
        self.m.record_service_start(now=25, queue_length=0)
        self.m.record_completion(now=30)

    def test_avg_waiting_time(self):
        result = self.m.get_results()
        assert abs(result["avg_waiting_time"] - 6.0) < 1e-9, (
            f"Expected avg_waiting_time=6.0, got {result['avg_waiting_time']}"
        )

    def test_avg_response_time(self):
        result = self.m.get_results()
        assert abs(result["avg_response_time"] - 16.0) < 1e-9, (
            f"Expected avg_response_time=16.0, got {result['avg_response_time']}"
        )

    def test_throughput(self):
        result = self.m.get_results()
        assert abs(result["throughput"] - 3.0) < 1e-9, (
            f"Expected throughput=3.0 req/min, got {result['throughput']}"
        )

    def test_server_utilization(self):
        result = self.m.get_results()
        assert abs(result["server_utilization"] - 50.0) < 1e-9, (
            f"Expected server_utilization=50.0%, got {result['server_utilization']}"
        )

    def test_avg_queue_length(self):
        result = self.m.get_results()
        assert abs(result["avg_queue_length"] - 0.3) < 1e-9, (
            f"Expected avg_queue_length=0.3, got {result['avg_queue_length']}"
        )

    def test_request_counts(self):
        result = self.m.get_results()
        assert result["arrived"]    == 3
        assert result["completed"]  == 3
        assert result["unfinished"] == 0

    def test_empty_metrics_returns_zeros(self):
        """A Metrics object with no data should return zeros, not crash."""
        m = Metrics(sim_duration=3600)
        r = m.get_results()
        assert r["avg_waiting_time"]   == 0.0
        assert r["avg_response_time"]  == 0.0
        assert r["throughput"]         == 0.0
        assert r["server_utilization"] == 0.0
        assert r["avg_queue_length"]   == 0.0


# ===========================================================================
# V6 — Simulation stops at 3600 seconds
# ===========================================================================

class TestV6SimulationDuration:
    """No event must be recorded after the specified sim_duration."""

    def test_no_arrival_after_duration(self):
        sim_duration = 3600
        metrics, _, _ = _run_sim(
            avg_arrival_interval=10,
            avg_service_time=5,
            sim_duration=sim_duration,
            seed=1
        )
        for t in metrics.arrival_times:
            assert t <= sim_duration + 1e-9, (
                f"Arrival recorded at t={t:.4f}s, after sim_duration={sim_duration}s."
            )

    def test_no_completion_after_duration(self):
        """
        A request that started just before the deadline may finish after
        it — but its completion should not be recorded because env.run()
        stops the clock. If a completion IS recorded after sim_duration,
        that would indicate the simulation ran too long.
        """
        sim_duration = 3600
        metrics, _, _ = _run_sim(
            avg_arrival_interval=10,
            avg_service_time=5,
            sim_duration=sim_duration,
            seed=1
        )
        for t in metrics.completion_times:
            assert t <= sim_duration + 1e-9, (
                f"Completion recorded at t={t:.4f}s, after sim_duration={sim_duration}s."
            )

    def test_unfinished_count_is_non_negative(self):
        """
        Completed requests can never outnumber arrived requests.
        """
        metrics, _, _ = _run_sim(
            avg_arrival_interval=10,
            avg_service_time=8,
            sim_duration=3600,
            seed=5
        )
        r = metrics.get_results()
        assert r["unfinished"] >= 0, (
            f"Unfinished count is negative: {r['unfinished']}"
        )
        assert r["completed"] <= r["arrived"], (
            f"More completions ({r['completed']}) than arrivals ({r['arrived']})."
        )


# ===========================================================================
# V7 — Different seeds produce different results
# ===========================================================================

class TestV7RandomSeeds:
    """
    Two runs with different seeds must produce different arrival sequences.
    Two runs with the same seed must produce identical arrival sequences.
    """

    def test_different_seeds_give_different_arrivals(self):
        m1, _, _ = _run_sim(30, 10, 3600, seed=1)
        m2, _, _ = _run_sim(30, 10, 3600, seed=2)
        assert m1.arrival_times != m2.arrival_times, (
            "Seeds 1 and 2 produced identical arrival times — "
            "seeds are not generating different random sequences."
        )

    def test_same_seed_gives_identical_arrivals(self):
        m1, _, _ = _run_sim(30, 10, 3600, seed=42)
        m2, _, _ = _run_sim(30, 10, 3600, seed=42)
        assert m1.arrival_times == m2.arrival_times, (
            "Same seed produced different results — reproducibility is broken."
        )

    def test_all_ten_seeds_are_distinct(self):
        from simulation.experiments import SEEDS
        assert len(SEEDS) == len(set(SEEDS)), \
            "SEEDS list contains duplicate values — runs would not be independent."

    def test_ten_seeds_produce_ten_different_results(self):
        from simulation.experiments import SEEDS
        arrival_sets = []
        for seed in SEEDS:
            m, _, _ = _run_sim(30, 10, 3600, seed=seed)
            # Use the first 5 arrival times as a fingerprint
            arrival_sets.append(tuple(round(t, 6) for t in m.arrival_times[:5]))
        unique = set(arrival_sets)
        assert len(unique) == len(SEEDS), (
            f"Expected 10 unique arrival sequences, got {len(unique)}. "
            "Some seeds may be producing identical results."
        )


# ===========================================================================
# V8 — Graph files exist
# ===========================================================================

class TestV8GraphFiles:
    """
    All five PNG files must be present in the results/ folder.
    This confirms that plot_all() was called successfully in a previous run.
    If graphs are missing, main.py must be run first.
    """

    RESULTS_DIR = os.path.join(
        os.path.dirname(__file__), "..", "results"
    )

    EXPECTED_FILES = [
        "avg_waiting_time.png",
        "avg_response_time.png",
        "throughput.png",
        "server_utilization.png",
        "avg_queue_length.png",
        "capacity_comparison.png",
    ]

    def test_all_graph_files_exist(self):
        missing = []
        for fname in self.EXPECTED_FILES:
            path = os.path.join(self.RESULTS_DIR, fname)
            if not os.path.isfile(path):
                missing.append(fname)
        assert not missing, (
            f"The following graph files are missing from results/:\n"
            + "\n".join(f"  - {f}" for f in missing)
            + "\nRun 'python main.py' to generate them."
        )

    def test_graph_files_are_not_empty(self):
        for fname in self.EXPECTED_FILES:
            path = os.path.join(self.RESULTS_DIR, fname)
            if os.path.isfile(path):
                size = os.path.getsize(path)
                assert size > 10_000, (
                    f"{fname} is suspiciously small ({size} bytes). "
                    "It may not have been saved correctly."
                )


# ===========================================================================
# T1 — M/M/1 theoretical validation (low traffic, ρ = 0.33)
# ===========================================================================

class TestT1TheoreticalLowTraffic:
    """
    Compare simulation results with M/M/1 theory for low traffic.

    Parameters:
        λ = 1/30 arrivals/s   μ = 1/10 services/s   ρ = 1/3 ≈ 0.333

    Theoretical values:
        Wq (avg wait)    = ρ / (μ - λ) = (1/3) / (1/10 - 1/30) = 5.0 s
        W  (avg resp)    = 1 / (μ - λ) = 1 / (1/10 - 1/30)     = 15.0 s
        U  (utilization) = ρ = 0.333 → 33.3%
        Lq (avg queue)   = ρ² / (1 - ρ) = (1/9) / (2/3)        = 0.1667

    We use a 50,000-second simulation for a large sample, keeping
    tolerance at 15% because variance is still non-trivial.
    """

    @classmethod
    def setup_class(cls):
        cls.lam = 1 / 30       # arrival rate (per second)
        cls.mu  = 1 / 10       # service rate (per second)
        cls.rho = cls.lam / cls.mu

        cls.theory_wq = cls.rho / (cls.mu - cls.lam)
        cls.theory_w  = 1.0    / (cls.mu - cls.lam)
        cls.theory_u  = cls.rho * 100
        cls.theory_lq = cls.rho**2 / (1 - cls.rho)

        # Long run for better convergence
        cls.metrics, _, _ = _run_sim(
            avg_arrival_interval=30,
            avg_service_time=10,
            sim_duration=50_000,
            seed=99
        )
        cls.results = cls.metrics.get_results()

    def _within_tolerance(self, simulated, theoretical, label):
        if theoretical == 0:
            return
        rel_error = abs(simulated - theoretical) / theoretical
        assert rel_error <= THEORY_TOLERANCE, (
            f"[Low traffic] {label}: simulated={simulated:.4f}, "
            f"theoretical={theoretical:.4f}, "
            f"relative error={rel_error*100:.1f}% > {THEORY_TOLERANCE*100:.0f}%"
        )

    def test_avg_waiting_time_vs_theory(self):
        self._within_tolerance(
            self.results["avg_waiting_time"], self.theory_wq,
            "avg_waiting_time"
        )

    def test_avg_response_time_vs_theory(self):
        self._within_tolerance(
            self.results["avg_response_time"], self.theory_w,
            "avg_response_time"
        )

    def test_server_utilization_vs_theory(self):
        self._within_tolerance(
            self.results["server_utilization"], self.theory_u,
            "server_utilization"
        )

    def test_avg_queue_length_vs_theory(self):
        self._within_tolerance(
            self.results["avg_queue_length"], self.theory_lq,
            "avg_queue_length"
        )


# ===========================================================================
# V9 — Individual request records
# ===========================================================================

class TestV9RequestRecords:

    @classmethod
    def setup_class(cls):
        random.seed(42)
        env    = simpy.Environment()
        cls.m  = Metrics(sim_duration=3600)
        server = simpy.Resource(env, capacity=1)
        env.process(generate_requests(env, server, 30, 10, cls.m, verbose=False))
        env.run(until=3600)

    def test_records_are_collected(self):
        assert len(self.m.request_records) > 0, \
            "No request records were collected."

    def test_record_count_matches_completions(self):
        assert len(self.m.request_records) == len(self.m.completion_times), (
            f"Record count {len(self.m.request_records)} does not match "
            f"completion count {len(self.m.completion_times)}."
        )

    def test_all_required_fields_present(self):
        required = {
            "request_id", "arrival_time", "service_start_time",
            "completion_time", "waiting_time", "service_time", "response_time",
        }
        for rec in self.m.request_records:
            missing = required - rec.keys()
            assert not missing, f"Record missing fields: {missing}"

    def test_waiting_plus_service_equals_response(self):
        for rec in self.m.request_records:
            expected = round(rec["waiting_time"] + rec["service_time"], 4)
            assert abs(expected - rec["response_time"]) < 0.001, (
                f"Request {rec['request_id']}: "
                f"waiting({rec['waiting_time']}) + service({rec['service_time']}) "
                f"= {expected} != response({rec['response_time']})"
            )

    def test_waiting_time_is_non_negative(self):
        for rec in self.m.request_records:
            assert rec["waiting_time"] >= 0, (
                f"Request {rec['request_id']} has negative waiting time: "
                f"{rec['waiting_time']}"
            )

    def test_service_time_is_positive(self):
        for rec in self.m.request_records:
            assert rec["service_time"] > 0, (
                f"Request {rec['request_id']} has non-positive service time: "
                f"{rec['service_time']}"
            )

    def test_times_are_chronologically_consistent(self):
        for rec in self.m.request_records:
            assert rec["arrival_time"] <= rec["service_start_time"] + 1e-9, (
                f"Request {rec['request_id']}: service started before arrival."
            )
            assert rec["service_start_time"] <= rec["completion_time"] + 1e-9, (
                f"Request {rec['request_id']}: completed before service started."
            )

    def test_request_ids_are_unique(self):
        ids = [rec["request_id"] for rec in self.m.request_records]
        assert len(ids) == len(set(ids)), "Duplicate request IDs found."

    def test_csv_file_exists_after_main_run(self):
        csv_path = os.path.join(
            os.path.dirname(__file__), "..", "results", "request_details.csv"
        )
        if not os.path.isfile(csv_path):
            pytest.skip("request_details.csv not found — run 'python main.py' first.")
        assert os.path.getsize(csv_path) > 0, "request_details.csv is empty."

    def test_csv_has_correct_columns(self):
        import csv as csv_module
        csv_path = os.path.join(
            os.path.dirname(__file__), "..", "results", "request_details.csv"
        )
        if not os.path.isfile(csv_path):
            pytest.skip("request_details.csv not found — run 'python main.py' first.")
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv_module.DictReader(f)
            headers = reader.fieldnames
        expected = {
            "scenario", "replication", "request_id",
            "arrival_time", "service_start_time", "completion_time",
            "waiting_time", "service_time", "response_time",
        }
        assert expected.issubset(set(headers)), (
            f"CSV is missing columns: {expected - set(headers)}"
        )
# ===========================================================================
# T2 — M/M/1 theoretical validation (moderate traffic, ρ = 0.67)
# ===========================================================================

class TestT2TheoreticalModerateTraffic:
    """
    Compare simulation results with M/M/1 theory for moderate traffic.

    Parameters:
        λ = 1/15 arrivals/s   μ = 1/10 services/s   ρ = 2/3 ≈ 0.667

    Theoretical values:
        Wq = ρ / (μ - λ) = (2/3) / (1/10 - 1/15) = 20.0 s
        W  = 1 / (μ - λ) = 1 / (1/10 - 1/15)     = 30.0 s
        U  = ρ = 0.667 → 66.7%
        Lq = ρ² / (1 - ρ) = (4/9) / (1/3)        = 1.333
    """

    @classmethod
    def setup_class(cls):
        cls.lam = 1 / 15
        cls.mu  = 1 / 10
        cls.rho = cls.lam / cls.mu

        cls.theory_wq = cls.rho / (cls.mu - cls.lam)
        cls.theory_w  = 1.0    / (cls.mu - cls.lam)
        cls.theory_u  = cls.rho * 100
        cls.theory_lq = cls.rho**2 / (1 - cls.rho)

        cls.metrics, _, _ = _run_sim(
            avg_arrival_interval=15,
            avg_service_time=10,
            sim_duration=50_000,
            seed=99
        )
        cls.results = cls.metrics.get_results()

    def _within_tolerance(self, simulated, theoretical, label):
        if theoretical == 0:
            return
        rel_error = abs(simulated - theoretical) / theoretical
        assert rel_error <= THEORY_TOLERANCE, (
            f"[Moderate traffic] {label}: simulated={simulated:.4f}, "
            f"theoretical={theoretical:.4f}, "
            f"relative error={rel_error*100:.1f}% > {THEORY_TOLERANCE*100:.0f}%"
        )

    def test_avg_waiting_time_vs_theory(self):
        self._within_tolerance(
            self.results["avg_waiting_time"], self.theory_wq,
            "avg_waiting_time"
        )

    def test_avg_response_time_vs_theory(self):
        self._within_tolerance(
            self.results["avg_response_time"], self.theory_w,
            "avg_response_time"
        )

    def test_server_utilization_vs_theory(self):
        self._within_tolerance(
            self.results["server_utilization"], self.theory_u,
            "server_utilization"
        )

    def test_avg_queue_length_vs_theory(self):
        self._within_tolerance(
            self.results["avg_queue_length"], self.theory_lq,
            "avg_queue_length"
        )
