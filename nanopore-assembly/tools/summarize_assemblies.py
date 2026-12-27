#!/usr/bin/env python3
"""Combine the assemblies, and the QUAST, mlst and abricate results of several
isolates, into tables.

summary.tsv  one row per isolate: sequence type, assembly statistics, counts
contigs.tsv  one row per contig: size, depth, circular or not, what is on it
genes.tsv    one row per resistance gene or plasmid type and contig it is on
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


def contigs(path):
    """{name: {length, depth, circular}}, from dragonflye's headers, such as
    '>contig00001 len=5435746 cov=55.0 ... circular=Y'."""
    found = {}
    with open(path) as f:
        for line in f:
            if line.startswith(">"):
                name, *rest = line[1:].split()
                facts = dict(word.split("=", 1) for word in rest if "=" in word)
                contig = found[name] = {"length": 0, "depth": facts.get("cov", "NA"),
                                        "circular": {"Y": "yes", "N": "no"}.get(facts.get("circular"), "NA")}
            else:
                contig["length"] += len(line.strip())
    return found


def genes(kind, path):
    """[kind, name, contig, copies, identity, coverage, resistance], one per
    gene and contig, with the numbers of the best copy there."""
    found = {}
    for r in read_tsv(path):
        found.setdefault((r["GENE"], r["SEQUENCE"]), []).append(r)
    rows = []
    for name, contig in sorted(found, key=lambda k: (k[0].lower(), k[1])):
        copies = found[name, contig]
        best = max(copies, key=lambda r: (float(r["%IDENTITY"]), float(r["%COVERAGE"])))
        rows.append([kind, name, contig, len(copies), best["%IDENTITY"], best["%COVERAGE"],
                     best["RESISTANCE"]])
    return rows


def names(rows, contig=None):
    return sorted({r[1] for r in rows if contig in (None, r[2])}, key=str.lower)


def tied_schemes(log, chosen):
    """Other schemes that fit as well as the chosen one, from a log line such as
    'WARNING: ecoli_achtman_4(14464)==klebsiella(11) score=100 x.fasta'."""
    with open(log) as f:
        ties = [m for line in f if "==" in line for m in re.findall(r"(\w+)\(([^)]*)\)", line)]
    return sorted({f"{scheme} {st}" for scheme, st in ties if scheme != chosen})


def main():
    p = argparse.ArgumentParser()
    inputs = ["ids", "assemblies", "quast", "mlst", "mlst-logs", "resistance", "plasmids"]
    for name in inputs:
        p.add_argument(f"--{name}", nargs="+", required=True)
    a = p.parse_args()
    columns = [getattr(a, name.replace("-", "_")) for name in inputs]
    if len({len(c) for c in columns}) > 1:
        p.error("every option needs the same number of values")
    if len(set(a.ids)) < len(a.ids):
        p.error("sample ids must be unique")

    summary, all_contigs, all_genes = [], [], []
    for sample, fasta, quast_tsv, mlst_tsv, mlst_log, resistance_tsv, plasmids_tsv in zip(*columns):
        with open(quast_tsv, newline="") as f:
            quast = dict(row[:2] for row in csv.reader(f, delimiter="\t"))
        assembly = contigs(fasta)
        mlst = read_tsv(mlst_tsv)[0]
        resistance = genes("resistance gene", resistance_tsv)
        plasmids = genes("plasmid type", plasmids_tsv)
        summary.append([
            sample, mlst["SCHEME"], mlst["ST"], mlst["STATUS"],
            ", ".join(tied_schemes(mlst_log, mlst["SCHEME"])) or "-",
            sum(c["length"] for c in assembly.values()), len(assembly),
            sum(c["circular"] == "yes" for c in assembly.values()),
            quast["N50"], quast["GC (%)"],
            quast.get("Genome fraction (%)", "NA"), quast.get("# misassemblies", "NA"),
            quast.get("# mismatches per 100 kbp", "NA"), quast.get("# indels per 100 kbp", "NA"),
            len(names(resistance)), len(names(plasmids))])
        for name, c in assembly.items():
            all_contigs.append([sample, name, c["length"], c["depth"], c["circular"],
                                ", ".join(names(plasmids, name)) or "-",
                                ", ".join(names(resistance, name)) or "-"])
        all_genes += [[sample] + row for row in resistance + plasmids]

    write_tsv("summary.tsv",
              ["sample", "mlst_scheme", "sequence_type", "mlst_status", "mlst_also_fits",
               "length", "contigs", "circular_contigs", "n50", "gc_percent", "genome_fraction",
               "misassemblies", "mismatches_per_100kb", "indels_per_100kb",
               "resistance_genes", "plasmid_types"], summary)
    write_tsv("contigs.tsv",
              ["sample", "contig", "length", "depth", "circular", "plasmid_types",
               "resistance_genes"], all_contigs)
    write_tsv("genes.tsv",
              ["sample", "kind", "name", "contig", "copies", "identity", "coverage",
               "resistance"], all_genes)


if __name__ == "__main__":
    main()
