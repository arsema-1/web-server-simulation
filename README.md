# Web Server Queueing Simulation

A discrete-event simulation of a single-server web server queue, built with Python and [SimPy](https://simpy.readthedocs.io/). The project models how request traffic affects waiting time, response time, throughput, server utilization, and queue length.

## Group Members

| Name | ID |
|---|---|
| ANASIMOS DERBE | ETS0151/15 |
| ARSEMA TEFERA | ETS0160/15 |
| ARSEMA TEWODROS | ETS0161/15 |
| ARSEMA TSEGAY | ETS0167/15 |
| AZARYA MELKAMU | ETS0187/15 |

## Project Overview

This simulation represents a web server as a single-server queueing system:

- **Arrivals:** requests arrive according to a Poisson process (exponential interarrival times).
- **Service:** each request is served for an exponentially distributed time (mean 10 seconds).
- **Queue discipline:** first-come, first-served (FIFO).
- **Server capacity:** 1 server.
- **Simulation horizon:** 3,600 seconds (60 minutes) per run.

The experiment runs three traffic scenarios, with 10 replications each:

| Scenario | Mean arrival rate | Mean interarrival time |
|---|---:|---:|
| Low traffic | 2 requests/min | 30 s |
| Moderate traffic | 4 requests/min | 15 s |
| High traffic | 7 requests/min | 60/7 s (~8.57 s) |

## Project Structure

```text
web-server-simulation/
├── main.py                      # Entry point
├── generate_data.py             # Generates synthetic input data
├── analyze_data.py              # Analyzes input data and saves charts
├── requirements.txt             # Python dependencies
├── data/
│   └── synthetic_input_data.csv
├── analysis/
│   ├── statistics_summary.csv
│   ├── interarrival_time_dist.png
│   └── service_time_dist.png
├── simulation/
│   ├── request_generator.py     # Generates arrivals and request processes
│   ├── server.py                # Service-time model
│   ├── metrics.py               # Collects and computes performance metrics
│   ├── experiments.py           # Runs scenarios and exports CSV results
│   └── grapher.py               # Creates result charts
├── results/                     # Experiment outputs (CSV + charts)
└── tests/
    └── test_simulation.py       # Automated tests
```

## Requirements

- Python 3.10+ (tested with Python 3.12)
- pip

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## How to Run

### Run the full experiment

```bash
python main.py
```

This runs all three traffic scenarios (10 replications each), prints summary tables, saves request-level results to CSV, and generates comparison charts in `results/`.

### Run a single verbose simulation

In `main.py`, set:

```python
RUN_EXPERIMENTS = False
```

Then run:

```bash
python main.py
```

This prints each request's arrival, service start, and completion events for one simulation run.

### Generate and analyze input data

```bash
python generate_data.py
python analyze_data.py
```

These commands create the synthetic input dataset in `data/` and save analysis outputs in `analysis/`.

## Running Tests

```bash
python -m pytest tests -v
```

The tests verify the simulation logic, metric calculations, experiment outputs, and generated chart files.

## Outputs

After running the experiment, the `results/` folder contains:

- `request_details.csv` — per-request records (arrival, wait, service, response times)
- `avg_waiting_time.png`
- `avg_response_time.png`
- `throughput.png`
- `server_utilization.png`
- `avg_queue_length.png`

## Notes

- Random seeds are fixed (`1-10`) so experiment results are reproducible.
- The model uses synthetic exponentially distributed input data for arrivals and service times.
- The simulation is a finite-horizon run (60 minutes), so results can vary between replications.
