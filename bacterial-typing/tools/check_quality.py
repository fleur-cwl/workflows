#!/usr/bin/env python3
"""Decide whether a sample is good enough to go on with. Writes check.json:

  ok      false if the sample fails
  notes   what is wrong, each "fail: ..." or "warn: ..."
  depth   (reads) how often the reads left after trimming cover the genome
"""
import argparse
import csv
import json


def check_reads(a):
    with open(a.fastp) as f:
        bases = json.load(f)["summary"]["after_filtering"]["total_bases"]
    depth = bases / a.genome_size
    notes = []
    if depth < a.min_depth:
        notes.append(f"fail: {depth:.1f}x after trimming, needs {a.min_depth:g}x")
    elif depth < a.warn_depth:
        notes.append(f"warn: {depth:.1f}x after trimming, better {a.warn_depth:g}x")
    return {"depth": round(depth, 1)}, notes


def check_assembly(a):
    with open(a.quast, newline="") as f:
        quast = dict(row[:2] for row in csv.reader(f, delimiter="\t"))
    length, contigs = int(quast["Total length"]), int(quast["# contigs"])
    share = 100 * length / a.genome_size
    notes = []
    if not a.min_length <= share <= a.max_length:
        notes.append(f"fail: assembly is {share:.0f}% of the expected length, not {a.min_length:g} to {a.max_length:g}%")
    if contigs > a.warn_contigs:
        notes.append(f"warn: {contigs} contigs, better {a.warn_contigs} or fewer")
    return {}, notes


def main():
    p = argparse.ArgumentParser()
    checks = p.add_subparsers(dest="check", required=True)
    reads = checks.add_parser("reads")
    reads.add_argument("--fastp", required=True)
    reads.add_argument("--min-depth", type=float, required=True)
    reads.add_argument("--warn-depth", type=float, required=True)
    reads.set_defaults(run=check_reads)
    assembly = checks.add_parser("assembly")
    assembly.add_argument("--quast", required=True)
    assembly.add_argument("--min-length", type=float, required=True)
    assembly.add_argument("--max-length", type=float, required=True)
    assembly.add_argument("--warn-contigs", type=int, required=True)
    assembly.set_defaults(run=check_assembly)
    for c in (reads, assembly):
        c.add_argument("--genome-size", type=int, required=True)
    a = p.parse_args()
    if a.genome_size <= 0:
        p.error("the genome size must be more than 0")
    result, notes = a.run(a)
    with open("check.json", "w") as f:
        json.dump({"ok": not any(n.startswith("fail") for n in notes), "notes": notes, **result}, f)


if __name__ == "__main__":
    main()
