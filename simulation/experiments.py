import csv
import math
import os
import statistics
import simpy
import random

from simulation.metrics import Metrics
from simulation.request_generator import generate_requests

NUM_RUNS = 10
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

AVG_SERVICE_TIME = 10
SIM_DURATION     = 3600

# Two-tailed 95% confidence-interval multiplier for n = 10 samples.
# t(0.975, df = 9) = 2.262
T_CRITICAL_95_DF9 = 2.262

SCENARIOS = [
    ("Low traffic    (2 req/min)",   30.0),
    ("Moderate traffic (4 req/min)", 15.0),
    ("High traffic   (7 req/min)",   60 / 7),
]

# Capacity experiment: hold the overloaded traffic rate constant and vary
# the number of identical servers.  This isolates the effect of capacity.
CAPACITY_TRAFFIC_INTERVAL = 60 / 7          # 7 requests / minute
CAPACITY_LEVELS = [1, 2, 3, 4]


def run_one_scenario(avg_arrival_interval, avg_service_time, sim_duration, seed,
                     return_records=False, num_servers=1):
    random.seed(seed)

    env     = simpy.Environment()
    metrics = Metrics(sim_duration=sim_duration, num_servers=num_servers)
    server  = simpy.Resource(env, capacity=num_servers)

    env.process(
        generate_requests(env, server, avg_arrival_interval, avg_service_time, metrics, verbose=False)
    )

    env.run(until=sim_duration)

    if return_records:
        return metrics.get_results(), metrics.request_records
    return metrics.get_results()


def _summarize(runs):
    """
    Return the mean, sample standard deviation and 95% confidence-interval
    half-width for every numeric metric in a list of run-result dictionaries.
    """
    keys = runs[0].keys()
    summary = {}
    for key in keys:
        values = [r[key] for r in runs]
        mean = statistics.mean(values)
        sd = statistics.stdev(values) if len(values) > 1 else 0.0
        half_width = T_CRITICAL_95_DF9 * sd / math.sqrt(len(values))
        summary[key] = {
            "mean": mean,
            "sd": sd,
            "ci95": half_width,
        }
    return summary


def _write_run_csv(path, scenario, runs):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fieldnames = ["scenario", "replication"] + list(runs[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for i, r in enumerate(runs, start=1):
            row = {"scenario": scenario, "replication": i}
            row.update(r)
            writer.writerow(row)


def run_scenario_set(label, avg_arrival_interval):
    print(f"\n{'=' * 62}")
    print(f"  Scenario: {label}")
    print(f"  Arrival interval : {avg_arrival_interval:.2f}s  |  Service time: {AVG_SERVICE_TIME}s  |  Duration: {SIM_DURATION}s")
    print(f"{'=' * 62}")
    print(f"  {'Run':>4}  {'Arrived':>8}  {'Completed':>10}  {'Unfinished':>11}  {'Wait(s)':>8}  {'Resp(s)':>8}  {'Util%':>7}")
    print(f"  {'-'*4}  {'-'*8}  {'-'*10}  {'-'*11}  {'-'*8}  {'-'*8}  {'-'*7}")

    all_results = []

    for i, seed in enumerate(SEEDS):
        r = run_one_scenario(avg_arrival_interval, AVG_SERVICE_TIME, SIM_DURATION, seed)
        all_results.append(r)

        print(f"  {i+1:>4}  {r['arrived']:>8}  {r['completed']:>10}  {r['unfinished']:>11}  "
              f"{r['avg_waiting_time']:>8.2f}  {r['avg_response_time']:>8.2f}  {r['server_utilization']:>7.2f}")

    metric_keys = [
        "avg_waiting_time", "avg_response_time", "throughput",
        "server_utilization", "avg_queue_length",
        "arrived", "completed", "unfinished",
    ]
    averages = {
        key: sum(r[key] for r in all_results) / NUM_RUNS
        for key in metric_keys
    }

    print(f"  {'----':>4}  {'--------':>8}  {'----------':>10}  {'----------':>11}  {'--------':>8}  {'--------':>8}  {'-------':>7}")
    print(f"  {'AVG':>4}  {averages['arrived']:>8.1f}  {averages['completed']:>10.1f}  {averages['unfinished']:>11.1f}  "
          f"{averages['avg_waiting_time']:>8.2f}  {averages['avg_response_time']:>8.2f}  {averages['server_utilization']:>7.2f}")

    return averages


def run_all_scenarios():
    print("\n" + "=" * 62)
    print("  WEB SERVER SIMULATION — MULTI-SCENARIO EXPERIMENT")
    print(f"  Runs per scenario : {NUM_RUNS}")
    print(f"  Service time      : {AVG_SERVICE_TIME}s (exponential)")
    print(f"  Simulation time   : {SIM_DURATION}s (60 minutes)")
    print("=" * 62)

    scenario_averages = []

    for label, avg_interval in SCENARIOS:
        avg = run_scenario_set(label, avg_interval)
        scenario_averages.append((label, avg))

    print("\n\n" + "=" * 62)
    print("  COMPARISON TABLE  (averages across 10 runs)")
    print("=" * 62)

    col = 20
    header_labels = [label.split("(")[0].strip() for label, _ in scenario_averages]
    print(f"  {'Metric':<28}" + "".join(f"{h:>{col}}" for h in header_labels))
    print(f"  {'-'*28}" + ("-" * col) * len(scenario_averages))

    rows = [
        ("Avg Waiting Time (s)",   "avg_waiting_time",   "{:.2f}"),
        ("Avg Response Time (s)",  "avg_response_time",  "{:.2f}"),
        ("Throughput (req/min)",   "throughput",          "{:.2f}"),
        ("Server Utilization (%)", "server_utilization", "{:.2f}"),
        ("Avg Queue Length (req)", "avg_queue_length",   "{:.4f}"),
        ("Avg Arrived",            "arrived",             "{:.1f}"),
        ("Avg Completed",          "completed",           "{:.1f}"),
        ("Avg Unfinished",         "unfinished",          "{:.1f}"),
    ]

    for row_label, key, fmt in rows:
        values = "".join(f"{fmt.format(avg[key]):>{col}}" for _, avg in scenario_averages)
        print(f"  {row_label:<28}{values}")

    print("=" * 62)

    return scenario_averages


RECORDS_CSV = os.path.join("results", "request_details.csv")
SCENARIO_RUNS_CSV = os.path.join("results", "scenario_runs.csv")
SCENARIO_SUMMARY_CSV = os.path.join("results", "scenario_summary.csv")
CAPACITY_RUNS_CSV = os.path.join("results", "capacity_runs.csv")
CAPACITY_SUMMARY_CSV = os.path.join("results", "capacity_summary.csv")
SAMPLE_SIZE = 10


def _write_records_csv(all_records, filepath):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    fieldnames = [
        "scenario", "replication",
        "request_id", "arrival_time", "service_start_time",
        "completion_time", "waiting_time", "service_time", "response_time",
    ]
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_records)


def _print_sample_table(scenario_label, replication, records):
    print(f"\n  Sample requests — {scenario_label}  (replication {replication})")
    print(f"  {'Req':>5}  {'Arrival(s)':>10}  {'Wait(s)':>8}  {'Service(s)':>10}  {'Response(s)':>11}")
    print(f"  {'-----':>5}  {'----------':>10}  {'--------':>8}  {'----------':>10}  {'-----------':>11}")
    for rec in records[:SAMPLE_SIZE]:
        print(f"  {rec['request_id']:>5}  "
              f"{rec['arrival_time']:>10.2f}  "
              f"{rec['waiting_time']:>8.2f}  "
              f"{rec['service_time']:>10.2f}  "
              f"{rec['response_time']:>11.2f}")


def run_all_scenarios_with_records():
    print("\n" + "=" * 62)
    print("  WEB SERVER SIMULATION — MULTI-SCENARIO EXPERIMENT")
    print(f"  Runs per scenario : {NUM_RUNS}")
    print(f"  Service time      : {AVG_SERVICE_TIME}s (exponential)")
    print(f"  Simulation time   : {SIM_DURATION}s (60 minutes)")
    print("=" * 62)

    scenario_averages = []
    all_records       = []
    all_scenario_runs = []

    for label, avg_interval in SCENARIOS:
        print(f"\n{'=' * 62}")
        print(f"  Scenario: {label}")
        print(f"  Arrival interval : {avg_interval:.2f}s  |  Service time: {AVG_SERVICE_TIME}s  |  Duration: {SIM_DURATION}s")
        print(f"{'=' * 62}")
        print(f"  {'Run':>4}  {'Arrived':>8}  {'Completed':>10}  {'Unfinished':>11}  {'Wait(s)':>8}  {'Resp(s)':>8}  {'Util%':>7}")
        print(f"  {'-'*4}  {'-'*8}  {'-'*10}  {'-'*11}  {'-'*8}  {'-'*8}  {'-'*7}")

        all_run_results   = []
        sample_records    = None
        sample_replication = None

        for i, seed in enumerate(SEEDS):
            r, records = run_one_scenario(
                avg_interval, AVG_SERVICE_TIME, SIM_DURATION, seed,
                return_records=True
            )
            all_run_results.append(r)

            for rec in records:
                tagged = dict(rec)
                tagged["scenario"]    = label
                tagged["replication"] = i + 1
                all_records.append(tagged)

            if i == 0:
                sample_records     = records
                sample_replication = 1

            print(f"  {i+1:>4}  {r['arrived']:>8}  {r['completed']:>10}  {r['unfinished']:>11}  "
                  f"{r['avg_waiting_time']:>8.2f}  {r['avg_response_time']:>8.2f}  {r['server_utilization']:>7.2f}")

        metric_keys = [
            "avg_waiting_time", "avg_response_time", "throughput",
            "server_utilization", "avg_queue_length",
            "arrived", "completed", "unfinished",
        ]
        averages = {
            key: sum(r[key] for r in all_run_results) / NUM_RUNS
            for key in metric_keys
        }

        print(f"  {'----':>4}  {'--------':>8}  {'----------':>10}  {'----------':>11}  {'--------':>8}  {'--------':>8}  {'-------':>7}")
        print(f"  {'AVG':>4}  {averages['arrived']:>8.1f}  {averages['completed']:>10.1f}  {averages['unfinished']:>11.1f}  "
              f"{averages['avg_waiting_time']:>8.2f}  {averages['avg_response_time']:>8.2f}  {averages['server_utilization']:>7.2f}")

        _print_sample_table(label, sample_replication, sample_records)

        scenario_averages.append((label, averages))
        all_scenario_runs.append((label, all_run_results))

    print("\n\n" + "=" * 62)
    print("  COMPARISON TABLE  (averages across 10 runs)")
    print("=" * 62)

    col = 20
    header_labels = [label.split("(")[0].strip() for label, _ in scenario_averages]
    print(f"  {'Metric':<28}" + "".join(f"{h:>{col}}" for h in header_labels))
    print(f"  {'-'*28}" + ("-" * col) * len(scenario_averages))

    table_rows = [
        ("Avg Waiting Time (s)",   "avg_waiting_time",   "{:.2f}"),
        ("Avg Response Time (s)",  "avg_response_time",  "{:.2f}"),
        ("Throughput (req/min)",   "throughput",          "{:.2f}"),
        ("Server Utilization (%)", "server_utilization", "{:.2f}"),
        ("Avg Queue Length (req)", "avg_queue_length",   "{:.4f}"),
        ("Avg Arrived",            "arrived",             "{:.1f}"),
        ("Avg Completed",          "completed",           "{:.1f}"),
        ("Avg Unfinished",         "unfinished",          "{:.1f}"),
    ]

    for row_label, key, fmt in table_rows:
        values = "".join(f"{fmt.format(avg[key]):>{col}}" for _, avg in scenario_averages)
        print(f"  {row_label:<28}{values}")

    print("=" * 62)

    _write_records_csv(all_records, RECORDS_CSV)
    print(f"\n  Request details CSV saved to: {os.path.abspath(RECORDS_CSV)}")
    print(f"  Total individual request records: {len(all_records)}")

    _write_scenario_summaries(all_scenario_runs)

    return scenario_averages


def _write_scenario_summaries(all_scenario_runs):
    """Write run-level and summary (mean, SD, 95% CI) CSVs."""
    os.makedirs("results", exist_ok=True)

    with open(SCENARIO_RUNS_CSV, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["scenario", "replication"] + list(all_scenario_runs[0][1][0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for label, runs in all_scenario_runs:
            for i, r in enumerate(runs, start=1):
                row = {"scenario": label, "replication": i}
                row.update(r)
                writer.writerow(row)

    with open(SCENARIO_SUMMARY_CSV, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["scenario", "metric", "mean", "sd", "ci95_half_width"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for label, runs in all_scenario_runs:
            summary = _summarize(runs)
            for metric, stats in summary.items():
                writer.writerow({
                    "scenario": label,
                    "metric": metric,
                    "mean": round(stats["mean"], 6),
                    "sd": round(stats["sd"], 6),
                    "ci95_half_width": round(stats["ci95"], 6),
                })

    print(f"  Scenario run data saved to: {os.path.abspath(SCENARIO_RUNS_CSV)}")
    print(f"  Scenario summary saved to:  {os.path.abspath(SCENARIO_SUMMARY_CSV)}")


def run_capacity_experiment():
    """
    Hold the high-traffic arrival rate (7 req/min) constant and vary the
    number of identical servers from 1 to 4.

    For every capacity level the same 10 random seeds are used.  Because the
    seeds are common across configurations, differences between capacity
    levels are not caused by different random streams (common random numbers).
    """
    print("\n\n" + "=" * 62)
    print("  CAPACITY EXPERIMENT — HIGH TRAFFIC (7 req/min)")
    print(f"  Service time : {AVG_SERVICE_TIME}s (exponential)")
    print(f"  Duration     : {SIM_DURATION}s | Runs per level: {NUM_RUNS}")
    print("=" * 62)
    print(f"  {'Servers':>7}  {'Wait(s)':>9}  {'Resp(s)':>9}  {'Util%':>7}  "
          f"{'Queue':>9}  {'Completed':>10}  {'Unfinished':>10}")
    print(f"  {'-'*7}  {'-'*9}  {'-'*9}  {'-'*7}  {'-'*9}  {'-'*10}  {'-'*10}")

    capacity_results = []
    all_capacity_runs = []

    for num_servers in CAPACITY_LEVELS:
        runs = []
        for seed in SEEDS:
            r = run_one_scenario(
                CAPACITY_TRAFFIC_INTERVAL, AVG_SERVICE_TIME, SIM_DURATION, seed,
                num_servers=num_servers,
            )
            runs.append(r)

        summary = _summarize(runs)
        averages = {key: stats["mean"] for key, stats in summary.items()}

        print(f"  {num_servers:>7}  {averages['avg_waiting_time']:>9.2f}  "
              f"{averages['avg_response_time']:>9.2f}  "
              f"{averages['server_utilization']:>7.2f}  "
              f"{averages['avg_queue_length']:>9.4f}  "
              f"{averages['completed']:>10.1f}  "
              f"{averages['unfinished']:>10.1f}")

        result = {
            "num_servers": num_servers,
            "label": f"{num_servers} server" + ("" if num_servers == 1 else "s"),
            **averages,
            "ci95_waiting": summary["avg_waiting_time"]["ci95"],
            "ci95_response": summary["avg_response_time"]["ci95"],
        }
        capacity_results.append(result)
        all_capacity_runs.append((result["label"], runs))

    _write_capacity_csvs(all_capacity_runs)
    print("=" * 62)

    return capacity_results


def _write_capacity_csvs(all_capacity_runs):
    os.makedirs("results", exist_ok=True)

    with open(CAPACITY_RUNS_CSV, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["configuration", "replication"] + list(all_capacity_runs[0][1][0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for label, runs in all_capacity_runs:
            for i, r in enumerate(runs, start=1):
                row = {"configuration": label, "replication": i}
                row.update(r)
                writer.writerow(row)

    with open(CAPACITY_SUMMARY_CSV, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["configuration", "metric", "mean", "sd", "ci95_half_width"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for label, runs in all_capacity_runs:
            summary = _summarize(runs)
            for metric, stats in summary.items():
                writer.writerow({
                    "configuration": label,
                    "metric": metric,
                    "mean": round(stats["mean"], 6),
                    "sd": round(stats["sd"], 6),
                    "ci95_half_width": round(stats["ci95"], 6),
                })

    print(f"\n  Capacity run data saved to: {os.path.abspath(CAPACITY_RUNS_CSV)}")
    print(f"  Capacity summary saved to:  {os.path.abspath(CAPACITY_SUMMARY_CSV)}")
