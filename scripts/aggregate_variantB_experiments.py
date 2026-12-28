#!/usr/bin/env python3
"""Aggregate Variant B experiment shards, enforce validity & anchor parity.

Merges shard_*.jsonl outputs produced by ``scripts/run_variantB_experiments.py``
into three CSVs plus a provenance summary under ``docs/benchmark/variantB_experiments/``:
  - scores.csv        (1,838 x 25 makespans)
  - overhead_ms.csv   (1,838 x 25 perf_counter wall-clock ms)
  - diagnostics.csv   (duplicate counts, damping counts, validity flags)
  - summary.json      (validity, anchor parity, SHA-256 provenance, pooled geomeans)

Verification gates (exit non-zero on failure):
  1. 100% schedule validity (0 invalid schedules and 0 parse/runtime errors).
  2. Exact 1:1 makespan parity for all 6 anchor policies against
     ``docs/benchmark/variantB_scores.csv``.

Usage:
    python3 scripts/aggregate_variantB_experiments.py \\
        --results shards \\
        --reference docs/benchmark/variantB_scores.csv \\
        --out docs/benchmark/variantB_experiments
"""

from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from run_variantB_experiments import ANCHOR_POLICIES, VARIANTB_POLICY_ORDER  # noqa: E402

DUP_DIAG_POLICIES = (
    "ECTD",
    "LSTD",
    "HCNFD",
    "CPFD",
    "LDLS",
    "v:stock_rank_oct",
    "v:stock_rank_heft",
    "v:stock_rank_outdeg",
    "v:rank_oct",
    "v:rank_heft",
    "v:rank_outdeg",
    "v:no_damping",
    "v:damp_threshold_p",
    "v:k_round_hundredths",
    "v:k_round_none",
    "v:dct_mean_w",
    "v:no_dup",
    "v:mpeft",
)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def geomean(values):
    pos = [v for v in values if v is not None and v > 0]
    if not pos:
        return None
    return math.exp(sum(math.log(v) for v in pos) / len(pos))


def load_shards(results_dir):
    rows = []
    seen = set()
    paths = sorted(glob.glob(os.path.join(results_dir, "shard_*.jsonl")))
    if not paths:
        raise SystemExit("no shard_*.jsonl under %s" % results_dir)
    for path in paths:
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                inst = row["instance"]
                if inst in seen:
                    raise SystemExit("duplicate instance across shards: %s" % inst)
                seen.add(inst)
                rows.append(row)
    rows.sort(key=lambda r: r["instance"])
    return rows, len(paths)


def check_parity(rows, reference_csv, allow_partial=False):
    """Verify exact 1:1 makespan parity for all 6 anchor policies."""
    if not os.path.isfile(reference_csv):
        raise SystemExit("reference CSV not found: %s" % reference_csv)

    ref = {}
    with open(reference_csv, newline="") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            ref[r["instance"]] = {p: float(r[p]) for p in ANCHOR_POLICIES}

    scored_ids = {r["instance"] for r in rows}
    ref_ids = set(ref.keys())

    missing_in_scored = sorted(ref_ids - scored_ids)
    extra_in_scored = sorted(scored_ids - ref_ids)
    if extra_in_scored:
        raise SystemExit(
            "parity failed: %d scored instances missing from reference (e.g. %s)"
            % (len(extra_in_scored), extra_in_scored[:5])
        )
    if not allow_partial and missing_in_scored:
        raise SystemExit(
            "parity failed: %d reference instances missing from shards (e.g. %s)"
            % (len(missing_in_scored), missing_in_scored[:5])
        )

    mismatches = []
    for row in rows:
        inst = row["instance"]
        ref_row = ref[inst]
        for pol in ANCHOR_POLICIES:
            got = row["makespan"].get(pol)
            exp = ref_row[pol]
            if got is None or abs(got - exp) > 1e-6:
                mismatches.append((inst, pol, got, exp))

    if mismatches:
        sample = "; ".join(
            "%s/%s got=%s exp=%s" % m for m in mismatches[:10]
        )
        raise SystemExit(
            "anchor parity failed: %d mismatches (%s)" % (len(mismatches), sample)
        )

    return {
        "reference_csv": reference_csv,
        "reference_sha256": sha256_file(reference_csv),
        "reference_rows": len(ref),
        "checked_rows": len(rows),
        "partial": bool(allow_partial and len(rows) < len(ref)),
        "mismatches": 0,
        "ok": True,
    }


def main():
    ap = argparse.ArgumentParser(
        description="Aggregate Variant B experiment shards with validity & parity gates."
    )
    ap.add_argument("--results", required=True, help="directory containing shard_*.jsonl")
    ap.add_argument("--reference", default="docs/benchmark/variantB_scores.csv",
                    help="reference CSV for 6-anchor makespan parity gate")
    ap.add_argument("--out", default="docs/benchmark/variantB_experiments")
    ap.add_argument("--allow-partial", action="store_true",
                    help="allow subset of 1,838 instances (still parity-checks scored rows)")
    args = ap.parse_args()

    rows, shard_count = load_shards(args.results)
    policies = list(VARIANTB_POLICY_ORDER)

    parse_errors = [r for r in rows if "error" in r]
    if parse_errors:
        sample = "; ".join("%s: %s" % (r["instance"], r["error"]) for r in parse_errors[:5])
        raise SystemExit(
            "parse/runtime errors on %d instances (%s)" % (len(parse_errors), sample)
        )

    invalid_counts = {p: 0 for p in policies}
    invalid_samples = []
    for row in rows:
        for p in policies:
            if not row.get("valid", {}).get(p, False):
                invalid_counts[p] += 1
                if len(invalid_samples) < 10:
                    invalid_samples.append((row["instance"], p, row.get("errors", {}).get(p)))

    total_invalid = sum(invalid_counts.values())
    if total_invalid > 0:
        raise SystemExit(
            "schedule validity gate failed: %d invalid schedules across %d rows (samples: %s)"
            % (total_invalid, len(rows), invalid_samples)
        )

    parity = check_parity(rows, args.reference, allow_partial=args.allow_partial)

    os.makedirs(args.out, exist_ok=True)
    scores_path = os.path.join(args.out, "scores.csv")
    overhead_path = os.path.join(args.out, "overhead_ms.csv")
    diag_path = os.path.join(args.out, "diagnostics.csv")
    summary_path = os.path.join(args.out, "summary.json")

    base_cols = ["instance", "family", "tasks", "processors"]

    with open(scores_path, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(base_cols + policies)
        for r in rows:
            writer.writerow(
                [r["instance"], r["family"], r["tasks"], r["processors"]]
                + [r["makespan"][p] for p in policies]
            )

    with open(overhead_path, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(base_cols + policies)
        for r in rows:
            writer.writerow(
                [r["instance"], r["family"], r["tasks"], r["processors"]]
                + [r["overhead_ms"][p] for p in policies]
            )

    diag_cols = (
        base_cols
        + [
            "n",
            "edges",
            "all_valid",
            "ectd_damping_tasks",
            "ectd_damping_selected_tasks",
            "ectd_damping_scored_tasks",
            "damp_p_damping_tasks",
            "damp_p_damping_selected_tasks",
        ]
        + ["dup_%s" % p for p in DUP_DIAG_POLICIES]
    )
    with open(diag_path, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(diag_cols)
        for r in rows:
            d_ectd = r.get("damping", {}).get("ECTD", {})
            d_p = r.get("damping", {}).get("v:damp_threshold_p", {})
            writer.writerow(
                [
                    r["instance"],
                    r["family"],
                    r["tasks"],
                    r["processors"],
                    r["n"],
                    r["edges"],
                    1 if all(r["valid"].values()) else 0,
                    d_ectd.get("damping_tasks", 0),
                    d_ectd.get("damping_selected_tasks", 0),
                    d_ectd.get("damping_scored_tasks", 0),
                    d_p.get("damping_tasks", 0),
                    d_p.get("damping_selected_tasks", 0),
                ]
                + [r["duplicates"].get(p, 0) for p in DUP_DIAG_POLICIES]
            )

    pooled_geomean = {
        p: round(geomean([r["makespan"][p] for r in rows]), 4)
        for p in policies
    }
    median_ms = {
        p: round(statistics.median([r["overhead_ms"][p] for r in rows]), 4)
        for p in policies
    }
    mean_dups = {
        p: round(sum(r["duplicates"].get(p, 0) for r in rows) / len(rows), 3)
        for p in DUP_DIAG_POLICIES
    }

    summary = {
        "instances_scored": len(rows),
        "shards_merged": shard_count,
        "policies": policies,
        "all_valid": True,
        "invalid_counts": invalid_counts,
        "parity": parity,
        "pooled_geomean_makespan": pooled_geomean,
        "median_overhead_ms": median_ms,
        "mean_duplicate_count": mean_dups,
        "outputs_sha256": {
            "scores.csv": sha256_file(scores_path),
            "overhead_ms.csv": sha256_file(overhead_path),
            "diagnostics.csv": sha256_file(diag_path),
        },
    }
    with open(summary_path, "w") as fh:
        json.dump(summary, fh, indent=1, sort_keys=True)
        fh.write("\n")

    print("aggregated %d instances from %d shard(s) across %d policies" % (
        len(rows), shard_count, len(policies)))
    print("validity gate: PASS (0 invalid schedules)")
    print("parity gate:   PASS (%d rows matched 6 anchors exactly)" % parity["checked_rows"])
    print("\n%-22s %12s %12s" % ("policy", "geomean", "median_ms"))
    for p in sorted(policies, key=lambda k: pooled_geomean[k]):
        print("%-22s %12.2f %12.3f" % (p, pooled_geomean[p], median_ms[p]))
    print("\nwrote %s, %s, %s, %s" % (scores_path, overhead_path, diag_path, summary_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
