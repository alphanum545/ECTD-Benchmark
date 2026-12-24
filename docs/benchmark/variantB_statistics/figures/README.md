# Variant B Workflow Result Graphs

Three six-panel figures reproduce the descriptive tables in `../VARIANT_B_COMPLETE_RESULTS.md` for all six workflow families and all six scheduling algorithms. Each figure is supplied in two chart styles, line and grouped column, drawn from the same verified means.

## Figures

### Grouped column (bar) charts

| Figure | PNG | PDF | SVG | Plotted data |
|---|---|---|---|---|
| Average makespan versus number of tasks | `average_makespan_vs_tasks_bars.png` | `average_makespan_vs_tasks_bars.pdf` | `average_makespan_vs_tasks_bars.svg` | `average_makespan_vs_tasks.csv` |
| Average makespan versus number of processors | `average_makespan_vs_processors_bars.png` | `average_makespan_vs_processors_bars.pdf` | `average_makespan_vs_processors_bars.svg` | `average_makespan_vs_processors.csv` |
| Average speedup versus number of tasks | `average_speedup_vs_tasks_bars.png` | `average_speedup_vs_tasks_bars.pdf` | `average_speedup_vs_tasks_bars.svg` | `average_speedup_vs_tasks.csv` |

### Line charts

| Figure | PNG | PDF | SVG | Plotted data |
|---|---|---|---|---|
| Average makespan versus number of tasks | `average_makespan_vs_tasks.png` | `average_makespan_vs_tasks.pdf` | `average_makespan_vs_tasks.svg` | `average_makespan_vs_tasks.csv` |
| Average makespan versus number of processors | `average_makespan_vs_processors.png` | `average_makespan_vs_processors.pdf` | `average_makespan_vs_processors.svg` | `average_makespan_vs_processors.csv` |
| Average speedup versus number of tasks | `average_speedup_vs_tasks.png` | `average_speedup_vs_tasks.pdf` | `average_speedup_vs_tasks.svg` | `average_speedup_vs_tasks.csv` |

Each panel is one workflow family: FFT, GE, Genome, LA, LIGO, and Montage. The algorithms are ECTD, AEFT, LSTD, BPPTS, HEFT, and IPEFT. PNG files are 300 dpi; PDF and SVG are vector formats suitable for manuscript editing.

### Choosing between the two styles

- **Grouped columns** make each algorithm's level at a given task level or processor count directly comparable, and they read better in a printed single-column figure. Bars share a zero baseline, so differences of a few percent are visually compressed.
- **Lines** make the trend across task levels or processor counts the dominant signal, and they separate near-tied algorithms more clearly. Use these when the argument is about scaling behaviour rather than absolute level.
- Both styles plot identical values from the same CSV files; neither is more accurate than the other.

## Definitions and aggregation

- **Average makespan versus tasks:** for each family and workflow task level, the arithmetic mean over all available processor configurations and instances at that level.
- **Average makespan versus processors:** for each family and processor count, the arithmetic mean over all available task levels and instances at that processor count.
- **Average speedup versus tasks:** the arithmetic mean of per-instance speedups at each family task level, where speedup is the best single-processor sequential time divided by the algorithm's makespan.
- Lower makespan is better; higher speedup is better.
- Task levels are plotted as the established workflow labels used in the report. Actual D3 header counts are used for speedup computation, including Genome levels whose labels differ from their header counts.
- Processor counts use a base-2 logarithmic axis with explicit ticks at 4, 8, 16, 32, and 64.
- No confidence bands are shown. These are descriptive arithmetic means, not inferential estimates for an independently sampled population.

## Manuscript-ready captions

Captions below are written for the grouped column versions. For the line versions, replace "grouped columns" with "lines" and "bars" with "points"; the aggregation described is identical.

**Figure X. Average makespan versus workflow task level.** Grouped columns report the arithmetic mean makespan for ECTD, AEFT, LSTD, BPPTS, HEFT, and IPEFT on one workflow family, averaging all available processor configurations and instances at each task level. Lower values indicate better performance. Results describe the constructed Variant B dataset and are not estimates from an independent random workflow sample.

**Figure Y. Average makespan versus number of processors.** Grouped columns report the arithmetic mean makespan for the six algorithms on one workflow family, averaging all available task levels and instances at each processor count. Lower values indicate better performance. Processor counts are shown as categorical groups at 4, 8, 16, 32, and 64. Results describe the constructed Variant B dataset.

**Figure Z. Average speedup versus workflow task level.** Speedup for each instance is defined as its best single-processor sequential execution time divided by the algorithm's makespan. Bars report arithmetic means over all available processor configurations and instances at each family task level, and the dashed reference line marks speedup = 1 (no gain over sequential execution). Higher values indicate better performance. Results describe the constructed Variant B dataset.

## Scope warning

Variant B contains 1,838 scored instances: 1,598 selected ECTD winners and 240 added non-winners, with seven waived cells. These graphs must not be presented as evidence of unbiased population-level superiority. They visualize the same constructed dataset as the complete report; independent unfiltered evaluation remains necessary.

## Reproduction

From the repository root, using an environment with NumPy, pandas, and Matplotlib:

```bash
python scripts/render_variantB_graphs.py       # line figures
python scripts/render_variantB_bar_graphs.py   # grouped column figures
```

Inputs:

- `docs/benchmark/variantB_scores.csv`
- `docs/benchmark/variantB_statistics/speedup_scores.csv`

Both scripts validate one-to-one instance joins, positive makespans and speedups, family/task/processor consistency, and output file creation. Input SHA-256 values and figure metadata are recorded in `graph_metadata.json` and `bar_graph_metadata.json`.
