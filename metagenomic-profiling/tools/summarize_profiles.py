#!/usr/bin/env python3
"""Combine sylph profiles and fastp reports of several samples into tables.

profiles.tsv   one row per sample and genome found
abundance.tsv  sequence abundance (%), one row per genome, one column per sample
reads.tsv      reads before and after trimming, per sample
"""
import argparse
import csv
import json
import os
import re


def genome_name(path):
    """'/x/Listeria_innocua.fasta.gz' -> 'Listeria_innocua'"""
    return re.sub(r"\.(fasta|fa|fna)(\.gz)?$", "", os.path.basename(path))


def write_tsv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ids", nargs="+", required=True)
    p.add_argument("--profiles", nargs="+", required=True)
    p.add_argument("--fastp", nargs="+", required=True)
    a = p.parse_args()
    if not len(a.ids) == len(a.profiles) == len(a.fastp):
        p.error("--ids, --profiles and --fastp need the same number of values")
    if len(set(a.ids)) < len(a.ids):
        p.error("sample ids must be unique")

    found, abundance = [], {}
    for sample, path in zip(a.ids, a.profiles):
        with open(path, newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        rows.sort(key=lambda r: -float(r["Sequence_abundance"]))
        for r in rows:
            name = genome_name(r["Genome_file"])
            abundance.setdefault(name, {})[sample] = r["Sequence_abundance"]
            found.append([sample, name, r["Sequence_abundance"], r["Taxonomic_abundance"],
                          r["Adjusted_ANI"], r["Eff_cov"], r["Containment_ind"], r["Contig_name"]])
    write_tsv("profiles.tsv",
              ["sample", "genome", "sequence_abundance", "taxonomic_abundance",
               "adjusted_ani", "effective_coverage", "kmers_found", "first_contig"], found)
    write_tsv("abundance.tsv", ["genome"] + a.ids,
              [[g] + [abundance[g].get(s, "0") for s in a.ids] for g in sorted(abundance)])

    reads = []
    for sample, path in zip(a.ids, a.fastp):
        with open(path) as f:
            s = json.load(f)["summary"]
        before, after = s["before_filtering"], s["after_filtering"]
        n, kept = before["total_reads"], after["total_reads"]
        reads.append([sample, n, kept, f"{100 * kept / n:.2f}" if n else "NA",
                      after["total_bases"], f"{after['q30_rate']:.4f}"])
    write_tsv("reads.tsv", ["sample", "reads", "reads_kept", "percent_kept",
                            "bases_kept", "q30_rate"], reads)


if __name__ == "__main__":
    main()
