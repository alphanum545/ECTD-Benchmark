#!/usr/bin/env python3
"""Run all 25 Variant B experiment policies across sharded workflow instances.

Scores the 1,838 unseen Variant B workflows across 6 anchor policies, 3
manuscript continuity baselines, 3 published broad-duplication baselines
(HCNFD, CPFD, LDLS), and 13 H1/H2/H3/Comment-G ablation policies in one pass.

Sharding uses longest-processing-time-first (LPTF) on ``n^2 + n*p`` so heavy
instances are balanced evenly across 20 shards x 4 worker processes.

Usage:
    python3 scripts/run_variantB_experiments.py \\
        --data-root releases/variant-B-1845/instances \\
        --shard 0 --shards 20 --workers 4 --out shards
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import _paths  # noqa: E402

_PACKAGE_ROOT = _paths.find_package_root()
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

from ectdbench import policy_table  # noqa: E402
from ectdbench.baselines import run_cpop, run_ippts, run_peft  # noqa: E402
from ectdbench.duplication_baselines import run_cpfd, run_hcnfd, run_ldls  # noqa: E402
from ectdbench.engine import validate_schedule  # noqa: E402
from ectdbench.model import Problem  # noqa: E402
from ectd_variants import VARIANTS  # noqa: E402

LEVEL_RE = re.compile(r"^(\d+)Nodes$")
PROC_RE = re.compile(r"^(\d+)PROCESSORS$")

ANCHOR_POLICIES = ("ECTD", "AEFT", "BPPTS", "HEFT", "LSTD", "IPEFT")

VARIANTB_POLICY_ORDER = (
    # 6 anchors (re-timed + exact parity check against variantB_scores.csv)
    "ECTD",
    "AEFT",
    "BPPTS",
    "HEFT",
    "LSTD",
    "IPEFT",
    # 3 manuscript continuity baselines
    "PEFT",
    "CPOP",
    "IPPTS-ready",
    # 3 published broad-duplication baselines (Comment D)
    "HCNFD",
    "CPFD",
    "LDLS",
    # 3 H1 ranking ablations: stock ECTD, only the priority order changes.
    # These are the arms to compare with ECTD.
    "v:stock_rank_oct",
    "v:stock_rank_heft",
    "v:stock_rank_outdeg",
    # 3 ranking variants under the own-cost scoring rule. Comparable with each
    # other, not with ECTD: their scoring rule differs too.
    "v:rank_oct",
    "v:rank_heft",
    "v:rank_outdeg",
    # 5 H2 damping & Comment G sensitivity ablations
    "v:no_damping",
    "v:damp_threshold_p",
    "v:k_round_hundredths",
    "v:k_round_none",
    "v:dct_mean_w",
    # 2 H3 duplication ablations
    "v:no_dup",
    "v:mpeft",
)


def build_policy_registry():
    """Return an ordered dict mapping all 25 policy names to callables."""
    anchors = policy_table()
    registry = {}
    for name in ANCHOR_POLICIES:
        registry[name] = anchors[name]
    registry["PEFT"] = run_peft
    registry["CPOP"] = run_cpop
    registry["IPPTS-ready"] = run_ippts
    registry["HCNFD"] = run_hcnfd
    registry["CPFD"] = run_cpfd
    registry["LDLS"] = run_ldls
    for name in VARIANTB_POLICY_ORDER:
        if name in registry:
            continue
        if name not in VARIANTS:
            raise KeyError("Variant B policy not found in VARIANTS: %s" % name)
        registry[name] = VARIANTS[name]
    ordered = {name: registry[name] for name in VARIANTB_POLICY_ORDER}
    assert len(ordered) == 25, "expected 25 policies, got %d" % len(ordered)
    return ordered


def discover(data_root):
    """Return one record per workflow instance file, with LPTF shard weight."""
    found = []
    pattern = os.path.join(data_root, "*", "*Nodes", "*PROCESSORS", "*.txt")
    for path in sorted(glob.glob(pattern)):
        parts = os.path.normpath(path).split(os.sep)
        family, level_dir, proc_dir = parts[-4], parts[-3], parts[-2]
        level_match = LEVEL_RE.match(level_dir)
        proc_match = PROC_RE.match(proc_dir)
        if not level_match or not proc_match:
            continue
        n = int(level_match.group(1))
        p = int(proc_match.group(1))
        filename = os.path.basename(path)
        stem = os.path.splitext(filename)[0]
        found.append({
            "path": path,
            "instance": stem,
            "id": "%s/%s/%s/%s" % (family, level_dir, proc_dir, filename),
            "family": family,
            "tasks": n,
            "processors": p,
            "weight": n * n + n * p,
        })
    return found


def assign_shards(records, shards):
    """Longest-processing-time-first assignment on n^2 + n*p."""
    order = sorted(
        range(len(records)),
        key=lambda i: (-records[i]["weight"], records[i]["id"]),
    )
    loads = [0] * shards
    buckets = [[] for _ in range(shards)]
    for i in order:
        target = min(range(shards), key=lambda s: (loads[s], s))
        buckets[target].append(records[i])
        loads[target] += records[i]["weight"]
    return buckets, loads


def parse_instance(path):
    """Parse a D1/D2/D3 workflow instance file into (n, p, comp, comm, fmt)."""
    with open(path) as fh:
        tokens = fh.read().split()
    n, p = int(tokens[0]), int(tokens[1])
    for fmt, hdr in (("D1", p + 5 * p), ("D2", 5 * p), ("D3", 0)):
        if 2 + hdr + n * p + n * n != len(tokens):
            continue
        j = 2 + hdr
        comp = [[float(tokens[j + r * p + c]) for c in range(p)] for r in range(n)]
        j += n * p
        comm = [[float(tokens[j + r * n + c]) for c in range(n)] for r in range(n)]
        return n, p, comp, comm, fmt
    raise ValueError("unrecognized instance format: %s" % path)


def to_problem(record):
    """Parse one workflow record into a validated Problem."""
    n, p, comp, comm, fmt = parse_instance(record["path"])
    edges = [
        (u, v, comm[u][v])
        for u in range(n)
        for v in range(n)
        if comm[u][v] != -1.0
    ]
    problem = Problem(
        comp,
        edges,
        name=record["instance"],
        metadata={
            "family": record["family"],
            "tasks": record["tasks"],
            "processors": p,
            "format": fmt,
            "id": record["id"],
        },
    )
    return problem, fmt


def score_one(record, registry, validate=True):
    """Score all 25 policies on one workflow instance with timing & diagnostics."""
    t_start = time.perf_counter()
    try:
        problem, fmt = to_problem(record)
    except Exception as exc:
        return {
            "instance": record["instance"],
            "id": record["id"],
            "family": record["family"],
            "tasks": record["tasks"],
            "processors": record["processors"],
            "error": "%s: %s" % (type(exc).__name__, exc),
        }

    makespan = {}
    overhead_ms = {}
    valid = {}
    errors = {}
    duplicates = {}
    damping = {}
    lower_bound = None

    for name, fn in registry.items():
        # IPEFT matches score_variantB.py (insertion=False); all others True.
        insertion = (name != "IPEFT")
        t0 = time.perf_counter()
        try:
            schedule = fn(problem, insertion=insertion)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            makespan[name] = float(schedule.makespan)
            overhead_ms[name] = round(elapsed_ms, 4)
            duplicates[name] = int(schedule.duplicate_count)
            if schedule.diagnostics:
                damping[name] = {
                    "damping_tasks": int(schedule.diagnostics.get("damping_tasks", 0)),
                    "damping_selected_tasks": int(
                        schedule.diagnostics.get("damping_selected_tasks", 0)
                    ),
                    "damping_scored_tasks": int(
                        schedule.diagnostics.get("damping_scored_tasks", 0)
                    ),
                    "min_weight": float(schedule.diagnostics.get("min_weight", 1.0)),
                }
            if validate:
                report = validate_schedule(problem, schedule)
                valid[name] = bool(report["valid"])
                if report["errors"]:
                    errors[name] = report["errors"][:5]
                if lower_bound is None:
                    lower_bound = float(report["lower_bound"])
            else:
                valid[name] = True
        except Exception as exc:
            overhead_ms[name] = round((time.perf_counter() - t0) * 1000.0, 4)
            makespan[name] = None
            valid[name] = False
            errors[name] = ["%s: %s" % (type(exc).__name__, exc)]
            duplicates[name] = 0

    return {
        "instance": record["instance"],
        "id": record["id"],
        "family": record["family"],
        "tasks": record["tasks"],
        "processors": record["processors"],
        "format": fmt,
        "n": problem.original_n,
        "nodes_with_dummy": problem.n,
        "edges": len(problem.edges),
        "lower_bound": lower_bound,
        "makespan": makespan,
        "overhead_ms": overhead_ms,
        "valid": valid,
        "errors": errors,
        "duplicates": duplicates,
        "damping": damping,
        "elapsed_s": round(time.perf_counter() - t_start, 4),
    }


_WORKER_REGISTRY = None
_WORKER_VALIDATE = True


def _init_worker(validate):
    global _WORKER_REGISTRY, _WORKER_VALIDATE
    _WORKER_REGISTRY = build_policy_registry()
    _WORKER_VALIDATE = validate


def _score_task(record):
    return score_one(record, _WORKER_REGISTRY, validate=_WORKER_VALIDATE)


def default_workers():
    return max(1, min(4, os.cpu_count() or 1))


def main():
    ap = argparse.ArgumentParser(
        description="Run all 25 Variant B experiment policies over sharded workflows."
    )
    ap.add_argument("--data-root", required=True,
                    help="directory holding <Family>/<N>Nodes/<P>PROCESSORS/*.txt")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--shards", type=int, default=1)
    ap.add_argument("--workers", type=int, default=0,
                    help="parallel worker processes (0 = auto, capped at 4)")
    ap.add_argument("--out", default="shards")
    ap.add_argument("--limit", type=int, default=0,
                    help="score only the first N instances in this shard (0 = all)")
    ap.add_argument("--instances", default="",
                    help="comma-separated instance basenames to filter (for smoke tests)")
    ap.add_argument("--no-validate", action="store_true")
    args = ap.parse_args()

    if not os.path.isdir(args.data_root):
        raise SystemExit("not a directory: %s" % args.data_root)
    if not (0 <= args.shard < args.shards):
        raise SystemExit("invalid shard %d for shards=%d" % (args.shard, args.shards))

    records = discover(args.data_root)
    if not records:
        raise SystemExit("no instance files under %s" % args.data_root)

    if args.instances:
        wanted = {x.strip() for x in args.instances.split(",") if x.strip()}
        records = [r for r in records if r["instance"] in wanted]
        if not records:
            raise SystemExit("no instances matched --instances=%s" % args.instances)

    buckets, loads = assign_shards(records, args.shards)
    mine = buckets[args.shard]
    if args.limit > 0:
        mine = mine[:args.limit]

    workers = args.workers if args.workers > 0 else default_workers()
    workers = max(1, min(workers, len(mine) or 1))

    registry = build_policy_registry()
    os.makedirs(args.out, exist_ok=True)
    tag = "shard_%02d" % args.shard
    jsonl_path = os.path.join(args.out, tag + ".jsonl")

    print("data_root %s" % args.data_root)
    print("instances %d total, %d in shard %d/%d" % (
        len(records), len(mine), args.shard, args.shards))
    print("weight    %d of %d (%.2f%%)" % (
        loads[args.shard], sum(loads),
        100.0 * loads[args.shard] / max(sum(loads), 1)))
    print("policies  %d: %s" % (len(registry), ", ".join(registry)))
    print("workers   %d" % workers)

    started = time.perf_counter()
    written = 0
    failures = 0
    validate = not args.no_validate

    def tally(row):
        nonlocal written, failures
        written += 1
        if "error" in row or not all(row.get("valid", {}).values()):
            failures += 1

    with open(jsonl_path, "w") as fh:
        if workers <= 1:
            for i, rec in enumerate(mine, 1):
                row = score_one(rec, registry, validate=validate)
                fh.write(json.dumps(row, sort_keys=True) + "\n")
                fh.flush()
                tally(row)
                if i % 10 == 0 or i == len(mine):
                    elapsed = time.perf_counter() - started
                    rate = elapsed / i
                    print("  %4d/%d  %.1fs elapsed  %.2fs/file  eta %.0fs  failures=%d" % (
                        i, len(mine), elapsed, rate, rate * (len(mine) - i), failures),
                        flush=True)
        else:
            with Pool(workers, initializer=_init_worker, initargs=(validate,)) as pool:
                for i, row in enumerate(pool.imap(_score_task, mine, chunksize=1), 1):
                    fh.write(json.dumps(row, sort_keys=True) + "\n")
                    fh.flush()
                    tally(row)
                    if i % 10 == 0 or i == len(mine):
                        elapsed = time.perf_counter() - started
                        rate = elapsed / i
                        print("  %4d/%d  %.1fs elapsed  %.2fs/file  eta %.0fs  failures=%d" % (
                            i, len(mine), elapsed, rate, rate * (len(mine) - i), failures),
                            flush=True)

    summary = {
        "shard": args.shard,
        "shards": args.shards,
        "instances_total": len(records),
        "instances_scored": written,
        "weight": loads[args.shard],
        "weight_total": sum(loads),
        "policies": list(registry.keys()),
        "failures": failures,
        "elapsed_seconds": round(time.perf_counter() - started, 2),
        "workers": workers,
    }
    with open(os.path.join(args.out, tag + ".json"), "w") as fh:
        json.dump(summary, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(json.dumps(summary, indent=1, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
