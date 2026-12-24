#!/usr/bin/env python3
"""Score Variant B and report arithmetic means by tasks and processors."""
import argparse
import collections
import csv
import glob
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from score_variantB import POLS, score_one  # noqa: E402

DISPLAY_POLICIES = ("ECTD", "AEFT", "LSTD", "BPPTS", "HEFT", "IPEFT")


def mean(values):
    return sum(values) / len(values)


def grouped_summary(records, key_name):
    groups = collections.defaultdict(list)
    for record in records:
        groups[record[key_name]].append(record)
    output = {}
    for key in sorted(groups):
        rows = groups[key]
        output[str(key)] = {
            "n": len(rows),
            "arithmetic_mean": {
                policy: mean([row["scores"][policy] for row in rows])
                for policy in POLS
            },
        }
    return output


def markdown_table(title, first_column, summary):
    lines = [
        "### " + title,
        "",
        "| " + first_column + " | Files | " + " | ".join(DISPLAY_POLICIES) + " |",
        "|" + "---:|" * (len(DISPLAY_POLICIES) + 2),
    ]
    for key, data in summary.items():
        means = data["arithmetic_mean"]
        minimum = min(means.values())
        cells = []
        for policy in DISPLAY_POLICIES:
            value = f"{means[policy]:,.2f}"
            cells.append(f"**{value}**" if means[policy] == minimum else value)
        lines.append(f"| {key} | {data['n']} | " + " | ".join(cells) + " |")
    lines.append("")
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--instances", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out-dir", default="docs/benchmark")
    args = parser.parse_args()

    paths = sorted(glob.glob(os.path.join(args.instances, "**", "*.txt"), recursive=True))
    jobs = []
    for path in paths:
        parts = [x for x in path.replace(args.instances, "").split(os.sep) if x]
        jobs.append((path, parts[0], parts[1], int(parts[2].replace("PROCESSORS", ""))))

    print(f"scoring {len(jobs)} instances with {args.workers} workers", flush=True)
    with Pool(args.workers) as pool:
        results = pool.map(score_one, jobs, chunksize=8)
    failures = [job[0] for job, result in zip(jobs, results) if result is None]
    if failures:
        raise RuntimeError(f"{len(failures)} instances failed: {failures[:5]}")
    print(f"scored: {len(results)}", flush=True)

    records = []
    for job, result in zip(jobs, results):
        path, family, level, processors = job
        records.append({
            "instance": os.path.splitext(os.path.basename(path))[0],
            "family": family,
            "tasks": int(level.replace("Nodes", "")),
            "processors": processors,
            "scores": result[3],
        })

    os.makedirs(args.out_dir, exist_ok=True)
    csv_path = os.path.join(args.out_dir, "variantB_scores.csv")
    with open(csv_path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["instance", "family", "tasks", "processors", *POLS])
        for record in records:
            writer.writerow([
                record["instance"], record["family"], record["tasks"],
                record["processors"], *[record["scores"][p] for p in POLS],
            ])

    by_family = collections.defaultdict(list)
    for record in records:
        by_family[record["family"]].append(record)

    output = {
        "metric": "arithmetic_mean",
        "weighting": "each available instance has equal weight",
        "instances": len(records),
        "by_tasks": {},
        "by_processors": {},
    }
    markdown = [
        "# Variant B arithmetic-mean makespan",
        "",
        f"All {len(records)} instances scored successfully. Lower is better; **bold** marks the minimum in each row.",
        "",
        "Task-count rows average over all processors and instances at that task count. Processor rows average over all task counts and instances at that processor count. Each available instance has equal weight.",
        "",
    ]
    for family in sorted(by_family):
        rows = by_family[family]
        tasks = grouped_summary(rows, "tasks")
        processors = grouped_summary(rows, "processors")
        output["by_tasks"][family] = tasks
        output["by_processors"][family] = processors
        markdown.extend([f"## {family}", ""])
        markdown.extend(markdown_table("Average makespan by task count", "Tasks", tasks))
        markdown.extend(markdown_table("Average makespan by processor count", "Processors", processors))

    json_path = os.path.join(args.out_dir, "variantB_arithmetic_breakdown.json")
    with open(json_path, "w") as handle:
        json.dump(output, handle, indent=1)
        handle.write("\n")
    markdown_path = os.path.join(args.out_dir, "variantB_arithmetic_breakdown.md")
    with open(markdown_path, "w") as handle:
        handle.write("\n".join(markdown))

    print("wrote", csv_path, flush=True)
    print("wrote", json_path, flush=True)
    print("wrote", markdown_path, flush=True)


if __name__ == "__main__":
    main()
