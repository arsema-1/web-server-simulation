import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SCENARIO_DISPLAY_NAMES = ["Low\n(2 req/min)", "Moderate\n(4 req/min)", "High\n(7 req/min)"]
BAR_COLORS = ["#4C72B0", "#55A868", "#C44E52"]
FIG_SIZE    = (7, 4.5)
TITLE_SIZE  = 13
LABEL_SIZE  = 11
TICK_SIZE   = 10
VALUE_SIZE  = 10


def _base_bar_chart(values, title, ylabel, filename, results_dir,
                    value_fmt="{:.2f}", ylim_top_factor=1.25):
    fig, ax = plt.subplots(figsize=FIG_SIZE)

    x_positions = range(len(values))

    bars = ax.bar(x_positions, values, color=BAR_COLORS,
                  width=0.5, edgecolor="white", linewidth=0.8)

    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(values) * 0.02,
            value_fmt.format(val),
            ha="center", va="bottom",
            fontsize=VALUE_SIZE, fontweight="bold"
        )

    ax.set_title(title, fontsize=TITLE_SIZE, fontweight="bold", pad=12)
    ax.set_ylabel(ylabel, fontsize=LABEL_SIZE)
    ax.set_xlabel("Traffic Scenario", fontsize=LABEL_SIZE)
    ax.set_xticks(list(x_positions))
    ax.set_xticklabels(SCENARIO_DISPLAY_NAMES, fontsize=TICK_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_SIZE)
    ax.set_ylim(0, max(values) * ylim_top_factor)

    fig.text(0.5, -0.04,
             "Average of 10 independent runs per scenario  |  "
             "Service time: 10 s  |  Simulation: 60 min",
             ha="center", fontsize=8, color="gray")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    plt.tight_layout()

    filepath = os.path.join(results_dir, filename)
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"  Saved: {filepath}")


def plot_avg_waiting_time(scenario_averages, results_dir):
    values = [avg["avg_waiting_time"] for _, avg in scenario_averages]
    _base_bar_chart(
        values=values,
        title="Average Waiting Time by Traffic Scenario",
        ylabel="Average Waiting Time (seconds)",
        filename="avg_waiting_time.png",
        results_dir=results_dir,
        value_fmt="{:.2f}",
    )


def plot_avg_response_time(scenario_averages, results_dir):
    values = [avg["avg_response_time"] for _, avg in scenario_averages]
    _base_bar_chart(
        values=values,
        title="Average Response Time by Traffic Scenario",
        ylabel="Average Response Time (seconds)",
        filename="avg_response_time.png",
        results_dir=results_dir,
        value_fmt="{:.2f}",
    )


def plot_throughput(scenario_averages, results_dir):
    values = [avg["throughput"] for _, avg in scenario_averages]
    _base_bar_chart(
        values=values,
        title="Throughput by Traffic Scenario",
        ylabel="Throughput (requests / minute)",
        filename="throughput.png",
        results_dir=results_dir,
        value_fmt="{:.2f}",
    )


def plot_server_utilization(scenario_averages, results_dir):
    values = [avg["server_utilization"] for _, avg in scenario_averages]

    fig, ax = plt.subplots(figsize=FIG_SIZE)

    x_positions = range(len(values))

    bars = ax.bar(x_positions, values, color=BAR_COLORS,
                  width=0.5, edgecolor="white", linewidth=0.8)

    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{val:.2f}%",
            ha="center", va="bottom",
            fontsize=VALUE_SIZE, fontweight="bold"
        )

    ax.axhline(y=100, color="red", linestyle="--", linewidth=1.2, label="100% capacity")
    ax.legend(fontsize=9, loc="lower right")

    ax.set_title("Server Utilization by Traffic Scenario", fontsize=TITLE_SIZE, fontweight="bold", pad=12)
    ax.set_ylabel("Server Utilization (%)", fontsize=LABEL_SIZE)
    ax.set_xlabel("Traffic Scenario", fontsize=LABEL_SIZE)
    ax.set_xticks(list(x_positions))
    ax.set_xticklabels(SCENARIO_DISPLAY_NAMES, fontsize=TICK_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_SIZE)
    ax.set_ylim(0, 115)

    fig.text(0.5, -0.04,
             "Average of 10 independent runs per scenario  |  "
             "Service time: 10 s  |  Simulation: 60 min",
             ha="center", fontsize=8, color="gray")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    plt.tight_layout()

    filepath = os.path.join(results_dir, "server_utilization.png")
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"  Saved: {filepath}")


def plot_avg_queue_length(scenario_averages, results_dir):
    values = [avg["avg_queue_length"] for _, avg in scenario_averages]
    _base_bar_chart(
        values=values,
        title="Average Queue Length by Traffic Scenario",
        ylabel="Average Queue Length (requests)",
        filename="avg_queue_length.png",
        results_dir=results_dir,
        value_fmt="{:.4f}",
        ylim_top_factor=1.30,
    )


def plot_capacity_comparison(capacity_results, results_dir="results"):
    """
    Four-panel comparison of server capacities under constant high traffic.

    capacity_results is the list returned by
    simulation.experiments.run_capacity_experiment().
    """
    labels = [f"{r['num_servers']}\nserver" + ("" if r["num_servers"] == 1 else "s")
              for r in capacity_results]
    x_positions = range(len(capacity_results))

    panels = [
        ("avg_waiting_time", "Average Waiting Time (s)",
         "Average Waiting Time", "{:.2f}", False),
        ("avg_response_time", "Average Response Time (s)",
         "Average Response Time", "{:.2f}", False),
        ("throughput", "Throughput (requests / minute)",
         "Throughput", "{:.2f}", False),
        ("server_utilization", "Server Utilization (%)",
         "Server Utilization", "{:.2f}", True),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    fig.suptitle(
        "Effect of Server Capacity under High Traffic (7 requests/min)",
        fontsize=14, fontweight="bold", y=1.00
    )

    for ax, (key, ylabel, title, fmt, is_percent) in zip(axes.flat, panels):
        values = [r[key] for r in capacity_results]
        bars = ax.bar(x_positions, values, color=BAR_COLORS[:len(values)],
                      width=0.55, edgecolor="white", linewidth=0.8)

        for bar, val in zip(bars, values):
            offset = max(values) * 0.02 if max(values) > 0 else 0.5
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + offset,
                    fmt.format(val), ha="center", va="bottom",
                    fontsize=9, fontweight="bold")

        if key == "avg_waiting_time":
            ax.axhline(y=30, color="red", linestyle="--", linewidth=1.2,
                       label="SLA target: 30 s")
            ax.legend(fontsize=8, loc="upper right")

        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=9)
        ax.set_xlabel("Number of servers", fontsize=9)
        ax.set_xticks(list(x_positions))
        ax.set_xticklabels(labels, fontsize=9)
        ax.tick_params(axis="y", labelsize=8)
        ax.set_ylim(0, (115 if is_percent else max(values) * 1.30) if max(values) else 1)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.yaxis.grid(True, linestyle="--", alpha=0.5)
        ax.set_axisbelow(True)

    fig.text(
        0.5, -0.01,
        "Average of 10 runs per configuration  |  Common random seeds  |  "
        "Service time: 10 s  |  Simulation: 60 min",
        ha="center", fontsize=8, color="gray"
    )

    plt.tight_layout()
    filepath = os.path.join(results_dir, "capacity_comparison.png")
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"  Saved: {filepath}")


def plot_all(scenario_averages, results_dir="results"):
    print("\n" + "=" * 62)
    print("  GENERATING GRAPHS")
    print("=" * 62)

    plot_avg_waiting_time(scenario_averages, results_dir)
    plot_avg_response_time(scenario_averages, results_dir)
    plot_throughput(scenario_averages, results_dir)
    plot_server_utilization(scenario_averages, results_dir)
    plot_avg_queue_length(scenario_averages, results_dir)

    print("=" * 62)
    print(f"  All 5 graphs saved to: {os.path.abspath(results_dir)}")
    print("=" * 62)
