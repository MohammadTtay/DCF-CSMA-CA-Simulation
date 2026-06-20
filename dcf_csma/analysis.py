"""Part 2 analysis: aggregate experiment results and plot them.

Uses the permitted libraries (numpy, pandas, matplotlib) to run the
N x CWmin grid over several seeds, average the metrics, save a CSV, and
render the figures used in the report.
"""

from __future__ import annotations

import os

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")           # headless backend (no display needed)
import matplotlib.pyplot as plt    # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402

from .experiments import DEFAULT_CWS, DEFAULT_NS, run_experiment  # noqa: E402

# consistent colours per series
_CW_COLORS = {4: "#d62728", 8: "#ff7f0e", 16: "#2ca02c", 32: "#1f77b4"}
_N_COLORS = {5: "#1f77b4", 10: "#ff7f0e", 20: "#d62728"}


# --------------------------------------------------------------------------- #
#  Data collection
# --------------------------------------------------------------------------- #
def collect_results(ns=DEFAULT_NS, cws=DEFAULT_CWS, seeds=range(5),
                    target_packets=1000, mean_interarrival=25.0) -> pd.DataFrame:
    """Run every (N, CWmin) over each seed and return a tidy DataFrame."""
    rows = []
    for n in ns:
        for cw in cws:
            for seed in seeds:
                r = run_experiment(n, cw, target_packets=target_packets,
                                   mean_interarrival=mean_interarrival, seed=seed)
                rows.append({
                    "N": r.n, "CWmin": r.cw_min, "seed": seed,
                    "success": r.success, "collision_events": r.collision_events,
                    "attempts": r.attempts, "P_collision": r.p_collision,
                    "avg_delay": r.avg_delay,
                    "avg_retransmissions": r.avg_retransmissions,
                    "success_pct": r.success_pct, "collision_pct": r.collision_pct,
                    "idle_pct": r.idle_pct,
                })
    return pd.DataFrame(rows)


def aggregate(df: pd.DataFrame) -> pd.DataFrame:
    """Average the per-seed runs for each (N, CWmin)."""
    return (df.drop(columns="seed")
              .groupby(["N", "CWmin"], as_index=False)
              .mean(numeric_only=True))


# --------------------------------------------------------------------------- #
#  Figures
# --------------------------------------------------------------------------- #
def _finish(ax, title, xlabel, ylabel, legend_title=None):
    ax.set_title(title, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.3)
    if legend_title:
        ax.legend(title=legend_title)


def plot_pcoll_vs_n(agg, path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for cw in sorted(agg["CWmin"].unique()):
        sub = agg[agg["CWmin"] == cw].sort_values("N")
        ax.plot(sub["N"], sub["P_collision"], marker="o",
                color=_CW_COLORS.get(cw), label=f"CWmin={cw}")
    _finish(ax, "Collision probability vs number of stations (Q-a)",
            "Number of stations N", "P_collision", "Contention window")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def plot_pcoll_vs_cw(agg, path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for n in sorted(agg["N"].unique()):
        sub = agg[agg["N"] == n].sort_values("CWmin")
        ax.plot(sub["CWmin"], sub["P_collision"], marker="o",
                color=_N_COLORS.get(n), label=f"N={n}")
    ax.set_xscale("log", base=2)
    ax.set_xticks(sorted(agg["CWmin"].unique()))
    ax.get_xaxis().set_major_formatter(mticker.ScalarFormatter())
    _finish(ax, "Collision probability vs CWmin (Q-b)",
            "CWmin (log2 scale)", "P_collision", "Stations")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def plot_delay_vs_cw(agg, path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for n in sorted(agg["N"].unique()):
        sub = agg[agg["N"] == n].sort_values("CWmin")
        ax.plot(sub["CWmin"], sub["avg_delay"], marker="s",
                color=_N_COLORS.get(n), label=f"N={n}")
    ax.set_xscale("log", base=2)
    ax.set_xticks(sorted(agg["CWmin"].unique()))
    ax.get_xaxis().set_major_formatter(mticker.ScalarFormatter())
    _finish(ax, "Average packet delay vs CWmin (Q-c)",
            "CWmin (log2 scale)", "Average delay (slots)", "Stations")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def plot_channel_state(agg, path):
    """Stacked bars of channel-state percentages for every (N, CWmin)."""
    agg = agg.sort_values(["N", "CWmin"]).reset_index(drop=True)
    labels = [f"N{int(r.N)}\nCW{int(r.CWmin)}" for r in agg.itertuples()]
    x = np.arange(len(agg))
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.bar(x, agg["success_pct"], label="Successful DATA",
           color="#2ca02c")
    ax.bar(x, agg["collision_pct"], bottom=agg["success_pct"],
           label="Collision", color="#d62728")
    ax.bar(x, agg["idle_pct"],
           bottom=agg["success_pct"] + agg["collision_pct"],
           label="Idle (DIFS+backoff)", color="#cccccc")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylim(0, 100)
    _finish(ax, "Channel-state distribution per configuration (Q-d)",
            "", "Channel time (%)")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout(); fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


def plot_retransmissions(agg, path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for n in sorted(agg["N"].unique()):
        sub = agg[agg["N"] == n].sort_values("CWmin")
        ax.plot(sub["CWmin"], sub["avg_retransmissions"], marker="^",
                color=_N_COLORS.get(n), label=f"N={n}")
    ax.set_xscale("log", base=2)
    ax.set_xticks(sorted(agg["CWmin"].unique()))
    ax.get_xaxis().set_major_formatter(mticker.ScalarFormatter())
    _finish(ax, "Average retransmissions vs CWmin",
            "CWmin (log2 scale)", "Avg retransmissions / packet", "Stations")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


# --------------------------------------------------------------------------- #
#  Orchestration
# --------------------------------------------------------------------------- #
def run_analysis(out_dir="results", ns=DEFAULT_NS, cws=DEFAULT_CWS,
                 n_seeds=5, target_packets=1000, mean_interarrival=25.0):
    """Collect results, write CSVs, and render all figures into ``out_dir``."""
    fig_dir = os.path.join(out_dir, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    raw = collect_results(ns, cws, range(n_seeds), target_packets, mean_interarrival)
    agg = aggregate(raw)

    raw.to_csv(os.path.join(out_dir, "results_raw.csv"), index=False)
    agg.to_csv(os.path.join(out_dir, "results_mean.csv"), index=False)

    figures = {
        "fig1_pcoll_vs_N.png": plot_pcoll_vs_n,
        "fig2_pcoll_vs_CWmin.png": plot_pcoll_vs_cw,
        "fig3_delay_vs_CWmin.png": plot_delay_vs_cw,
        "fig4_channel_state.png": plot_channel_state,
        "fig5_retransmissions.png": plot_retransmissions,
    }
    for name, fn in figures.items():
        fn(agg, os.path.join(fig_dir, name))

    print(f"Averaged {n_seeds} seed(s) per configuration.")
    print(f"Wrote {out_dir}/results_mean.csv and {len(figures)} figures "
          f"to {fig_dir}/")
    print("\nAggregated results (mean over seeds):")
    cols = ["N", "CWmin", "P_collision", "avg_delay", "avg_retransmissions",
            "success_pct", "collision_pct", "idle_pct"]
    print(agg[cols].round(3).to_string(index=False))
    return agg
