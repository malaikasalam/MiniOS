"""
M6: Analysis of results/bench.csv (CLO 3).

pandas and matplotlib are allowed only in this file.
Saves the plots in results/plots/.
"""

import os

import matplotlib
matplotlib.use("Agg")           # save PNG files, no window needed
import matplotlib.pyplot as plt
import pandas as pd

BENCH_CSV = os.path.join("results", "bench.csv")
PLOT_DIR = os.path.join("results", "plots")
WORKLOADS = ["cpu-heavy", "interactive", "mixed"]
LABELS = ["fcfs", "sjf", "srtf", "priority", "rr q=4"]
QUANTA = [1, 2, 4, 8, 16]
T_95 = 2.262                    # t value for 10 seeds (9 degrees of freedom)


def load_results():
    # Read bench.csv and give every policy one label, e.g. "rr q=4".
    data = pd.read_csv(BENCH_CSV)
    data["label"] = data["algo"]
    is_rr = data["algo"] == "rr"
    quantum = data.loc[is_rr, "quantum"].astype(int).astype(str)
    data.loc[is_rr, "label"] = "rr q=" + quantum
    return data


def mean_and_ci(data, column):
    # Lecture concept: comparing schedulers with statistics. The 95%
    # confidence interval is t * std / sqrt(n) across the seeds.
    groups = data.groupby(["workload", "label"])[column]
    stats = groups.agg(["mean", "std", "count"])
    stats["ci95"] = T_95 * stats["std"] / stats["count"] ** 0.5
    return stats.reset_index()


def plot_by_algorithm(data, column, name, filename):
    # Lecture concept: scheduling criteria per workload (Chapter 6).
    # One panel per workload, one bar per algorithm, with the 95%
    # confidence interval as an error bar. RR is shown with quantum 4.
    stats = mean_and_ci(data[data["label"].isin(LABELS)], column)
    figure, axes = plt.subplots(1, 3, figsize=(15, 4.5))

    for axis, workload in zip(axes, WORKLOADS):
        part = stats[stats["workload"] == workload]
        part = part.set_index("label").loc[LABELS]
        axis.bar(LABELS, part["mean"], yerr=part["ci95"], capsize=4)
        axis.set_title(workload)
        axis.set_xlabel("Algorithm")
        axis.set_ylabel(f"{name} (time units)")

    figure.suptitle(f"{name} per algorithm (mean of 10 seeds, 95% CI)")
    figure.tight_layout()
    figure.savefig(os.path.join(PLOT_DIR, filename))
    plt.close(figure)


def main():
    if not os.path.exists(BENCH_CSV):
        print("ERR 404: results/bench.csv not found. "
              "Run: python3 -m minios bench")
        return

    os.makedirs(PLOT_DIR, exist_ok=True)
    data = load_results()
    plot_by_algorithm(data, "avg_wt", "Average waiting time",
                      "waiting_time.png")
    print(f"\nSaved plots in {PLOT_DIR}/")


if __name__ == "__main__":
    main()
