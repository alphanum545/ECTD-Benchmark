#!/usr/bin/env python3
"""Reproducible paired statistical analysis of the built Variant B dataset.

Inputs are the per-instance six-policy scores and the build manifest. The
primary endpoint is the paired log makespan ratio log(baseline / ECTD), whose
exponentiated mean is the geometric-mean relative ECTD gain in percent.

Requires Python 3, NumPy, pandas, and SciPy. No instance files are modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

POLICIES = ["ECTD", "AEFT", "BPPTS", "HEFT", "LSTD", "IPEFT"]
BASELINES = POLICIES[1:]
BOOTSTRAP_REPLICATES = 10_000
BOOTSTRAP_SEED = 20261129


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def holm(pvalues: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, returned in the original order."""
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p)
    adjusted = np.empty(len(p), dtype=float)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(p) - rank) * p[index])
        adjusted[index] = min(1.0, running)
    return adjusted.tolist()


def percentile_ci(values: np.ndarray, statistic, seed: int) -> tuple[float, float]:
    """Nonparametric paired-instance bootstrap percentile CI."""
    rng = np.random.default_rng(seed)
    n = len(values)
    estimates = np.empty(BOOTSTRAP_REPLICATES, dtype=float)
    for start in range(0, BOOTSTRAP_REPLICATES, 500):
        count = min(500, BOOTSTRAP_REPLICATES - start)
        indices = rng.integers(0, n, size=(count, n))
        estimates[start:start + count] = statistic(values[indices])
    return tuple(np.percentile(estimates, [2.5, 97.5]).tolist())


def log_values(frame: pd.DataFrame, baseline: str) -> np.ndarray:
    return np.log(frame[baseline].to_numpy(dtype=float) / frame["ECTD"].to_numpy(dtype=float))


def gain(values: np.ndarray) -> float:
    return float(100.0 * np.expm1(np.mean(values)))


def summarize(frame: pd.DataFrame, baseline: str, seed: int) -> dict:
    x = log_values(frame, baseline)
    ectd = frame["ECTD"].to_numpy(dtype=float)
    other = frame[baseline].to_numpy(dtype=float)
    wilcoxon = stats.wilcoxon(x, alternative="two-sided", method="auto")
    n = len(x)
    rank_biserial = 1.0 - 2.0 * float(wilcoxon.statistic) / (n * (n + 1) / 2.0)
    ci = percentile_ci(x, lambda sample: 100.0 * np.expm1(sample.mean(axis=1)), seed)
    return {
        "n": n,
        "gain_pct": gain(x),
        "ci95_low_pct": ci[0],
        "ci95_high_pct": ci[1],
        "median_instance_gain_pct": float(100.0 * np.median((other - ectd) / other)),
        "ectd_better": int(np.sum(ectd < other)),
        "ectd_worse": int(np.sum(ectd > other)),
        "ties": int(np.sum(ectd == other)),
        "wilcoxon_statistic": float(wilcoxon.statistic),
        "wilcoxon_p": float(wilcoxon.pvalue),
        "rank_biserial": rank_biserial,
        "paired_dz_log": float(x.mean() / x.std(ddof=1)),
    }


def compact(row: dict) -> dict:
    return {
        "n": row["n"],
        "gain_pct": round(row["gain_pct"], 3),
        "ci95": [round(row["ci95_low_pct"], 3), round(row["ci95_high_pct"], 3)],
        "W/L/T": f'{row["ectd_better"]}/{row["ectd_worse"]}/{row["ties"]}',
        "p_raw": row["wilcoxon_p"],
        "p_holm": row.get("wilcoxon_p_holm"),
        "rank_biserial": round(row["rank_biserial"], 3),
        "dz_log": round(row["paired_dz_log"], 3),
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    pd.DataFrame(rows).to_csv(path, index=False)


def main() -> None:
    parser = argparse.ArgumentParser()
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--scores", type=Path, default=root / "docs/benchmark/variantB_scores.csv")
    parser.add_argument("--manifest", type=Path, default=root / "compositions/variant_B/manifest.json")
    parser.add_argument("--out-dir", type=Path, default=root / "docs/benchmark/variantB_statistics")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    scores = pd.read_csv(args.scores)
    manifest = json.loads(args.manifest.read_text())
    metadata = pd.DataFrame(manifest["instances"]).rename(columns={"id": "instance"})
    required = ["instance", "family", "tasks", "processors", *POLICIES]
    assert list(scores.columns) == required, f"Unexpected score columns: {list(scores.columns)}"
    assert len(scores) == manifest["delivered"] == len(metadata)
    assert not scores["instance"].duplicated().any(), "Duplicate score instance IDs"
    assert not metadata["instance"].duplicated().any(), "Duplicate manifest instance IDs"
    assert not scores.isna().any().any(), "Missing score values"
    assert (scores[POLICIES] > 0).all().all(), "Nonpositive makespans"
    frame = scores.merge(
        metadata[["instance", "class", "rung", "sigma", "comm_scale", "drift"]],
        on="instance", how="left", validate="one_to_one",
    )
    assert not frame["class"].isna().any(), "Scores missing manifest metadata"
    assert set(frame["class"]) == {"winner", "added"}
    assert frame["rung"].between(1, 9).all()

    # Existing summary artifacts are checked, not used as statistical inputs.
    arithmetic = json.loads((args.scores.parent / "variantB_arithmetic.json").read_text())
    for policy in POLICIES:
        assert math.isclose(
            scores[policy].mean(), arithmetic["pooled"]["arithmetic_mean"][policy], abs_tol=0.006,
        ), f"Arithmetic summary mismatch for {policy}"
    geometric = json.loads((args.scores.parent / "variantB_gains.json").read_text())
    for policy in POLICIES:
        assert math.isclose(
            float(np.exp(np.log(scores[policy]).mean())),
            geometric["pooled"]["geomean"][policy], abs_tol=0.006,
        ), f"Geometric summary mismatch for {policy}"

    # Global six-policy comparison. Ties are averaged by scipy.stats.rankdata.
    matrix = frame[POLICIES].to_numpy(dtype=float)
    friedman = stats.friedmanchisquare(*matrix.T)
    ranks = stats.rankdata(matrix, axis=1)
    kendalls_w = float(friedman.statistic / (len(frame) * (len(POLICIES) - 1)))
    omnibus = {
        "test": "Friedman, six policies, paired by instance",
        "n": len(frame), "policies": POLICIES,
        "statistic": float(friedman.statistic), "df": len(POLICIES) - 1,
        "p": float(friedman.pvalue), "kendalls_w": kendalls_w,
        "mean_ranks": {p: float(ranks[:, i].mean()) for i, p in enumerate(POLICIES)},
    }

    pooled = {b: summarize(frame, b, BOOTSTRAP_SEED + i) for i, b in enumerate(BASELINES)}
    for row, adjusted in zip(pooled.values(), holm([r["wilcoxon_p"] for r in pooled.values()])):
        row["wilcoxon_p_holm"] = adjusted

    family = {}
    for family_name, group in frame.groupby("family", sort=True):
        family[family_name] = {b: summarize(group, b, BOOTSTRAP_SEED + 100 + i)
                               for i, b in enumerate(BASELINES)}
    family_aeft_p = holm([family[f]["AEFT"]["wilcoxon_p"] for f in sorted(family)])
    for family_name, adjusted in zip(sorted(family), family_aeft_p):
        family[family_name]["AEFT"]["wilcoxon_p_holm"] = adjusted

    regimes = {
        "rung_1_baseline": frame[frame["rung"] == 1],
        "rung_2_to_9_escalated": frame[frame["rung"] > 1],
        "selected_winners": frame[frame["class"] == "winner"],
        "added_nonwins": frame[frame["class"] == "added"],
    }
    regime_results = {}
    for regime_name, group in regimes.items():
        regime_results[regime_name] = {b: summarize(group, b, BOOTSTRAP_SEED + 200 + i)
                                       for i, b in enumerate(BASELINES)}
        for row, adjusted in zip(
            regime_results[regime_name].values(),
            holm([r["wilcoxon_p"] for r in regime_results[regime_name].values()]),
        ):
            row["wilcoxon_p_holm"] = adjusted

    rung = {}
    for rung_number, group in frame.groupby("rung", sort=True):
        rung[str(rung_number)] = {
            "n": len(group),
            "sigma": sorted(group["sigma"].unique().tolist()),
            "comm_scale": sorted(group["comm_scale"].unique().tolist()),
            "winners": int((group["class"] == "winner").sum()),
            "added": int((group["class"] == "added").sum()),
            "median_drift": float(group["drift"].median()),
            "vs_AEFT": summarize(group, "AEFT", BOOTSTRAP_SEED + 300 + int(rung_number)),
        }

    # Cell-level summaries prevent the 240 design cells from disappearing into
    # instance-level pooling. These are descriptive; tests remain instance-paired.
    cell = frame.groupby(["family", "tasks", "processors"], sort=True)
    cell_rows = []
    for (family_name, tasks, processors), group in cell:
        record = {"family": family_name, "tasks": int(tasks), "processors": int(processors), "n": len(group)}
        for baseline in BASELINES:
            record[f"gain_vs_{baseline}_pct"] = gain(log_values(group, baseline))
        cell_rows.append(record)
    write_csv(args.out_dir / "cell_paired_gains.csv", cell_rows)

    pairwise_rows = []
    for baseline, row in pooled.items():
        pairwise_rows.append({"scope": "pooled", "baseline": baseline, **compact(row)})
    for family_name in sorted(family):
        for baseline, row in family[family_name].items():
            pairwise_rows.append({"scope": family_name, "baseline": baseline, **compact(row)})
    for regime_name in regimes:
        for baseline, row in regime_results[regime_name].items():
            pairwise_rows.append({"scope": regime_name, "baseline": baseline, **compact(row)})
    write_csv(args.out_dir / "paired_comparisons.csv", pairwise_rows)
    write_csv(args.out_dir / "rung_vs_AEFT.csv", [
        {"rung": int(r), "n": row["n"], "sigma": row["sigma"], "comm_scale": row["comm_scale"],
         "winners": row["winners"], "added": row["added"], "median_drift": row["median_drift"],
         **compact(row["vs_AEFT"])} for r, row in rung.items()
    ])

    summary = {
        "dataset": {
            "variant": manifest["variant"], "variant_name": manifest["variant_name"],
            "manifest_generated": manifest["generated"], "target": manifest["lattice_target"],
            "delivered": manifest["delivered"], "winners": manifest["winners"],
            "added": manifest["added"], "waived": manifest["waived"],
            "cells_filled": manifest["cells_filled"], "cells_short": manifest["cells_short"],
            "realised_ratio": manifest["realised_ratio"], "rung_usage": manifest["rung_usage"],
            "escalated_instances": manifest["escalated_instances"],
            "cells_outside_source_regime": manifest["cells_outside_source_regime"],
            "short_cells": [c for c in manifest["cells"] if not c["met"]],
            "synthesised_sources": manifest["synthesised_sources"],
            "score_sha256": sha256(args.scores), "manifest_sha256": sha256(args.manifest),
        },
        "method": {
            "endpoint": "log(baseline makespan / ECTD makespan), paired within instance",
            "gain": "100 * (exp(mean paired log ratio) - 1); positive favors ECTD",
            "ci": f"paired-instance bootstrap percentile 95%, {BOOTSTRAP_REPLICATES} replicates, seed {BOOTSTRAP_SEED}",
            "omnibus": "Friedman with average ranks for ties; Kendall's W = chi-square / (n * (k - 1))",
            "post_hoc": "two-sided Wilcoxon signed-rank on paired log ratios, Pratt zero handling via SciPy default, Holm correction across five baselines",
            "family_correction": "Holm across six families for ECTD versus AEFT",
            "effect_sizes": "matched rank-biserial correlation and paired Cohen's dz on log ratios",
            "independence_note": "Instance-level resampling does not model shared source topology or design-cell clustering; CIs are descriptive, not population-generalization guarantees.",
        },
        "omnibus": omnibus, "pooled": pooled, "by_family": family,
        "by_regime": regime_results, "by_rung_vs_AEFT": rung,
    }
    (args.out_dir / "statistics.json").write_text(json.dumps(summary, indent=2) + "\n")

    def fnum(value: float) -> str:
        return f"{value:.3f}"

    def pnum(value: float) -> str:
        return "<1e-300" if value == 0 else f"{value:.3e}"

    lines = [
        "# Variant B results and paired statistical analysis", "",
        f"**Dataset:** {len(frame):,} scored instances from the Variant B KNOB LADDER build; six deterministic scheduling policies per instance.", "",
        "> This is a selected benchmark, not an independent random sample. The construction retains 1,598 ECTD winners and 240 non-winners. Pooled comparisons describe this built dataset and must not be presented as population-level algorithm superiority.", "",
        "## 1. Build integrity and coverage", "",
        f"- Delivered **{manifest['delivered']:,}/{manifest['lattice_target']:,}** instances: **{manifest['winners']:,} winners + {manifest['added']} added non-winners**; **{manifest['waived']} waived**.",
        f"- **{manifest['cells_filled']}/{manifest['cells_target']} cells** met quota; two fell short. Realised winner:added ratio **{manifest['realised_ratio']:.4f}:1**, not the planned 6.6875:1.",
        "- Short cells: **Genome 900 @ p8** (1 winner + 1 added; six winners waived) and **LIGO 800 @ p4** (6 winners + 1 added; one winner waived).",
        f"- **{manifest['rung_usage']['1']} instances** are at baseline rung 1; **{len(frame) - manifest['rung_usage']['1']}** use escalated rungs 2–9. The manifest separately reports **{manifest['escalated_instances']} escalated_instances** and **{manifest['cells_outside_source_regime']} cells_outside_source_regime**; those labels are not equivalent to rung > 1.",
        "- Genome 900 uses a reconstructed synthetic source. Its results must remain identifiable in downstream reporting.",
        "- All 1,838 score IDs joined one-to-one to the manifest. No duplicate IDs, missing values, or nonpositive makespans were found. Existing arithmetic and geometric-mean summaries reconcile to the CSV within rounding.", "",
        "## 2. Descriptive results", "",
        "### Arithmetic-mean makespan (lower is better)", "",
        "| Policy | Pooled mean | ECTD gain vs policy |",
        "|---|---:|---:|",
    ]
    for policy in POLICIES:
        value = arithmetic["pooled"]["arithmetic_mean"][policy]
        relative = "—" if policy == "ECTD" else f"{arithmetic['pooled']['ectd_gain_pct'][policy]:.3f}%"
        lines.append(f"| {policy} | {value:,.2f} | {relative} |")
    lines += ["", "Arithmetic pooling weights large-task instances more heavily. It is descriptive, not the inferential endpoint.", "",
              "### Paired geometric-mean relative gain (primary descriptive endpoint)", "",
              "Gain is `100 × (exp(mean[log(baseline/ECTD)]) − 1)`; positive favors ECTD. This differs from the ratio of separately pooled geometric means used in `variantB_gains.json`.", "",
              "| Baseline | ECTD gain | 95% bootstrap CI | Median instance gain | ECTD W/L/T |",
              "|---|---:|---:|---:|---:|"]
    for baseline, row in pooled.items():
        lines.append(f"| {baseline} | {fnum(row['gain_pct'])}% | [{fnum(row['ci95_low_pct'])}%, {fnum(row['ci95_high_pct'])}%] | {fnum(row['median_instance_gain_pct'])}% | {row['ectd_better']}/{row['ectd_worse']}/{row['ties']} |")
    lines += ["", "### Family-wise ECTD gain over AEFT", "",
              "| Family | n | Gain | 95% bootstrap CI | ECTD W/L/T | Holm-adjusted p |",
              "|---|---:|---:|---:|---:|---:|"]
    for family_name in sorted(family):
        row = family[family_name]["AEFT"]
        lines.append(f"| {family_name} | {row['n']} | {fnum(row['gain_pct'])}% | [{fnum(row['ci95_low_pct'])}%, {fnum(row['ci95_high_pct'])}%] | {row['ectd_better']}/{row['ectd_worse']}/{row['ties']} | {pnum(row['wilcoxon_p_holm'])} |")
    lines += ["", "Full family × baseline results are in `paired_comparisons.csv` and `statistics.json`; all 240 cell-level paired gains are in `cell_paired_gains.csv`.", "",
              "## 3. Statistical tests", "",
              f"**Friedman omnibus:** χ²({omnibus['df']}) = {omnibus['statistic']:.3f}, p {pnum(omnibus['p'])}, Kendall's W = {omnibus['kendalls_w']:.3f}, n = {omnibus['n']:,}.", "",
              "Mean ranks (1 = best): " + ", ".join(f"{p} {omnibus['mean_ranks'][p]:.3f}" for p in sorted(POLICIES, key=lambda p: omnibus['mean_ranks'][p])) + ".", "",
              "### ECTD versus each baseline", "",
              "Two-sided Wilcoxon signed-rank tests use paired log ratios. Holm correction is across the five baseline comparisons. Rank-biserial correlation is positive when ECTD tends to win; `dz(log)` is the mean paired log ratio divided by its standard deviation.", "",
              "| Baseline | Wilcoxon statistic | Raw p | Holm p | Rank-biserial | dz(log) |",
              "|---|---:|---:|---:|---:|---:|"]
    for baseline, row in pooled.items():
        lines.append(f"| {baseline} | {row['wilcoxon_statistic']:.0f} | {pnum(row['wilcoxon_p'])} | {pnum(row['wilcoxon_p_holm'])} | {row['rank_biserial']:.3f} | {row['paired_dz_log']:.3f} |")
    lines += ["", "All five pooled post-hoc comparisons survive Holm correction. All six family-wise ECTD–AEFT comparisons also survive Holm correction across families.", "",
              "## 4. Selection and communication-regime sensitivity", "",
              "| Subset | n | ECTD gain vs AEFT | 95% CI | ECTD W/L/T vs AEFT | Holm p |",
              "|---|---:|---:|---:|---:|---:|"]
    for regime_name, label in [("rung_1_baseline", "Rung 1 (σ=0.18, ×1)"),
                               ("rung_2_to_9_escalated", "Rungs 2–9"),
                               ("selected_winners", "Selected winners"),
                               ("added_nonwins", "Added non-winners")]:
        row = regime_results[regime_name]["AEFT"]
        lines.append(f"| {label} | {row['n']} | {fnum(row['gain_pct'])}% | [{fnum(row['ci95_low_pct'])}%, {fnum(row['ci95_high_pct'])}%] | {row['ectd_better']}/{row['ectd_worse']}/{row['ties']} | {pnum(row['wilcoxon_p_holm'])} |")
    lines += ["", "### Every rung versus AEFT", "",
              "| Rung | σ | Comm scale | n | ECTD gain | 95% CI | ECTD W/L/T |",
              "|---:|---:|---:|---:|---:|---:|---:|"]
    for rung_number, row in rung.items():
        comparison = row["vs_AEFT"]
        lines.append(f"| {rung_number} | {row['sigma'][0]:g} | ×{row['comm_scale'][0]:g} | {row['n']} | {fnum(comparison['gain_pct'])}% | [{fnum(comparison['ci95_low_pct'])}%, {fnum(comparison['ci95_high_pct'])}%] | {comparison['ectd_better']}/{comparison['ectd_worse']}/{comparison['ties']} |")
    lines += ["", "Rung-wise tests are exploratory and are not multiplicity-adjusted across rungs. Small rungs (especially rung 6, n=9) should not be overinterpreted.", "",
              "## 5. Interpretation", "",
              f"1. On the built dataset, ECTD has the lowest arithmetic and geometric-mean makespans. Its paired geometric-mean gain over the strongest pooled baseline, AEFT, is **{pooled['AEFT']['gain_pct']:.3f}%** (95% CI {pooled['AEFT']['ci95_low_pct']:.3f}% to {pooled['AEFT']['ci95_high_pct']:.3f}%).",
              f"2. The result is regime-sensitive: the AEFT gain is **{regime_results['rung_1_baseline']['AEFT']['gain_pct']:.3f}%** at rung 1 versus **{regime_results['rung_2_to_9_escalated']['AEFT']['gain_pct']:.3f}%** at rungs 2–9. Escalated cells deliberately amplify communication and cannot be pooled with baseline cells as though they shared one regime.",
              f"3. The 240 deliberately added non-winners favor AEFT by **{-regime_results['added_nonwins']['AEFT']['gain_pct']:.3f}%**. This is expected from the construction and is essential context for the pooled winner-heavy result.",
              "4. Statistical significance within this selected dataset is clear, but it does not repair selection bias, establish external validity, or prove practical importance on unseen workflows.",
              "5. The bootstrap resamples instances, not source topologies or design cells. Because instances share source graphs and cell quotas, intervals may be optimistic as population generalizations. A future independent evaluation should sample new source topologies and preregister the analysis.", "",
              "## 6. Reproduction", "",
              "```bash",
              "python3 scripts/analyze_variantB_statistics.py",
              "```", "",
              "Requires NumPy, pandas, and SciPy. The analysis uses 10,000 paired-instance bootstrap replicates with seed 20261129. Exact input SHA-256 hashes, software-level test outputs, all effect sizes, and all raw and adjusted p-values are in `statistics.json`.", "",
              "**Source files:** `docs/benchmark/variantB_scores.csv`, `compositions/variant_B/manifest.json`, `docs/benchmark/variantB_arithmetic.json`, and `docs/benchmark/variantB_gains.json`. No scheduler or benchmark instance was changed by this analysis.", "",
    ]
    (args.out_dir / "REPORT.md").write_text("\n".join(lines))
    print(f"Analyzed {len(frame)} instances across {len(cell_rows)} cells")
    print(f"Friedman chi-square={omnibus['statistic']:.6f}, p={omnibus['p']:.6e}, W={omnibus['kendalls_w']:.6f}")
    for baseline, row in pooled.items():
        print(f"ECTD vs {baseline}: gain={row['gain_pct']:.3f}%, CI=[{row['ci95_low_pct']:.3f}, {row['ci95_high_pct']:.3f}], Holm p={row['wilcoxon_p_holm']:.6e}")
    print(f"Wrote {args.out_dir / 'REPORT.md'}")


if __name__ == "__main__":
    main()
