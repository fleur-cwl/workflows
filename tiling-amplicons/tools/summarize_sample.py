#!/usr/bin/env python3
"""Combine the results of one sample into tables.

summary.tsv    one row: quality, how much of the genome was found, counts
variants.tsv   one row per difference from the reference
amplicons.tsv  one row per amplicon, with its number of read pairs

A sample without reads of the virus has NA for what couldn't be measured.
"""
import argparse
import csv
import gzip
import json


def read_tsv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def variants(path):
    """[segment, position, ref, alt, kind, frequency, depth, strand_check] of each."""
    found = []
    with gzip.open(path, "rt") as f:
        for line in f:
            if line[0] == "#":
                continue
            segment, position, _, ref, alt, _, _, info = line.rstrip("\n").split("\t")[:8]
            info = dict(x.split("=", 1) for x in info.split(";") if "=" in x)
            if info["ConsensusTag"] == "one_strand":
                continue  # an error, that isn't in the genome
            kind = ("mixed" if info["ConsensusTag"] == "ambiguous" else "substitution" if len(ref) == len(alt)
                    else "deletion" if len(ref) > len(alt) else "insertion")
            found.append([segment, int(position), ref, alt, kind, f"{float(info['VAF']):.3f}", info["DP"],
                          info.get("StrandCheck", "-")])
    return found


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--id", required=True)
    p.add_argument("--fastp", required=True)
    p.add_argument("--amplicons")
    p.add_argument("--coverage")
    p.add_argument("--mask")
    p.add_argument("--vcf")
    p.add_argument("--min-depth", type=int, required=True)
    p.add_argument("--min-covered", type=float, required=True)
    p.add_argument("--warn-covered", type=float, required=True)
    a = p.parse_args()

    with open(a.fastp) as f:
        reads = json.load(f)["summary"]["after_filtering"]["total_reads"]
    row = {"sample": a.id, "qc": "fail", "qc_notes": "no reads of the virus", "read_pairs": reads // 2,
           **dict.fromkeys(["genome_covered", "mean_depth", "amplicons_low", "substitutions", "insertions",
                            "deletions", "mixed_positions", "strand_check_skipped"], "NA")}
    found, amplicons = [], []
    if a.vcf:
        depths = [int(r["depth"]) for r in read_tsv(a.coverage)]
        with open(a.mask) as f:
            masked = sum(int(last) - int(first) + 1 for _, first, last in csv.reader(f, delimiter="\t"))
        covered = 100 * (1 - masked / len(depths))
        found = variants(a.vcf)
        kinds = [v[4] for v in found]
        amplicons = [[r["amplicon"], r["start"], r["end"], int(r["kept"]) + int(r["removed_by_normalise"])]
                     for r in read_tsv(a.amplicons)]
        low = [r[0] for r in amplicons if r[3] < a.min_depth]
        note = f"{covered:.1f}% of the genome covered"
        row.update(
            qc="fail" if covered < a.min_covered else "warn" if covered < a.warn_covered else "pass",
            qc_notes=f"{note}, needs {a.min_covered:g}%" if covered < a.min_covered
            else f"{note}, better {a.warn_covered:g}%" if covered < a.warn_covered else "-",
            genome_covered=f"{covered:.2f}", mean_depth=round(sum(depths) / len(depths)), amplicons_low=len(low),
            substitutions=kinds.count("substitution"), insertions=kinds.count("insertion"),
            deletions=kinds.count("deletion"), mixed_positions=kinds.count("mixed"),
            strand_check_skipped=sum(v[7] == "few_reads" for v in found))

    write_tsv("summary.tsv", row.keys(), [row.values()])
    write_tsv("variants.tsv", ["sample", "segment", "position", "ref", "alt", "kind", "frequency", "depth", "strand_check"],
              [[a.id] + v for v in found])
    write_tsv("amplicons.tsv", ["sample", "amplicon", "start", "end", "read_pairs"], [[a.id] + r for r in amplicons])


if __name__ == "__main__":
    main()
