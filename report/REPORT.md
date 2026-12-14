---
title: "Simulation and Modeling of a Web Server Queueing System"
subtitle: |
  Mini Project Report
  Simulation and Modeling in Software Engineering
author:
  - "ANASIMOS DERBE — ETS0151/15"
  - "ARSEMA TEFERA — ETS0160/15"
  - "ARSEMA TEWODROS — ETS0161/15"
  - "ARSEMA TSEGAY — ETS0167/15"
  - "AZARYA MELKAMU — ETS0187/15"
date: "December 2026"
lang: en
---

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Abstract

Web servers are shared resources: when requests arrive faster than they can be
served, they wait in a queue, and response time rises in a highly non-linear
way. This project applies discrete-event simulation and queueing theory to a
single-tier web service in order to predict performance, compare capacity
configurations, and support a concrete capacity-planning decision. The system
is modelled as an M/M/c queue with Poisson arrivals, exponentially distributed
service times, a first-come-first-served (FIFO) queue, and $c$ identical
servers. The model is implemented in Python with the SimPy discrete-event
simulation library.

Three traffic scenarios (2, 4 and 7 requests per minute) were each replicated
10 times over a simulated 60-minute peak period. A second experiment held the
arrival rate at 7 requests per minute and varied capacity from one to four
servers. Input data were generated from the model's assumed distributions
(1,500 samples) and analysed for mean, dispersion and goodness of fit. The
simulation was verified with 52 automated tests and validated against the
M/M/1 and M/M/2 analytical formulas; all validation errors were below 13%.
Under low and moderate traffic the simulated mean waiting times were 5.98 s and
17.64 s respectively, close to analytical expectations. Under high traffic with
one server the offered load exceeded capacity ($\rho = 1.17$), utilisation
reached 98%, waiting time averaged 275 s, and 15% of requests were still
unfinished after one hour. Adding a second server reduced the mean waiting time
to 4.76 s and the unfinished fraction to 0.3%, meeting an illustrative 30-second
service-level objective. A third server reduced waiting time to 0.67 s but
increased the cost proxy (server-hours per 1,000 completed requests) by 47%.
The report concludes that two servers are the appropriate minimum for the
studied peak, with a third server justified only if traffic growth above about
20% is expected. The project demonstrates how simulation, calibrated input
models, designed experiments and statistical analysis can turn a software
performance problem into an auditable engineering decision.

**Keywords:** discrete-event simulation; queueing theory; M/M/c; SimPy; web
server performance; capacity planning; verification and validation; service
level objective.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Abbreviations and Symbols

**Table 1.** Abbreviations, symbols and baseline parameter values.

| Symbol / term | Meaning | Value used |
|---|---|---|
| $\lambda$ | Request arrival rate | 2, 4 or 7 requests/min |
| $\mu$ | Service rate of one server | 0.1 requests/s (mean 10 s) |
| $c$ | Number of identical servers | 1, 2, 3 or 4 |
| $\rho$ | Traffic intensity, $\lambda/(c\mu)$ | varies by scenario |
| $W_q$ | Mean waiting time in queue | output |
| $W$ | Mean response time, $W_q + 1/\mu$ | output |
| $L_q$ | Time-average queue length | output |
| $U$ | Server utilisation | output |
| $X$ | Throughput | output |
| FIFO | First-come, first-served | queue discipline |
| DES | Discrete-event simulation | method |
| CI | Confidence interval | statistical output |
| KPI | Key performance indicator | response time, throughput, etc. |
| SLA / SLO | Service-level agreement / objective | $W_q \le 30$ s |
| CSV | Comma-separated values | result format |

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# 1. Introduction

## 1.1 Background

A web server receives requests from many clients, performs some work for each
request (parsing, authentication, database access, rendering or computation),
and returns a response. The server has a finite service capacity. When the
arrival rate is low, a request usually finds an idle server and is served
immediately. As the arrival rate approaches capacity, however, requests begin
to queue, and the mean waiting time grows without bound as traffic intensity
approaches one. This behaviour is not linear: a small increase in load near
saturation can multiply response time several times over.

The problem is central to software engineering because performance is a
functional-quality attribute that affects user satisfaction, revenue, resource
cost and system reliability. Modern deployment platforms make it easy to add
or remove server instances, but deciding *when* and *how many* instances to run
is still a prediction problem. Over-provisioning wastes money; under-provisioning
violates service-level objectives and can trigger timeouts, retries and cascading
failures. A model that predicts the effect of traffic and capacity before a
deployment is therefore valuable.

## 1.2 Why simulation and modeling

Analytical queueing theory gives exact long-run results for simple systems such
as M/M/1 and M/M/c queues. Those results are useful for quick estimates, but
real systems violate the assumptions in many ways: traffic varies over time,
service times are not exactly exponential, servers may fail, requests may have
priorities, and queues may be bounded. Simulation represents these details
directly. A discrete-event simulation (DES) jumps from one event to the next
(arrival, service start, completion), maintains the state of the queue and
servers, and records performance measures. It can answer "what if" questions
without changing production infrastructure, and it can be repeated with
different random seeds to quantify uncertainty.

This project therefore combines both approaches. Queueing theory provides a
transparent baseline and a way to validate the simulation. The simulation
extends the analysis to finite observation windows, overload conditions and
alternative capacity configurations.

## 1.3 Objectives

The objectives of the project are to:

1. Model a web server as a stochastic queueing system with Poisson arrivals,
   exponential service times, a FIFO queue and $c$ identical servers.
2. Implement a reproducible discrete-event simulation of the system in Python
   using SimPy.
3. Generate and analyse input data for three traffic levels, and justify the
   chosen probability distributions.
4. Verify the implementation with automated tests and validate its output
   against M/M/1 and M/M/2 analytical results.
5. Design and run experiments that measure waiting time, response time,
   throughput, utilisation, queue length and unfinished work.
6. Use the results to recommend a server capacity that satisfies an illustrative
   service-level objective at acceptable cost, and to discuss the implications
   for software engineering practice.

## 1.4 Scope and delimitation

The model covers one service tier: a pool of identical web servers behind an
unbounded FIFO queue. Arrivals are Poisson and service times are exponential.
The system starts empty and is observed for a fixed 60-minute peak period. The
main decision variable is the number of servers; the main traffic variable is
the request arrival rate.

The following are outside the scope of this mini project:

- multi-tier architectures (load balancer, application server, database, cache),
- network delay and bandwidth effects,
- non-exponential service-time distributions and heavy-tailed workloads,
- priorities, deadlines, retries, timeouts and admission control,
- server failures, restarts, heterogeneity and autoscaling delays,
- diurnal traffic patterns and long-term seasonality,
- detailed cost accounting for a particular cloud provider.

These restrictions keep the model understandable and verifiable. Section 9.4
explains how each could be added in future work.

## 1.5 Significance of the project

The project is relevant to software engineering in four ways. First, it shows
how a performance question can be converted into a formal model with defined
entities, state variables, parameters and output measures. Second, it
demonstrates an end-to-end simulation workflow: input modelling, implementation,
verification, validation, experimentation and analysis. Third, it produces a
practical capacity-planning result: a minimum server count for a given peak and
service-level objective, together with the cost of additional headroom. Fourth,
it illustrates why utilisation should not be treated as a target on its own:
a server running at 98% utilisation is not efficient, it is saturated and
delivering poor latency.

## 1.6 Organisation of the report

Section 2 defines the problem and the assumptions. Section 3 presents the
conceptual model and the queueing-theory baseline. Section 4 describes the
input data and their analysis. Section 5 explains the simulation design and
implementation. Section 6 reports verification and validation. Section 7
describes the experiments. Section 8 presents and interprets the results.
Section 9 concludes, discusses limitations and recommends future work.
Section 10 documents the artifacts, and the appendices provide a user manual,
code structure and detailed result tables.

# 2. Problem Definition

## 2.1 System under study

The system is a single web service that receives independent requests. Each
request requires one unit of service from one server. If at least one server is
idle, the request starts service immediately; otherwise it joins the end of a
single FIFO queue. When a server finishes, it takes the request at the head of
the queue, if any. Requests do not abandon the queue, there is no limit on the
queue length, and all servers are equally fast.

This abstraction is a standard representation of a web or application server
pool. A request corresponds to an HTTP transaction; the queue corresponds to
requests that have been accepted but are waiting for a worker thread or
process; a server corresponds to a worker, process or instance; service time
corresponds to the time spent processing the request. The abstraction also
applies to other software resources, such as database connection pools, job
schedulers and message consumers.

## 2.2 Real-life scenario

Consider a small online service that runs a single application server. During
normal hours it receives about 2 requests per minute. At lunchtime traffic rises
to about 4 requests per minute, and during a marketing campaign or end-of-day
batch it reaches about 7 requests per minute. Each request takes 10 seconds of
server work on average, but the actual time varies: some requests are simple
cache hits, others require computation or I/O.

The operations team observes that response time is acceptable at low traffic
but becomes unacceptable during peaks. Adding servers costs money, and the team
does not know whether one extra server is enough or whether three are needed.
They need a defensible answer to three questions: what performance does the
current one-server deployment deliver at each traffic level; how many servers
are required to meet the service-level objective; and what is the cost of
additional headroom.

## 2.3 Problem statement

Given a Poisson arrival process with rate $\lambda$, exponentially distributed
service times with mean $1/\mu = 10$ s, $c$ identical servers and a FIFO queue,
estimate the mean waiting time $W_q$, mean response time $W$, throughput $X$,
server utilisation $U$, time-average queue length $L_q$ and the amount of
unfinished work at the end of a 60-minute peak. Determine the smallest $c$ that
satisfies the service-level objective, and quantify the performance and cost
trade-offs of larger capacities.

## 2.4 Research questions

The project addresses the following questions:

1. How do waiting time, response time, throughput, utilisation and queue length
   change as the arrival rate increases from 2 to 4 to 7 requests per minute?
2. Does the simulation agree with analytical M/M/1 and M/M/2 results when the
   analytical assumptions hold?
3. How does adding servers change performance under a fixed high-traffic load?
4. Which capacity minimises cost while satisfying an average waiting-time
   objective of 30 seconds and a completion objective of at least 98%?
5. What are the limitations of the model, and how precise are the estimated
   performance measures given the number of replications?

## 2.5 Key assumptions

The model rests on the following assumptions, which are stated explicitly so
that the results can be interpreted correctly:

1. **Single service tier.** The server pool is the only bottleneck. Network,
   load-balancer, database and client effects are excluded.
2. **Poisson arrivals.** Requests arrive independently, and the number of
   arrivals in an interval depends only on the interval length. Interarrival
   times are exponentially distributed with mean $1/\lambda$.
3. **Exponential service.** Service times are independent and identically
   distributed exponential random variables with mean 10 s. The coefficient of
   variation is therefore 1.
4. **Homogeneous servers.** All servers have the same service-rate distribution.
5. **Unbounded FIFO queue.** There is no admission control, request rejection or
   queue limit; requests are served in arrival order.
6. **No abandonment or retry.** A request waits until it is served.
7. **Work-conserving servers.** A server never idles while a request is waiting.
8. **No failures.** Servers do not crash, restart or slow down during the run.
9. **Stationary parameters.** Arrival and service rates are constant during the
   60-minute run.
10. **Empty initial state.** The system starts with no requests in the queue and
    all servers idle.

## 2.6 Constraints

The project must be completed with commonly available open-source tools, must
run on a standard laptop, and must produce reproducible results. The simulation
therefore uses a fixed set of random seeds and a one-hour horizon, and stores
all outputs as CSV and PNG files. The input dataset is synthetic because a
production trace was not available; this is treated as a limitation and not
hidden. The model is deliberately kept small enough to be verified thoroughly.

## 2.7 Performance measures and service-level objective

The following measures are recorded:

- **Waiting time** $W_q$: time from arrival until service starts.
- **Response time** $W$: time from arrival until service completes; for each
  request, $W = W_q + S$, where $S$ is its service time.
- **Throughput** $X$: completed requests per minute.
- **Server utilisation** $U$: total busy server time divided by total available
  server time, expressed as a percentage.
- **Average queue length** $L_q$: time-weighted average number of requests
  waiting (excluding those in service).
- **Unfinished requests**: requests that have arrived but not completed by the
  end of the observation window.
- **Completed count** and **arrival count**: used to check conservation.

For the capacity decision, an illustrative service-level objective is used:
the mean waiting time during the peak hour must not exceed **30 seconds**, and
at least **98% of arrived requests must complete** within the hour (equivalently,
unfinished work must be below 2%). These thresholds are not claimed to be
universal; they make the trade-off concrete and can be replaced by a real
contract.

# 3. Conceptual Model

## 3.1 Model boundary and entities

The conceptual model is shown in Figure 1. The system boundary encloses the
queue and the server pool. The outside world is represented only by the arrival
process and by the stream of completed responses. The model has four entities:

- **Request**: the unit of work. It has an identity, an arrival time, a service
  start time, a completion time and a required service time.
- **Queue**: an ordered waiting line. It holds requests that have arrived but
  have not yet acquired a server.
- **Server**: a resource that serves one request at a time. The pool contains
  $c$ identical servers.
- **Clock and event list**: the simulation engine maintains simulated time and
  the set of future events.

![Figure 1. Conceptual model of the web-server queueing system. Requests arrive as a Poisson process, wait in a FIFO queue when all servers are busy, receive service from one of $c$ identical servers, and are recorded by the metrics collector.](figures/architecture.png){width=5.8in}

## 3.2 Arrival process

Requests arrive according to a Poisson process with rate $\lambda$. In a small
interval $\Delta t$,

$$P(\text{one arrival in } \Delta t) = \lambda \Delta t + o(\Delta t),$$

and the probability of more than one arrival is negligible. The interarrival
times are independent exponential random variables with probability density

$$f_A(t) = \lambda e^{-\lambda t}, \qquad t \ge 0,$$

and mean $1/\lambda$. The exponential distribution is memoryless, which makes
the Poisson process mathematically tractable and is a reasonable first
approximation for many request streams. For the three traffic levels,
$\lambda$ is 2, 4 and 7 requests per minute, corresponding to mean interarrival
times of 30 s, 15 s and 8.571 s.

## 3.3 Service process

The service time $S$ of a request is exponentially distributed with rate $\mu$
and mean $1/\mu = 10$ s:

$$f_S(s) = \mu e^{-\mu s}, \qquad s \ge 0.$$

The service rate of one server is therefore $\mu = 0.1$ requests per second, or
6 requests per minute. With $c$ servers, the maximum sustainable throughput is
$c\mu$ requests per minute, ignoring variability and finite-horizon effects.
This value is central to the analysis: one server can serve at most 6 requests
per minute on average, so a demand of 7 requests per minute cannot be sustained
by one server.

## 3.4 Queue discipline and capacity

The queue is FIFO and unbounded. FIFO is the default discipline of most web
server worker pools and is easy to explain and verify. The unbounded assumption
avoids request rejection, but it has an important consequence: when $\rho \ge 1$
the queue grows without limit, and a finite simulation measures only a
transient snapshot. The model reports unfinished work explicitly so that this
situation is visible rather than hidden.

## 3.5 State variables, parameters and outputs

Table 2 separates the model's inputs, state variables and outputs. This
separation is important for verification: inputs are controlled by the
experimenter, state variables are maintained by the simulation, and outputs are
derived from event records.

**Table 2.** Model variables and parameters.

| Category | Name | Type / unit | Role |
|---|---|---|---|
| Input parameter | $\lambda$ | requests/min | Arrival rate |
| Input parameter | $1/\mu$ | seconds | Mean service time |
| Input parameter | $c$ | integer | Number of servers |
| Input parameter | $T$ | seconds | Simulation horizon (3600) |
| Input parameter | seed | integer | Random-number seed |
| State variable | $n_q(t)$ | requests | Number waiting at time $t$ |
| State variable | $n_s(t)$ | requests | Number in service at time $t$ |
| State variable | busy servers | integer | Servers currently occupied |
| State variable | event list | priority queue | Future arrivals and completions |
| Output | $W_q$ | seconds | Mean waiting time |
| Output | $W$ | seconds | Mean response time |
| Output | $X$ | requests/min | Throughput |
| Output | $U$ | percent | Average server utilisation |
| Output | $L_q$ | requests | Time-average queue length |
| Output | unfinished | requests | Arrived minus completed |

## 3.6 Analytical baseline

For a single server ($c=1$) with $\rho = \lambda/\mu < 1$, the M/M/1 formulas
are:

$$L_q = \frac{\rho^2}{1-\rho}, \qquad W_q = \frac{\rho}{\mu-\lambda}, \qquad W = \frac{1}{\mu-\lambda}, \qquad U = \rho.$$

For $c$ servers, let $a = \lambda/\mu$ be the offered load in erlangs and let
$\rho = a/c$. The Erlang-C formulas are:

$$P_0 = \left[\sum_{n=0}^{c-1}\frac{a^n}{n!} + \frac{a^c}{c!}\frac{1}{1-\rho}\right]^{-1},$$

$$L_q = P_0 \frac{a^c \rho}{c! (1-\rho)^2}, \qquad W_q = \frac{L_q}{\lambda}, \qquad W = W_q + \frac{1}{\mu}, \qquad U = \rho.$$

Little's law relates the averages:

$$L = \lambda W, \qquad L_q = \lambda W_q.$$

These formulas are used in two ways. First, they provide the expected values
for low and moderate traffic, where the simulation should agree closely.
Second, they explain why the high-traffic single-server case is unstable:
$\rho = (7/60)/(1/10) = 1.167 > 1$, so no finite steady-state mean waiting time
exists.

## 3.7 Process flow and object model

Figure 2 shows the life cycle of a request and the simulation loop. Each arrival
creates a process. The process records its arrival, requests a server, waits if
necessary, draws a service time, advances the clock, records completion and
releases the server. A separate generator process schedules the next arrival.
The simulation engine repeatedly processes the earliest event until the clock
reaches 3600 s.

![Figure 2. Process flow for a single request and the simulation loop. The generator schedules arrivals; each request independently competes for a server and records its timing data.](figures/process_flow.png){width=5.2in}

Figure 3 shows the main software classes and their relationships. `Metrics`
collects event records and computes the performance measures. `RequestGenerator`
creates arrivals. `ServerProcess` (the `handle_request` generator) implements
the request life cycle. `Experiments` configures replications and scenarios,
and `Grapher` produces the figures. SimPy supplies the environment and the
resource abstraction.

![Figure 3. UML-style overview of the simulation code. Arrows show dependencies; the Metrics object is the shared sink for recorded events.](figures/uml_classes.png){width=5.8in}

## 3.8 Mapping to software engineering

The mapping from queueing concepts to software artifacts is direct:

- a request is an HTTP transaction or a job;
- the queue is the set of accepted requests waiting for a worker;
- a server is a worker thread, process, container or virtual machine;
- service time is CPU, I/O and dependency latency;
- capacity is the number of workers or instances;
- utilisation is the fraction of worker time that is busy.

This mapping makes the model useful beyond web servers. The same structure can
describe database connection pools, background job runners, API gateways and
message consumers. The key managerial insight is that queueing delay is governed
by both the mean load and its variability, and that operating close to 100%
utilisation is incompatible with low latency.

# 4. Data Collection and Input Analysis

## 4.1 Data requirements

The simulation needs two input processes: the arrival process and the service
process. For arrivals, the relevant observations are the timestamps of request
arrivals, from which interarrival times are computed. For service, the relevant
observations are the time each request spends being processed, excluding time
spent waiting in the queue. The analysis also needs the traffic level associated
with each observation, because the project studies three scenarios with
different arrival rates.

## 4.2 Real-world data sources and collection procedure

In a production setting, these data would be collected from:

- **Web-server access logs** (for example Apache or Nginx logs), which provide a
  timestamp for each request and sometimes the response time and status code.
- **Application performance monitoring** (APM) tools, which provide request
  traces, latency distributions and queue or thread-pool metrics.
- **Operating-system and container metrics**, which provide CPU, memory and
  concurrency measurements.
- **Controlled load tests** (for example with k6, JMeter or Locust), which can
  generate known arrival rates and measure service times under controlled
  conditions.
- **Cloud provider metrics**, which provide request counts, latency percentiles
  and instance utilisation.

A practical extraction procedure is:

1. Select a representative peak period and exclude maintenance windows.
2. Parse timestamps into a common time unit (seconds or milliseconds).
3. Remove duplicate records and non-application traffic such as health checks.
4. Compute interarrival times as the difference between consecutive arrival
   timestamps.
5. Estimate service time from server-side request duration, or from
   start/finish log entries; do not use client-side latency, which includes
   network and queueing delay.
6. Segment the data by traffic level (for example by hour or by load-test
   stage).
7. Fit distributions and test goodness of fit.
8. Use the fitted parameters, or the empirical distributions, as simulation
   inputs.

For this mini project a production trace was not available, so the input
dataset is synthetic. This is stated explicitly because the validity of the
conclusions depends on the input assumptions. The synthetic data are not
presented as real measurements.

## 4.3 Synthetic input generation

The dataset contains 1,500 samples: 500 for each traffic level. Each row
contains the scenario label, the target arrival rate, the mean interarrival
time, one sampled interarrival time and one sampled service time. The samples
were drawn with Python's `random.expovariate` function using a fixed seed (42),
so the dataset is reproducible. The same distribution family is used by the
simulation itself. This has two purposes: it verifies that the input analysis
pipeline works, and it allows the fitted parameters to be compared with the
known generating values. It does not substitute for real trace data.

## 4.4 Preprocessing and descriptive analysis

The preprocessing steps were: loading the CSV, checking column types and missing
values, grouping by scenario, and computing count, mean, median, standard
deviation, minimum and maximum for both time variables. The coefficient of
variation (CV = standard deviation / mean) was also computed. For an exponential
distribution the CV should be approximately 1, so this is a simple distribution
check in addition to the histograms.

**Table 3.** Descriptive statistics of the synthetic input data (500 samples per scenario).

| Scenario | Target IAT (s) | Mean IAT (s) | IAT error | IAT SD (s) | Mean ST (s) | ST error | ST SD (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Low (2 req/min) | 30.000 | 32.137 | 7.12% | 34.135 | 10.389 | 3.89% | 10.417 |
| Moderate (4 req/min) | 15.000 | 14.591 | 2.73% | 14.231 | 9.822 | 1.78% | 9.776 |
| High (7 req/min) | 8.571 | 8.840 | 3.13% | 9.563 | 10.457 | 4.57% | 10.883 |

All observed means are within 7.2% of their targets, which is reasonable for
500 samples from a highly variable distribution. The coefficients of variation
range from 0.98 to 1.08, consistent with exponential data. The observed
interarrival standard deviations are close to their means, and the service-time
standard deviations are close to 10 s.

## 4.5 Distribution analysis

Figure 4 shows a histogram of the 500 interarrival times for each scenario with
the theoretical exponential probability density curve overlaid. Figure 5 shows
the service-time histograms for all three scenarios with the common exponential
curve. The histograms follow the characteristic exponential shape: a high
frequency of short times and a long right tail.

![Figure 4. Interarrival-time distributions for the three traffic scenarios. Histograms are normalised to density and compared with the theoretical exponential density; the observed mean is shown as a vertical line.](figures/input_interarrival.png){width=5.8in}

![Figure 5. Service-time distributions for all scenarios. The same exponential distribution with mean 10 s is used for every server, so the three histograms should overlap.](figures/input_service_time.png){width=4.2in}

A Kolmogorov–Smirnov (KS) goodness-of-fit test against the exponential
distribution was also applied. For interarrival times, the test statistics were
$D = 0.0369$ ($p = 0.491$), $D = 0.0258$ ($p = 0.885$) and $D = 0.0274$
($p = 0.836$) for the low, moderate and high scenarios. For service times, the
corresponding statistics were $D = 0.0316$ ($p = 0.690$), $D = 0.0329$
($p = 0.638$) and $D = 0.0216$ ($p = 0.970$). None of the tests rejects the
exponential assumption at the 5% significance level. This is expected because
the data were generated from that distribution, but it confirms that the
analysis pipeline is correct and that a real dataset could be tested in the
same way.

## 4.6 From data to simulation parameters

The simulation uses the target means rather than the sample means: 30 s, 15 s
and 8.571 s for interarrival times, and 10 s for service time. This avoids
propagating sampling error from the input dataset into the experiment and keeps
the scenarios exactly comparable. The input analysis is still valuable because
it documents variability and checks the assumed distribution. In a real study,
the fitted parameters would be estimated from the trace, and their uncertainty
would be propagated into the simulation (for example by fitting a distribution
to bootstrap samples).

## 4.7 Limitations of the input data

The main limitation is that the data are synthetic. They reproduce the assumed
exponential distributions but not the peculiarities of real traffic, such as
burstiness, correlations, daily cycles, heavy tails or priority effects.
Real service times often have a coefficient of variation below or above 1;
real arrivals may be better described by a Markov-modulated or self-similar
process. The model is therefore best interpreted as a controlled laboratory for
the queueing mechanism, not as a validated digital twin of a specific company.
This limitation is revisited in Section 9.3.

# 5. Simulation Design

## 5.1 Choice of simulation technique

Several modelling techniques could be used. Table 4 compares them for this
problem.

**Table 4.** Comparison of candidate modelling techniques.

| Technique | How it works | Strengths | Weaknesses | Fit to this project |
|---|---|---|---|---|
| Analytical queueing | Closed-form M/M/c formulas | Exact, instant, transparent | Requires strong assumptions; little flexibility | Used as baseline and validation |
| Discrete-event simulation | Jumps between timed events; maintains queue and server state | Handles stochasticity, finite horizons, arbitrary logic | Requires careful verification; run time grows with events | **Selected** |
| Monte Carlo simulation | Repeated random sampling of a static model | Simple; good for uncertainty and integrals | Does not naturally represent queue dynamics over time | Not sufficient alone |
| Agent-based modelling | Simulates interacting autonomous agents | Captures heterogeneous behaviour and emergence | More complex; harder to validate for a simple queue | Unnecessary at this scale |

Discrete-event simulation is the natural fit: the system is a queue with timed
state changes, the performance measures are time- and event-based, and the
model must represent finite observation windows and overload. Monte Carlo
sampling is used implicitly for the random inputs and for replication, but it
is not the organising technique. Agent-based modelling would be appropriate if
requests had rich behaviour, learning or interaction, which they do not.

## 5.2 Tool and environment

The simulation is implemented in **Python 3.12** with **SimPy 4.1.2**, an
open-source process-oriented discrete-event simulation library. SimPy provides
the simulation environment, the event queue, the `timeout` mechanism and the
`Resource` abstraction with a configurable capacity. The analysis uses NumPy,
pandas and Matplotlib; the test suite uses pytest.

The alternatives considered were Arena, AnyLogic, MATLAB/Simulink and a custom
event-loop implementation. Python and SimPy were selected because they are free,
scriptable, reproducible, easy to version-control and already familiar to the
author. A graphical tool would have produced a nicer animation but would have
made automated testing and fine-grained output analysis harder. A custom event
loop would have demonstrated more low-level knowledge but would have added
implementation risk without improving the model.

**Table 5.** Software environment used for the experiments.

| Component | Version / role |
|---|---|
| Python | 3.12.4 — execution environment |
| SimPy | 4.1.2 — discrete-event engine and resources |
| NumPy | 2.4.1 — numerical support |
| pandas | 3.0.1 — input-data analysis |
| Matplotlib | 3.10.8 — figures |
| pytest | 8.3.4 — automated verification |
| Operating system | Windows 11 (results are platform-independent) |

## 5.3 Module structure

The code is organised into small modules with one responsibility each:

| Module | Responsibility |
|---|---|
| `simulation/request_generator.py` | Generates Poisson arrivals and starts a request process for each arrival |
| `simulation/server.py` | Implements the request life cycle: acquire server, wait, serve, release, record |
| `simulation/metrics.py` | Stores event records and computes $W_q$, $W$, $X$, $U$, $L_q$ and counts |
| `simulation/experiments.py` | Runs replications, scenarios and the capacity experiment; writes CSV outputs |
| `simulation/grapher.py` | Produces bar charts and the capacity comparison figure |
| `main.py` | Entry point for the full experiment suite |
| `generate_data.py` | Creates the synthetic input dataset |
| `analyze_data.py` | Computes input statistics and distribution figures |
| `make_report_figures.py` | Builds diagrams and additional report figures |
| `tests/` | 52 automated verification and validation tests |

This separation makes the code testable. For example, the metric formulas can
be tested with injected timestamps, independently of the random simulation,
and the multi-server behaviour can be tested without running the full
experiment suite.

## 5.4 Event scheduling and request life cycle

SimPy uses a process-oriented style. A generator function yields timeouts and
resource requests; the environment resumes it when the corresponding event
occurs. The arrival generator is:

```python
def generate_requests(env, server, avg_arrival_interval,
                      avg_service_time, metrics, verbose=True):
    request_id = 1
    while True:
        inter_arrival_time = random.expovariate(1.0 / avg_arrival_interval)
        yield env.timeout(inter_arrival_time)
        env.process(handle_request(env, request_id, server,
                                   avg_service_time, metrics, verbose))
        request_id += 1
```

The request process is:

```python
def handle_request(env, request_id, server, avg_service_time, metrics, verbose=True):
    arrival_time = env.now
    req = server.request()
    metrics.record_arrival(arrival_time, len(server.queue))

    yield req
    service_start_time = env.now
    metrics.record_service_start(service_start_time, len(server.queue))

    service_time = random.expovariate(1.0 / avg_service_time)
    yield env.timeout(service_time)

    metrics.record_completion(env.now)
    metrics.record_request_detail(
        request_id=request_id,
        arrival_time=arrival_time,
        service_start_time=service_start_time,
        completion_time=env.now,
    )
    server.release(req)
```

The key correctness properties are: a request cannot start service before it
arrives; a server serves at most one request at a time; a request cannot
complete before it starts; and the queue is FIFO. These properties are checked
by the test suite rather than assumed.

## 5.5 Randomness, seeds and reproducibility

The simulation uses Python's `random` module. Each replication is initialised
with a seed from the fixed list `[1, 2, ..., 10]`. This gives three useful
properties:

1. **Reproducibility**: running the same configuration with the same seed
   produces exactly the same event sequence.
2. **Independence**: different seeds produce different, statistically
   independent replications.
3. **Common random numbers**: when comparing capacity levels, the same ten
   seeds are used for every level. This reduces the variance of the *difference*
   between configurations, because the same underlying arrival pattern is used
   across configurations.

The last point is a standard variance-reduction technique in simulation
experimentation. It does not eliminate variance, but it makes comparisons
fairer than using unrelated random streams.

## 5.6 Data structures and metrics

For every completed request, the simulation stores a record with the request
identifier, arrival time, service start time, completion time, waiting time,
service time and response time. At the end of a run, the following measures are
computed:

- $\bar{W}_q$: arithmetic mean of the waiting times of completed requests.
- $\bar{W}$: arithmetic mean of the response times of completed requests.
- $X$: completed requests divided by the 60-minute observation window.
- $U$: total busy server time divided by $(T \times c)$, expressed as a
  percentage. For $c$ servers this is the *average utilisation per server*, not
  the sum of utilisations.
- $L_q$: time-weighted average of the queue length. The queue-length history is
  integrated over the observation window.

The distinction between $L_q$ and the total number in the system is important.
For a single server, $L = L_q + U$ (in consistent units). The project reports
$L_q$ because queue length is the quantity most directly related to waiting.

## 5.7 Finite-horizon and censoring effects

A request that is still in the system when the clock reaches 3600 s has not
completed and therefore has no response time. Such requests are counted as
*unfinished* but are not included in the mean waiting-time and response-time
calculations. Under stable traffic this censoring is negligible. Under
overload it is substantial, and the reported mean waiting time is biased
downward because the longest-waiting requests are precisely the ones still in
the queue. This is why the high-traffic single-server results are interpreted
as a transient snapshot and not as a steady-state average. The capacity
comparison and the analytical check make the instability explicit.

## 5.8 Computational cost

A 60-minute run generates roughly 118, 235 or 419 arrivals for the three traffic
levels, so each replication is very fast (well under a second). The full suite
of 30 traffic replications plus 40 capacity replications, the input-data
analysis and the figures completes in a few seconds on a standard laptop. The
50,000-second validation runs are also inexpensive. This leaves ample room for
larger replication counts in future work.

# 6. Model Verification and Validation

## 6.1 Definitions and approach

**Verification** asks whether the model was implemented correctly: does the
code do what the specification says? **Validation** asks whether the model is an
adequate representation of the real system for the intended purpose. The two
questions are different. A model can be correctly implemented but still be a
poor representation of reality.

Verification was performed with automated tests, code inspection and
hand-calculated examples. Validation was performed by comparing the simulation
with M/M/1 and M/M/2 analytical results, checking Little's law, and examining
whether the response of the model to changes in load is qualitatively and
quantitatively plausible.

## 6.2 Automated verification suite

The project contains **52 automated tests**, all of which pass. The tests are
organised into the categories shown in Table 6.

**Table 6.** Verification test categories and what they check.

| Category | Main checks |
|---|---|
| V1 — single-server capacity | Resource capacity is one; no two requests are served simultaneously |
| V2 — FIFO discipline | Service starts in arrival order; arrival times are non-decreasing |
| V3 — arrival distribution | Exponential sample mean and positivity; observed interarrival mean |
| V4 — service distribution | Exponential sample mean and positivity; observed service mean |
| V5 — metric formulas | Known timestamps produce exact hand-calculated values; empty metrics return zeros |
| V6 — time boundary | No event after 3600 s; unfinished count is non-negative; completions never exceed arrivals |
| V7 — random seeds | Same seed reproduces; different seeds differ; all ten seeds are distinct |
| V8 — graph outputs | All expected PNG files exist and are non-trivial in size |
| V9 — request records | Record count, required fields, timing consistency, non-negative waits, unique IDs, CSV schema |
| V10 — multi-server | Capacity limit is respected; more servers reduce waiting; utilisation uses total capacity |
| T1 — M/M/1 low traffic | Four metrics compared with analytical values over 50,000 s |
| T2 — M/M/1 moderate traffic | Four metrics compared with analytical values over 50,000 s |
| T3 — M/M/2 high traffic | Waiting, response and utilisation compared with Erlang-C values over 50,000 s |

The hand-calculated test V5 is particularly useful. It injects three requests
with known timestamps into an otherwise empty `Metrics` object and checks that
the formulas return exactly the expected values (for example, a mean waiting
time of 6.0 s, a mean response time of 16.0 s, 50% utilisation and a time-average
queue length of 0.3). This isolates the formulas from the random simulation and
catches errors that would be hidden by random variation.

Additional checks include: an empty metrics object returns zeros rather than
raising an exception; a request's waiting time plus service time equals its
response time; all timestamps are chronologically consistent; and the CSV output
contains the expected columns.

## 6.3 Validation against analytical results

The analytical validation used long runs of 50,000 simulated seconds, which is
about 14 hours of simulated time. This reduces the Monte Carlo error relative to
a 60-minute run. Table 7 compares the simulation with theory.

**Table 7.** Validation of the simulation against M/M/1 and M/M/2 analytical results (50,000 s, seed 99).

| Scenario | Metric | Analytical | Simulated | Relative error |
|---|---|---:|---:|---:|
| Low, $c=1$, $\rho=0.333$ | $W_q$ (s) | 5.000 | 5.456 | 9.11% |
| | $W$ (s) | 15.000 | 15.535 | 3.56% |
| | $L_q$ | 0.1667 | 0.1882 | 12.94% |
| | $U$ (%) | 33.33 | 34.69 | 4.07% |
| Moderate, $c=1$, $\rho=0.667$ | $W_q$ (s) | 20.000 | 21.615 | 8.07% |
| | $W$ (s) | 30.000 | 31.578 | 5.26% |
| | $L_q$ | 1.333 | 1.453 | 9.00% |
| | $U$ (%) | 66.67 | 66.75 | 0.13% |
| High, $c=2$, $\rho=0.583$ | $W_q$ (s) | 5.158 | 5.315 | 3.05% |
| | $W$ (s) | 15.158 | 15.226 | 0.45% |
| | $L_q$ | 0.6018 | 0.6192 | 2.91% |
| | $U$ (%) | 58.33 | 57.73 | 1.04% |

All relative errors are below 13%, and most are below 9%. The largest error is
for $L_q$ in the low-traffic case, where the absolute value is small (0.17), so
a small absolute difference appears large in percentage terms. Given the
stochastic nature of the simulation, these results provide strong evidence that
the implementation is correct and that the model reproduces the analytical
queueing behaviour.

## 6.4 Little's law consistency

Little's law provides an independent check that does not depend on the
distributional assumptions. For each long validation run, the observed mean
queue length was compared with $\lambda \bar{W}_q$. The results are shown in
Table 8.

**Table 8.** Little's-law consistency check for the long validation runs.

| Scenario | $\lambda$ (req/s) | $\bar{W}_q$ (s) | $\lambda \bar{W}_q$ | Observed $L_q$ | Relative difference |
|---|---:|---:|---:|---:|---:|
| Low, $c=1$ | 0.03333 | 5.456 | 0.1819 | 0.1882 | 3.49% |
| Moderate, $c=1$ | 0.06667 | 21.615 | 1.4410 | 1.4533 | 0.85% |
| High, $c=2$ | 0.11667 | 5.315 | 0.6201 | 0.6192 | 0.15% |

The agreement is excellent. This is a strong internal-consistency check
because the queue-length average is computed from a separate time-weighted
history, while the waiting-time average is computed from per-request records.

## 6.5 Face validity and sensitivity

The model passes several qualitative face-validity checks:

- Waiting time and queue length increase as traffic increases.
- Utilisation increases with traffic and approaches 100% when the system is
  saturated.
- Adding servers reduces waiting time and utilisation per server.
- Throughput approaches the service capacity but cannot exceed it on average.
- The high-traffic single-server case shows growing unfinished work, as
  queueing theory predicts for $\rho > 1$.

These are not formal proofs, but they are important sanity checks. A model that
violated them would be suspect even if its code ran without errors.

## 6.6 Threats to validity

The main threats are:

1. **Input validity.** The input data are synthetic and assume exponential
   interarrival and service times. Real traffic may be burstier or correlated.
2. **Model scope.** Network, database, load-balancer, retry and failure effects
   are excluded. These can dominate real response time.
3. **Finite horizon.** A 60-minute run starts empty and observes a transient.
   The steady-state analytical validation uses much longer runs, but the
   decision experiment is intentionally a peak-hour analysis.
4. **Censoring under overload.** Completed-only averages are biased downward
   when many requests are unfinished.
5. **Statistical precision.** Ten replications give wide confidence intervals
   for waiting time, especially at low traffic. Section 8.5 quantifies this.
6. **Parameter uncertainty.** The mean service time and arrival rates are
   treated as known. In practice they are estimated with error.

These threats do not invalidate the comparative conclusions, but they limit
the precision of absolute predictions. They are discussed again in Section 9.3.

# 7. Experimentation

## 7.1 Experimental objectives

The experiments answer two questions:

1. **Traffic experiment:** how does performance change when the arrival rate
   increases while capacity is fixed at one server?
2. **Capacity experiment:** how does performance change when capacity increases
   while the arrival rate is fixed at the high-traffic level?

The first experiment exposes the congestion effect. The second identifies the
capacity needed to meet the service-level objective.

## 7.2 Traffic experiment design

Three traffic levels were selected to represent low, moderate and high demand:
2, 4 and 7 requests per minute. With a mean service time of 10 s, the traffic
intensities for one server are 0.333, 0.667 and 1.167. The first two are stable;
the third is overloaded. This is deliberate: it shows both the stable regime and
the failure mode that motivates capacity planning.

Each scenario was replicated 10 times with seeds 1–10. Every replication used a
60-minute simulated peak and started from an empty system. The resulting
per-request records were saved so that the analysis can be reproduced and
audited.

## 7.3 Capacity experiment design

The capacity experiment fixes the arrival rate at 7 requests per minute and
varies the number of servers from 1 to 4. The traffic intensities are therefore
1.167, 0.583, 0.389 and 0.292. The same ten seeds are used at every capacity
level (common random numbers), so differences between levels are not caused by
different arrival streams.

**Table 9.** Experimental design.

| Experiment | Factor | Levels | Replications | Horizon | Response measures |
|---|---|---|---:|---:|---|
| Traffic | Arrival rate $\lambda$ | 2, 4, 7 req/min | 10 | 3600 s | $W_q$, $W$, $X$, $U$, $L_q$, counts |
| Capacity | Number of servers $c$ | 1, 2, 3, 4 | 10 | 3600 s | $W_q$, $W$, $X$, $U$, $L_q$, counts |

## 7.4 Replication and confidence intervals

For each configuration, the 10 replication means are averaged. The sample
standard deviation $s$ and the 95% confidence interval are computed as

$$\bar{x} \pm t_{0.975,\,n-1}\frac{s}{\sqrt{n}},$$

where $n=10$ and $t_{0.975,9}=2.262$. The confidence interval describes the
uncertainty of the estimated mean, not the spread of individual requests. The
spread of individual request times is much larger, as the queue-length and
percentile results show.

The relative precision of an estimate is the confidence-interval half-width
divided by the mean. For waiting time at low traffic, the half-width is about
3.0 s on a mean of 5.98 s, or about 50%. This is wide. Section 8.5 estimates
the number of replications needed for a target precision of ±10%.

## 7.5 Experimental procedure

The full experiment is executed with `python main.py`. The procedure is:

1. Seed the random-number generator for each replication.
2. Create a SimPy environment, a `Metrics` object and a `Resource` with the
   required capacity.
3. Start the arrival generator.
4. Run the environment until the 3600-second horizon.
5. Extract the metrics and, for the traffic experiment, the per-request records.
6. Repeat steps 1–5 for all seeds in the configuration.
7. Compute the mean, standard deviation and confidence interval.
8. Write the run-level and summary CSV files.
9. Generate the comparison charts.

The input-data pipeline is executed separately with `python generate_data.py`
and `python analyze_data.py`. The report figures are built with
`python make_report_figures.py`. The test suite is executed with
`python -m pytest tests -q`.

## 7.6 Controls for fairness and reproducibility

Several controls make the comparison fair:

- **Fixed horizon:** every replication runs for exactly 3600 s.
- **Fixed service distribution:** every server has the same mean service time.
- **Common random numbers:** capacity levels share the same seeds.
- **Identical warm-up:** every run starts empty.
- **Recorded raw data:** all per-run metrics are written to CSV, so summary
  values can be recomputed independently.
- **Automated tests:** the code is checked before the experiments are trusted.
- **Version-controlled code and fixed seeds:** the experiment can be repeated
  exactly.

One caveat is that the random service-time draws are consumed in event order,
so changing the number of servers changes which random draw is assigned to
which request. Common random numbers therefore reduce but do not eliminate
configuration-to-configuration noise. This is normal in stochastic simulation
and is why confidence intervals are reported.

# 8. Results and Analysis

## 8.1 Traffic experiment results

Table 10 summarises the three traffic scenarios. Each value is the mean of ten
independent 60-minute replications; the number after ± is the 95% confidence
interval half-width.

**Table 10.** Traffic experiment results (mean ± 95% CI, 10 replications per scenario).

| Metric | Low (2 req/min) | Moderate (4 req/min) | High (7 req/min) |
|---|---:|---:|---:|
| Mean waiting time $W_q$ (s) | 5.98 ± 3.01 | 17.64 ± 4.57 | 275.13 ± 68.56 |
| Mean response time $W$ (s) | 16.27 ± 3.50 | 27.69 ± 4.99 | 285.11 ± 68.82 |
| Throughput $X$ (req/min) | 1.965 ± 0.131 | 3.895 ± 0.187 | 5.907 ± 0.224 |
| Server utilisation $U$ (%) | 33.82 ± 3.91 | 65.24 ± 4.73 | 98.03 ± 1.30 |
| Average queue length $L_q$ | 0.201 ± 0.114 | 1.162 ± 0.314 | 32.714 ± 9.191 |
| Arrived requests | 118.3 ± 7.9 | 235.3 ± 11.3 | 419.0 ± 14.4 |
| Completed requests | 117.9 ± 7.9 | 233.7 ± 11.2 | 354.4 ± 13.4 |
| Unfinished requests | 0.4 ± 0.5 | 1.6 ± 1.3 | 64.6 ± 20.7 |

The arrival counts confirm that the generator produced the intended load:
118.3 arrivals in 60 minutes is 1.97 requests per minute, 235.3 is 3.92 and
419.0 is 6.98. The small differences from the targets are normal sampling
variation.

At low traffic, the system is stable and lightly loaded. Utilisation is 33.8%,
the queue is usually empty, and the mean waiting time is about 6 s. The
analytical M/M/1 prediction is 5 s, and the long-run validation in Table 7
agrees to within 9%. The 60-minute estimate is slightly higher because of
sampling variation; its confidence interval is wide.

At moderate traffic, utilisation rises to 65.2% and the mean waiting time to
17.6 s. The analytical prediction is 20 s. The queue now has a visible
time-average length of 1.16 requests, and occasional bursts produce waits much
longer than the mean. The system is still stable, but it is entering the region
where small load increases cause large delay increases.

At high traffic with one server, the offered load exceeds capacity:
$\rho = 1.167$. Utilisation is 98.0%, the queue averages 32.7 requests, and the
mean waiting time of completed requests is 275 s. This number understates the
true congestion because 64.6 requests (15.4% of arrivals) had not completed by
the end of the hour and are excluded from the completed-request average.
Throughput is 5.91 requests per minute, close to the one-server service capacity
of 6 per minute, but below the 7 per minute arrival rate. The difference
accumulates as unfinished work. The system is not in steady state; the queue
would continue to grow if the run were extended.

The progression from low to moderate to high is strongly non-linear. Waiting
time rises by a factor of about 2.9 when the arrival rate doubles from 2 to 4,
and then explodes when the arrival rate rises from 4 to 7 and the system becomes
overloaded. Utilisation rises from 34% to 65% to 98%. This is the central
queueing insight: performance is not proportional to load, and the last part of
the capacity envelope is the most expensive in latency terms.

![Figure 6. Average waiting time by traffic scenario. Waiting time grows non-linearly as utilisation approaches saturation.](figures/traffic_waiting.png){width=5.0in}

![Figure 7. Average response time by traffic scenario. Response time includes both waiting and service.](figures/traffic_response.png){width=5.0in}

![Figure 8. Throughput by traffic scenario. Throughput saturates near the service capacity and cannot keep up with the 7 req/min demand when only one server is available.](figures/traffic_throughput.png){width=5.0in}

![Figure 9. Server utilisation by traffic scenario. The high-traffic case runs at 98% utilisation, leaving almost no headroom.](figures/traffic_utilization.png){width=5.0in}

![Figure 10. Average queue length by traffic scenario. The queue grows sharply once the arrival rate exceeds the service capacity.](figures/traffic_queue.png){width=5.0in}

## 8.2 Capacity experiment results

Table 11 shows the effect of adding servers while holding the arrival rate at
7 requests per minute.

**Table 11.** Capacity experiment results (mean ± 95% CI, 10 replications per configuration, 7 req/min).

| Metric | 1 server | 2 servers | 3 servers | 4 servers |
|---|---:|---:|---:|---:|
| Mean waiting time $W_q$ (s) | 275.13 ± 68.56 | 4.76 ± 1.35 | 0.67 ± 0.20 | 0.08 ± 0.04 |
| Mean response time $W$ (s) | 285.11 ± 68.82 | 14.68 ± 1.55 | 10.77 ± 0.44 | 10.07 ± 0.36 |
| Throughput $X$ (req/min) | 5.907 ± 0.224 | 6.922 ± 0.228 | 7.083 ± 0.252 | 6.978 ± 0.157 |
| Utilisation per server $U$ (%) | 98.03 ± 1.30 | 57.27 ± 3.01 | 39.70 ± 1.65 | 29.04 ± 0.90 |
| Average queue length $L_q$ | 32.714 ± 9.191 | 0.560 ± 0.184 | 0.080 ± 0.026 | 0.009 ± 0.005 |
| Completed requests | 354.4 ± 13.4 | 415.3 ± 13.7 | 425.0 ± 15.1 | 418.7 ± 9.4 |
| Unfinished requests | 64.6 ± 20.7 | 1.4 ± 1.3 | 0.8 ± 0.6 | 1.2 ± 0.9 |

The improvement from one to two servers is dramatic. Waiting time falls from
275 s to 4.76 s, a reduction of about 98%. Response time falls from 285 s to
14.7 s, and unfinished work falls from 64.6 requests to 1.4. Throughput rises
from 5.91 to 6.92 requests per minute, close to the demand of 7. Utilisation per
server falls to 57%, leaving room for bursts.

The two-server result agrees closely with the M/M/2 analytical prediction of
$W_q = 5.16$ s and $W = 15.16$ s (Table 7). The small difference is consistent
with the finite 60-minute horizon and sampling error.

Adding a third server reduces waiting time further, to 0.67 s, and raises
throughput to 7.08 requests per minute. Utilisation per server falls to 40%.
The marginal benefit in waiting time is large in relative terms but small in
absolute terms: the system was already meeting the 30-second objective with two
servers. The fourth server reduces waiting time to 0.08 s, but utilisation per
server falls to 29% and the additional capacity is mostly idle. The slight
non-monotonicity in completed requests (418.7 for four servers versus 425.0 for
three) is within the confidence intervals and reflects different assignments of
random service times near the end of the horizon; it is not evidence that four
servers are worse.

![Figure 11. Effect of server capacity under high traffic. The top-left panel shows waiting time against the 30-second service-level target; the other panels show response time, throughput and utilisation.](figures/capacity_comparison.png){width=5.8in}

## 8.3 Queue dynamics and individual request behaviour

Averages hide the time dimension. Figure 12 shows the queue length over time for
a single high-traffic, one-server run, together with cumulative arrivals and
completions. The queue does not stay near its average: it alternates between
periods of low occupancy and long busy periods. The cumulative curves separate
steadily after the first few minutes, which is the signature of an overloaded
system. In this run the queue reached 57 requests, the 95th percentile waiting
time was 437 s, the maximum wait was 469 s, and 56 requests were unfinished at
the end of the hour.

![Figure 12. Queue length and cumulative arrivals/completions for a representative high-traffic, one-server replication (seed 1). The widening gap between arrivals and completions shows that demand exceeds capacity.](figures/queue_dynamics.png){width=5.8in}

Figure 13 shows the same phenomenon at the level of individual requests. Each
horizontal bar is a request. The grey segment is time spent waiting; the blue
segment is service. Early requests are served almost immediately. As the run
progresses, the grey segments lengthen and overlap, because many requests are
waiting while only one is being served. This visualises the FIFO queue directly
and explains why the mean waiting time is dominated by a subset of requests
that experience very long delays.

![Figure 13. Per-request waiting (grey) and service (blue) times for the first 40 requests of a high-traffic replication. Waiting dominates as the queue builds.](figures/gantt_high_traffic.png){width=5.8in}

## 8.4 Service-level and cost analysis

Table 12 combines the capacity results with the illustrative service-level
objective and a simple cost proxy. The cost proxy is *server-hours per 1,000
completed requests*, computed as $c \times 1000 / \text{completed requests}$.
It ignores fixed costs, licensing, energy and SLA penalties, but it captures the
main capacity trade-off: more servers raise the cost of delivering the same
workload.

**Table 12.** Service-level assessment and cost proxy for the high-traffic load.

| Configuration | $W_q$ (s) | Unfinished (%) | Meets 30 s and 98%? | Server-hours / 1,000 completed | Relative cost |
|---|---:|---:|---|---:|---:|
| 1 server | 275.13 | 15.4 | No | 2.82 (not sustainable) | — |
| 2 servers | 4.76 | 0.33 | **Yes** | 4.82 | 1.00 |
| 3 servers | 0.67 | 0.19 | Yes | 7.06 | 1.47 |
| 4 servers | 0.08 | 0.29 | Yes | 9.55 | 1.98 |

The one-server configuration fails both parts of the objective: its mean wait is
far above 30 s and 15.4% of requests are unfinished. The 2.82 server-hours per
1,000 completed requests is therefore misleading, because it is achieved by
deferring work indefinitely rather than by delivering it. Two servers meet the
objective with a comfortable margin: the mean wait is 4.76 s, only 0.33% of
requests are unfinished, and utilisation per server is 57%. Three servers meet
the objective with more headroom but cost 47% more per completed request.
Four servers nearly double the cost of two servers for a marginal latency gain.

**Recommendation:** deploy **two servers** as the minimum for a sustained peak
of 7 requests per minute. If traffic is expected to grow, or if the service must
survive bursts and instance failures without violating the objective, deploy
**three servers**. A fourth server is not justified by this workload.

The recommendation can be expressed in terms of headroom. Two servers have a
combined service capacity of 12 requests per minute. Keeping utilisation at or
below 70% for stability implies a sustainable arrival rate of at most
$0.7 \times 12 = 8.4$ requests per minute, about 20% above the observed peak.
Three servers support up to $0.7 \times 18 = 12.6$ requests per minute, about
80% above the peak. This is a more useful planning statement than a single
server count, because it connects capacity to a utilisation policy.

## 8.5 Statistical precision

The confidence intervals in Tables 10 and 11 show that ten replications are
enough to establish the qualitative conclusions but not to pin down waiting
times precisely. Table 13 estimates the number of replications needed to obtain
a 95% confidence interval of ±10% of the mean, using

$$n \ge \left(\frac{t_{0.975,n-1}\,s}{\epsilon\,\bar{x}}\right)^2,$$

with $\epsilon = 0.10$ and the observed standard deviation and mean.

**Table 13.** Replications required for ±10% precision on mean waiting time (95% confidence).

| Configuration | Observed mean (s) | Observed SD (s) | Replications for ±10% |
|---|---:|---:|---:|
| Low traffic, 1 server | 5.98 | 4.21 | 254 |
| Moderate traffic, 1 server | 17.64 | 6.39 | 68 |
| High traffic, 1 server | 275.13 | 95.85 | 63 |
| High traffic, 2 servers | 4.76 | 1.89 | 81 |

Waiting time is inherently noisy because it is dominated by the tail of the
queue-length distribution. Throughput and utilisation are much more precise:
their relative confidence half-widths are below 7% for every traffic scenario.
A practical study that needs accurate waiting-time estimates should therefore
use at least 60–80 replications for the peak scenarios, and more than 200 for
low-traffic waiting time. The 10-replication design used here is appropriate
for a mini project and for comparative conclusions, but it should not be used
to quote a precise absolute latency without a wider interval.

## 8.6 Interpretation and implications for software engineering

The results support several practical conclusions.

**Utilisation is not a goal.** The one-server high-traffic case runs at 98%
utilisation, which looks efficient but delivers a mean wait of 275 s and leaves
15% of work unfinished. A useful operating policy is to keep average utilisation
well below saturation—often 60–70%—so that bursts can be absorbed. The exact
threshold depends on the service-level objective and on the variability of the
workload.

**Queueing delay is non-linear.** Doubling traffic from 2 to 4 requests per
minute roughly triples waiting time, and increasing it to 7 minutes makes the
system unstable. Capacity planning based on linear extrapolation would badly
underestimate the required servers. Analytical or simulation models are needed
to capture the curve.

**Variability matters as much as the mean.** The mean service time is 10 s, but
service times range from near zero to more than 70 s in the input data. This
variability, combined with Poisson arrivals, produces long queues even when the
mean load is below capacity. Reducing variability (for example by caching,
faster dependencies or admission control) can improve latency without adding
servers.

**Adding one server can be transformative.** Moving from one to two servers
changes the high-traffic regime from unstable to stable. This is a consequence
of the utilisation dropping from 117% of capacity to 58%. In practical terms,
the second server is not a marginal improvement; it is the difference between a
system that works and one that does not.

**Monitor the right metrics.** Mean response time alone can hide severe tail
latency. The queue-length timeline and the 95th-percentile waiting time show
that some requests wait more than 400 s even though the mean is 275 s. Production
monitoring should track queue depth, utilisation, completion rate and tail
latency, not only the average.

**Autoscaling needs headroom and time.** A reactive autoscaler that adds a
server only after utilisation reaches 95% will already be in the unstable
region. The model suggests scaling before utilisation exceeds about 70%, and
keeping at least one server of headroom for bursts. It also highlights the cost
of over-provisioning: the fourth server adds almost no useful throughput.

## 8.7 Comparison with the literature

The results are consistent with classical queueing theory and with standard
simulation texts. Law [1] and Banks et al. [2] emphasise that simulation output
is a random variable and must be reported with confidence intervals, which is
why the experiment uses replications and CIs rather than single runs. Kleinrock
[3] and Gross et al. [4] derive the M/M/1 and M/M/c formulas used for validation.
Menascé et al. [7] and Harchol-Balter [11] discuss the practical implications
for computer-system capacity planning: utilisation near saturation produces
disproportionate delay, and variability is a first-class design concern. The
project's contribution is to apply these ideas end-to-end to a software service,
with a reproducible implementation, automated verification and an explicit
capacity decision.

# 9. Conclusion

## 9.1 Summary of findings

This project modelled a web server as an M/M/c queue and implemented a
reproducible discrete-event simulation in Python/SimPy. The main findings are:

1. **Low traffic is comfortable.** At 2 requests per minute, one server runs at
   about 34% utilisation and delivers a mean wait of about 6 s and a mean
   response time of about 16 s. The analytical M/M/1 prediction is 5 s and 15 s.
2. **Moderate traffic is still stable but latency rises.** At 4 requests per
   minute, utilisation is about 65%, the mean wait is about 18 s, and the mean
   response time is about 28 s. The system is approaching the steep part of the
   delay curve.
3. **High traffic overloads one server.** At 7 requests per minute, the offered
   load is 117% of capacity. Utilisation is 98%, the mean wait is 275 s, the
   queue averages 33 requests, and 15% of requests are unfinished after an hour.
   This is not a sustainable operating point.
4. **Two servers restore stability.** At the same high traffic, two servers
   reduce the mean wait to 4.76 s, the mean response time to 14.7 s, and
   unfinished work to 0.3%. The configuration meets the illustrative 30-second
   waiting-time objective and the 98% completion objective.
5. **A third server adds headroom, not necessity.** Three servers reduce the
   mean wait to 0.67 s but increase the cost proxy by 47%. A fourth server
   nearly doubles the cost of two servers for a negligible latency gain.
6. **The model is verified and validated.** All 52 automated tests pass, and
   the simulation agrees with M/M/1 and M/M/2 analytical results within 13% on
   long runs. Little's law holds within 3.5%.

## 9.2 Recommendations

For the studied service and peak:

- Deploy **two servers** as the minimum capacity for 7 requests per minute.
- Use **three servers** if traffic is expected to grow by more than about 20%,
  or if high availability and burst absorption are required.
- Do not operate a single server at this peak. It is mathematically unstable
  and fails the service-level objective.
- Keep average utilisation at or below about 70% as an operating policy.
- Monitor queue depth, utilisation, throughput and tail latency, not only mean
  response time.
- Re-estimate the arrival and service distributions from production data
  before making a larger capital decision.

## 9.3 Limitations

The study has several limitations:

1. **Synthetic input data.** The input dataset is generated from assumed
   exponential distributions rather than collected from a production server.
   The model is therefore a demonstration of method and mechanism, not a
   calibrated digital twin of a specific service.
2. **Exponential assumptions.** Real service times and arrivals may be bursty,
   correlated or heavy-tailed. The exponential assumption is a useful first
   approximation but can understate tail latency.
3. **Single service tier.** The model excludes network, load-balancer, database,
   cache and client effects. In a real system these can be the dominant source
   of delay.
4. **No failures or autoscaling.** Servers never fail, and capacity is fixed for
   the duration of a run. Real autoscaling has delays, cold starts and
   instability.
5. **Unbounded queue.** The model allows unlimited waiting. Real systems have
   timeouts, queue limits and load shedding, which change the performance
   profile and convert delay into errors.
6. **Finite horizon and censoring.** The 60-minute peak starts from an empty
   system and ends with unfinished work under overload. Completed-request
   averages are biased downward when the system is saturated.
7. **Statistical precision.** Ten replications give wide confidence intervals
   for waiting time, particularly at low traffic.
8. **No formal cost model.** The cost proxy ignores fixed costs, licensing,
   energy, SLA penalties and the business cost of downtime.

These limitations qualify the absolute numbers but not the main comparative
conclusions, which are consistent with queueing theory and with the validation
experiments.

## 9.4 Future work

Several extensions would strengthen the model:

- **Calibrate with real data.** Extract interarrival and service times from
  access logs and APM traces, fit distributions, and validate the model against
  observed latency percentiles.
- **Use empirical or heavy-tailed distributions.** Replace the exponential
  service assumption with a fitted lognormal, Pareto or phase-type distribution
  and study the effect on tail latency.
- **Model a multi-tier system.** Add a load balancer, application servers, a
  database connection pool and a cache, with feedback and dependencies.
- **Add priorities and deadlines.** Model interactive, batch and background
  requests with different service classes and scheduling policies.
- **Add failures and autoscaling.** Model server failures, restarts, health
  checks and delayed scaling decisions.
- **Model admission control and timeouts.** Study load shedding, bounded queues
  and retries, including the risk of retry storms.
- **Optimise cost explicitly.** Replace the simple cost proxy with a full
  cost model that includes instance prices, SLA penalties and energy.
- **Use variance reduction and larger experiments.** Apply common random
  numbers more systematically, antithetic variates or importance sampling, and
  run enough replications for tight confidence intervals.
- **Build an interactive dashboard.** Let a user change arrival rate, service
  time and capacity and see the predicted performance immediately.

## 9.5 Reflection

The project shows that simulation is not only a way to compute numbers; it is a
way to structure a performance argument. The most valuable steps were often the
least glamorous: writing down assumptions, defining metrics precisely, checking
formulas by hand, and testing the code. The analytical baseline was essential
because it provided an independent reference; without it, a plausible-looking
simulation could easily be wrong. The capacity experiment was essential because
it converted a descriptive result ("the server is slow") into a decision ("use
two servers, and three if growth exceeds about 20%"). This combination of
theory, implementation, verification and designed experimentation is the core
of simulation and modelling in software engineering.

# References

[1] Law, A. M. (2015). *Simulation Modeling and Analysis* (5th ed.).
McGraw-Hill Education.

[2] Banks, J., Carson, J. S., Nelson, B. L., & Nicol, D. M. (2010).
*Discrete-Event System Simulation* (5th ed.). Pearson.

[3] Kleinrock, L. (1975). *Queueing Systems, Volume 1: Theory*. Wiley.

[4] Gross, D., Shortle, J. F., Thompson, J. M., & Harris, C. M. (2008).
*Fundamentals of Queueing Theory* (4th ed.). Wiley.

[5] SimPy Development Team. (2024). *SimPy Documentation* (Version 4.1).
https://simpy.readthedocs.io/

[6] Python Software Foundation. (2024). *Python 3.12 Documentation*.
https://docs.python.org/3.12/

[7] Menascé, D. A., Almeida, V. A. F., & Dowdy, L. W. (2004).
*Performance by Design: Computer Capacity Planning by Example*. Prentice Hall.

[8] Jain, R. (1991). *The Art of Computer Systems Performance Analysis:
Techniques for Experimental Design, Measurement, Simulation, and Modeling*.
Wiley.

[9] Little, J. D. C. (1961). A proof for the queuing formula: $L = \lambda W$.
*Operations Research*, 9(3), 383–387.

[10] Erlang, A. K. (1917). Solution of some problems in the theory of
probabilities of significance in automatic telephone exchanges.
*Post Office Electrical Engineers' Journal*, 10, 189–197.

[11] Harchol-Balter, M. (2013). *Performance Modeling and Design of Computer
Systems: Queueing Theory in Action*. Cambridge University Press.

[12] Fielding, R. T. (2000). *Architectural Styles and the Design of
Network-based Software Architectures*. PhD dissertation, University of
California, Irvine.

# 10. Documentation and Appendices

## 10.1 Deliverables and repository structure

The project repository contains the complete simulation model, the input-data
pipeline, the test suite, the raw result files, the figures and this report.
Table 14 maps the artifacts to their purpose.

**Table 14.** Project artifacts and their purpose.

| Path | Purpose |
|---|---|
| `main.py` | Runs the full traffic and capacity experiments and generates charts |
| `simulation/` | Simulation package: arrivals, server process, metrics, experiments, graphing |
| `tests/` | 52 automated verification and validation tests |
| `generate_data.py` | Generates the synthetic input dataset |
| `analyze_data.py` | Produces input statistics and distribution figures |
| `make_report_figures.py` | Builds conceptual diagrams and additional report figures |
| `data/synthetic_input_data.csv` | 1,500 input samples (500 per traffic level) |
| `analysis/statistics_summary.csv` | Descriptive statistics for the input data |
| `results/request_details.csv` | Per-request timing records for all traffic replications |
| `results/scenario_runs.csv` | Run-level metrics for the traffic experiment |
| `results/scenario_summary.csv` | Mean, SD and 95% CI for the traffic experiment |
| `results/capacity_runs.csv` | Run-level metrics for the capacity experiment |
| `results/capacity_summary.csv` | Mean, SD and 95% CI for the capacity experiment |
| `results/*.png` | Traffic and capacity charts |
| `report/REPORT.md` | Markdown source of this report |
| `report/Web_Server_Simulation_Report.docx` | Formatted Word version of this report |
| `README.md` | User manual and project overview |

## 10.2 Reproducibility

The complete workflow can be reproduced from a clean checkout with the
following commands (Windows PowerShell syntax; the Python commands are
cross-platform):

```text
python -m pip install -r requirements.txt
python generate_data.py
python analyze_data.py
python main.py
python make_report_figures.py
python -m pytest tests -q
python build_report.py
```

`build_report.py` converts `report/REPORT.md` to the Word report, adds page
numbers and updates the table of contents. All random seeds are fixed, so the
numerical results are reproducible. Absolute runtimes depend on the machine,
but the full suite completes in a few seconds on a standard laptop.

## 10.3 Appendix A — User manual

### A.1 Prerequisites

- Python 3.10 or newer (the project was tested with Python 3.12.4).
- `pip` for installing dependencies.
- A terminal (PowerShell, Command Prompt or a Unix shell).

### A.2 Installation

```text
cd web-server-simulation
python -m pip install -r requirements.txt
```

The dependencies are SimPy, NumPy, Matplotlib, pandas and pytest. The report
builder additionally uses pypandoc, pypandoc_binary and python-docx.

### A.3 Running the full experiment

```text
python main.py
```

This runs:

- the three traffic scenarios, 10 replications each,
- the four capacity levels, 10 replications each,
- the CSV exports,
- all comparison charts.

Expected console output includes a table for each scenario, a comparison table,
the capacity table and a list of saved files. The run takes a few seconds.

### A.4 Running a single verbose simulation

In `main.py`, set `RUN_EXPERIMENTS = False` and run `python main.py`. The
simulation then prints the arrival, service start and completion of every
request for a single 60-minute run. This is useful for debugging and for
understanding the event sequence.

### A.5 Regenerating the input data and analysis

```text
python generate_data.py
python analyze_data.py
```

The first command writes `data/synthetic_input_data.csv`; the second writes
`analysis/statistics_summary.csv` and the two input-distribution figures.

### A.6 Running the tests

```text
python -m pytest tests -q
```

All 52 tests should pass. To see the test names, use `-v`. To run only the
capacity tests, use `python -m pytest tests/test_capacity.py -v`.

### A.7 Building the report

```text
python build_report.py
```

This creates `report/Web_Server_Simulation_Report.docx`. The Word document is
generated from `report/REPORT.md`; open it in Word to update the table of
contents if Word does not update it automatically.

### A.8 Changing the model parameters

The main parameters are defined near the top of `simulation/experiments.py`:

- `AVG_SERVICE_TIME`: mean service time in seconds (default 10).
- `SIM_DURATION`: simulated horizon in seconds (default 3600).
- `NUM_RUNS` and `SEEDS`: number of replications and their seeds.
- `SCENARIOS`: list of (label, mean interarrival time) pairs.
- `CAPACITY_LEVELS`: server counts for the capacity experiment.

To add a traffic scenario, append a `(label, mean_interarrival_time)` pair to
`SCENARIOS`. To add a capacity level, append an integer to `CAPACITY_LEVELS`.
The charts use the order of the lists.

### A.9 Troubleshooting

- **`ModuleNotFoundError: simpy`** — install the dependencies with
  `python -m pip install -r requirements.txt`.
- **Missing PNG files** — run `python main.py` before the tests; some tests
  check that the charts exist.
- **`ModuleNotFoundError: docx` when building the report** — install the report
  dependencies: `python -m pip install pypandoc pypandoc_binary python-docx`.
- **Matplotlib display errors** — the project forces the non-interactive `Agg`
  backend, so no display is required.
- **Different numbers** — check that the seeds and parameters have not been
  changed. The results are reproducible only with the same seeds.

### A.10 Extending the model

The cleanest extension points are:

- Add a new distribution in `simulation/server.py` or
  `simulation/request_generator.py`.
- Add a new metric in `simulation/metrics.py` and include it in `get_results`.
- Add a new experiment in `simulation/experiments.py`.
- Add a new chart in `simulation/grapher.py`.
- Add tests in `tests/`.

Because the metrics and experiments are separated, a new metric can be tested
with injected timestamps before it is used in a random simulation.

## 10.4 Appendix B — Code and data dictionary

### B.1 Request record fields

Each row in `results/request_details.csv` contains:

| Field | Meaning |
|---|---|
| `scenario` | Traffic scenario label |
| `replication` | Replication number (1–10) |
| `request_id` | Request number within the replication |
| `arrival_time` | Simulated arrival time (s) |
| `service_start_time` | Simulated service start time (s) |
| `completion_time` | Simulated completion time (s) |
| `waiting_time` | `service_start_time - arrival_time` (s) |
| `service_time` | `completion_time - service_start_time` (s) |
| `response_time` | `completion_time - arrival_time` (s) |

### B.2 Run-level metric fields

The files `results/scenario_runs.csv` and `results/capacity_runs.csv` contain:

| Field | Meaning |
|---|---|
| `avg_waiting_time` | Mean waiting time of completed requests (s) |
| `avg_response_time` | Mean response time of completed requests (s) |
| `throughput` | Completed requests per minute |
| `server_utilization` | Average utilisation per server (%) |
| `avg_queue_length` | Time-average number of waiting requests |
| `arrived` | Requests that arrived during the run |
| `completed` | Requests that completed during the run |
| `unfinished` | Arrived minus completed |

### B.3 Summary files

`results/scenario_summary.csv` and `results/capacity_summary.csv` are in long
format with one row per (configuration, metric) pair. Each row contains the
mean, sample standard deviation and 95% confidence-interval half-width. This
makes it easy to recompute the report tables or to plot error bars.

### B.4 Implementation notes

- The queue-length average is computed by integrating the queue-length history
  over the simulation horizon, not by averaging the queue lengths observed at
  arrival instants. The two are not the same.
- For multi-server runs, per-request records are used to compute response time
  and utilisation. This avoids incorrectly pairing completion order with
  arrival order when servers finish out of order.
- The utilisation denominator is $T \times c$, so the reported utilisation is
  the average utilisation of one server, not the sum across servers.
- The capacity experiment uses common random seeds, but the service-time draws
  are consumed in event order, so the configurations are not perfectly
  synchronised. Confidence intervals are therefore reported.

## 10.5 Appendix C — Detailed result tables

### C.1 Input-data statistics

The full statistics are in `analysis/statistics_summary.csv`. Key values are
reproduced in Table 3. The KS test results are:

| Scenario | IAT KS $D$ | IAT $p$ | ST KS $D$ | ST $p$ |
|---|---:|---:|---:|---:|
| Low | 0.0369 | 0.491 | 0.0316 | 0.690 |
| Moderate | 0.0258 | 0.885 | 0.0329 | 0.638 |
| High | 0.0274 | 0.836 | 0.0216 | 0.970 |

### C.2 Long-run validation details

The long-run validation used seed 99 and a horizon of 50,000 s. The detailed
values are in Table 7. The simulation completed 1,721 requests in the low case,
3,350 in the moderate case and 5,825 in the high two-server case. The
corresponding arrival counts were 1,722, 3,357 and 5,825. The small differences
are requests that were in the system at the end of the horizon.

### C.3 Replication-level data

The complete replication-level data are in `results/scenario_runs.csv` (30 rows)
and `results/capacity_runs.csv` (40 rows). The per-request data are in
`results/request_details.csv` (7,060 rows for the traffic experiment). These
files allow an examiner or reviewer to recompute every average in this report.

### C.4 Test execution

The test suite was executed with:

```text
python -m pytest tests -q
```

Result: **52 passed**. The tests cover single-server and multi-server
behaviour, FIFO order, distribution sampling, metric formulas, time boundaries,
seed reproducibility, request-record integrity, graph generation and analytical
validation.

### C.5 Note on reproducibility

All results in this report were generated from the code and seeds in the
repository. Re-running the commands in Section 10.2 reproduces the CSV files,
the charts and the numerical tables. Small differences in the last decimal
place may occur if library versions differ; the qualitative conclusions are
robust to such differences.


