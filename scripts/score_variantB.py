#!/usr/bin/env python3
"""Score all six policies on every Variant B instance and report ECTD's gain.

Gain = (other - ECTD) / other * 100, positive means ECTD wins.
Reports pooled geometric-mean makespan per family and per algorithm, plus
ECTD's gain over each baseline, and strict win counts.
"""
import argparse, collections, glob, json, math, os, sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import _paths
sys.path.insert(0, _paths.find_package_root())

from ectdbench import policy_table
from ectdbench.model import Problem
from ectdbench.engine import validate_schedule

POLS = ("ECTD", "AEFT", "BPPTS", "HEFT", "LSTD", "IPEFT")
_TABLE = None


def table():
    global _TABLE
    if _TABLE is None:
        _TABLE = policy_table()
    return _TABLE


def detect(path):
    with open(path) as fh:
        t = fh.read().split()
    n, p = int(t[0]), int(t[1])
    for name, hdr in (("D1", p + 5 * p), ("D2", 5 * p), ("D3", 0)):
        if 2 + hdr + n * p + n * n != len(t):
            continue
        j = 2
        if name == "D1":
            j += p
        if name != "D3":
            j += 5 * p
        comp = [[int(t[j + r * p + c]) for c in range(p)] for r in range(n)]
        j += n * p
        comm = [[int(t[j + r * n + c]) for c in range(n)] for r in range(n)]
        return n, p, comp, comm
    raise ValueError("no format: %s" % path)


def score_one(job):
    path, family, level, p = job
    n, pp, comp, comm = detect(path)
    edges = [(u, v, float(comm[u][v]))
             for u in range(n) for v in range(n) if comm[u][v] != -1]
    prob = Problem([[float(x) for x in row] for row in comp], edges, name=path)
    sc = {}
    for name in POLS:
        sch = table()[name](prob, insertion=(name != "IPEFT"))
        if not validate_schedule(prob, sch)["valid"]:
            return None
        sc[name] = sch.makespan
    return (family, level, p, sc)


def gmean(vals):
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="docs/benchmark/variantB_gains.json")
    args = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(args.instances, "**", "*.txt"), recursive=True))
    jobs = []
    for path in paths:
        parts = path.replace(args.instances, "").split(os.sep)
        parts = [x for x in parts if x]
        family = parts[0]
        level = parts[1]
        p = int(parts[2].replace("PROCESSORS", ""))
        jobs.append((path, family, level, p))

    print("scoring %d instances with %d workers" % (len(jobs), args.workers))
    with Pool(args.workers) as pool:
        results = [r for r in pool.map(score_one, jobs, chunksize=8) if r]
    print("scored:", len(results))

    by_fam = collections.defaultdict(lambda: collections.defaultdict(list))
    wins = collections.Counter()
    for fam, level, p, sc in results:
        best = min(sc, key=sc.get)
        wins[(fam, best)] += 1
        for name in POLS:
            by_fam[fam][name].append(sc[name])

    out = {"instances": len(results), "families": {}, "pooled": {}, "wins": {}}
    allp = collections.defaultdict(list)
    for fam in sorted(by_fam):
        gm = {name: gmean(by_fam[fam][name]) for name in POLS}
        gain = {name: round((gm[name] - gm["ECTD"]) / gm[name] * 100, 3)
                for name in POLS if name != "ECTD"}
        out["families"][fam] = {
            "n": len(by_fam[fam]["ECTD"]),
            "geomean": {k: round(v, 2) for k, v in gm.items()},
            "ectd_gain_pct": gain,
            "wins": {name: wins[(fam, name)] for name in POLS},
        }
        for name in POLS:
            allp[name].extend(by_fam[fam][name])

    gm = {name: gmean(allp[name]) for name in POLS}
    out["pooled"] = {
        "geomean": {k: round(v, 2) for k, v in gm.items()},
        "ectd_gain_pct": {name: round((gm[name] - gm["ECTD"]) / gm[name] * 100, 3)
                          for name in POLS if name != "ECTD"},
        "wins": {name: sum(wins[(f, name)] for f in by_fam) for name in POLS},
    }

    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1)
    print("wrote", args.out)

    print("\n=== POOLED ===")
    for name in sorted(POLS, key=lambda x: gm[x]):
        g = out["pooled"]["ectd_gain_pct"].get(name, 0.0)
        print("  %-6s %10.2f  ECTD gain %+6.2f%%  wins %d"
              % (name, gm[name], g, out["pooled"]["wins"][name]))
    print("\n=== PER FAMILY: ECTD gain over each ===")
    print(f"{'family':>9} {'n':>5} " + "".join(f"{n:>9}" for n in POLS if n != "ECTD"))
    for fam in sorted(out["families"]):
        d = out["families"][fam]
        print(f"{fam:>9} {d['n']:>5} " +
              "".join(f"{d['ectd_gain_pct'][n]:>+8.2f}%" for n in POLS if n != "ECTD"))


if __name__ == "__main__":
    main()
