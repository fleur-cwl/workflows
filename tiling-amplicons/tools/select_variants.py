#!/usr/bin/env python3
"""Decide which of freebayes' variants go into the consensus genome.

consensus.vcf  the variants to apply, each with a ConsensusTag: "fixed", or
               "ambiguous" for a base that only some of the reads have
mask.txt       the positions with too few reads

Adapted from process_gvcf.py of artic-network/amplicon-nf
(https://github.com/artic-network/amplicon-nf, MIT License, Copyright (c) The
artic-network/amplicon-nf team), which is based on the Illumina workflow of
https://github.com/jts/ncov2019-artic-nf by Jared Simpson.
"""
import argparse
from collections import defaultdict

import pysam


def new_record(header, parent, position, ref, alt, frequency):
    r = header.new_record(contig=parent.chrom, start=position - 1, alleles=(ref, alt))
    r.info["DP"] = parent.info["DP"]
    r.info["VAF"] = [frequency]
    return r


def indel(header, record, frequencies):
    """The most frequent insertion or deletion, if at least half of the reads have
    one, whichever it is: a consensus can't show an uncertain length."""
    if sum(frequencies) < 0.5:
        return []
    frequency, alt = max(zip(frequencies, record.alts), key=lambda x: x[0])
    return [new_record(header, record, record.pos, record.ref, alt, frequency)]


def substitutions(header, record, frequencies):
    """Of each position of the variant, the most frequent base that isn't the reference's."""
    found = []
    for i, ref in enumerate(record.ref):
        bases = defaultdict(float)
        for alt, frequency in zip(record.alts, frequencies):
            if alt[i] != ref:
                bases[alt[i]] += frequency
        if bases:
            base = max("ACGT", key=lambda b: bases[b])
            found.append(new_record(header, record, record.pos + i, ref, base, bases[base]))
    return found


def ranges(positions):
    """[first, last] of each run of neighbouring positions."""
    found = []
    for p in positions:
        if found and p == found[-1][1] + 1:
            found[-1][1] = p
        else:
            found.append([p, p])
    return found


def main():
    p = argparse.ArgumentParser()
    p.add_argument("gvcf")
    p.add_argument("--min-depth", type=int, required=True)
    p.add_argument("--min-frequency", type=float, required=True)
    p.add_argument("--fixed-frequency", type=float, required=True)
    a = p.parse_args()

    vcf = pysam.VariantFile(a.gvcf)
    header = vcf.header
    header.info.add("VAF", "A", "Float", "Share of the reads that have the variant")
    header.info.add("ConsensusTag", 1, "String", "How to put it into the consensus: fixed or ambiguous")
    depths = {name: [0] * contig.length for name, contig in header.contigs.items()}
    current = None
    with pysam.VariantFile("consensus.vcf", "w", header=header) as out:
        for record in vcf:
            depth, last = record.info["DP"], record.stop
            # freebayes puts the last position of a segment on the next one:
            # https://github.com/freebayes/freebayes/issues/276
            if current and record.chrom != current and last == len(depths[current]):
                record.chrom, last = current, record.pos
            current = record.chrom
            for i in range(record.pos, last + 1):
                depths[current][i - 1] = depth
            if record.alts[0] == "<*>" or depth < a.min_depth:
                continue

            frequencies = [count / depth for count in record.info["AO"]]
            is_indel = any(len(alt) != len(record.ref) for alt in record.alts)
            for r in (indel if is_indel else substitutions)(header, record, frequencies):
                if r.info["VAF"][0] >= a.min_frequency:
                    fixed = is_indel or r.info["VAF"][0] > a.fixed_frequency
                    r.info["ConsensusTag"] = "fixed" if fixed else "ambiguous"
                    out.write(r)

    with open("mask.txt", "w") as f:
        for name, contig in depths.items():
            for first, last in ranges(i for i, d in enumerate(contig, 1) if d < a.min_depth):
                print(name, first, last, sep="\t", file=f)


if __name__ == "__main__":
    main()
