#!/usr/bin/env python3
"""Combine the checks, assembly and results of one isolate into tables.

summary.tsv  one row: quality, sequence type, assembly statistics, counts
contigs.tsv  one row per contig: size, depth, circular or not, what is on it
genes.tsv    one row per resistance gene or plasmid type and contig it is on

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


def quality(checks, notes):
    if not all(c["ok"] for c in checks):
        return "fail"
    return next((q for q in ("warn", "not checked") if any(n.startswith(q) for n in notes)), "pass")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True)
    p.add_argument("--checks", nargs="+", required=True)
    for name in ["assembly", "quast", "mlst", "mlst-log", "resistance", "plasmids"]:
        p.add_argument(f"--{name}")
    a = p.parse_args()

    checks = []
    for path in a.checks:
        with open(path) as f:
            checks.append(json.load(f))
    notes = [n for c in checks for n in c["notes"]]
    row = {
        "sample": a.id, "qc": quality(checks, notes), "qc_notes": "; ".join(notes) or "-",
        "depth": "NA" if checks[0]["depth"] is None else checks[0]["depth"],
        **dict.fromkeys(["mlst_scheme", "sequence_type", "mlst_status", "mlst_also_fits", "length", "contigs",
                         "circular_contigs", "n50", "gc_percent", "genome_fraction", "misassemblies",
                         "mismatches_per_100kb", "indels_per_100kb", "resistance_genes", "plasmid_types"], "NA"),
    }
    assembly = contigs(a.assembly) if a.assembly else {}
    if a.assembly:
        row.update(length=sum(c["length"] for c in assembly.values()), contigs=len(assembly),
                   circular_contigs=sum(c["circular"] == "yes" for c in assembly.values()))
    if a.quast:
        with open(a.quast, newline="") as f:
            quast = dict(r[:2] for r in csv.reader(f, delimiter="\t"))
        for column, name in {"n50": "N50", "gc_percent": "GC (%)", "genome_fraction": "Genome fraction (%)",
                             "misassemblies": "# misassemblies", "mismatches_per_100kb": "# mismatches per 100 kbp",
                             "indels_per_100kb": "# indels per 100 kbp"}.items():
            row[column] = quast.get(name, "NA")
    if a.mlst:
        mlst = read_tsv(a.mlst)[0]
        row.update(mlst_scheme=mlst["SCHEME"], sequence_type=mlst["ST"], mlst_status=mlst["STATUS"],
                   mlst_also_fits=", ".join(tied_schemes(a.mlst_log, mlst["SCHEME"])) or "-")
    resistance = genes("resistance gene", a.resistance) if a.resistance else None
    plasmids = genes("plasmid type", a.plasmids) if a.plasmids else None
    if resistance is not None:
        row["resistance_genes"] = len(names(resistance))
    if plasmids is not None:
        row["plasmid_types"] = len(names(plasmids))

    def on(contig, found):
        return "NA" if found is None else ", ".join(names(found, contig)) or "-"

    write_tsv("summary.tsv", row.keys(), [row.values()])
    write_tsv("contigs.tsv",
              ["sample", "contig", "length", "depth", "circular", "plasmid_types", "resistance_genes"],
              [[a.id, name, c["length"], c["depth"], c["circular"], on(name, plasmids), on(name, resistance)]
               for name, c in assembly.items()])
    write_tsv("genes.tsv",
              ["sample", "kind", "name", "contig", "copies", "identity", "coverage", "resistance"],
              [[a.id] + r for r in (resistance or []) + (plasmids or [])])


if __name__ == "__main__":
    main()
