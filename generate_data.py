"""
generate_data.py
----------------
Generates synthetic input data for the Data Collection and Input Analysis
section of the web-server simulation project.

What this script does
---------------------
It draws random interarrival times and service times using exactly the same
probability distributions and Python functions that the simulation itself
uses (random.expovariate), so the data accurately represents the
simulation's assumptions.

The data is SYNTHETIC — it is computer-generated from known distributions,
not collected from a real web server.  Its purpose is to:
  1. Demonstrate that the simulation inputs follow exponential distributions.
  2. Provide a dataset for statistical analysis (mean, variance, histogram).
  3. Allow the distributions to be verified independently of the simulation.

Output
------
  data/synthetic_input_data.csv

Columns
-------
  scenario             : human-readable traffic level label
  arrival_rate_per_min : the target arrival rate in requests per minute
  avg_arrival_interval_s : mean interarrival time in seconds (= 60 / rate)
  interarrival_time_s  : one sampled interarrival time (seconds)
  service_time_s       : one sampled service time (seconds)

Usage
-----
  python generate_data.py

No external libraries are required — only Python's standard library.
"""

import csv
import os
import random
import statistics

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

RANDOM_SEED      = 42        # Fixed seed — rerunning produces identical data
SAMPLES_PER_SCENARIO = 500   # Samples per traffic level (1500 rows total)
AVG_SERVICE_TIME = 10.0      # seconds — same value used throughout simulation
OUTPUT_DIR       = "data"
OUTPUT_FILE      = os.path.join(OUTPUT_DIR, "synthetic_input_data.csv")

# Traffic scenarios — (label, arrival rate in requests per minute)
# Arrival interval = 60 / rate  (converts req/min to seconds between arrivals)
SCENARIOS = [
    ("Low traffic",      2),   # interval = 30.0 s,  rho = 10/30 = 0.33
    ("Moderate traffic", 4),   # interval = 15.0 s,  rho = 10/15 = 0.67
    ("High traffic",     7),   # interval = 60/7 s,  rho = 10/(60/7) = 1.17
]


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def generate_samples(label, arrival_rate_per_min, avg_service_time,
                     n_samples, rng):
    """
    Draw n_samples pairs of (interarrival_time, service_time) for one
    traffic scenario.

    Uses the same expovariate() call as request_generator.py and server.py
    so the distributions are identical to those in the simulation.

    Parameters
    ----------
    label                : str    — scenario name
    arrival_rate_per_min : float  — requests per minute
    avg_service_time     : float  — mean service time in seconds
    n_samples            : int    — number of samples to draw
    rng                  : random.Random — seeded RNG instance

    Returns
    -------
    list of dicts — one dict per sample, with all five CSV columns
    """
    avg_arrival_interval = 60.0 / arrival_rate_per_min

    rows = []
    for _ in range(n_samples):
        # Interarrival time: exponential with mean = avg_arrival_interval
        # This is the same call used in request_generator.py:
        #   random.expovariate(1.0 / avg_arrival_interval)
        interarrival = rng.expovariate(1.0 / avg_arrival_interval)

        # Service time: exponential with mean = avg_service_time
        # This is the same call used in server.py:
        #   random.expovariate(1.0 / avg_service_time)
        service = rng.expovariate(1.0 / avg_service_time)

        rows.append({
            "scenario":               label,
            "arrival_rate_per_min":   arrival_rate_per_min,
            "avg_arrival_interval_s": round(avg_arrival_interval, 6),
            "interarrival_time_s":    round(interarrival, 6),
            "service_time_s":         round(service, 6),
        })

    return rows


def write_csv(rows, filepath):
    """Write all rows to a CSV file, creating parent directories if needed."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    fieldnames = [
        "scenario",
        "arrival_rate_per_min",
        "avg_arrival_interval_s",
        "interarrival_time_s",
        "service_time_s",
    ]

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def print_summary(all_rows):
    """
    Print a plain-text summary table showing sample count, mean
    interarrival time, and mean service time for each scenario.
    """
    print()
    print("=" * 68)
    print("  SYNTHETIC INPUT DATA — SUMMARY")
    print("  NOTE: All data is computer-generated, not from a real server.")
    print(f"  Random seed : {RANDOM_SEED}")
    print(f"  Output file : {os.path.abspath(OUTPUT_FILE)}")
    print("=" * 68)
    print(f"  {'Scenario':<20} {'N':>5}  "
          f"{'Mean IAT (s)':>13}  {'Target IAT (s)':>14}  "
          f"{'Mean ST (s)':>12}  {'Target ST (s)':>13}")
    print(f"  {'-'*20} {'-'*5}  {'-'*13}  {'-'*14}  {'-'*12}  {'-'*13}")

    # Group rows by scenario label
    from collections import defaultdict
    groups = defaultdict(list)
    for row in all_rows:
        groups[row["scenario"]].append(row)

    for label, arrival_rate in SCENARIOS:
        rows = groups[label]
        n = len(rows)
        interarrivals = [r["interarrival_time_s"] for r in rows]
        services      = [r["service_time_s"]      for r in rows]
        mean_iat = statistics.mean(interarrivals)
        mean_st  = statistics.mean(services)
        target_iat = 60.0 / arrival_rate

        print(f"  {label:<20} {n:>5}  "
              f"{mean_iat:>13.4f}  {target_iat:>14.4f}  "
              f"{mean_st:>12.4f}  {AVG_SERVICE_TIME:>13.4f}")

    total = len(all_rows)
    print(f"  {'-'*20} {'-'*5}")
    print(f"  {'TOTAL':<20} {total:>5}")
    print("=" * 68)
    print()
    print("  Column descriptions:")
    print("    scenario             — traffic level label")
    print("    arrival_rate_per_min — target arrival rate (requests/min)")
    print("    avg_arrival_interval_s — mean interarrival time (seconds)")
    print("    interarrival_time_s  — one sampled interarrival time (seconds)")
    print("    service_time_s       — one sampled service time (seconds)")
    print()
    print("  Distribution used for both columns: Exponential")
    print("  Generation function : random.expovariate(1.0 / mean)")
    print("  (Identical to the function used in the simulation itself.)")
    print("=" * 68)
    print()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print()
    print("Generating synthetic input data...")

    # One seeded RNG instance used for all scenarios in sequence.
    # Using a single instance (rather than re-seeding per scenario) means
    # the scenarios are independent of each other — changing the number of
    # samples in one scenario does not affect another.
    rng = random.Random(RANDOM_SEED)

    all_rows = []
    for label, arrival_rate in SCENARIOS:
        rows = generate_samples(
            label=label,
            arrival_rate_per_min=arrival_rate,
            avg_service_time=AVG_SERVICE_TIME,
            n_samples=SAMPLES_PER_SCENARIO,
            rng=rng,
        )
        all_rows.extend(rows)
        print(f"  Generated {len(rows)} samples for: {label}")

    write_csv(all_rows, OUTPUT_FILE)
    print(f"  Saved to: {os.path.abspath(OUTPUT_FILE)}")

    print_summary(all_rows)


if __name__ == "__main__":
    main()
