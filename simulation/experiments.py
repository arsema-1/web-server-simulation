import csv
import os
import simpy
import random

from simulation.metrics import Metrics
from simulation.request_generator import generate_requests

NUM_RUNS = 10
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

AVG_SERVICE_TIME = 10
SIM_DURATION     = 3600

SCENARIOS = [
    ("Low traffic    (2 req/min)",   30.0),
    ("Moderate traffic (4 req/min)", 15.0),
    ("High traffic   (7 req/min)",   60 / 7),
]


def run_one_scenario(avg_arrival_interval, avg_service_time, sim_duration, seed,
                     return_records=False):
    random.seed(seed)

    env     = simpy.Environment()
    metrics = Metrics(sim_duration=sim_duration)
    server  = simpy.Resource(env, capacity=1)

    env.process(
        generate_requests(env, server, avg_arrival_interval, avg_service_time, metrics, verbose=False)
    )

    env.run(until=sim_duration)

    if return_records:
        return metrics.get_results(), metrics.request_records
    return metrics.get_results()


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

    return scenario_averages
