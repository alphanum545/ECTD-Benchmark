#!/usr/bin/env python3
"""Render publication-ready Variant B workflow result graphs.

The three figures reproduce the descriptive tables in
VARIANT_B_COMPLETE_RESULTS.md directly from per-instance scores. No scheduler,
instance, raw score, or statistical result is changed.
"""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/benchmark/variantB_statistics"
FIGURES = OUT / "figures"
POLICIES = ["ECTD", "AEFT", "LSTD", "BPPTS", "HEFT", "IPEFT"]
FAMILIES = ["FFT", "GE", "Genome", "LA", "LIGO", "Montage"]
STYLE = {
    "ECTD": {"color": "#0072B2", "marker": "o", "linestyle": "-"},
    "AEFT": {"color": "#D55E00", "marker": "s", "linestyle": "--"},
    "LSTD": {"color": "#009E73", "marker": "^", "linestyle": "-."},
    "BPPTS": {"color": "#CC79A7", "marker": "D", "linestyle": ":"},
    "HEFT": {"color": "#E69F00", "marker": "v", "linestyle": "--"},
    "IPEFT": {"color": "#6A51A3", "marker": "P", "linestyle": "-."},
}


def configure():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.alpha": 0.22,
        "grid.linewidth": 0.6,
        "legend.fontsize": 9,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.08,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    })


def grouped_scores():
    scores = pd.read_csv(ROOT / "docs/benchmark/variantB_scores.csv")
    speedup = pd.read_csv(OUT / "speedup_scores.csv")
    assert len(scores) == len(speedup) == 1838
    assert not scores["instance"].duplicated().any()
    assert not speedup["instance"].duplicated().any()
    assert set(scores["instance"]) == set(speedup["instance"])
    assert set(scores["family"]) == set(FAMILIES)
    assert (scores[POLICIES] > 0).all().all()
    assert (speedup[POLICIES] > 0).all().all()
    assert (speedup["sequential_time"] > 0).all()

    joined = scores[["instance", "family", "tasks", "processors"]].merge(
        speedup[["instance", "family", "task_level", "actual_tasks", "processors"]],
        on="instance", how="inner", validate="one_to_one", suffixes=("_score", "_speed"),
    )
    assert len(joined) == 1838
    assert (joined["family_score"] == joined["family_speed"]).all()
    assert (joined["tasks"] == joined["task_level"]).all()
    assert (joined["processors_score"] == joined["processors_speed"]).all()

    # Recompute the exact arithmetic means used by the report renderer.
    makespan_tasks = scores.groupby(["family", "tasks"], sort=True)[POLICIES].mean()
    makespan_processors = scores.groupby(["family", "processors"], sort=True)[POLICIES].mean()
    speedup_tasks = speedup.groupby(["family", "task_level"], sort=True)[POLICIES].mean()
    counts_tasks = scores.groupby(["family", "tasks"], sort=True).size()
    counts_processors = scores.groupby(["family", "processors"], sort=True).size()
    return scores, speedup, makespan_tasks, makespan_processors, speedup_tasks, counts_tasks, counts_processors


def draw_figure(grouped, counts, title, xlabel, ylabel, stem, log_x=False):
    fig, axes = plt.subplots(2, 3, figsize=(15.2, 8.8), sharex=False, sharey=False)
    for family, ax in zip(FAMILIES, axes.flat):
        family_data = grouped.loc[family]
        x = np.asarray(family_data.index, dtype=float)
        for policy in POLICIES:
            ax.plot(
                x, family_data[policy].to_numpy(), label=policy,
                linewidth=1.8, markersize=5.2, markeredgewidth=0.7,
                markeredgecolor="white", **STYLE[policy],
            )
        ax.set_title(family, fontweight="bold", pad=7)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.set_xticks(x)
        if log_x:
            ax.set_xscale("log", base=2)
            ax.xaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
            ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        else:
            ax.tick_params(axis="x", rotation=45)
        ax.margins(x=0.04, y=0.10)
        ax.set_axisbelow(True)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        # Record the exact group sizes used, including the two short cells.
        for key in family_data.index:
            assert int(counts.loc[(family, key)]) > 0

    handles = [Line2D([0], [0], label=policy, linewidth=1.8, markersize=5.5,
                      markeredgecolor="white", **STYLE[policy]) for policy in POLICIES]
    fig.legend(handles=handles, labels=POLICIES, loc="upper center", ncol=6,
               frameon=False, bbox_to_anchor=(0.5, 0.945), handlelength=2.6,
               columnspacing=1.8)
    fig.suptitle(title, fontsize=15, fontweight="bold", y=0.995)
    fig.text(0.5, 0.012,
             "Arithmetic means over available Variant B instances; lower makespan is better."
             if "Makespan" in title else
             "Arithmetic means over available Variant B instances; higher speedup is better.",
             ha="center", fontsize=9, color="#444444")
    fig.subplots_adjust(left=0.065, right=0.985, bottom=0.105, top=0.865,
                        wspace=0.27, hspace=0.43)
    for extension in ("png", "pdf", "svg"):
        path = FIGURES / f"{stem}.{extension}"
        fig.savefig(path)
    plt.close(fig)


def write_grouped_csv(grouped, counts, filename, index_name):
    rows = []
    for (family, key), values in grouped.iterrows():
        rows.append({"family": family, index_name: key,
                     "files": int(counts.loc[(family, key)]),
                     **{policy: float(values[policy]) for policy in POLICIES}})
    pd.DataFrame(rows).to_csv(FIGURES / filename, index=False, float_format="%.12g")


def main():
    configure()
    FIGURES.mkdir(parents=True, exist_ok=True)
    scores, speedup, mt, mp, st, ct, cp = grouped_scores()
    draw_figure(mt, ct, "Average Makespan versus Number of Tasks",
                "Workflow task level", "Average makespan",
                "average_makespan_vs_tasks", log_x=False)
    draw_figure(mp, cp, "Average Makespan versus Number of Processors",
                "Number of processors", "Average makespan",
                "average_makespan_vs_processors", log_x=True)
    draw_figure(st, ct, "Average Speedup versus Number of Tasks",
                "Workflow task level", "Average speedup",
                "average_speedup_vs_tasks", log_x=False)
    write_grouped_csv(mt, ct, "average_makespan_vs_tasks.csv", "task_level")
    write_grouped_csv(mp, cp, "average_makespan_vs_processors.csv", "processors")
    write_grouped_csv(st, ct, "average_speedup_vs_tasks.csv", "task_level")

    metadata = {
        "dataset": "Variant B (KNOB LADDER)",
        "instances": len(scores),
        "families": FAMILIES,
        "policies": POLICIES,
        "figures": [
            {"stem": "average_makespan_vs_tasks", "rows": len(mt), "formats": ["png", "pdf", "svg"]},
            {"stem": "average_makespan_vs_processors", "rows": len(mp), "formats": ["png", "pdf", "svg"]},
            {"stem": "average_speedup_vs_tasks", "rows": len(st), "formats": ["png", "pdf", "svg"]},
        ],
        "inputs": {
            "variantB_scores.csv": hashlib.sha256((ROOT / "docs/benchmark/variantB_scores.csv").read_bytes()).hexdigest(),
            "speedup_scores.csv": hashlib.sha256((OUT / "speedup_scores.csv").read_bytes()).hexdigest(),
        },
        "notes": [
            "Points are arithmetic means over all available instances in each family and task/processor group.",
            "Task levels are categorical labels, matching the report tables; Genome uses established level labels.",
            "Speedup is best single-processor sequential time divided by algorithm makespan.",
            "Variant B is winner-enriched: 1,598 selected ECTD winners and 240 added non-winners.",
            "No inferential confidence bands are drawn; these are descriptive means, not independent-population estimates.",
        ],
    }
    (FIGURES / "graph_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(f"Wrote 9 figure files and 3 grouped CSV files to {FIGURES}")
    print(f"Validated {len(scores)} instances; table rows: tasks={len(mt)}, processors={len(mp)}, speedup={len(st)}")
    for stem in ("average_makespan_vs_tasks", "average_makespan_vs_processors", "average_speedup_vs_tasks"):
        for extension in ("png", "pdf", "svg"):
            path = FIGURES / f"{stem}.{extension}"
            assert path.exists() and path.stat().st_size > 1000
            print(f"{path.name}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
