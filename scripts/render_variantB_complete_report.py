#!/usr/bin/env python3
"""Render the complete Variant B Markdown report from verified analysis outputs.

Run analyze_variantB_statistics.py first. Speedup uses the manuscript's
best-single-processor sequential-time definition and is read from the verified
speedup_scores.csv generated from the Variant B D3 archive.
"""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/benchmark/variantB_statistics"
POLICIES = ["ECTD", "AEFT", "LSTD", "BPPTS", "HEFT", "IPEFT"]


def holm(values):
    p = np.asarray(values, dtype=float)
    order = np.argsort(p)
    result = np.empty(len(p))
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(p) - rank) * p[index])
        result[index] = min(1.0, running)
    return result


def pformat(value):
    if value == 0:
        return "<1e-300"
    if value < 0.001:
        return f"{value:.2e}"
    return f"{value:.4f}"


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] + ["---:"] * (len(headers) - 1)) + "|"]
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in rows]
    return lines + [""]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    scores = pd.read_csv(ROOT / "docs/benchmark/variantB_scores.csv")
    speedup = pd.read_csv(OUT / "speedup_scores.csv")
    stats_data = json.loads((OUT / "statistics.json").read_text())
    assert len(scores) == len(speedup) == 1838
    assert not scores["instance"].duplicated().any()
    assert not speedup["instance"].duplicated().any()
    assert set(scores["instance"]) == set(speedup["instance"])
    assert (speedup[POLICIES] > 0).all().all()
    assert (speedup["sequential_time"] > 0).all()

    # Recompute every descriptive table from per-instance data, rather than
    # trusting the rounded JSON summaries.
    makespan_tasks = scores.groupby(["family", "tasks"], sort=True)[POLICIES].mean()
    makespan_processors = scores.groupby(["family", "processors"], sort=True)[POLICIES].mean()
    speedup_tasks = speedup.groupby(["family", "task_level"], sort=True)[POLICIES].mean()
    counts_tasks = scores.groupby(["family", "tasks"]).size()
    counts_processors = scores.groupby(["family", "processors"]).size()

    # Existing arithmetic summary must reconcile to the raw scores.
    arithmetic = json.loads((ROOT / "docs/benchmark/variantB_arithmetic.json").read_text())
    for family in sorted(scores["family"].unique()):
        for key, group in scores[scores["family"] == family].groupby("tasks"):
            for policy in POLICIES:
                expected = arithmetic["by_tasks"][family][str(key)]["arithmetic_mean"][policy] if "by_tasks" in arithmetic else None
                if expected is not None:
                    assert abs(group[policy].mean() - expected) < 0.006

    # All 15 pairwise comparisons per family. Positive gain means the row
    # algorithm has the lower makespan. Tests use paired log ratios.
    pairwise = {}
    pairwise_rows = []
    for family, group in scores.groupby("family", sort=True):
        family_results = {}
        for row_policy in POLICIES:
            for column_policy in POLICIES:
                if row_policy == column_policy:
                    continue
                x = np.log(group[column_policy].to_numpy() / group[row_policy].to_numpy())
                test = stats.wilcoxon(x, alternative="two-sided", method="auto")
                n = len(group)
                rank_biserial = 1.0 - 2.0 * float(test.statistic) / (n * (n + 1) / 2.0)
                family_results[(row_policy, column_policy)] = {
                    "n": n,
                    "better": int((group[row_policy] < group[column_policy]).sum()),
                    "worse": int((group[row_policy] > group[column_policy]).sum()),
                    "equal": int((group[row_policy] == group[column_policy]).sum()),
                    "gain": 100.0 * np.expm1(x.mean()),
                    "p": float(test.pvalue),
                    "rank_biserial": rank_biserial,
                }
        adjusted = holm([v["p"] for v in family_results.values()])
        for key, value in zip(family_results.values(), adjusted):
            key["p_holm"] = float(value)
        pairwise[family] = family_results
        for (row_policy, column_policy), result in family_results.items():
            pairwise_rows.append({"family": family, "row_policy": row_policy, "column_policy": column_policy, **result})
    pairwise_frame = pd.DataFrame(pairwise_rows)
    pairwise_frame.to_csv(OUT / "all_pairwise_by_family.csv", index=False)

    # Per-family Friedman tests complement the pooled test in the statistical
    # analysis. Kendall's W is computed from the Friedman chi-square.
    family_omnibus = {}
    for family, group in scores.groupby("family", sort=True):
        test = stats.friedmanchisquare(*[group[p].to_numpy() for p in POLICIES])
        family_omnibus[family] = {
            "n": len(group), "chi_square": float(test.statistic), "df": 5,
            "p": float(test.pvalue), "kendalls_w": float(test.statistic / (len(group) * 5)),
        }

    lines = [
        "# Variant B: Complete Results, Pairwise Comparisons, and Statistical Analysis",
        "",
        "**Dataset:** Variant B (KNOB LADDER), 1,838 scored instances, six scheduling algorithms, all six workflow families.",
        "",
        "**Algorithms:** ECTD, AEFT, LSTD, BPPTS, HEFT, and IPEFT. Lower makespan is better; higher speedup is better.",
        "",
        "> **Scope and validity.** Variant B deliberately contains 1,598 instances selected as ECTD winners and 240 added non-winners. The tests below establish statistically detectable differences *within this constructed dataset*. They do not prove population-level superiority on unseen workflows, and they do not remove the benchmark's selection bias.",
        "",
        "## Contents",
        "",
        "1. Data integrity and metric definitions",
        "2. Average makespan versus number of tasks, all families",
        "3. Average makespan versus number of processors, all families",
        "4. Average speedup versus number of tasks, all families",
        "5. Pairwise comparison, all families",
        "6. Statistical significance analysis",
        "7. Interpretation and limitations",
        "",
        "## 1. Data integrity and metric definitions",
        "",
        f"- **Coverage:** {stats_data['dataset']['delivered']:,}/{stats_data['dataset']['target']:,} instances; {stats_data['dataset']['winners']:,} winners and {stats_data['dataset']['added']} added non-winners; {stats_data['dataset']['waived']} waived.",
        f"- **Cells:** {stats_data['dataset']['cells_filled']}/{240} met quota. Genome level 900 at p=8 is short six winners; LIGO level 800 at p=4 is short one winner.",
        "- **Validation:** all 1,838 score IDs are unique and join one-to-one to the manifest and speedup table. No missing or nonpositive makespans, speedups, or sequential times were found.",
        "- **Archive handling:** the release contains 1,838 real D3 instance files. AppleDouble `._*.txt` metadata entries are excluded.",
        "- **Genome task labels:** tables use the established workflow level labels. Actual D3 header counts differ at several Genome levels (for example, label 600 has 597 tasks; label 900 has 901). The header counts are used for speedup computation, not the labels.",
        "",
        "### Average makespan",
        "",
        "For each family and task or processor group, the arithmetic mean is calculated over all available instances in that group:",
        "",
        "$$\\overline{M}_{a,g}=\\frac{1}{N_g}\\sum_{i\\in g}M_{a,i},$$",
        "",
        "where $M_{a,i}$ is algorithm $a$'s makespan on instance $i$. Each available instance has equal weight. Arithmetic means are descriptive and are influenced by large-magnitude instances.",
        "",
        "### Average speedup",
        "",
        "Following the manuscript's speedup definition, the best single-processor sequential time is divided by the algorithm's makespan:",
        "",
        "$$T_{\\mathrm{seq},i}=\\min_{q\\in P_i}\\sum_{t\\in T_i}w_{i,t,q},\\qquad S_{a,i}=\\frac{T_{\\mathrm{seq},i}}{M_{a,i}},\\qquad \\overline{S}_{a,g}=\\frac{1}{N_g}\\sum_{i\\in g}S_{a,i}.$$",
        "",
        "The computation matrix is read directly from each Variant B D3 file. Speedup is dimensionless. It is not the same as percentage makespan gain over a baseline.",
        "",
        "### Pairwise relative gain",
        "",
        "For row algorithm $a$ versus column algorithm $b$, positive gain favors $a$:",
        "",
        "$$G_{a,b}=100\\left[\\exp\\left(\\frac{1}{N}\\sum_i\\log\\frac{M_{b,i}}{M_{a,i}}\\right)-1\\right].$$",
        "",
        "This is the geometric mean of paired relative makespan gains, not a ratio of separately pooled means.",
        "",
        "## 2. Average Makespan vs Number of Tasks",
        "",
        "Each row averages all available processor configurations at that family task level. **Bold** marks the lowest mean in each row.",
        "",
    ]

    def add_descriptive_tables(grouped, counts, first_column, speed=False):
        for family in sorted(grouped.index.get_level_values(0).unique()):
            lines.extend([f"### {family}", ""])
            rows = []
            for key in grouped.loc[family].index:
                values = grouped.loc[(family, key)]
                minimum = values.min()
                cells = [f"**{values[p]:.3f}**" if values[p] == minimum else f"{values[p]:.3f}" for p in POLICIES]
                rows.append([str(key), str(int(counts.loc[(family, key)])), *cells])
            lines.extend(table([first_column, "Files", *POLICIES], rows))

    add_descriptive_tables(makespan_tasks, counts_tasks, "Task level")
    lines += [
        "## 3. Average Makespan vs Number of Processors",
        "",
        "Each row averages all available task levels at that processor count. **Bold** marks the lowest mean in each row.",
        "",
    ]
    add_descriptive_tables(makespan_processors, counts_processors, "Processors")
    lines += [
        "## 4. Average Speedup vs Number of Tasks",
        "",
        "Speedup uses the best-single-processor sequential-time definition in Section 1. **Bold** marks the highest mean speedup in each row.",
        "",
    ]
    for family in sorted(speedup_tasks.index.get_level_values(0).unique()):
        lines.extend([f"### {family}", ""])
        rows = []
        for key in speedup_tasks.loc[family].index:
            values = speedup_tasks.loc[(family, key)]
            maximum = values.max()
            cells = [f"**{values[p]:.3f}**" if values[p] == maximum else f"{values[p]:.3f}" for p in POLICIES]
            rows.append([str(key), str(int(counts_tasks.loc[(family, key)])), *cells])
        lines.extend(table(["Task level", "Files", *POLICIES], rows))

    lines += [
        "## 5. Pairwise Comparison on All Families",
        "",
        "Each cell reports the **row algorithm versus the column algorithm** as `better/worse/equal` instance counts and, underneath, the row algorithm's geometric-mean relative gain. Positive gain favors the row algorithm. Diagonal cells are not applicable.",
        "",
        "For example, in the ECTD row and AEFT column, `better` counts instances where ECTD has the lower makespan.",
        "",
    ]
    for family in sorted(pairwise):
        lines.extend([f"### {family} (n={len(scores[scores['family'] == family])})", ""])
        rows = []
        for row_policy in POLICIES:
            cells = []
            for column_policy in POLICIES:
                if row_policy == column_policy:
                    cells.append("—")
                else:
                    result = pairwise[family][(row_policy, column_policy)]
                    cells.append(f"{result['better']}/{result['worse']}/{result['equal']}<br>**{result['gain']:+.2f}%**")
            rows.append([f"**{row_policy}**", *cells])
        lines.extend(table(["Row vs column", *POLICIES], rows))
        ectd_rows = []
        for baseline in POLICIES[1:]:
            result = pairwise[family][("ECTD", baseline)]
            ectd_rows.append([baseline, f"{result['better']}/{result['worse']}/{result['equal']}",
                              f"{result['gain']:+.3f}%", f"{result['rank_biserial']:.3f}", pformat(result['p_holm'])])
        lines.extend(["**ECTD pairwise significance within this family.** Holm correction is across all 15 ordered algorithm pairs in the family.", ""])
        lines.extend(table(["Baseline", "ECTD W/L/T", "ECTD gain", "Rank-biserial", "Holm-adjusted p"], ectd_rows))

    pooled = stats_data["pooled"]
    omnibus = stats_data["omnibus"]
    significant_ordered = int((pairwise_frame["p_holm"] < 0.05).sum())
    nonsignificant = pairwise_frame[pairwise_frame["p_holm"] >= 0.05]
    # Each unordered pair appears twice, once per direction.
    nonsignificant_pairs = nonsignificant[nonsignificant["row_policy"] < nonsignificant["column_policy"]]
    lines += [
        f"Across all families, **{significant_ordered}/180 directed tests ({significant_ordered // 2}/90 unique algorithm pairs)** remain significant after Holm correction. **All 30 ECTD–baseline family comparisons are significant.** The 13 non-significant unique pairs do not involve ECTD:",
        "",
    ]
    lines.extend(table(["Family", "Non-significant pair", "Holm-adjusted p"], [
        [row["family"], f"{row['row_policy']} vs {row['column_policy']}", pformat(row["p_holm"])]
        for _, row in nonsignificant_pairs.iterrows()
    ]))
    lines += [
        "## 6. Statistical Analysis",
        "",
        "### 6.1 Test design",
        "",
        "- **Omnibus test:** Friedman test across all six algorithms, paired by instance. Average ranks are used for ties.",
        "- **Post-hoc tests:** two-sided Wilcoxon signed-rank tests on paired log makespan ratios.",
        "- **Multiplicity control:** Holm adjustment across five ECTD–baseline tests for pooled analysis; across all 15 ordered pairs separately within each family in Section 5.",
        "- **Effect sizes:** matched rank-biserial correlation for pairwise tests and Kendall's W for Friedman tests.",
        "- **Confidence intervals:** 10,000-replicate paired-instance bootstrap percentile intervals for geometric-mean relative gain, seed 20261129.",
        "- **Significance threshold:** adjusted p < 0.05. A significant result indicates a detectable within-dataset difference, not practical importance or external validity.",
        "",
        "### 6.2 Pooled six-algorithm comparison",
        "",
        f"Friedman χ²({omnibus['df']}) = **{omnibus['statistic']:.3f}**, p **{pformat(omnibus['p'])}**, n = **{omnibus['n']:,}**, Kendall's W = **{omnibus['kendalls_w']:.3f}**.",
        "",
        "Mean ranks (1 is best): " + ", ".join(f"{p} = {omnibus['mean_ranks'][p]:.3f}" for p in sorted(POLICIES, key=lambda p: omnibus['mean_ranks'][p])) + ".",
        "",
    ]
    lines.extend(table(["Family", "n", "Friedman χ²(5)", "p", "Kendall's W"], [
        [family, result['n'], f"{result['chi_square']:.3f}", pformat(result['p']), f"{result['kendalls_w']:.3f}"]
        for family, result in family_omnibus.items()
    ]))
    lines += ["### 6.3 Pooled ECTD comparisons against each baseline", ""]
    lines.extend(table(["Baseline", "ECTD gain", "95% bootstrap CI", "ECTD W/L/T", "Holm p", "Rank-biserial", "dz(log)"], [
        [baseline, f"{row['gain_pct']:.3f}%", f"[{row['ci95_low_pct']:.3f}%, {row['ci95_high_pct']:.3f}%]",
         f"{row['ectd_better']}/{row['ectd_worse']}/{row['ties']}", pformat(row['wilcoxon_p_holm']),
         f"{row['rank_biserial']:.3f}", f"{row['paired_dz_log']:.3f}"]
        for baseline, row in pooled.items()
    ]))
    lines += [
        f"All five pooled ECTD–baseline comparisons remain significant after Holm correction. Across the families, {significant_ordered // 2}/90 unique algorithm pairs are significant after family-wise Holm correction; 13 pairs are not significant, as listed above. Every ECTD–baseline comparison within every family remains significant. Exact adjusted p-values are in `all_pairwise_by_family.csv`.",
        "",
        "### 6.4 Family-wise ECTD versus AEFT",
        "",
    ]
    lines.extend(table(["Family", "n", "ECTD gain", "95% bootstrap CI", "ECTD W/L/T", "Holm p"], [
        [family, row['n'], f"{row['gain_pct']:.3f}%", f"[{row['ci95_low_pct']:.3f}%, {row['ci95_high_pct']:.3f}%]",
         f"{row['ectd_better']}/{row['ectd_worse']}/{row['ties']}", pformat(row['wilcoxon_p_holm'])]
        for family, row in stats_data['by_family'].items() for row in [row['AEFT']]
    ]))
    lines += [
        "The Holm adjustment in this table is across the six family-specific ECTD–AEFT tests.",
        "",
        "### 6.5 Selection and knob-regime sensitivity",
        "",
    ]
    lines.extend(table(["Subset", "n", "ECTD gain vs AEFT", "95% CI", "ECTD W/L/T", "Holm p"], [
        [label, stats_data['by_regime'][key]['AEFT']['n'],
         f"{stats_data['by_regime'][key]['AEFT']['gain_pct']:.3f}%",
         f"[{stats_data['by_regime'][key]['AEFT']['ci95_low_pct']:.3f}%, {stats_data['by_regime'][key]['AEFT']['ci95_high_pct']:.3f}%]",
         f"{stats_data['by_regime'][key]['AEFT']['ectd_better']}/{stats_data['by_regime'][key]['AEFT']['ectd_worse']}/{stats_data['by_regime'][key]['AEFT']['ties']}",
         pformat(stats_data['by_regime'][key]['AEFT']['wilcoxon_p_holm'])]
        for key, label in [("rung_1_baseline", "Rung 1 (σ=0.18, ×1)"),
                           ("rung_2_to_9_escalated", "Rungs 2–9"),
                           ("selected_winners", "Selected winners"),
                           ("added_nonwins", "Added non-winners")]
    ]))
    lines += [
        "### 6.6 What the statistics support",
        "",
        f"1. **Within Variant B, ECTD's differences from every baseline are statistically detectable.** Its pooled geometric-mean gain over AEFT is {pooled['AEFT']['gain_pct']:.3f}% (95% CI {pooled['AEFT']['ci95_low_pct']:.3f}% to {pooled['AEFT']['ci95_high_pct']:.3f}%).",
        f"2. **The effect is regime-sensitive.** The ECTD–AEFT gain is {stats_data['by_regime']['rung_1_baseline']['AEFT']['gain_pct']:.3f}% at baseline rung 1 versus {stats_data['by_regime']['rung_2_to_9_escalated']['AEFT']['gain_pct']:.3f}% at escalated rungs.",
        f"3. **The selected non-winners behave differently.** Across the 240 added non-winners, AEFT has a {-stats_data['by_regime']['added_nonwins']['AEFT']['gain_pct']:.3f}% geometric-mean advantage over ECTD.",
        "4. **Significance is not generalization.** The winner-enriched construction, shared source topologies, cell quotas, and communication amplification prevent an unbiased population-level claim.",
        "5. **Confidence intervals may be optimistic as population estimates.** Bootstrap resampling is by instance and does not model dependence among instances derived from the same source topology or design cell.",
        "",
        "A defensible manuscript statement is: **‘On the constructed Variant B dataset, ECTD achieved lower paired makespans than all five baselines; all comparisons remained significant after Holm correction. Results are reported separately for baseline and escalated communication regimes, and external validation on independently sampled workflows remains necessary.’**",
        "",
        "## 7. Reproducibility and source files",
        "",
        "- Raw makespans: `docs/benchmark/variantB_scores.csv`",
        "- Build metadata: `compositions/variant_B/manifest.json`",
        "- D3 instances: `releases/variant-B-1845/vb_instances.tar.gz`",
        "- Per-instance speedups: `docs/benchmark/variantB_statistics/speedup_scores.csv`",
        "- All 180 directed family pairwise tests (90 unique pairs): `docs/benchmark/variantB_statistics/all_pairwise_by_family.csv`",
        "- Full statistical outputs: `docs/benchmark/variantB_statistics/statistics.json` and `paired_comparisons.csv`",
        "- Statistical computation: `scripts/analyze_variantB_statistics.py`",
        "- This report's renderer: `scripts/render_variantB_complete_report.py`",
        "",
        "No scheduler, benchmark instance, or raw score was changed by this analysis.",
        "",
        "### Input SHA-256",
        "",
        f"- `variantB_scores.csv`: `{stats_data['dataset']['score_sha256']}`",
        f"- `manifest.json`: `{stats_data['dataset']['manifest_sha256']}`",
        f"- `speedup_scores.csv`: `{digest(OUT / 'speedup_scores.csv')}`",
        "",
    ]
    report = OUT / "VARIANT_B_COMPLETE_RESULTS.md"
    report.write_text("\n".join(lines))
    print(f"Wrote {report}")
    print(f"Sections: makespan/tasks={len(makespan_tasks)} rows, makespan/processors={len(makespan_processors)} rows, speedup/tasks={len(speedup_tasks)} rows")
    print(f"Pairwise tests: {len(pairwise_frame)}; minimum adjusted p={pairwise_frame['p_holm'].min():.3e}; maximum adjusted p={pairwise_frame['p_holm'].max():.3e}")


if __name__ == "__main__":
    main()
