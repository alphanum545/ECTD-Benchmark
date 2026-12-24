#!/usr/bin/env python3
"""Score Variant B instances and report arithmetic-mean makespans."""
import argparse
import collections
import glob
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from score_variantB import POLS, score_one  # noqa: E402


def mean(values):
    return sum(values) / len(values)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="docs/benchmark/variantB_arithmetic.json")
    args = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(args.instances, "**", "*.txt"), recursive=True))
    jobs = []
    for path in paths:
        parts = [x for x in path.replace(args.instances, "").split(os.sep) if x]
        jobs.append((path, parts[0], parts[1], int(parts[2].replace("PROCESSORS", ""))))

    print("scoring %d instances with %d workers" % (len(jobs), args.workers), flush=True)
    with Pool(args.workers) as pool:
        results = [r for r in pool.map(score_one, jobs, chunksize=8) if r is not None]
    if len(results) != len(jobs):
        raise RuntimeError("scored %d of %d instances" % (len(results), len(jobs)))
    print("scored:", len(results), flush=True)

    by_fam = collections.defaultdict(lambda: collections.defaultdict(list))
    wins = collections.Counter()
    for family, level, p, scores in results:
        best = min(scores, key=scores.get)
        wins[(family, best)] += 1
        for name in POLS:
            by_fam[family][name].append(scores[name])

    def summary(values_by_policy, family_wins):
        means = {name: mean(values_by_policy[name]) for name in POLS}
        return {
            "arithmetic_mean": {name: round(value, 2) for name, value in means.items()},
            "ectd_gain_pct": {
                name: round((means[name] - means["ECTD"]) / means[name] * 100, 3)
                for name in POLS if name != "ECTD"
            },
            "wins": {name: family_wins[name] for name in POLS},
        }

    families = {}
    all_values = collections.defaultdict(list)
    for family in sorted(by_fam):
        families[family] = {"n": len(by_fam[family]["ECTD"])}
        families[family].update(summary(
            by_fam[family],
            {name: wins[(family, name)] for name in POLS},
        ))
        for name in POLS:
            all_values[name].extend(by_fam[family][name])

    out = {
        "metric": "arithmetic_mean",
        "instances": len(results),
        "families": families,
        "pooled": summary(
            all_values,
            {name: sum(wins[(family, name)] for family in by_fam) for name in POLS},
        ),
    }
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    print("wrote", args.out, flush=True)

    print("\n=== POOLED ARITHMETIC MEAN ===")
    pooled = out["pooled"]["arithmetic_mean"]
    for name in sorted(POLS, key=lambda n: pooled[n]):
        gain = out["pooled"]["ectd_gain_pct"].get(name, 0.0)
        print("  %-6s %10.2f  ECTD gain %+6.2f%%  wins %d" %
              (name, pooled[name], gain, out["pooled"]["wins"][name]))
    print("\n=== PER FAMILY: ECTD gain over each ===")
    print(f"{'family':>9} {'n':>5} " + "".join(f"{n:>9}" for n in POLS if n != "ECTD"))
    for family, data in families.items():
        print(f"{family:>9} {data['n']:>5} " +
              "".join(f"{data['ectd_gain_pct'][n]:>+8.2f}%" for n in POLS if n != "ECTD"))


if __name__ == "__main__":
    main()
