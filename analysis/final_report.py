"""Validate the supplied Phase 2 CSVs and regenerate the final report exhibits.

This reconstructs aggregate exhibits, not missing trajectories or Q-tables.
Run from the repository root: python -m analysis.final_report
"""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import fmean, pstdev


POLICIES = [
    ("full", "Full rewards"),
    ("no_exploration", "No exploration bonus"),
    ("no_rediscovery", "No rediscovery bonus"),
    ("random", "Random"),
    ("rule", "Rule based"),
]


def read_rows(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def validate(comparison, summary):
    """Recompute every available evaluation mean/std from the per-run CSV."""
    for key, _ in POLICIES:
        rows = [row for row in comparison if row["run"] in
                {f"eval_{key}_seed0", f"eval_{key}_seed1"}]
        if len(rows) != 2 or any(int(row["episodes"]) != 6 for row in rows):
            raise ValueError(f"Expected two six-episode evaluation rows for {key}")
        saved = [row for row in summary if row["policy"] == key]
        if len(saved) != 1 or int(saved[0]["seeds"]) != 2:
            raise ValueError(f"Expected one two-seed summary for {key}")
        for metric in comparison[0]:
            if metric in ("run", "episodes"):
                continue
            values = [float(row[metric]) for row in rows if row[metric] != ""]
            for suffix, value in [("mean", fmean(values) if values else None),
                                  ("std", pstdev(values) if values else None)]:
                field = f"{metric}_{suffix}"
                expected = saved[0][field]
                if value is None:
                    if expected != "":
                        raise ValueError(f"Unexpected value in {key}/{field}")
                elif not math.isclose(value, float(expected), rel_tol=1e-10, abs_tol=1e-10):
                    raise ValueError(f"CSV mismatch: {key}/{field}")
        for row in rows:
            captures = float(row["capture_rate"]) * int(row["episodes"])
            if not math.isclose(captures, round(captures), abs_tol=1e-8):
                raise ValueError("Capture rate does not imply an integer count")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("docs/final/data"))
    parser.add_argument("--output", type=Path, default=Path("docs/final/figures"))
    parser.add_argument("--runs", type=Path, default=Path("docs/final/original_runs"))
    args = parser.parse_args()
    comparison = read_rows(args.data / "comparison.csv")
    summary = read_rows(args.data / "summary.csv")
    validate(comparison, summary)
    args.output.mkdir(parents=True, exist_ok=True)
    ordered = [next(row for row in summary if row["policy"] == key) for key, _ in POLICIES]
    with (args.output / "report_table.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["policy", "captures", "episodes", "capture_rate_percent",
                         "first_detection_sim_s", "successful_capture_sim_s",
                         "mean_collisions", "search_step_percent", "shielded_step_percent"])
        for (key, label), row in zip(POLICIES, ordered):
            writer.writerow([label, round(float(row["capture_rate_mean"]) * 12), 12,
                             float(row["capture_rate_mean"]) * 100,
                             row["mean_sim_s_to_first_detection_mean"],
                             row["mean_sim_s_to_capture_mean"], row["mean_collisions_mean"],
                             float(row["mean_search_override_rate_mean"]) * 100,
                             float(row["mean_shielded_rate_mean"]) * 100])

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5})
    labels = ["Full rewards", "No exploration", "No rediscovery", "Random", "Rule based"]
    colors = ["#3866bb", "#c87328", "#289f99", "#c9a52b", "#be6888"]
    fig, axes = plt.subplots(2, 1, figsize=(3.5, 3.4), layout="constrained")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#dddddd", linewidth=0.6)
        ax.invert_yaxis()
    rates = [float(row["capture_rate_mean"]) * 100 for row in ordered]
    times = [float(row["mean_sim_s_to_capture_mean"]) for row in ordered]
    axes[0].barh(labels, rates, color=colors, height=0.6)
    axes[0].set_xlim(0, 100)
    axes[0].set_xlabel("Capture rate (%)")
    for i, value in enumerate(rates):
        axes[0].text(value + 1.5, i, f"{value:.1f}% ({round(value * 12 / 100)}/12)", va="center")
    axes[1].barh(labels, times, color=colors, height=0.6)
    axes[1].set_xlim(0, 24)
    axes[1].set_xlabel("Successful capture time (simulation seconds)")
    for i, value in enumerate(times):
        axes[1].text(value + 0.3, i, f"{value:.2f}", va="center")
    fig.savefig(args.output / "capture_comparison.png", dpi=240)
    plt.close(fig)
    if args.runs.is_dir():
        import numpy as np
        from analysis.plot_results import moving_average
        fig, axes = plt.subplots(2, 1, figsize=(3.5, 3.3), layout="constrained", sharex=True)
        train_policies = POLICIES[:3]
        for index, (key, _) in enumerate(train_policies):
            reports = [json.loads((args.runs / f"train_{key}_seed{seed}" / "report.json").read_text())
                       for seed in (0, 1)]
            for ax, field in zip(axes, ("episode_return", "captured")):
                values = np.asarray([moving_average([float(episode[field]) for episode in report['episodes']], 5)
                                     for report in reports])
                x = np.arange(5, 5 + values.shape[1])
                ax.plot(x, values.mean(axis=0), color=colors[index], linewidth=1.2, label=labels[index])
                ax.fill_between(x, values.min(axis=0), values.max(axis=0), color=colors[index], alpha=0.15, linewidth=0)
        for ax in axes:
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis='y', color='#dddddd', linewidth=0.6)
        axes[0].set_ylabel('Episode return')
        axes[1].set_ylabel('Capture rate')
        axes[1].set_ylim(0, 1)
        axes[1].set_yticks([0, 0.5, 1], ['0%', '50%', '100%'])
        axes[1].set_xlabel('Training episode')
        axes[1].set_xticks([5, 10, 15, 20])
        handles, legend = axes[0].get_legend_handles_labels()
        fig.legend(handles, legend, loc='outside upper center', ncols=1, frameon=False, fontsize=7.5)
        fig.savefig(args.output/'learning_curves.png', dpi=240)
        plt.close(fig)
    print("Verified all evaluation means and population standard deviations against the supplied CSVs.")
    print(f"Wrote report_table.csv and report figures to {args.output}")


if __name__ == "__main__":
    main()
