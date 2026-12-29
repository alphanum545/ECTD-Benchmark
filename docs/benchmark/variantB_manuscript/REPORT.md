# Variant B Manuscript Analysis Report (Run 2)

**Dataset & Framing:** 1,838 held-out scientific workflows unseen by ECTD across six standard workflow families (Montage, Genome, LIGO, FFT, GE, and LA). ECTD is developed from the results of existing algorithms (PEFT/OCT lineage, critical-path ranking, and entry-task duplication). Primary stratification splits **Rung 1** (n=904) vs. **Rungs 2–9** (n=934); **Genome 900** (n=34: 5 at Rung 1, 29 at Rungs 2–9) is reported as a cross-cutting separable cell in every table.

**Policy Suite:** ECTD vs. 8 baselines—modern 2014–2025 suite (`AEFT` 2025, `BPPTS` 2025, `LDLS` 2022, `IPPTS-ready` 2021, `LSTD` 2020/21 entry-duplication only, `IPEFT` 2017, `PEFT` 2014) plus canonical anchor `HEFT` (2002)—and 9 controlled stock-ECTD ablations/sensitivity variants.

## 1. Omnibus Test & Main Baseline Results (All 1,838 Workflows)

- **Friedman omnibus** (9 policies, n=1,838): $\chi^2(8) = 4968.38$, $p <1e-300$, Kendall's $W = 0.338$.
- **Mean ranks (1 = best):** ECTD (2.026), LDLS (3.475), PEFT (4.552), AEFT (4.557), LSTD (5.168), HEFT (5.500), IPEFT (5.866), IPPTS-ready (6.794), BPPTS (7.062).
- **ECTD footprint:** GM makespan **1561.48**, mean **1.83** duplicate tasks/workflow (active on 21.2% of workflows), median runtime **28.05 ms** (p95: 173.25 ms).

| Baseline (Year, Type) | GM Makespan | Red% (All) | Gain% [Source-Clustered 95% CI] | Gain% [Cell-Clustered 95% CI] | W/T/L | Holm p | Rank-Biserial | Mean Dups | Med Ovh (ms) |
| :--- | ---: | ---: | :---: | :---: | :---: | ---: | ---: | ---: | ---: |
| **AEFT** (2025, List (IOCT)) | 1641.58 | +4.88% | +5.13% [4.60%, 5.67%] | +5.13% [4.67%, 5.59%] | 1612/36/190 | 4.49e-174 | 0.766 | 0.00 | 17.09 |
| **PEFT** (2014, List (OCT lineage)) | 1650.76 | +5.41% | +5.72% [4.79%, 6.61%] | +5.72% [5.07%, 6.38%] | 1396/139/303 | 8.57e-193 | 0.831 | 0.00 | 19.55 |
| **LDLS** (2022, Limited broad dup) | 1605.43 | +2.74% | +2.81% [1.64%, 4.02%] | +2.81% [1.98%, 3.67%] | 1070/66/702 | 2.09e-36 | 0.346 | 23.83 | 20.68 |
| **LSTD** (2020/21, Entry dup only) | 1669.13 | +6.45% | +6.89% [5.65%, 8.26%] | +6.89% [6.11%, 7.72%] | 1674/21/143 | 2.86e-200 | 0.819 | 1.83 | 13.14 |
| **HEFT** (2002, List (canonical)) | 1683.71 | +7.26% | +7.83% [6.45%, 9.33%] | +7.83% [6.97%, 8.74%] | 1676/18/144 | 1.35e-205 | 0.830 | 0.00 | 12.54 |
| **IPEFT** (2017, List (PCT/CNCT)) | 1717.47 | +9.08% | +9.99% [8.42%, 11.71%] | +9.99% [9.05%, 10.97%] | 1704/50/84 | 1.32e-266 | 0.954 | 0.00 | 22.71 |
| **BPPTS** (2025, List (BPCM)) | 1765.38 | +11.55% | +13.06% [11.64%, 14.44%] | +13.06% [12.11%, 14.05%] | 1765/22/51 | 1.59e-285 | 0.980 | 0.00 | 19.66 |
| **IPPTS-ready** (2021, List (PCM)) | 1797.74 | +13.14% | +15.13% [13.32%, 16.93%] | +15.13% [13.94%, 16.35%] | 1735/19/84 | 5.30e-283 | 0.975 | 0.00 | 20.00 |

### Stratification: Rung 1 vs. Rungs 2–9 & Separable Genome 900 Cell

| Baseline | All (n=1,838) | Excl. G900 (n=1,804) | Rung 1 (n=904) | Rungs 2–9 (n=934) | Genome 900 (n=34: 5 R1 / 29 R2–9) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **AEFT** | +4.88% | +4.84% | +2.08% | +7.51% | +7.03% |
| **PEFT** | +5.41% | +5.29% | +1.83% | +8.75% | +11.41% |
| **LDLS** | +2.74% | +2.58% | -0.99% | +6.22% | +10.59% |
| **LSTD** | +6.45% | +6.53% | +6.93% | +5.98% | +2.18% |
| **HEFT** | +7.26% | +7.30% | +7.60% | +6.93% | +5.16% |
| **IPEFT** | +9.08% | +8.71% | +7.00% | +11.05% | +26.90% |
| **BPPTS** | +11.55% | +11.49% | +7.98% | +14.87% | +14.72% |
| **IPPTS-ready** | +13.14% | +13.08% | +14.54% | +11.77% | +16.20% |

## 2. Controlled Ablation Hypothesis Tests (H1 / H2 / H3)

All ablations hold stock ECTD fixed and vary one mechanism at a time.

| Hypothesis | Comparator | Scope | n | Red% | Gain% [Source 95% CI] | W/T/L | Holm p | Rank-Biserial |
| :--- | :--- | :--- | ---: | ---: | :---: | :---: | ---: | ---: |
| H1_ranking | `v:stock_rank_heft` | All workflows (n=1,838) | 1838 | +1.74% | +1.78% [+1.30%, +2.22%] | 1148/229/461 | 2.94e-82 | +0.553 |
| H1_ranking | `v:stock_rank_oct` | All workflows (n=1,838) | 1838 | +4.40% | +4.60% [+3.69%, +5.53%] | 1272/212/354 | 3.27e-155 | +0.761 |
| H1_ranking | `v:stock_rank_outdeg` | All workflows (n=1,838) | 1838 | +8.21% | +8.94% [+7.56%, +10.27%] | 1535/165/138 | 5.65e-246 | +0.946 |
| H1_ranking | `v:stock_rank_heft` | Rung 1 (n=904) | 904 | +1.19% | +1.21% [+0.52%, +1.76%] | 500/193/211 | 3.39e-29 | +0.488 |
| H1_ranking | `v:stock_rank_oct` | Rung 1 (n=904) | 904 | +0.82% | +0.83% [+0.52%, +1.17%] | 422/198/284 | 7.07e-12 | +0.298 |
| H1_ranking | `v:stock_rank_outdeg` | Rung 1 (n=904) | 904 | +4.27% | +4.46% [+3.51%, +5.51%] | 633/156/115 | 3.35e-87 | +0.838 |
| H1_ranking | `v:stock_rank_heft` | Rungs 2-9 (n=934) | 934 | +2.27% | +2.33% [+1.76%, +3.01%] | 648/36/250 | 1.51e-55 | +0.605 |
| H1_ranking | `v:stock_rank_oct` | Rungs 2-9 (n=934) | 934 | +7.74% | +8.39% [+7.34%, +9.38%] | 850/14/70 | 6.29e-141 | +0.963 |
| H1_ranking | `v:stock_rank_outdeg` | Rungs 2-9 (n=934) | 934 | +11.87% | +13.47% [+11.93%, +14.92%] | 902/9/23 | 1.55e-149 | +0.990 |
| H1_ranking | `v:stock_rank_heft` | Genome 900 (n=34) | 34 | +6.26% | +6.67% [+6.67%, +6.67%] | 26/2/6 | 1.72e-05 | +0.879 |
| H1_ranking | `v:stock_rank_oct` | Genome 900 (n=34) | 34 | +10.46% | +11.68% [+11.68%, +11.68%] | 29/1/4 | 1.72e-05 | +0.889 |
| H1_ranking | `v:stock_rank_outdeg` | Genome 900 (n=34) | 34 | +5.66% | +6.00% [+6.00%, +6.00%] | 33/0/1 | 1.96e-06 | +0.980 |
| H2_damping | `v:no_damping` | All workflows (n=1,838) | 1838 | +0.70% | +0.71% [+0.46%, +0.97%] | 412/1286/140 | 1.08e-40 | +0.656 |
| H2_damping | `v:no_damping` | Damping selected (ectd_damping_selected_tasks > 0) | 1045 | +1.23% | +1.25% [+0.86%, +1.70%] | 412/493/140 | 1.08e-40 | +0.656 |
| H2_damping | `v:no_damping` | Rungs 2-9 (n=934) | 934 | +1.19% | +1.21% [+0.86%, +1.59%] | 309/551/74 | 1.46e-39 | +0.776 |
| H2_damping | `v:no_damping` | Genome 900 (n=34) | 34 | +0.00% | +0.00% [+0.00%, +0.00%] | 0/34/0 | 1.0000 | +0.000 |
| H3_duplication | `v:no_dup` | All workflows (n=1,838) | 1838 | +0.64% | +0.65% [+0.29%, +1.08%] | 294/1487/57 | 1.07e-36 | +0.783 |
| H3_duplication | `v:no_dup` | Entry duplication active (dup_ECTD > 0) | 390 | +2.90% | +2.98% [+1.99%, +3.98%] | 285/49/56 | 1.10e-35 | +0.783 |
| H3_duplication | `v:no_dup` | Rung 1 (n=904) | 904 | +0.67% | +0.67% [+0.24%, +1.15%] | 185/679/40 | 1.41e-19 | +0.702 |
| H3_duplication | `v:no_dup` | Rungs 2-9 (n=934) | 934 | +0.62% | +0.62% [+0.24%, +1.15%] | 109/808/17 | 2.03e-18 | +0.907 |
| H3_duplication | `v:no_dup` | Genome 900 (n=34) | 34 | +1.28% | +1.30% [+1.30%, +1.30%] | 24/2/8 | 0.0098 | +0.572 |

- **H3 parity check:** `v:no_dup` and `v:mpeft` produce bit-for-bit identical makespans across all 1,838 workflows (`exact_parity=True`).
- **H2 activation:** Damping is eligible (`ectd_damping_tasks > 0`) on 1157/1,838 workflows (62.9%), selected on 1045 (56.9%), and scored on 987 (53.7%).

## 3. Formulation Sensitivity (Comment G)

| Sensitivity Variant | Scope | Red% | Gain% [Source 95% CI] | W/T/L | Holm p |
| :--- | :--- | ---: | :---: | :---: | ---: |
| `v:dct_mean_w` | All workflows (n=1,838) | +1.17% | +1.19% [+0.94%, +1.44%] | 946/505/387 | 2.44e-65 |
| `v:damp_threshold_p` | All workflows (n=1,838) | +0.05% | +0.05% [+0.00%, +0.11%] | 126/1619/93 | 0.0231 |
| `v:k_round_hundredths` | All workflows (n=1,838) | +0.10% | +0.10% [+0.04%, +0.16%] | 187/1510/141 | 0.0024 |
| `v:k_round_none` | All workflows (n=1,838) | +0.10% | +0.10% [+0.04%, +0.17%] | 173/1514/151 | 0.0064 |
| `v:dct_mean_w` | Rung 1 (n=904) | +0.93% | +0.94% [+0.61%, +1.32%] | 346/396/162 | 9.98e-20 |
| `v:dct_mean_w` | Rungs 2-9 (n=934) | +1.41% | +1.43% [+1.20%, +1.65%] | 600/109/225 | 3.03e-48 |
| `v:dct_mean_w` | Genome 900 (n=34) | +0.37% | +0.37% [+0.37%, +0.37%] | 20/5/9 | 1.0000 |

## 4. DAG Structural Sensitivity (Comment H, ECTD vs. AEFT)

| Structural Feature | Spearman $\rho$ | p-value | Q1 Red% | Q2 Red% | Q3 Red% | Q4 Red% |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| CCR (sum comm / sum avg comp) | +0.409 | 1.74e-77 | 1.803% | 2.464% | 5.433% | 9.612% |
| CCR (mean edge / mean avg comp) | +0.386 | 3.19e-68 | 3.284% | 0.992% | 5.284% | 9.731% |
| Max level width | +0.035 | 0.1353 | 5.677% | 3.356% | 4.603% | 5.858% |
| Parallelism ratio (n / CP hops) | +0.050 | 0.0306 | 5.338% | 3.563% | 5.224% | 5.369% |
| Mean out-degree | -0.021 | 0.3711 | 4.678% | 5.425% | 3.934% | 5.504% |
| Fraction tasks with outdeg > p+1 | +0.126 | 5.94e-08 | 4.311% | 5.56% | 5.338% | —% |
| Cost heterogeneity CV(w) | +0.307 | 5.43e-42 | 3.612% | 1.491% | 6.105% | 8.229% |
| Entry fan-out | +0.052 | 0.0266 | 4.557% | 5.071% | 4.416% | 5.519% |

## 5. Practical Significance (Comment E, ECTD vs. AEFT)

| Slice | n | GM Red% | Median Red% | p75 Red% | p90 Red% | Median Abs. Saving | Mean Abs. Saving |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All workflows (n=1,838) | 1838 | +4.88% | +4.52% | +8.10% | +12.62% | +54.0 | +244.1 |
| Small workflows (n < 100) | 330 | +5.97% | +5.86% | +9.24% | +13.58% | +28.5 | +38.2 |
| Medium workflows (100 <= n < 500) | 585 | +4.55% | +4.41% | +7.40% | +11.23% | +48.0 | +100.3 |
| Large workflows (n >= 500) | 923 | +4.70% | +4.17% | +8.33% | +13.79% | +101.0 | +408.9 |
| High CCR (top quartile, CCR >= 8.39) | 460 | +9.61% | +8.81% | +13.13% | +17.68% | +425.5 | +891.8 |
| Low CCR (bottom quartile, CCR <= 1.35) | 460 | +1.80% | +2.79% | +6.27% | +10.23% | +13.0 | -33.9 |
| Genome 900 cell (n=34) | 34 | +7.03% | +7.74% | +10.73% | +17.86% | +33.5 | +192.9 |
| Manifest winner subset (n=1,598) | 1598 | +6.50% | +5.30% | +8.94% | +13.44% | +69.0 | +312.3 |
| Manifest added subset (n=240) | 240 | -6.62% | -4.33% | -0.61% | +3.35% | -29.0 | -209.5 |

## 6. Input Provenance (SHA-256)

- `scores.csv`: `34c6c9d47431ffc1172d4d9a47c8b468af88346a795079024bb0ee040e89466d`
- `diagnostics.csv`: `578d4d2eadb1114599f6dfc2f70cd6a74eabe0a772e8b1c302cfe2de67d724a6`
- `overhead_ms.csv`: `c35d9754b9226a9898ccf65c8857b4e280806b35cd41f7e87ac30f352f32c716`
- `manifest.json`: `548ceb7186cea270cb8f211164baac5c6f79ee3c48c31433e88353841c0c1c71`
