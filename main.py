"""
main.py
-------
Entry point for the web server simulation.

Run this file to execute the full multi-scenario experiment:
    python main.py

What it does
------------
Runs three traffic scenarios (low / moderate / high), each repeated
10 times with different random seeds. Prints per-run results for
every scenario and a final comparison table of averaged metrics.

To run a single verbose simulation instead (useful for debugging or
inspecting individual request events), set RUN_EXPERIMENTS = False.
"""

import simpy
import random

from simulation.request_generator import generate_requests
from simulation.metrics import Metrics
from simulation.experiments import run_all_scenarios
from simulation.grapher import plot_all

# ---------------------------------------------------------------------------
# Mode switch
# ---------------------------------------------------------------------------
# True  → run all three scenarios × 10 seeds each (the main experiment)
# False → run one single verbose simulation (shows every request event)
RUN_EXPERIMENTS = True

# ---------------------------------------------------------------------------
# Single-run parameters (used only when RUN_EXPERIMENTS = False)
# ---------------------------------------------------------------------------
RANDOM_SEED          = 42
AVG_ARRIVAL_INTERVAL = 30       # seconds between requests (low traffic)
AVG_SERVICE_TIME     = 10       # seconds to serve one request
SIM_DURATION         = 3600     # 60 minutes


# ---------------------------------------------------------------------------
# Single verbose run (kept from Stage 2 for reference and debugging)
# ---------------------------------------------------------------------------
def run_single_simulation():
    """Run one simulation with full per-request output."""
    print("=" * 60)
    print("  Web Server Discrete-Event Simulation  (single run)")
    print("=" * 60)
    print(f"  Arrival interval : ~{AVG_ARRIVAL_INTERVAL}s (exponential)")
    print(f"  Service time     : ~{AVG_SERVICE_TIME}s (exponential)")
    print(f"  Simulation time  : {SIM_DURATION}s ({SIM_DURATION // 60} minutes)")
    print(f"  Random seed      : {RANDOM_SEED}")
    print("=" * 60)
    print()

    random.seed(RANDOM_SEED)

    env     = simpy.Environment()
    metrics = Metrics(sim_duration=SIM_DURATION)
    server  = simpy.Resource(env, capacity=1)

    env.process(
        generate_requests(env, server, AVG_ARRIVAL_INTERVAL,
                          AVG_SERVICE_TIME, metrics, verbose=True)
    )

    env.run(until=SIM_DURATION)

    print()
    print("=" * 60)
    print("  Simulation complete.")
    print("=" * 60)
    print()

    metrics.report()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    if RUN_EXPERIMENTS:
        scenario_averages = run_all_scenarios()
        plot_all(scenario_averages, results_dir="results")
    else:
        run_single_simulation()
