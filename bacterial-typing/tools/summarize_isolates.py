#!/usr/bin/env python3
"""Combine the QUAST, mlst and abricate results of several isolates into tables.

summary.tsv  one row per isolate: sequence type, assembly statistics, counts
genes.tsv    one row per isolate and resistance gene or plasmid type found
"""
import argparse
import csv
import re


def read_tsv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def genes(kind, path):
    """[kind, name, copies, identity, coverage, resistance], each name once."""
    found = {}
    for r in read_tsv(path):
        found.setdefault(r["GENE"], []).append(r)
    rows = []
    for name in sorted(found, key=str.lower):
        best = max(found[name], key=lambda r: (float(r["%IDENTITY"]), float(r["%COVERAGE"])))
        rows.append([kind, name, len(found[name]), best["%IDENTITY"], best["%COVERAGE"],
                     best["RESISTANCE"]])
    return rows


def tied_schemes(log, chosen):
    """Other schemes that fit as well as the chosen one, from a log line such as
    'WARNING: ecoli_achtman_4(14464)==klebsiella(11) score=100 x.fasta'."""
    with open(log) as f:
        ties = [m for line in f if "==" in line for m in re.findall(r"(\w+)\(([^)]*)\)", line)]
    return sorted({f"{scheme} {st}" for scheme, st in ties if scheme != chosen})


def main():
    p = argparse.ArgumentParser()
    inputs = ["ids", "quast", "mlst", "mlst-logs", "resistance", "plasmids"]
    for name in inputs:
        p.add_argument(f"--{name}", nargs="+", required=True)
    a = p.parse_args()
    columns = [getattr(a, name.replace("-", "_")) for name in inputs]
    if len({len(c) for c in columns}) > 1:
        p.error("every option needs the same number of values")
    if len(set(a.ids)) < len(a.ids):
        p.error("sample ids must be unique")

    summary, all_genes = [], []
    for sample, quast_tsv, mlst_tsv, mlst_log, resistance_tsv, plasmids_tsv in zip(*columns):
        with open(quast_tsv, newline="") as f:
            quast = dict(row[:2] for row in csv.reader(f, delimiter="\t"))
        mlst = read_tsv(mlst_tsv)[0]
        resistance = genes("resistance gene", resistance_tsv)
        plasmids = genes("plasmid type", plasmids_tsv)
        summary.append([
            sample, mlst["SCHEME"], mlst["ST"], mlst["STATUS"],
            ", ".join(tied_schemes(mlst_log, mlst["SCHEME"])) or "-",
            quast["Total length"], quast["# contigs"], quast["N50"], quast["GC (%)"],
            quast.get("Genome fraction (%)", "NA"), quast.get("# misassemblies", "NA"),
            len(resistance), len(plasmids)])
        all_genes += [[sample] + row for row in resistance + plasmids]

    write_tsv("summary.tsv",
              ["sample", "mlst_scheme", "sequence_type", "mlst_status", "mlst_also_fits",
               "length", "contigs", "n50", "gc_percent", "genome_fraction", "misassemblies",
               "resistance_genes", "plasmid_types"], summary)
    write_tsv("genes.tsv",
              ["sample", "kind", "name", "copies", "identity", "coverage", "resistance"], all_genes)


if __name__ == "__main__":
    main()
