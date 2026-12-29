# Variant B Progression & Handoff Status

**Branch:** `ci/variantB-experiments`  
**Updated:** 2026-12-29

## Completed Stages

- **Run 0 — Corpus & Manifest (Done)**
  - Release asset `variant-B-1845/vb_instances.tar.gz` (1,838 held-out workflows; SHA-256 `1cd7e23fa8e6fa257bf1089b07654fa86eb034c5a906ed95af6c91d36709c1c5`). Local unpacked corpus stays untracked at `releases/variant-B-1845/instances/`.
  - Tracked manifest & baseline references: `compositions/variant_B/manifest.json`, `docs/benchmark/variantB_scores.csv`, `docs/benchmark/variantB_norun/`, `docs/benchmark/variantB_statistics/`.
- **Run 1 — CI Experiments (Done, commit `bec96d0`)**
  - All 1,838 workflows × 25 policies scored via `.github/workflows/variantB_experiments.yml` (20 shards × 4 vCPUs), 0 invalid schedules, 0 parity mismatches.
  - Tracked outputs: `docs/benchmark/variantB_experiments/{scores.csv,diagnostics.csv,overhead_ms.csv,summary.json}`.
- **Run 2 — Local Manuscript Analysis (Done)**
  - Script: `scripts/analyze_variantB_manuscript.py`
  - Tracked outputs: `docs/benchmark/variantB_manuscript/` (`REPORT.md`, `summary.json`, `baseline_comparisons.csv`, `hypotheses_h1_h2_h3.csv`, `sensitivity_commentG.csv`, `overhead_by_size.csv`, `rung_breakdown.csv`, `dag_features.csv`, `dag_structural_sensitivity.csv`, `practical_significance.csv`).

## Locked Decisions (Do Not Re-Open Without User Approval)

1. **Algorithm is frozen.** Do not modify ECTD or propose algorithm refinements.
2. **Manuscript baseline suite (8 baselines):**
   - Modern (2014–2025): `AEFT` (2025), `BPPTS` (2025), `LDLS` (2022, limited broad duplication), `IPPTS-ready` (2021), `LSTD` (2020/21, entry-duplication only), `IPEFT` (2017), `PEFT` (2014).
   - Canonical standard anchor: `HEFT` (2002).
   - Excluded as too old: `HCNFD` (2004), `CPOP` (2002), `CPFD` (1996/1999). (Their raw Run 1 columns remain in `docs/benchmark/variantB_experiments/` for reproducibility.)
3. **Controlled ablations & sensitivity (9 stock-ECTD variants):**
   - H1 ranking: `v:stock_rank_heft`, `v:stock_rank_oct`, `v:stock_rank_outdeg`. Exclude `v:rank_*` (they change both ranking and processor scoring to an experimental `own_cost` rule).
   - H2 damping: `v:no_damping`.
   - H3 entry duplication: `v:no_dup` (`v:mpeft` is bit-for-bit identical across all 1,838 workflows).
   - Comment G sensitivity: `v:dct_mean_w`, `v:damp_threshold_p`, `v:k_round_hundredths`, `v:k_round_none`.
4. **Binding framing rules:**
   - Describe the 1,838 instances only as workflows (Montage, Genome, LIGO, FFT, GE, LA), instances, or the Variant B set; never use "synthetic" provenance descriptors in outputs or manuscript prose.
   - State clearly that all 1,838 workflows are unseen by ECTD (held-out results) and that ECTD is developed from the results of existing algorithms (PEFT/OCT lineage, critical-path ranking, entry-task duplication).
   - Label `LSTD` as entry-duplication only.
   - Primary split is Rung 1 (n=904) vs. Rungs 2–9 (n=934); always keep **Genome 900** (n=34: 5 at Rung 1, 29 at Rungs 2–9) separable as a cross-cutting cell.

## Remaining Work

- **Run 3 — Real-World Two-Worker EC2 Validation (Comment H):** Write and run `scripts/select_ec2_instances.py` and `scripts/run_ec2_validation.py` on 6–12 `p=8` workflows across two 4-vCPU EC2 workers (decide H3: calibrate worker speeds to instance `CV(w)` vs. validate direction of effect only; replay locked baselines such as `ECTD`, `HEFT`, `PEFT`, `AEFT`, `LDLS`).
- **Manuscript Revision (`ECTD-Manuscript`, branch `revision/factual-fixes`):** Integrate Run 2 tables/figures and Run 3 EC2 results, and finalize point-by-point responses to `reviews/Comments.txt` (Comments A–H).
