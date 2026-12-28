#!/usr/bin/env python3
"""Combine the checks and results of one isolate into tables.

summary.tsv  one row: quality, sequence type, assembly statistics, counts
genes.tsv    one row per resistance gene or plasmid type found

An isolate that failed a check has NA for what wasn't looked into.
"""
import argparse
import csv
import json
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


def quality(checks, notes):
    if not all(c["ok"] for c in checks):
        return "fail"
    return next((q for q in ("warn", "not checked") if any(n.startswith(q) for n in notes)), "pass")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True)
    p.add_argument("--checks", nargs="+", required=True)
    for name in ["quast", "mlst", "mlst-log", "resistance", "plasmids"]:
        p.add_argument(f"--{name}")
    a = p.parse_args()

    checks = []
    for path in a.checks:
        with open(path) as f:
            checks.append(json.load(f))
    notes = [n for c in checks for n in c["notes"]]
    row = {
        "sample": a.id,
        "qc": quality(checks, notes),
        "qc_notes": "; ".join(notes) or "-",
        "depth": "NA" if checks[0]["depth"] is None else checks[0]["depth"],
        **dict.fromkeys(["mlst_scheme", "sequence_type", "mlst_status", "mlst_also_fits", "length", "contigs", "n50",
                         "gc_percent", "genome_fraction", "misassemblies", "resistance_genes", "plasmid_types"], "NA"),
    }
    if a.quast:
        with open(a.quast, newline="") as f:
            quast = dict(r[:2] for r in csv.reader(f, delimiter="\t"))
        for column, name in {"length": "Total length", "contigs": "# contigs", "n50": "N50", "gc_percent": "GC (%)",
                             "genome_fraction": "Genome fraction (%)", "misassemblies": "# misassemblies"}.items():
            row[column] = quast.get(name, "NA")
    if a.mlst:
        mlst = read_tsv(a.mlst)[0]
        row.update(mlst_scheme=mlst["SCHEME"], sequence_type=mlst["ST"], mlst_status=mlst["STATUS"],
                   mlst_also_fits=", ".join(tied_schemes(a.mlst_log, mlst["SCHEME"])) or "-")
    found = []
    for column, kind, path in [("resistance_genes", "resistance gene", a.resistance),
                               ("plasmid_types", "plasmid type", a.plasmids)]:
        if path:
            rows = genes(kind, path)
            row[column] = len(rows)
            found += rows

    write_tsv("summary.tsv", row.keys(), [row.values()])
    write_tsv("genes.tsv", ["sample", "kind", "name", "copies", "identity", "coverage", "resistance"],
              [[a.id] + r for r in found])


if __name__ == "__main__":
    main()
