#!/usr/bin/env python3
"""What broke at which depth: writes depth/results.tsv and prints a summary.

Usage: depth/analyse.py RUNS.db

Compares the results in depth/depth.db with the known answers by the rules of
report.py. Runs with the wrong genome size and with the right one are apart.
"""
import collections
import csv
import gzip
import importlib.util
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("report", os.path.join(TOP, "report.py"))
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

COLUMNS = ["isolate", "raw_depth", "size_given", "trimmed_depth", "reads_kept", "length", "expected_length", "contigs",
           "n50", "genome_fraction", "sequence_type", "type_right", "known_genes", "missed", "extra"]


def main():
    isolates = {i["id"]: i for i in report.read_tsv("isolates.tsv")}
    types = {t["sample"]: t["sequence_type"] for t in report.read_tsv("answers", "types.tsv")}
    answers = collections.defaultdict(list)
    for g in report.read_tsv("answers", "genes.tsv"):
        answers[g["sample"]].append(g)
    names = report.Names(report.read_tsv("answers", "gene-names.tsv"))
    reads = {r["sample"]: r for r in report.read_tsv("depth", "reads.tsv")}

    rows = []
    for path in (sys.argv[1], os.path.join(HERE, "depth.db")):
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        seen = set()
        for i in db.execute("SELECT i.* FROM isolate i JOIN run USING (run_id) ORDER BY started_at, row_no"):
            if i["sample"] in seen:  # a later version of the workflow
                continue
            seen.add(i["sample"])
            r = reads[i["sample"]]
            genes = {g[0] for g in db.execute(
                "SELECT name FROM gene WHERE kind = 'resistance gene' AND run_id = ? AND sample = ?",
                [i["run_id"], i["sample"]])}
            iso = r["isolate"]
            j = report.judge(isolates[iso], {"type": i["sequence_type"] or "-", "genes": genes}, types[iso], answers[iso], names)
            rows.append({**r, **{c: i[c] for c in ("length", "contigs", "n50", "genome_fraction")},
                         "expected_length": genome(iso),
                         "sequence_type": j["type"], "type_right": int(j["type_right"]),
                         "known_genes": len(j["known_genes"]), "missed": ", ".join(j["missed_genes"]),
                         "extra": ", ".join(j["extra_genes"])})
    for name in set(reads) - {r["sample"] for r in rows}:  # the assembly failed
        iso = reads[name]["isolate"]
        j = report.judge(isolates[iso], {"type": "-", "genes": set()}, types[iso], answers[iso], names)
        rows.append({**reads[name], "length": 0, "expected_length": genome(iso), "contigs": 0, "genome_fraction": 0,
                     "sequence_type": "failed", "type_right": 0, "known_genes": len(j["known_genes"]),
                     "missed": ", ".join(j["missed_genes"]), "extra": ""})
    rows.sort(key=lambda r: (r["isolate"], float(r["raw_depth"]), r["size_given"]))
    with open(os.path.join(HERE, "results.tsv"), "w", newline="") as f:
        w = csv.DictWriter(f, COLUMNS, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    chosen = {r["isolate"] for r in rows if r["raw_depth"] != "30"}
    print("raw  size   isolates  failed  type right  genes found  all found  none extra  genome covered")
    groups = collections.defaultdict(list)
    for r in rows:
        if r["isolate"] in chosen:
            groups[int(r["raw_depth"]), r["size_given"]].append(r)
    for (depth, sized), rs in sorted(groups.items()):
        known = sum(r["known_genes"] for r in rs)
        missed = sum(len(r["missed"].split(", ")) for r in rs if r["missed"])
        covered = sorted(r["genome_fraction"] or 0 for r in rs)
        print(f"{depth:>3}x {'given  ' if sized == '1' else 'guessed'} {len(rs):>5} {sum(r['sequence_type'] == 'failed' for r in rs):>8} {sum(r['type_right'] for r in rs):>11} "
              f"{known - missed:>8} of {known:<3} {sum(not r['missed'] for r in rs):>7} {sum(not r['extra'] for r in rs):>11}"
              f"      {covered[0]:.0f}% to {covered[-1]:.0f}%")


def genome(isolate):
    with gzip.open(os.path.join(TOP, "data", "genomes", f"{isolate}.fasta.gz"), "rt") as f:
        return sum(len(line.strip()) for line in f if line[0] != ">")


if __name__ == "__main__":
    main()
