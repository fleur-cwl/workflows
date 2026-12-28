#!/usr/bin/env python3
"""Clip the primers off mapped reads with align_trim, and sort and index the rest.

Primers are in the reads, but come from the kit, not from the sample. They would
hide the sample's own bases there.

If no reads are of the virus, as in a negative control, there is no BAM file.
"""
import subprocess
import sys

import pysam


def main():
    bam, primers, depth, min_mapq, distance, name = sys.argv[1:]
    with pysam.AlignmentFile(bam) as f:
        mapped = any(not read.is_unmapped for read in f)
    if not mapped:
        print("No reads map to the reference", file=sys.stderr)
        return
    subprocess.run(["align_trim", "--samfile", bam, "--output", "unsorted.bam", "--qc-prefix", "clip",
                    "--normalise", depth, "--min-mapq", min_mapq, "--primer-match-threshold", distance,
                    "--no-read-groups", "--quiet", primers], check=True)
    with pysam.AlignmentFile("unsorted.bam", check_sq=False) as f:
        kept = any(True for _ in f)
    if not kept:
        print("No reads match the primers", file=sys.stderr)
        return
    pysam.sort("-o", f"{name}.bam", "unsorted.bam")
    pysam.index(f"{name}.bam")


if __name__ == "__main__":
    main()
