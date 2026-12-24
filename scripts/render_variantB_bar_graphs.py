#!/usr/bin/env python3
"""Render Variant B workflow results as grouped column (bar) charts.

Reproduces the same three descriptive tables as the line figures, drawn as
grouped bars with a zero baseline. No scheduler, instance, raw score, or
statistical result is changed.
"""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/benchmark/variantB_statistics"
FIGURES = OUT / "figures"
POLICIES = ["ECTD", "AEFT", "LSTD", "BPPTS", "HEFT", "IPEFT"]
FAMILIES = ["FFT", "GE", "Genome", "LA", "LIGO", "Montage"]
COLORS = {
    "ECTD": "#0072B2",
    "AEFT": "#D55E00",
    "LSTD": "#009E73",
    "BPPTS": "#CC79A7",
    "HEFT": "#E69F00",
    "IPEFT": "#6A51A3",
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
        "xtick.labelsize": 8,
        "ytick.labelsize": 8.5,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.08,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    })


def load_grouped():
    scores = pd.read_csv(ROOT / "docs/benchmark/variantB_scores.csv")
    speedup = pd.read_csv(OUT / "speedup_scores.csv")
    assert len(scores) == len(speedup) == 1838
    assert not scores["instance"].duplicated().any()
    assert not speedup["instance"].duplicated().any()
    assert set(scores["instance"]) == set(speedup["instance"])
    assert set(scores["family"]) == set(FAMILIES)
    assert (scores[POLICIES] > 0).all().all()
    assert (speedup[POLICIES] > 0).all().all()

    joined = scores[["instance", "family", "tasks", "processors"]].merge(
        speedup[["instance", "family", "task_level", "processors"]],
        on="instance", how="inner", validate="one_to_one", suffixes=("_score", "_speed"),
    )
    assert len(joined) == 1838
    assert (joined["family_score"] == joined["family_speed"]).all()
    assert (joined["tasks"] == joined["task_level"]).all()
    assert (joined["processors_score"] == joined["processors_speed"]).all()

    makespan_tasks = scores.groupby(["family", "tasks"], sort=True)[POLICIES].mean()
    makespan_processors = scores.groupby(["family", "processors"], sort=True)[POLICIES].mean()
    speedup_tasks = speedup.groupby(["family", "task_level"], sort=True)[POLICIES].mean()
    counts_tasks = scores.groupby(["family", "tasks"], sort=True).size()
    counts_processors = scores.groupby(["family", "processors"], sort=True).size()
    return scores, makespan_tasks, makespan_processors, speedup_tasks, counts_tasks, counts_processors


def draw_bars(grouped, counts, title, xlabel, ylabel, stem, footnote,
              reference=None, rotate=45):
    fig, axes = plt.subplots(2, 3, figsize=(16.6, 9.9))
    width = 0.8 / len(POLICIES)
    centre = (len(POLICIES) - 1) / 2.0

    for family, ax in zip(FAMILIES, axes.flat):
        data = grouped.loc[family]
        labels = [str(int(key)) for key in data.index]
        positions = np.arange(len(labels), dtype=float)

        for index, policy in enumerate(POLICIES):
            ax.bar(
                positions + (index - centre) * width,
                data[policy].to_numpy(),
                width=width * 0.9,
                color=COLORS[policy],
                edgecolor="white",
                linewidth=0.35,
                zorder=3,
            )

        if reference is not None:
            ax.axhline(reference, color="#333333", linewidth=0.9,
                       linestyle=(0, (4, 3)), zorder=4)

        top = float(data[POLICIES].to_numpy().max())
        ax.set_ylim(0.0, top * (1.16 if reference is None else 1.22))
        ax.set_xticks(positions)
        ax.set_xticklabels(labels, rotation=rotate, ha="right", fontsize=7.6)
        ax.set_title(family, fontweight="bold", pad=7)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.set_axisbelow(True)
        ax.grid(axis="x", visible=False)
        ax.margins(x=0.015)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)

        for key in data.index:
            assert int(counts.loc[(family, key)]) > 0

    handles = [Patch(facecolor=COLORS[policy], edgecolor="white", label=policy)
               for policy in POLICIES]
    fig.legend(handles=handles, labels=POLICIES, loc="upper center", ncol=6,
               frameon=False, bbox_to_anchor=(0.5, 0.945), handlelength=1.9,
               columnspacing=1.9)
    fig.suptitle(title, fontsize=15, fontweight="bold", y=0.995)
    fig.text(0.5, 0.012, footnote, ha="center", fontsize=9, color="#444444")
    fig.subplots_adjust(left=0.058, right=0.988, bottom=0.115, top=0.862,
                        wspace=0.24, hspace=0.46)

    for extension in ("png", "pdf", "svg"):
        fig.savefig(FIGURES / f"{stem}.{extension}")
    plt.close(fig)


def main():
    configure()
    FIGURES.mkdir(parents=True, exist_ok=True)
    scores, mt, mp, st, ct, cp = load_grouped()

    draw_bars(
        mt, ct,
        "Average Makespan versus Number of Tasks",
        "Workflow task level", "Average makespan",
        "average_makespan_vs_tasks_bars",
        "Grouped columns, zero baseline; arithmetic means over available Variant B instances. Lower is better.",
    )
    draw_bars(
        mp, cp,
        "Average Makespan versus Number of Processors",
        "Number of processors", "Average makespan",
        "average_makespan_vs_processors_bars",
        "Grouped columns, zero baseline; arithmetic means over available Variant B instances. Lower is better.",
        rotate=0,
    )
    draw_bars(
        st, ct,
        "Average Speedup versus Number of Tasks",
        "Workflow task level", "Average speedup",
        "average_speedup_vs_tasks_bars",
        "Grouped columns, zero baseline; dashed line marks speedup = 1 (no gain). Higher is better.",
        reference=1.0,
    )

    metadata = {
        "dataset": "Variant B (KNOB LADDER)",
        "chart_type": "grouped column (bar)",
        "instances": len(scores),
        "families": FAMILIES,
        "policies": POLICIES,
        "figures": [
            {"stem": "average_makespan_vs_tasks_bars", "groups": len(mt)},
            {"stem": "average_makespan_vs_processors_bars", "groups": len(mp)},
            {"stem": "average_speedup_vs_tasks_bars", "groups": len(st)},
        ],
        "inputs": {
            "variantB_scores.csv": hashlib.sha256((ROOT / "docs/benchmark/variantB_scores.csv").read_bytes()).hexdigest(),
            "speedup_scores.csv": hashlib.sha256((OUT / "speedup_scores.csv").read_bytes()).hexdigest(),
        },
        "notes": [
            "Bars share a zero baseline, so small relative differences are visually compressed by design.",
            "Points are arithmetic means over all available instances in each family and task/processor group.",
            "Task levels are categorical labels, matching the report tables; Genome uses established level labels.",
            "Speedup is best single-processor sequential time divided by algorithm makespan.",
            "Variant B is winner-enriched: 1,598 selected ECTD winners and 240 added non-winners.",
        ],
    }
    (FIGURES / "bar_graph_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")

    print(f"Wrote 9 bar figure files to {FIGURES}")
    print(f"Validated {len(scores)} instances; groups: tasks={len(mt)}, processors={len(mp)}, speedup={len(st)}")
    for stem in ("average_makespan_vs_tasks_bars", "average_makespan_vs_processors_bars",
                 "average_speedup_vs_tasks_bars"):
        for extension in ("png", "pdf", "svg"):
            path = FIGURES / f"{stem}.{extension}"
            assert path.exists() and path.stat().st_size > 1000
            print(f"{path.name}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
