#!/usr/bin/env python3
"""Decide which of freebayes' variants go into the consensus genome.

consensus.vcf  the variants to apply, each with a ConsensusTag: "fixed", or
               "ambiguous" for a base that only some of the reads have, or
               "one_strand" for one that isn't applied, as only the reads of one
               strand have it: an error of the sequencing, not a mixture.
               StrandCheck says whether that was checked: "done", "few_reads" or
               "overlap"
mask.txt       the positions with too few reads

Adapted from process_gvcf.py of artic-network/amplicon-nf
(https://github.com/artic-network/amplicon-nf, MIT License, Copyright (c) The
artic-network/amplicon-nf team), which is based on the Illumina workflow of
https://github.com/jts/ncov2019-artic-nf by Jared Simpson.
"""
import argparse
import re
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
    """Of each position of the variant, the most frequent base that isn't the reference's,
    with its number of reads and that of all reads on the forward and the reverse strand."""
    info, found = record.info, []
    reads = info["SRF"] + sum(info["SAF"]), info["SRR"] + sum(info["SAR"])
    for i, ref in enumerate(record.ref):
        bases = defaultdict(float)
        for alt, frequency in zip(record.alts, frequencies):
            if alt[i] != ref:
                bases[alt[i]] += frequency
        if bases:
            base = max("ACGT", key=lambda b: bases[b])
            r = new_record(header, record, record.pos + i, ref, base, bases[base])
            has = [alt[i] == base for alt in record.alts]
            r.info["FWD"] = sum(n for n, x in zip(info["SAF"], has) if x), reads[0]
            r.info["REV"] = sum(n for n, x in zip(info["SAR"], has) if x), reads[1]
            found.append(r)
    return found


def single_amplicon(primer_bed, depths):
    """The positions, by segment, that are between the primers of just one amplicon."""
    ends = defaultdict(lambda: {"LEFT": [], "RIGHT": []})
    with open(primer_bed) as f:
        for line in f:
            name = re.search(r"_(\d+)_(LEFT|RIGHT)", line)
            if name and line[0] != "#":
                segment, start, end = line.split("\t")[:3]
                ends[segment, name[1]][name[2]].append(int(end) if name[2] == "LEFT" else int(start))
    count = {segment: [0] * (len(d) + 1) for segment, d in depths.items()}
    for (segment, _), x in ends.items():
        if segment in count and x["LEFT"] and x["RIGHT"]:
            for i in range(min(x["LEFT"]) + 1, min(max(x["RIGHT"]), len(depths[segment])) + 1):
                count[segment][i] += 1
    return {segment: {i for i, n in enumerate(c) if n == 1} for segment, c in count.items()}


def strand_check(r, single, min_depth):
    """Whether the strands of a mixed position can be compared: "done" if so, or why not.
    Not where amplicons overlap: the strands may be from different ones there, of which
    one may have amplified just one of the viruses. Elsewhere, both need enough reads."""
    if r.pos not in single[r.chrom]:
        return "overlap"
    return "few_reads" if min(r.info["FWD"][1], r.info["REV"][1]) < min_depth else "done"


def tag_mixed(r, min_strand_frequency):
    """What to do with a base that only some of the reads have, where the strands can be
    compared. Both bases of a real mixture are on both strands."""
    strands = [r.info["FWD"], r.info["REV"]]
    base = min(n / reads for n, reads in strands) >= min_strand_frequency
    others = min(1 - n / reads for n, reads in strands) >= min_strand_frequency
    if base == others:  # both are real, or it can't be told which is
        return "ambiguous"
    return "fixed" if base else "one_strand"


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
    p.add_argument("primer_bed")
    p.add_argument("--min-depth", type=int, required=True)
    p.add_argument("--min-frequency", type=float, required=True)
    p.add_argument("--fixed-frequency", type=float, required=True)
    p.add_argument("--min-strand-frequency", type=float, required=True)
    a = p.parse_args()

    vcf = pysam.VariantFile(a.gvcf)
    header = vcf.header
    header.info.add("VAF", "A", "Float", "Share of the reads that have the variant")
    header.info.add("ConsensusTag", 1, "String", "How to put it into the consensus: fixed, ambiguous, or one_strand (not)")
    header.info.add("StrandCheck", 1, "String", "Of mixed positions, whether both strands were checked for both bases: "
                    "done, few_reads (not done: too few reads on a strand), or overlap (not done: amplicons overlap)")
    header.info.add("FWD", 2, "Integer", "Reads on the forward strand: those with the variant, and all")
    header.info.add("REV", 2, "Integer", "Reads on the reverse strand: those with the variant, and all")
    depths = {name: [0] * contig.length for name, contig in header.contigs.items()}
    single = single_amplicon(a.primer_bed, depths)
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
                    if not fixed and a.min_strand_frequency > 0:  # 0 = don't check anywhere
                        r.info["StrandCheck"] = strand_check(r, single, a.min_depth)
                        if r.info["StrandCheck"] == "done":
                            r.info["ConsensusTag"] = tag_mixed(r, a.min_strand_frequency)
                    out.write(r)

    with open("mask.txt", "w") as f:
        for name, contig in depths.items():
            for first, last in ranges(i for i, d in enumerate(contig, 1) if d < a.min_depth):
                print(name, first, last, sep="\t", file=f)


if __name__ == "__main__":
    main()
