# Simulation and Modeling of a Web Server Queueing System

A discrete-event simulation of a single-tier web service, written in Python with
[SimPy](https://simpy.readthedocs.io/). The project studies how request arrival
rate and server capacity affect waiting time, response time, throughput,
utilisation and queue length, and it turns those results into a capacity-planning
recommendation.

This repository contains the complete mini-project deliverables for the course
**Simulation and Modeling in Software Engineering**:

- a fully functional simulation model;
- reproducible experiments with CSV outputs, confidence intervals and charts;
- a 52-test automated verification suite;
- a formatted report (PDF, 43 pages, 13 figures, 18 tables);
- this user manual.

**Group members:** ANASIMOS DERBE (ETS0151/15), ARSEMA TEFERA (ETS0160/15),
ARSEMA TEWODROS (ETS0161/15), ARSEMA TSEGAY (ETS0167/15), AZARYA MELKAMU
(ETS0187/15).

---

## Overview

The system is modelled as an **M/M/c queue**:

- requests arrive as a Poisson process (exponentially distributed interarrival
  times);
- service times are exponentially distributed with a mean of 10 seconds;
- requests are served first-come, first-served (FIFO);
- the queue is effectively unlimited;
- there are *c* identical servers, where *c* ranges from 1 to 4.

The simulation advances a SimPy environment over a 60-minute peak period
(3,600 simulated seconds). Each replication records per-request timestamps so
that waiting time, response time, throughput, time-average queue length and
per-server utilisation can be computed after the run.

### Research questions

1. How does response time behave as traffic approaches and exceeds capacity?
2. How many servers are needed to meet an illustrative 30-second waiting-time
   service-level objective at 7 requests per minute?
3. How well does the simulation agree with analytical M/M/1 and M/M/2 results?
4. What is the cost of over-provisioning capacity?

### Key results

Ten replications per configuration, 3,600 s horizon, mean service time 10 s.

| Scenario | Servers | Mean wait (s) | 95% CI (s) | Utilisation | Unfinished |
|---|---:|---:|---:|---:|---:|
| Low traffic (2 req/min) | 1 | 5.98 | ±3.01 | 33.8% | 0.4 |
| Moderate traffic (4 req/min) | 1 | 17.64 | ±4.57 | 65.2% | 1.6 |
| High traffic (7 req/min) | 1 | 275.13 | ±68.56 | 98.0% | 64.6 |
| High traffic (7 req/min) | 2 | 4.76 | ±1.35 | 57.3% | 1.4 |
| High traffic (7 req/min) | 3 | 0.67 | ±0.20 | 39.7% | 0.8 |
| High traffic (7 req/min) | 4 | 0.08 | ±0.04 | 29.0% | 1.2 |

**Recommendation:** two servers are the minimum for the studied 7 req/min peak.
A third server is justified only if traffic is expected to grow by more than
about 20%, because it raises the cost proxy (server-hours per 1,000 completed
requests) from 4.82 to 7.06.

Validation against the analytical M/M/1 and M/M/2 formulas produced errors below
13%, and Little's law agreed within 3.5% across the tested scenarios.

---

## Quick start

### Prerequisites

- Python 3.10 or newer (tested with Python 3.12.4)
- `pip`
- A terminal (PowerShell, Command Prompt or a Unix shell)

### Install

```powershell
cd web-server-simulation
python -m pip install -r requirements.txt
```

### Run the full experiment

```powershell
python main.py
```

This runs the three traffic scenarios and the four capacity levels (10
replications each), writes the CSV result files, and regenerates all charts. It
takes only a few seconds.

### Run one verbose simulation

Set `RUN_EXPERIMENTS = False` near the top of `main.py`, then run:

```powershell
python main.py
```

The simulator prints the arrival, service-start and completion event for every
request in a single 60-minute run. This is useful for debugging and for
inspecting the event sequence.

---

## Project structure

```text
web-server-simulation/
├── main.py                      # Entry point: experiments or one verbose run
├── generate_data.py             # Generates the synthetic input sample
├── analyze_data.py              # Descriptive statistics and input charts
├── build_report.py              # Markdown -> formatted Word report
├── make_report_figures.py       # Builds architecture/process/UML/report figures
├── requirements.txt
├── requirements-report.txt     # Extra dependencies for rebuilding the DOCX
├── data/
│   └── synthetic_input_data.csv
├── analysis/
│   ├── statistics_summary.csv
│   ├── interarrival_time_dist.png
│   └── service_time_dist.png
├── simulation/
│   ├── request_generator.py     # Poisson arrivals and request lifecycle
│   ├── server.py                # Service-time model
│   ├── metrics.py               # Recording and metric calculations
│   ├── experiments.py           # Traffic and capacity experiments
│   └── grapher.py               # Result charts
├── tests/
│   ├── test_simulation.py       # Core model, metrics and output tests
│   └── test_capacity.py         # Multi-server and M/M/2 tests
├── results/                     # Generated CSVs and charts
└── report/
    ├── REPORT.md                # Report source
    ├── Group 6 Web Server Simulation Report.pdf
    └── figures/                 # Report figures
```

### Simulation modules

- **`simulation/request_generator.py`** — generates arrivals and drives each
  request through the server resource. It records queue-entry, service-start and
  completion times.
- **`simulation/server.py`** — draws exponential service times.
- **`simulation/metrics.py`** — stores per-request records and computes mean
  waiting/response time, throughput, time-average queue length and per-server
  utilisation. Supports `num_servers > 1`.
- **`simulation/experiments.py`** — runs the traffic and capacity experiments,
  aggregates replications, computes 95% confidence intervals and writes CSVs.
- **`simulation/grapher.py`** — produces the comparison charts.

---

## Outputs

Running `python main.py` creates or updates:

| File | Contents |
|---|---|
| `results/request_details.csv` | One row per request with arrival, service-start, completion, waiting, service and response times |
| `results/scenario_runs.csv` | Run-level metrics for the three traffic scenarios |
| `results/scenario_summary.csv` | Mean, standard deviation and 95% CI for each scenario metric |
| `results/capacity_runs.csv` | Run-level metrics for 1–4 servers at high traffic |
| `results/capacity_summary.csv` | Mean, standard deviation and 95% CI for each capacity level |
| `results/run_log.txt` | Console transcript of the experiment |
| `results/*.png` | Traffic comparison charts and the capacity chart |

The summary files are in long format with one row per
`(configuration, metric)` pair. This makes it easy to recompute report tables or
plot error bars.

---

## Model parameters and assumptions

The main parameters are defined near the top of `simulation/experiments.py`:

| Parameter | Default | Meaning |
|---|---:|---|
| `AVG_SERVICE_TIME` | 10 s | Mean exponential service time |
| `SIM_DURATION` | 3,600 s | Simulated peak period |
| `NUM_RUNS` | 10 | Replications per configuration |
| `SEEDS` | 1–10 | Random seeds (common across configurations) |
| `SCENARIOS` | 2, 4, 7 req/min | Low, moderate and high traffic |
| `CAPACITY_LEVELS` | 1, 2, 3, 4 | Servers in the capacity experiment |

To add a traffic scenario, append a `(label, mean_interarrival_time)` pair to
`SCENARIOS`. To add a capacity level, append an integer to `CAPACITY_LEVELS`.
Charts follow the order of these lists.

### Assumptions and limitations

- **Synthetic inputs.** The input sample in `data/` is generated from the
  model's own assumed distributions. It is used to demonstrate input analysis
  and goodness-of-fit testing, not to represent measurements from a production
  server. A real study should replace it with timestamped request logs.
- **Single-tier service.** The model represents one queue and a pool of
  identical servers. It does not model databases, caches, networks or
  dependencies between requests.
- **Stationary arrivals.** The arrival rate is constant during each run; no
  diurnal pattern or burstiness beyond the Poisson assumption is included.
- **Infinite queue.** No requests are rejected when the queue is long. Real
  systems may shed load or time out.
- **Exponential service.** Service times are memoryless. Heavy-tailed or
  multi-modal service distributions would change the tail behaviour.
- **Warm-up.** The 60-minute horizon is treated as the peak period and is not
  truncated; requests unfinished at the end remain in the `unfinished` count.
- **Common random numbers are not perfectly synchronised.** Seeds are shared,
  but service-time draws are consumed in event order, so configurations are not
  fully coupled. Confidence intervals are reported instead of relying on
  paired differences.

These limitations are discussed in the report, and the validation section
quantifies the model's agreement with analytical results.

---

## Verification and validation

### Automated tests

```powershell
python -m pytest tests -q
```

Expected result:

```text
52 passed
```

Use `-v` to see individual test names. To run only the multi-server tests:

```powershell
python -m pytest tests/test_capacity.py -v
```

The tests cover:

- arrival and service-time distributions;
- FIFO ordering and single-server behaviour;
- metric calculations, including time-average queue length;
- multi-server capacity and per-server utilisation;
- M/M/2 analytical comparison;
- CSV schemas and output files;
- chart generation.

> Some tests check that chart files exist. Run `python main.py` before the test
> suite on a clean checkout.

### Analytical validation

The simulation is compared with the M/M/1 and M/M/2 formulas for mean waiting
time and mean response time. For the tested configurations, all relative errors
were below 13%. Little's law differences were 3.49%, 0.85% and 0.15% for the low,
moderate and high two-server cases. The long-run validation used seed 99 and a
50,000 s horizon to reduce initialization and termination effects.

---

## Regenerating the input data and analysis

```powershell
python generate_data.py
python analyze_data.py
```

The first command writes `data/synthetic_input_data.csv` (1,500 samples). The
second writes `analysis/statistics_summary.csv` and the two input-distribution
figures. The report's goodness-of-fit results (Kolmogorov–Smirnov tests) come
from this analysis.

---

## Building the report

The report source is `report/REPORT.md`. To rebuild the Word document:

```powershell
python -m pip install -r requirements-report.txt
python build_report.py
```

This creates `report/Web_Server_Simulation_Report.docx`. The builder:

1. creates a styled Pandoc reference document;
2. converts the Markdown report with a table of contents;
3. moves the TOC behind the title page and inserts page breaks;
4. applies A4 page size, margins, header and "Page X of Y" footer;
5. formats tables with borders, shaded repeated header rows and a small font;
6. asks Word to refresh fields and the TOC when the file is opened.

Open the DOCX in Microsoft Word and allow field updates if prompted. If the TOC
does not refresh automatically, right-click it and choose **Update Field →
Update entire table**.

The final PDF is 43 pages and contains 13 figures and 18 tables. Rebuilt Word
files may paginate slightly differently depending on the Word version and
installed fonts.

### Rebuilding the report figures

```powershell
python make_report_figures.py
```

This generates the architecture, process-flow, UML, queue-dynamics, Gantt and
input-distribution figures in `report/figures/`, and copies the result charts
from `results/`.

---

## Reproducibility

Results are reproducible only with the same seeds and parameters. The default
seeds are `1–10`; changing `SEEDS`, `NUM_RUNS`, `SIM_DURATION`,
`AVG_SERVICE_TIME` or `SCENARIOS` will change the reported numbers.

All random draws use Python's `random` module with an explicit seed at the start
of each replication. No global state is shared between replications.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: simpy` | `python -m pip install -r requirements.txt` |
| Missing PNG files during tests | Run `python main.py` first |
| `ModuleNotFoundError: docx` when building the report | `python -m pip install -r requirements-report.txt` |
| Matplotlib display errors | The project forces the non-interactive `Agg` backend; no display is required |
| Different numbers | Check that seeds and parameters have not changed |
| TOC page numbers are stale | Update the TOC field in Word |

---

## Extending the model

The cleanest extension points are:

- add a new arrival or service distribution in
  `simulation/request_generator.py` or `simulation/server.py`;
- add a metric in `simulation/metrics.py` and expose it in `get_results`;
- add an experiment in `simulation/experiments.py`;
- add a chart in `simulation/grapher.py`;
- add tests in `tests/`.

Because metrics and experiments are separated, a new metric can be tested with
injected timestamps before it is used in a random simulation.

---

## Deliverables

| Deliverable | Location |
|---|---|
| Mini-project report (PDF) | `report/Group 6 Web Server Simulation Report.pdf` |
| Report source (Markdown) | `report/REPORT.md` |
| Simulation model | `simulation/` |
| Experiment driver | `main.py` |
| Automated tests | `tests/` |
| Result data and charts | `results/` and `analysis/` |
| User manual | `README.md` (this file) |

`python build_report.py` can regenerate an editable DOCX version of the report.

---

## Data provenance

The input data are **synthetic** and were generated for this academic project to
demonstrate input modelling, distribution fitting and simulation-based
inference. They are not production measurements. The report clearly labels them
as synthetic and describes how real request logs could be collected to replace
them in a production study.
