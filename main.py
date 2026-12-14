import simpy
import random

from simulation.request_generator import generate_requests
from simulation.metrics import Metrics
from simulation.experiments import (
    run_all_scenarios, run_all_scenarios_with_records, run_capacity_experiment,
)
from simulation.grapher import plot_all, plot_capacity_comparison

RUN_EXPERIMENTS = True

RANDOM_SEED          = 42
AVG_ARRIVAL_INTERVAL = 30
AVG_SERVICE_TIME     = 10
SIM_DURATION         = 3600


def run_single_simulation():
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


if __name__ == "__main__":
    if RUN_EXPERIMENTS:
        scenario_averages = run_all_scenarios_with_records()
        plot_all(scenario_averages, results_dir="results")

        capacity_results = run_capacity_experiment()
        plot_capacity_comparison(capacity_results, results_dir="results")
    else:
        run_single_simulation()
