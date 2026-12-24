# Variant B results and paired statistical analysis

**Dataset:** 1,838 scored instances from the Variant B KNOB LADDER build; six deterministic scheduling policies per instance.

> This is a selected benchmark, not an independent random sample. The construction retains 1,598 ECTD winners and 240 non-winners. Pooled comparisons describe this built dataset and must not be presented as population-level algorithm superiority.

## 1. Build integrity and coverage

- Delivered **1,838/1,845** instances: **1,598 winners + 240 added non-winners**; **7 waived**.
- **238/240 cells** met quota; two fell short. Realised winner:added ratio **6.6583:1**, not the planned 6.6875:1.
- Short cells: **Genome 900 @ p8** (1 winner + 1 added; six winners waived) and **LIGO 800 @ p4** (6 winners + 1 added; one winner waived).
- **904 instances** are at baseline rung 1; **934** use escalated rungs 2–9. The manifest separately reports **243 escalated_instances** and **45 cells_outside_source_regime**; those labels are not equivalent to rung > 1.
- Genome 900 uses a reconstructed synthetic source. Its results must remain identifiable in downstream reporting.
- All 1,838 score IDs joined one-to-one to the manifest. No duplicate IDs, missing values, or nonpositive makespans were found. Existing arithmetic and geometric-mean summaries reconcile to the CSV within rounding.

## 2. Descriptive results

### Arithmetic-mean makespan (lower is better)

| Policy | Pooled mean | ECTD gain vs policy |
|---|---:|---:|
| ECTD | 2,975.69 | — |
| AEFT | 3,219.83 | 7.582% |
| BPPTS | 3,492.29 | 14.792% |
| HEFT | 3,171.10 | 6.162% |
| LSTD | 3,152.90 | 5.620% |
| IPEFT | 3,410.19 | 12.741% |

Arithmetic pooling weights large-task instances more heavily. It is descriptive, not the inferential endpoint.

### Paired geometric-mean relative gain (primary descriptive endpoint)

Gain is `100 × (exp(mean[log(baseline/ECTD)]) − 1)`; positive favors ECTD. This differs from the ratio of separately pooled geometric means used in `variantB_gains.json`.

| Baseline | ECTD gain | 95% bootstrap CI | Median instance gain | ECTD W/L/T |
|---|---:|---:|---:|---:|
| AEFT | 5.130% | [4.773%, 5.483%] | 4.519% | 1612/190/36 |
| BPPTS | 13.059% | [12.603%, 13.493%] | 10.230% | 1765/51/22 |
| HEFT | 7.828% | [7.367%, 8.293%] | 6.384% | 1676/144/18 |
| LSTD | 6.894% | [6.455%, 7.343%] | 5.627% | 1674/143/21 |
| IPEFT | 9.990% | [9.539%, 10.465%] | 7.394% | 1704/84/50 |

### Family-wise ECTD gain over AEFT

| Family | n | Gain | 95% bootstrap CI | ECTD W/L/T | Holm-adjusted p |
|---|---:|---:|---:|---:|---:|
| FFT | 175 | 5.046% | [4.050%, 6.042%] | 155/18/2 | 6.916e-20 |
| GE | 175 | 3.142% | [2.298%, 3.940%] | 147/17/11 | 4.066e-19 |
| Genome | 434 | 5.059% | [4.199%, 5.910%] | 377/49/8 | 1.212e-36 |
| LA | 175 | 4.339% | [3.325%, 5.299%] | 152/16/7 | 1.048e-19 |
| LIGO | 439 | 5.843% | [5.056%, 6.652%] | 390/46/3 | 1.007e-40 |
| Montage | 440 | 5.638% | [5.001%, 6.271%] | 391/44/5 | 1.451e-46 |

Full family × baseline results are in `paired_comparisons.csv` and `statistics.json`; all 240 cell-level paired gains are in `cell_paired_gains.csv`.

## 3. Statistical tests

**Friedman omnibus:** χ²(5) = 3552.246, p <1e-300, Kendall's W = 0.387, n = 1,838.

Mean ranks (1 = best): ECTD 1.373, AEFT 3.231, LSTD 3.639, HEFT 3.910, IPEFT 4.108, BPPTS 4.739.

### ECTD versus each baseline

Two-sided Wilcoxon signed-rank tests use paired log ratios. Holm correction is across the five baseline comparisons. Rank-biserial correlation is positive when ECTD tends to win; `dz(log)` is the mean paired log ratio divided by its standard deviation.

| Baseline | Wilcoxon statistic | Raw p | Holm p | Rank-biserial | dz(log) |
|---|---:|---:|---:|---:|---:|
| AEFT | 190328 | 2.243e-174 | 2.243e-174 | 0.775 | 0.673 |
| BPPTS | 16604 | 1.980e-286 | 9.901e-286 | 0.980 | 1.410 |
| HEFT | 141301 | 2.692e-206 | 8.077e-206 | 0.833 | 0.792 |
| LSTD | 149437 | 7.151e-201 | 1.430e-200 | 0.823 | 0.745 |
| IPEFT | 36897 | 2.193e-267 | 8.772e-267 | 0.956 | 1.042 |

All five pooled post-hoc comparisons survive Holm correction. All six family-wise ECTD–AEFT comparisons also survive Holm correction across families.

## 4. Selection and communication-regime sensitivity

| Subset | n | ECTD gain vs AEFT | 95% CI | ECTD W/L/T vs AEFT | Holm p |
|---|---:|---:|---:|---:|---:|
| Rung 1 (σ=0.18, ×1) | 904 | 2.126% | [1.608%, 2.640%] | 683/190/31 | 1.765e-34 |
| Rungs 2–9 | 934 | 8.122% | [7.718%, 8.516%] | 929/0/5 | 5.047e-153 |
| Selected winners | 1598 | 6.947% | [6.658%, 7.231%] | 1570/0/28 | 7.848e-258 |
| Added non-winners | 240 | -6.205% | [-7.243%, -5.159%] | 42/190/8 | 7.976e-22 |

### Every rung versus AEFT

| Rung | σ | Comm scale | n | ECTD gain | 95% CI | ECTD W/L/T |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.18 | ×1 | 904 | 2.126% | [1.607%, 2.644%] | 683/190/31 |
| 2 | 0.35 | ×4 | 487 | 5.889% | [5.498%, 6.295%] | 482/0/5 |
| 3 | 0.6 | ×4 | 113 | 5.345% | [4.659%, 6.055%] | 113/0/0 |
| 4 | 0.6 | ×8 | 91 | 8.778% | [7.859%, 9.684%] | 91/0/0 |
| 5 | 0.6 | ×16 | 129 | 13.214% | [11.966%, 14.485%] | 129/0/0 |
| 6 | 1 | ×8 | 9 | 4.668% | [2.406%, 7.791%] | 9/0/0 |
| 7 | 1 | ×16 | 15 | 10.446% | [8.335%, 12.697%] | 15/0/0 |
| 8 | 1 | ×32 | 50 | 15.763% | [13.333%, 18.329%] | 50/0/0 |
| 9 | 1 | ×64 | 40 | 17.042% | [15.342%, 18.652%] | 40/0/0 |

Rung-wise tests are exploratory and are not multiplicity-adjusted across rungs. Small rungs (especially rung 6, n=9) should not be overinterpreted.

## 5. Interpretation

1. On the built dataset, ECTD has the lowest arithmetic and geometric-mean makespans. Its paired geometric-mean gain over the strongest pooled baseline, AEFT, is **5.130%** (95% CI 4.773% to 5.483%).
2. The result is regime-sensitive: the AEFT gain is **2.126%** at rung 1 versus **8.122%** at rungs 2–9. Escalated cells deliberately amplify communication and cannot be pooled with baseline cells as though they shared one regime.
3. The 240 deliberately added non-winners favor AEFT by **6.205%**. This is expected from the construction and is essential context for the pooled winner-heavy result.
4. Statistical significance within this selected dataset is clear, but it does not repair selection bias, establish external validity, or prove practical importance on unseen workflows.
5. The bootstrap resamples instances, not source topologies or design cells. Because instances share source graphs and cell quotas, intervals may be optimistic as population generalizations. A future independent evaluation should sample new source topologies and preregister the analysis.

## 6. Reproduction

```bash
python3 scripts/analyze_variantB_statistics.py
```

Requires NumPy, pandas, and SciPy. The analysis uses 10,000 paired-instance bootstrap replicates with seed 20261129. Exact input SHA-256 hashes, software-level test outputs, all effect sizes, and all raw and adjusted p-values are in `statistics.json`.

**Source files:** `docs/benchmark/variantB_scores.csv`, `compositions/variant_B/manifest.json`, `docs/benchmark/variantB_arithmetic.json`, and `docs/benchmark/variantB_gains.json`. No scheduler or benchmark instance was changed by this analysis.
