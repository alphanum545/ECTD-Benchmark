#!/usr/bin/env python3
"""No-new-run analyses on the Variant B set (reviewer comments E, F, H).

Reads only existing artifacts:
  docs/benchmark/variantB_scores.csv            (1,838 x 6 makespans)
  compositions/variant_B/manifest.json          (rung, class, source per instance)
  releases/variant-B-1845/instances/**/*.txt    (graphs, for structural metrics)

Writes docs/benchmark/variantB_norun/:
  structural_metrics.csv     one row per instance
  practical_significance.json/.md
  structural_sensitivity.json/.md
  clustered_bootstrap.json/.md

Standard library only. No scheduler is executed; no makespan is recomputed.
Gain convention matches REPORT.md: 100*(exp(mean(log(base/ECTD)))-1), positive favours ECTD.
"""
import csv, glob, json, math, os, random, statistics, sys, hashlib
from collections import defaultdict, deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORES = os.path.join(ROOT, "docs/benchmark/variantB_scores.csv")
MANIFEST = os.path.join(ROOT, "compositions/variant_B/manifest.json")
INST = os.path.join(ROOT, "releases/variant-B-1845/instances")
OUT = os.path.join(ROOT, "docs/benchmark/variantB_norun")
BASES = ["AEFT", "BPPTS", "HEFT", "LSTD", "IPEFT"]
SEED = 20261206
REPS = 10000


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def geo_gain(logs):
    return 100.0 * (math.exp(sum(logs) / len(logs)) - 1.0) if logs else float("nan")


def quantile(xs, q):
    s = sorted(xs)
    if not s:
        return float("nan")
    k = (len(s) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def spearman(x, y):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else float("nan")


# ---------------------------------------------------------------- structure
def parse_instance(path):
    with open(path) as f:
        n, p = map(int, f.readline().split())
        task_mean, task_cv = [], []
        for _ in range(n):
            row = [float(x) for x in f.readline().split()]
            m = sum(row) / p
            task_mean.append(m)
            if m > 0 and p > 1:
                sd = math.sqrt(sum((x - m) ** 2 for x in row) / p)
                task_cv.append(sd / m)
            else:
                task_cv.append(0.0)
        succ = [[] for _ in range(n)]
        indeg = [0] * n
        comm = []
        entry_comm = []
        for i in range(n):
            vals = f.readline().split()
            for j, v in enumerate(vals):
                if v != "-1":
                    c = float(v)
                    if c < 0:
                        continue
                    succ[i].append(j)
                    indeg[j] += 1
                    comm.append(c)
    entries = [i for i in range(n) if indeg[i] == 0]
    # levels (longest path in hops)
    level = [0] * n
    dq = deque(entries)
    deg = indeg[:]
    seen = 0
    while dq:
        u = dq.popleft()
        seen += 1
        for v in succ[u]:
            level[v] = max(level[v], level[u] + 1)
            deg[v] -= 1
            if deg[v] == 0:
                dq.append(v)
    depth = max(level) + 1
    width = defaultdict(int)
    for l in level:
        width[l] += 1
    outdeg = [len(s) for s in succ]
    mean_w = sum(task_mean) / n
    mean_c = sum(comm) / len(comm) if comm else 0.0
    # entry-edge communication relative to mean computation (duplication pressure)
    e_comm = []
    with open(path) as f:
        f.readline()
        for _ in range(n):
            f.readline()
        rows = {}
        for i in range(n):
            line = f.readline()
            if i in entries:
                rows[i] = line.split()
    for e in entries:
        for v in rows[e]:
            if v != "-1" and float(v) >= 0:
                e_comm.append(float(v))
    return {
        "n": n, "p": p, "edges": len(comm), "acyclic": int(seen == n),
        "entries": len(entries), "depth": depth,
        "max_width": max(width.values()),
        "parallelism": round(n / depth, 4),
        "width_over_p": round(max(width.values()) / p, 4),
        "mean_outdeg": round(len(comm) / n, 4),
        "max_outdeg": max(outdeg),
        "entry_fanout": sum(outdeg[e] for e in entries),
        "frac_damping_eligible": round(sum(1 for d in outdeg if d > p + 1) / n, 6),
        "ccr": round(mean_c / mean_w, 6) if mean_w else float("nan"),
        "cost_cv": round(statistics.fmean(task_cv), 6),
        "entry_comm_ratio": round((sum(e_comm) / len(e_comm)) / mean_w, 6) if e_comm and mean_w else 0.0,
    }


# ---------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    rows = list(csv.DictReader(open(SCORES, newline="")))
    man = {i["id"]: i for i in json.load(open(MANIFEST))["instances"]}
    assert len(rows) == 1838 and set(r["instance"] for r in rows) == set(man), "join failed"
    for r in rows:
        m = man[r["instance"]]
        r.update(rung=int(m["rung"]), cls=m["class"], source=m["source"],
                 level=m["level"], set=m["set"], comm_scale=float(m["comm_scale"]))
        r["tasks"] = int(r["tasks"]); r["processors"] = int(r["processors"])
        for k in ["ECTD"] + BASES:
            r[k] = float(r[k])

    # ---- structural metrics (parse graphs)
    files = {os.path.basename(f)[:-4]: f for f in glob.glob(os.path.join(INST, "**/*.txt"), recursive=True)}
    assert set(files) == set(man), "instance files do not join"
    smpath = os.path.join(OUT, "structural_metrics.csv")
    struct = {}
    if os.path.exists(smpath) and "--reparse" not in sys.argv:
        for s in csv.DictReader(open(smpath)):
            struct[s["instance"]] = {k: float(v) for k, v in s.items() if k != "instance"}
    else:
        for k, (iid, path) in enumerate(sorted(files.items())):
            struct[iid] = parse_instance(path)
            if k % 200 == 0:
                print(f"parsed {k}/1838", flush=True)
        cols = list(next(iter(struct.values())).keys())
        with open(smpath, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["instance"] + cols)
            for iid in sorted(struct):
                w.writerow([iid] + [struct[iid][c] for c in cols])
    for r in rows:
        r["S"] = struct[r["instance"]]
        r["lr"] = {b: math.log(r[b] / r["ECTD"]) for b in BASES}

    subsets = {
        "all": rows,
        "rung1": [r for r in rows if r["rung"] == 1],
        "rung2_9": [r for r in rows if r["rung"] > 1],
        "rung1_winners": [r for r in rows if r["rung"] == 1 and r["cls"] == "winner"],
        "added_nonwinners": [r for r in rows if r["cls"] == "added"],
        "genome900_crosscut": [r for r in rows if r["family"] == "Genome" and r["level"] == "900Nodes"],
    }

    # ---------------------------------------------------------- E: practical significance
    def gain_pct(r, b):
        return 100.0 * (r[b] / r["ECTD"] - 1.0)

    def summarise(sub, b):
        g = [gain_pct(r, b) for r in sub]
        saved = [r[b] - r["ECTD"] for r in sub]
        rel_red = [100.0 * (r[b] - r["ECTD"]) / r[b] for r in sub]  # makespan reduction %
        return {
            "n": len(sub),
            "geo_gain_pct": round(geo_gain([r["lr"][b] for r in sub]), 3),
            "mean_abs_saving": round(statistics.fmean(saved), 2),
            "median_abs_saving": round(statistics.median(saved), 2),
            "mean_makespan_reduction_pct": round(statistics.fmean(rel_red), 3),
            "gain_p10": round(quantile(g, .10), 3), "gain_p25": round(quantile(g, .25), 3),
            "gain_p50": round(quantile(g, .50), 3), "gain_p75": round(quantile(g, .75), 3),
            "gain_p90": round(quantile(g, .90), 3),
            "share_gain_ge_5pct": round(sum(x >= 5 for x in g) / len(g), 4),
            "share_gain_ge_10pct": round(sum(x >= 10 for x in g) / len(g), 4),
            "share_loss": round(sum(x < 0 for x in g) / len(g), 4),
            "worst_loss_pct": round(min(g), 3),
        }

    E = {"definition": {
        "gain_pct": "100*(base/ECTD-1) per instance; positive favours ECTD",
        "geo_gain_pct": "100*(exp(mean log(base/ECTD))-1), same as REPORT.md",
        "abs_saving": "base makespan - ECTD makespan, model time units",
        "makespan_reduction_pct": "100*(base-ECTD)/base"}}
    for name in ["all", "rung1", "rung2_9", "rung1_winners", "added_nonwinners"]:
        E[name] = {b: summarise(subsets[name], b) for b in BASES}
    # size slices on rung 1 (the conservative regime)
    def nbin(n):
        return "<100" if n < 100 else "100-299" if n < 300 else "300-499" if n < 500 else "500-999" if n < 1000 else ">=1000"
    E["rung1_by_n"] = {}
    for bn in ["<100", "100-299", "300-499", "500-999", ">=1000"]:
        sub = [r for r in subsets["rung1"] if nbin(r["tasks"]) == bn]
        if sub:
            E["rung1_by_n"][bn] = {b: summarise(sub, b) for b in ["AEFT", "LSTD", "HEFT"]}
    E["rung1_by_p"] = {}
    for p in sorted({r["processors"] for r in rows}):
        sub = [r for r in subsets["rung1"] if r["processors"] == p]
        E["rung1_by_p"][str(p)] = {b: summarise(sub, b) for b in ["AEFT", "LSTD", "HEFT"]}
    # rung-1 high-CCR slice (top quartile of measured CCR within rung 1)
    ccr1 = [r["S"]["ccr"] for r in subsets["rung1"]]
    q75 = quantile(ccr1, .75)
    E["rung1_ccr_top_quartile"] = {"ccr_threshold": round(q75, 4),
        **{b: summarise([r for r in subsets["rung1"] if r["S"]["ccr"] >= q75], b) for b in ["AEFT", "LSTD", "HEFT"]}}
    E["rung1_n_ge_500"] = {b: summarise([r for r in subsets["rung1"] if r["tasks"] >= 500], b) for b in ["AEFT", "LSTD", "HEFT"]}
    # composition check: rung-1 slices split by class (239 of 240 added sit at rung 1)
    E["rung1_composition"] = {}
    for key, pred in ([(bn, lambda r, bn=bn: nbin(r["tasks"]) == bn) for bn in ["<100", "100-299", "300-499", "500-999", ">=1000"]]
                      + [(f"p{p}", lambda r, p=p: r["processors"] == p) for p in sorted({r["processors"] for r in rows})]):
        sl = [r for r in subsets["rung1"] if pred(r)]
        w = [r["lr"]["AEFT"] for r in sl if r["cls"] == "winner"]
        a = [r["lr"]["AEFT"] for r in sl if r["cls"] == "added"]
        E["rung1_composition"][key] = {"n_winners": len(w), "gain_winners_vs_AEFT": round(geo_gain(w), 3),
                                       "n_added": len(a), "gain_added_vs_AEFT": round(geo_gain(a), 3),
                                       "added_share": round(len(a) / len(sl), 4)}
    E["added_at_rung1"] = sum(1 for r in subsets["added_nonwinners"] if r["rung"] == 1)
    json.dump(E, open(os.path.join(OUT, "practical_significance.json"), "w"), indent=2)

    # ---------------------------------------------------------- H: structural sensitivity
    metrics = ["tasks", "processors", "ccr", "cost_cv", "parallelism", "width_over_p",
               "mean_outdeg", "max_outdeg", "entry_fanout", "frac_damping_eligible", "entry_comm_ratio", "depth"]
    def mval(r, m):
        return float(r["tasks"]) if m == "tasks" else float(r["processors"]) if m == "processors" else float(r["S"][m])
    H = {"note": "Spearman rho between metric and per-instance log(AEFT/ECTD); quartile bins report paired geo gain vs AEFT. Computed separately per regime; rung 2-9 CCR is inflated by construction.",
         "by_regime": {}}
    for reg in ["rung1", "rung2_9"]:
        sub = subsets[reg]
        y = [r["lr"]["AEFT"] for r in sub]
        H["by_regime"][reg] = {}
        for m in metrics:
            x = [mval(r, m) for r in sub]
            qs = [quantile(x, q) for q in (.25, .5, .75)]
            bins = {"Q1": [], "Q2": [], "Q3": [], "Q4": []}
            for r, xv in zip(sub, x):
                k = "Q1" if xv <= qs[0] else "Q2" if xv <= qs[1] else "Q3" if xv <= qs[2] else "Q4"
                bins[k].append(r)
            H["by_regime"][reg][m] = {
                "spearman_vs_logratio_AEFT": round(spearman(x, y), 4),
                "cutpoints": [round(v, 4) for v in qs],
                "bins": {k: {"n": len(v), "geo_gain_vs_AEFT": round(geo_gain([r["lr"]["AEFT"] for r in v]), 3),
                             "geo_gain_vs_LSTD": round(geo_gain([r["lr"]["LSTD"] for r in v]), 3),
                             "loss_share_vs_AEFT": round(sum(r["lr"]["AEFT"] < 0 for r in v) / len(v), 4) if v else None}
                         for k, v in bins.items()}}
    # damping relevance: instances with zero eligible tasks cannot be affected by H2's k
    H["damping_eligibility"] = {}
    for reg in ["all", "rung1"]:
        sub = subsets[reg]
        zero = [r for r in sub if r["S"]["frac_damping_eligible"] == 0]
        pos = [r for r in sub if r["S"]["frac_damping_eligible"] > 0]
        H["damping_eligibility"][reg] = {
            "n_zero_eligible": len(zero), "n_some_eligible": len(pos),
            "geo_gain_vs_AEFT_zero": round(geo_gain([r["lr"]["AEFT"] for r in zero]), 3) if zero else None,
            "geo_gain_vs_AEFT_some": round(geo_gain([r["lr"]["AEFT"] for r in pos]), 3) if pos else None}
    json.dump(H, open(os.path.join(OUT, "structural_sensitivity.json"), "w"), indent=2)

    # ---------------------------------------------------------- F: clustered bootstrap
    rng = random.Random(SEED)
    def boot(sub, b, key):
        cl = defaultdict(lambda: [0.0, 0])
        for r in sub:
            c = cl[key(r)]
            c[0] += r["lr"][b]; c[1] += 1
        cs = list(cl.values())
        k = len(cs)
        est = []
        for _ in range(REPS):
            s = n = 0.0
            for _ in range(k):
                c = cs[rng.randrange(k)]
                s += c[0]; n += c[1]
            est.append(100.0 * (math.exp(s / n) - 1.0))
        est.sort()
        return {"clusters": k, "ci95": [round(est[int(.025 * REPS)], 3), round(est[int(.975 * REPS) - 1], 3)]}
    F = {"method": f"{REPS} replicates, seed {SEED}; resample whole clusters, estimate = paired geo gain on pooled resampled instances",
         "cluster_keys": {"instance": "each instance (reproduces REPORT.md style)",
                          "source": "manifest source file (topology)",
                          "cell": "family x level x p x set design cell"}}
    keys = {"instance": lambda r: r["instance"], "source": lambda r: r["source"],
            "cell": lambda r: (r["family"], r["level"], r["processors"], r["set"])}
    for name in ["all", "rung1", "rung2_9"]:
        F[name] = {}
        for b in BASES:
            F[name][b] = {"geo_gain_pct": round(geo_gain([r["lr"][b] for r in subsets[name]]), 3)}
            for kn, kf in keys.items():
                F[name][b][kn] = boot(subsets[name], b, kf)
        print(f"bootstrap {name} done", flush=True)
    F["inputs_sha256"] = {"scores": sha(SCORES), "manifest": sha(MANIFEST)}
    json.dump(F, open(os.path.join(OUT, "clustered_bootstrap.json"), "w"), indent=2)

    # ---------------------------------------------------------- markdown
    L = ["# Variant B: no-new-run analyses (Comments E, F, H)", "",
         "Inputs: `variantB_scores.csv`, `compositions/variant_B/manifest.json`, the 1,838 instance graphs. No scheduler was run.",
         "Gain = paired geometric-mean gain, positive favours ECTD. Selected dataset: 1,598 winners + 240 added non-winners; see REPORT.md.", "",
         "## E. Practical significance", "",
         "### Distribution of per-instance gain vs AEFT", "",
         "| Subset | n | Geo gain | p10 | p25 | Median | p75 | p90 | ≥5% | ≥10% | Losses | Mean saving (time units) |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name in ["all", "rung1", "rung1_winners", "rung2_9", "added_nonwinners"]:
        s = E[name]["AEFT"]
        L.append(f"| {name} | {s['n']} | {s['geo_gain_pct']}% | {s['gain_p10']}% | {s['gain_p25']}% | {s['gain_p50']}% | {s['gain_p75']}% | {s['gain_p90']}% | {100*s['share_gain_ge_5pct']:.1f}% | {100*s['share_gain_ge_10pct']:.1f}% | {100*s['share_loss']:.1f}% | {s['mean_abs_saving']} |")
    L += ["", "### Rung 1 (σ=0.18, ×1), by task count: geo gain vs AEFT / LSTD / HEFT", "",
          "| n tasks | n inst | vs AEFT | vs LSTD | vs HEFT | AEFT p90 | AEFT losses |", "|---|---:|---:|---:|---:|---:|---:|"]
    for bn, d in E["rung1_by_n"].items():
        L.append(f"| {bn} | {d['AEFT']['n']} | {d['AEFT']['geo_gain_pct']}% | {d['LSTD']['geo_gain_pct']}% | {d['HEFT']['geo_gain_pct']}% | {d['AEFT']['gain_p90']}% | {100*d['AEFT']['share_loss']:.1f}% |")
    L += ["", "### Rung 1 by processor count", "", "| p | n inst | vs AEFT | vs LSTD | vs HEFT |", "|---:|---:|---:|---:|---:|"]
    for p, d in E["rung1_by_p"].items():
        L.append(f"| {p} | {d['AEFT']['n']} | {d['AEFT']['geo_gain_pct']}% | {d['LSTD']['geo_gain_pct']}% | {d['HEFT']['geo_gain_pct']}% |")
    t = E["rung1_ccr_top_quartile"]; g5 = E["rung1_n_ge_500"]
    L += ["", f"- Rung 1, top-quartile measured CCR (≥ {t['ccr_threshold']}): n={t['AEFT']['n']}, vs AEFT {t['AEFT']['geo_gain_pct']}%, vs LSTD {t['LSTD']['geo_gain_pct']}%, vs HEFT {t['HEFT']['geo_gain_pct']}%.",
          f"- Rung 1, n ≥ 500 tasks: n={g5['AEFT']['n']}, vs AEFT {g5['AEFT']['geo_gain_pct']}%, vs LSTD {g5['LSTD']['geo_gain_pct']}%, vs HEFT {g5['HEFT']['geo_gain_pct']}%.", "",
          f"### Rung 1 composition check ({E['added_at_rung1']} of 240 added non-winners sit at rung 1)", "",
          "Pooled rung-1 slices mix winners and added instances in unequal shares. Report them separately.", "",
          "| Slice | Winners n | Winners vs AEFT | Added n | Added vs AEFT | Added share |", "|---|---:|---:|---:|---:|---:|"]
    for k, d in E["rung1_composition"].items():
        L.append(f"| {k} | {d['n_winners']} | {d['gain_winners_vs_AEFT']}% | {d['n_added']} | {d['gain_added_vs_AEFT']}% | {100*d['added_share']:.0f}% |")
    L += [""]
    L += ["## F. Bootstrap CIs clustered by topology and design cell", "",
          "| Subset | Baseline | Geo gain | CI instance | CI source (k) | CI cell (k) |", "|---|---|---:|---:|---:|---:|"]
    for name in ["all", "rung1", "rung2_9"]:
        for b in BASES:
            d = F[name][b]
            L.append(f"| {name} | {b} | {d['geo_gain_pct']}% | [{d['instance']['ci95'][0]}, {d['instance']['ci95'][1]}] | [{d['source']['ci95'][0]}, {d['source']['ci95'][1]}] ({d['source']['clusters']}) | [{d['cell']['ci95'][0]}, {d['cell']['ci95'][1]}] ({d['cell']['clusters']}) |")
    L += ["", "## H. DAG structural sensitivity (gain vs AEFT)", "",
          "Spearman ρ between each metric and per-instance log(AEFT/ECTD); then quartile-bin geo gains.", ""]
    for reg in ["rung1", "rung2_9"]:
        L += [f"### {reg}", "", "| Metric | ρ | Q1 | Q2 | Q3 | Q4 | cut points |", "|---|---:|---:|---:|---:|---:|---|"]
        for m, d in H["by_regime"][reg].items():
            b = d["bins"]
            L.append(f"| {m} | {d['spearman_vs_logratio_AEFT']} | {b['Q1']['geo_gain_vs_AEFT']}% | {b['Q2']['geo_gain_vs_AEFT']}% | {b['Q3']['geo_gain_vs_AEFT']}% | {b['Q4']['geo_gain_vs_AEFT']}% | {d['cutpoints']} |")
        L.append("")
    L += ["### Damping eligibility (tasks with out-degree > p+1)", ""]
    for reg, d in H["damping_eligibility"].items():
        L.append(f"- {reg}: {d['n_zero_eligible']} instances have no eligible task (k ≡ 1, H2 cannot act), {d['n_some_eligible']} have at least one. Geo gain vs AEFT: {d['geo_gain_vs_AEFT_zero']}% vs {d['geo_gain_vs_AEFT_some']}%. Descriptive only: it says nothing causal about k.")
    L += ["", f"Input SHA-256: scores `{F['inputs_sha256']['scores']}`, manifest `{F['inputs_sha256']['manifest']}`.", ""]
    open(os.path.join(OUT, "REPORT.md"), "w").write("\n".join(L))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
