"""
make_report_figures.py
----------------------
Builds every figure used in the project report:

  report/figures/architecture.png        system / conceptual model
  report/figures/process_flow.png        request life-cycle flowchart
  report/figures/uml_classes.png         UML-style class overview
  report/figures/queue_dynamics.png      queue length + cumulative counts
  report/figures/gantt_high_traffic.png  per-request wait/service timeline

It also copies the charts produced by main.py, generate_data.py and
analyze_data.py into report/figures/ using descriptive file names.

Run from the project root:
    python make_report_figures.py
"""

import os
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon

from simulation.experiments import run_one_scenario, CAPACITY_TRAFFIC_INTERVAL

RESULTS_DIR = "results"
ANALYSIS_DIR = "analysis"
FIGURE_DIR = os.path.join("report", "figures")

BLUE = "#4C72B0"
GREEN = "#55A868"
RED = "#C44E52"
GREY = "#6C757D"
LIGHT_BLUE = "#DCE6F2"
LIGHT_GREEN = "#DFF0E3"
LIGHT_RED = "#F7DDDD"
LIGHT_GREY = "#EEF1F4"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _box(ax, x, y, w, h, text, facecolor=LIGHT_BLUE, edgecolor=BLUE,
         fontsize=10, bold=False, rounded=0.8):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.25,rounding_size={rounded}",
        linewidth=1.4, edgecolor=edgecolor, facecolor=facecolor,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fontsize, fontweight="bold" if bold else "normal",
            wrap=True)


def _arrow(ax, start, end, color=GREY, style="-|>", lw=1.5, label=None,
           label_offset=(0, 3)):
    arrow = FancyArrowPatch(
        start, end, arrowstyle=style, mutation_scale=16,
        linewidth=lw, color=color, shrinkA=2, shrinkB=2,
    )
    ax.add_patch(arrow)
    if label:
        mx = (start[0] + end[0]) / 2 + label_offset[0]
        my = (start[1] + end[1]) / 2 + label_offset[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=8,
                color=color, bbox=dict(boxstyle="round,pad=0.2", fc="white",
                                       ec="none", alpha=0.9))


def _blank_axes(figsize, xlim=(0, 120), ylim=(0, 80)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis("off")
    return fig, ax


def _save(fig, name):
    path = os.path.join(FIGURE_DIR, name)
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  Saved: {path}")


# ---------------------------------------------------------------------------
# Diagram 1 — system / conceptual model
# ---------------------------------------------------------------------------

def draw_architecture():
    fig, ax = _blank_axes((13, 6.2), xlim=(0, 128), ylim=(0, 78))

    ax.text(64, 74, "Conceptual Model of the Web-Server Queueing System",
            ha="center", va="center", fontsize=14, fontweight="bold")

    _box(ax, 3, 42, 22, 17,
         "Client population\n\nRequests arrive as a\nPoisson process\n(rate $\\lambda$)",
         facecolor=LIGHT_GREY, edgecolor=GREY, fontsize=9.5)

    _box(ax, 34, 42, 25, 17,
         "FIFO waiting queue\n\nUnbounded, first-come\nfirst-served\n(queue length $L_q$)",
         facecolor=LIGHT_BLUE, edgecolor=BLUE, fontsize=9.5)

    _box(ax, 68, 38, 27, 25,
         "Web server pool\n\n$c$ identical servers\nService time $\\sim$ Exp($\\mu$)\n"
         "mean = 10 s\n(utilisation $U$)",
         facecolor=LIGHT_GREEN, edgecolor=GREEN, fontsize=9.5)

    _box(ax, 104, 42, 21, 17,
         "Completed\nrequests\n\nResponses sent\n(throughput $X$)",
         facecolor=LIGHT_GREY, edgecolor=GREY, fontsize=9.5)

    _arrow(ax, (25, 50.5), (34, 50.5), label="$\\lambda$ = 2, 4 or 7 req/min")
    _arrow(ax, (59, 50.5), (68, 50.5), label="dequeue")
    _arrow(ax, (95, 50.5), (104, 50.5), label="after service")

    # Metrics collector
    _box(ax, 34, 10, 61, 15,
         "Metrics collector / output analysis\n\n"
         "waiting time  $W_q$   |   response time  $W$   |   throughput  $X$\n"
         "server utilisation  $U$   |   average queue length  $L_q$   |   unfinished work",
         facecolor="#FFF6DA", edgecolor="#B8860B", fontsize=9.5)

    _arrow(ax, (50, 42), (50, 25), label="arrival / start events", label_offset=(17, 0))
    _arrow(ax, (75, 38), (75, 25), label="completion events", label_offset=(16, 0))

    # Simulation clock strip
    _box(ax, 3, 1, 122, 5,
         "SimPy discrete-event clock  —  simulated time advances from event to event (0 → 3600 s)",
         facecolor="#E8E8E8", edgecolor=GREY, fontsize=9)
    _arrow(ax, (14, 6), (14, 10), color=GREY, style="<|-", lw=1.2)

    ax.text(64, 33.5,
            "System boundary: one web service; outside world reduces to an arrival process",
            ha="center", va="center", fontsize=8.5, color=GREY, style="italic")

    _save(fig, "architecture.png")


# ---------------------------------------------------------------------------
# Diagram 2 — request life-cycle / simulation flow
# ---------------------------------------------------------------------------

def draw_process_flow():
    fig, ax = _blank_axes((10.5, 12), xlim=(0, 100), ylim=(0, 150))

    ax.text(50, 146, "Simulation Process Flow (per request)",
            ha="center", va="center", fontsize=14, fontweight="bold")

    _box(ax, 30, 132, 40, 9, "Start: initialise environment\nand schedule first arrival",
         facecolor=LIGHT_GREY, edgecolor=GREY, fontsize=9.5, bold=True)

    _box(ax, 30, 116, 40, 10,
         "Draw interarrival time\n$\\Delta t \\sim$ Exp($1/\\lambda$)\nadvance simulated clock",
         facecolor=LIGHT_BLUE, edgecolor=BLUE, fontsize=9.5)

    _box(ax, 30, 101, 40, 9,
         "Create request $i$ at time $t$\nrecord arrival",
         facecolor=LIGHT_BLUE, edgecolor=BLUE, fontsize=9.5)

    # Decision diamond
    diamond = Polygon([[50, 96], [64, 86], [50, 76], [36, 86]],
                      closed=True, facecolor="#FFF6DA", edgecolor="#B8860B",
                      linewidth=1.4)
    ax.add_patch(diamond)
    ax.text(50, 86, "Server\navailable?", ha="center", va="center",
            fontsize=9.5, fontweight="bold")

    _box(ax, 6, 77, 24, 9, "Join FIFO queue\n(wait)",
         facecolor=LIGHT_RED, edgecolor=RED, fontsize=9.5)
    _box(ax, 70, 77, 24, 9, "Begin service\nimmediately",
         facecolor=LIGHT_GREEN, edgecolor=GREEN, fontsize=9.5)

    _box(ax, 30, 60, 40, 11,
         "Draw service time\n$s \\sim$ Exp($1/\\mu$), mean 10 s\n"
         "advance clock by $s$",
         facecolor=LIGHT_GREEN, edgecolor=GREEN, fontsize=9.5)

    _box(ax, 30, 45, 40, 9,
         "Complete request\nrecord completion, waiting,\nservice and response times",
         facecolor="#FFF6DA", edgecolor="#B8860B", fontsize=9.5)

    _box(ax, 30, 29, 40, 9,
         "Is $t < 3600$ s?",
         facecolor=LIGHT_GREY, edgecolor=GREY, fontsize=9.5, bold=True)

    _box(ax, 30, 13, 40, 10,
         "End: compute averages, confidence\nintervals and write CSV / charts",
         facecolor=LIGHT_GREY, edgecolor=GREY, fontsize=9.5, bold=True)

    # Arrows
    _arrow(ax, (50, 132), (50, 126))
    _arrow(ax, (50, 116), (50, 110))
    _arrow(ax, (50, 101), (50, 96.5), label="arrival event", label_offset=(10, 0))
    _arrow(ax, (36, 86), (30, 86), label="no (busy)", label_offset=(0, 4))
    _arrow(ax, (64, 86), (70, 86), label="yes (idle)", label_offset=(0, 4))
    _arrow(ax, (18, 77), (36, 68), label="granted", label_offset=(-5, 4))
    _arrow(ax, (82, 77), (64, 68), label="start", label_offset=(5, 4))
    _arrow(ax, (50, 60), (50, 54))
    _arrow(ax, (50, 45), (50, 38))
    _arrow(ax, (50, 29), (50, 23))
    _arrow(ax, (70, 33.5), (94, 33.5), label="", lw=1.4)
    _arrow(ax, (94, 33.5), (94, 121), label="next arrival", label_offset=(7, -2), lw=1.4)
    _arrow(ax, (94, 121), (70, 121), lw=1.4)

    ax.text(50, 5.5,
            "Each arrival spawns an independent process; the discrete-event "
            "clock interleaves all processes in time order.",
            ha="center", fontsize=8.5, color=GREY, style="italic")

    _save(fig, "process_flow.png")


# ---------------------------------------------------------------------------
# Diagram 3 — UML-style class overview
# ---------------------------------------------------------------------------

def _class_box(ax, x, y, w, h, title, attributes, methods,
               facecolor=LIGHT_BLUE, edgecolor=BLUE):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.6",
        linewidth=1.3, edgecolor=edgecolor, facecolor=facecolor))
    ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top",
            fontsize=9.5, fontweight="bold")
    ax.plot([x, x + w], [y + h - 4.5, y + h - 4.5], color=edgecolor, lw=0.9)
    if attributes:
        ax.text(x + 1.2, y + h - 6.0, attributes, ha="left", va="top",
                fontsize=7.6, linespacing=1.35)
    if methods:
        ax.plot([x, x + w], [y + h * 0.42, y + h * 0.42], color=edgecolor, lw=0.9)
        ax.text(x + 1.2, y + h * 0.38, methods, ha="left", va="top",
                fontsize=7.6, linespacing=1.35)


def draw_uml_classes():
    fig, ax = _blank_axes((13, 8), xlim=(0, 120), ylim=(0, 105))

    ax.text(60, 101, "UML-Style Overview of the Simulation Classes",
            ha="center", va="center", fontsize=14, fontweight="bold")

    _class_box(ax, 3, 64, 34, 28, "Metrics",
               "sim_duration : float\nnum_servers : int\narrival_times : list\n"
               "service_start : list\ncompletion_times : list\nrequest_records : list",
               "record_arrival()\nrecord_service_start()\nrecord_completion()\n"
               "record_request_detail()\nget_results()\nreport()",
               facecolor="#FFF6DA", edgecolor="#B8860B")

    _class_box(ax, 43, 64, 34, 28, "RequestGenerator",
               "avg_arrival_interval : float\navg_service_time : float",
               "generate_requests(env,\n  server, ...) : generator\n\n"
               "draws Exp(1/$\\lambda$) interarrivals",
               facecolor=LIGHT_BLUE, edgecolor=BLUE)

    _class_box(ax, 83, 64, 34, 28, "ServerProcess",
               "request_id : int\narrival_time : float",
               "handle_request(env, id,\n  server, ...) : generator\n\n"
               "acquires Resource, draws\nExp(1/$\\mu$) service time",
               facecolor=LIGHT_GREEN, edgecolor=GREEN)

    _class_box(ax, 3, 27, 34, 31, "Experiments",
               "NUM_RUNS = 10\nSEEDS = [1..10]\nSCENARIOS : list\nCAPACITY_LEVELS = [1..4]",
               "run_one_scenario()\nrun_all_scenarios_with_records()\n"
               "run_capacity_experiment()\n_summarize()  (mean, SD, CI)",
               facecolor=LIGHT_GREY, edgecolor=GREY)

    _class_box(ax, 43, 27, 34, 31, "Grapher",
               "SCENARIO_DISPLAY_NAMES\nBAR_COLORS",
               "plot_avg_waiting_time()\nplot_avg_response_time()\n"
               "plot_throughput()\nplot_server_utilization()\n"
               "plot_avg_queue_length()\nplot_capacity_comparison()",
               facecolor=LIGHT_GREY, edgecolor=GREY)

    _class_box(ax, 83, 27, 34, 31, "SimPy (library)",
               "Environment\nResource (capacity = c)\nProcess / event queue",
               "env.run(until = 3600)\nenv.timeout(dt)\n"
               "server.request()\nserver.release(req)",
               facecolor="#E8E8E8", edgecolor=GREY)

    # Relationships
    _arrow(ax, (37, 78), (43, 78), style="-[", lw=1.2)
    _arrow(ax, (77, 78), (83, 78), style="-[", lw=1.2)
    _arrow(ax, (20, 64), (20, 58), style="-|>", lw=1.2)
    _arrow(ax, (60, 64), (60, 58), style="-|>", lw=1.2)
    _arrow(ax, (100, 64), (100, 58), style="-|>", lw=1.2)
    _arrow(ax, (37, 42), (43, 42), style="-|>", lw=1.2)
    _arrow(ax, (77, 42), (83, 42), style="-|>", lw=1.2)

    ax.text(60, 17,
            "Solid arrows: dependency / uses.   Metrics is the shared sink for "
            "every recorded event.",
            ha="center", fontsize=8.5, color=GREY, style="italic")

    _save(fig, "uml_classes.png")


# ---------------------------------------------------------------------------
# Run-time charts
# ---------------------------------------------------------------------------

def draw_queue_dynamics():
    """One high-traffic replication: queue length and cumulative counts."""
    result, records = run_one_scenario(
        CAPACITY_TRAFFIC_INTERVAL, 10, 3600, seed=1, return_records=True
    )

    # Re-run to obtain queue history (run_one_scenario hides the Metrics object)
    import random
    import simpy
    from simulation.metrics import Metrics
    from simulation.request_generator import generate_requests

    random.seed(1)
    env = simpy.Environment()
    metrics = Metrics(sim_duration=3600, num_servers=1)
    server = simpy.Resource(env, capacity=1)
    env.process(generate_requests(env, server, CAPACITY_TRAFFIC_INTERVAL, 10,
                                  metrics, verbose=False))
    env.run(until=3600)

    history = sorted(metrics._queue_history, key=lambda x: x[0])
    times = [t for t, _ in history]
    queues = [q for _, q in history]

    arrivals = sorted(metrics.arrival_times)
    completions = sorted(metrics.completion_times)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))

    axes[0].step(times, queues, where="post", color=RED, linewidth=1.2)
    axes[0].fill_between(times, queues, step="post", color=RED, alpha=0.18)
    axes[0].set_title("Queue Length during a High-Traffic Run (7 req/min)",
                      fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Simulated time (s)")
    axes[0].set_ylabel("Requests waiting in queue")
    axes[0].grid(True, linestyle="--", alpha=0.4)

    axes[1].step(arrivals, range(1, len(arrivals) + 1), where="post",
                 color=BLUE, linewidth=1.6, label="Arrivals")
    axes[1].step(completions, range(1, len(completions) + 1), where="post",
                 color=GREEN, linewidth=1.6, label="Completions")
    axes[1].set_title("Cumulative Arrivals and Completions",
                      fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Simulated time (s)")
    axes[1].set_ylabel("Cumulative requests")
    axes[1].legend(fontsize=9)
    axes[1].grid(True, linestyle="--", alpha=0.4)

    for ax in axes:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.text(0.5, -0.02,
             "Single replication, seed = 1  |  one server  |  "
             "$\\lambda$ = 7 req/min, mean service = 10 s ($\\rho$ = 1.17)",
             ha="center", fontsize=8.5, color=GREY)

    plt.tight_layout()
    _save(fig, "queue_dynamics.png")


def draw_gantt():
    """Per-request wait/service bars for the first 40 requests."""
    _, records = run_one_scenario(
        CAPACITY_TRAFFIC_INTERVAL, 10, 900, seed=1, return_records=True
    )
    records = records[:40]

    fig, ax = plt.subplots(figsize=(12, 7))
    y_positions = range(len(records))

    for y, rec in zip(y_positions, records):
        wait_start = rec["arrival_time"]
        wait_end = rec["service_start_time"]
        service_end = rec["completion_time"]

        if wait_end > wait_start:
            ax.barh(y, wait_end - wait_start, left=wait_start, height=0.72,
                    color="#C9CDD2", edgecolor="white", linewidth=0.4)
        ax.barh(y, service_end - wait_end, left=wait_end, height=0.72,
                color=BLUE, edgecolor="white", linewidth=0.4)

    ax.set_yticks(list(y_positions))
    ax.set_yticklabels([str(r["request_id"]) for r in records], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel("Simulated time (s)")
    ax.set_ylabel("Request ID")
    ax.set_title(
        "Per-Request Waiting (grey) and Service (blue) — High Traffic",
        fontsize=12, fontweight="bold")
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(facecolor="#C9CDD2", label="Waiting time in queue"),
        Patch(facecolor=BLUE, label="Service time"),
    ], fontsize=9, loc="lower right")

    fig.text(0.5, -0.01,
             "First 40 completed requests, seed = 1  |  "
             "$\\lambda$ = 7 req/min, mean service = 10 s",
             ha="center", fontsize=8.5, color=GREY)

    plt.tight_layout()
    _save(fig, "gantt_high_traffic.png")


# ---------------------------------------------------------------------------
# Copy existing charts
# ---------------------------------------------------------------------------

COPY_MAP = {
    os.path.join(ANALYSIS_DIR, "interarrival_time_dist.png"): "input_interarrival.png",
    os.path.join(ANALYSIS_DIR, "service_time_dist.png"): "input_service_time.png",
    os.path.join(RESULTS_DIR, "avg_waiting_time.png"): "traffic_waiting.png",
    os.path.join(RESULTS_DIR, "avg_response_time.png"): "traffic_response.png",
    os.path.join(RESULTS_DIR, "throughput.png"): "traffic_throughput.png",
    os.path.join(RESULTS_DIR, "server_utilization.png"): "traffic_utilization.png",
    os.path.join(RESULTS_DIR, "avg_queue_length.png"): "traffic_queue.png",
    os.path.join(RESULTS_DIR, "capacity_comparison.png"): "capacity_comparison.png",
}


def copy_existing_charts():
    for source, target in COPY_MAP.items():
        if os.path.isfile(source):
            shutil.copyfile(source, os.path.join(FIGURE_DIR, target))
            print(f"  Copied: {source} -> {target}")
        else:
            print(f"  WARNING: missing {source}")


def main():
    os.makedirs(FIGURE_DIR, exist_ok=True)
    print("Building report figures...")

    draw_architecture()
    draw_process_flow()
    draw_uml_classes()
    draw_queue_dynamics()
    draw_gantt()
    copy_existing_charts()

    print(f"\nAll report figures are in: {os.path.abspath(FIGURE_DIR)}")


if __name__ == "__main__":
    main()
