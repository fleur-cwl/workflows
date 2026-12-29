#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.8"
# dependencies = ["pysam"]
# ///
"""Test the check for both strands on a small made-up case, without downloads.

A genome of 100 bases with two amplicons, that overlap at positions 51 to 60, and
mixed positions there and on both sides, some with too few reads on one strand.
Runs select_variants.py, make_consensus.sh and summarize_sample.py on it.

Needs uv (https://docs.astral.sh/uv/), or Python with pysam; and bcftools.
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

import pysam

pysam.set_verbosity(0)  # or it warns that a VCF has no index
TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
GENOME = "A" * 100
# Between the primers: 11 to 60, and 51 to 90
PRIMERS = [("v_1_LEFT_1", 0, 10, "+"), ("v_1_RIGHT_1", 60, 70, "-"),
           ("v_2_LEFT_1", 40, 50, "+"), ("v_2_RIGHT_1", 90, 100, "-")]
HEADER = """##fileformat=VCFv4.2
##contig=<ID=virus,length=100>
##INFO=<ID=DP,Number=1,Type=Integer,Description="">
##INFO=<ID=END,Number=1,Type=Integer,Description="">
##INFO=<ID=AO,Number=A,Type=Integer,Description="">
##INFO=<ID=SRF,Number=1,Type=Integer,Description="">
##INFO=<ID=SRR,Number=1,Type=Integer,Description="">
##INFO=<ID=SAF,Number=A,Type=Integer,Description="">
##INFO=<ID=SAR,Number=A,Type=Integer,Description="">
#CHROM	POS	ID	REF	ALT	QUAL	FILTER	INFO
"""
# Reads with A and with G on the forward strand, and on the reverse strand
READS = {
    20: (70, 30, 70, 30),  # enough reads on both strands, which both have G
    25: (50, 50, 100, 0),  # enough reads on both strands, but only one has G
    30: (50, 50, 19, 0),   # one read too few on the reverse strand
    35: (19, 0, 50, 50),   # one read too few on the forward strand
    40: (50, 50, 20, 0),   # just enough
    45: (0, 100, 0, 5),    # not mixed: nothing to check
    55: (50, 50, 100, 0),  # the amplicons overlap
    57: (50, 50, 19, 0),   # they overlap, and there are too few reads
    80: (50, 50, 19, 0),   # too few reads, in the other amplicon
}
CHECKS = {20: "done", 25: "done", 30: "few_reads", 35: "few_reads", 40: "done", 45: None,
          55: "overlap", 57: "overlap", 80: "few_reads"}
MIXED = [20, 30, 35, 55, 57, 80]  # those that the genome has: 25 and 40 are errors


def gvcf():
    lines, last = [], 0
    for position, (af, gf, ar, gr) in [*READS.items(), (101, (0, 0, 0, 0))]:
        lines.append(f"virus\t{last + 1}\t.\tA\t<*>\t0\t.\tDP=200;END={position - 1}\n")
        if position <= 100:
            lines.append(f"virus\t{position}\t.\tA\tG\t0\t.\tDP={af + gf + ar + gr};AO={gf + gr};"
                         f"SRF={af};SRR={ar};SAF={gf};SAR={gr}\n")
        last = position
    return HEADER + "".join(lines)


class StrandCheck(unittest.TestCase):
    def run_tools(self, min_strand_frequency="0.05"):
        """Of the made-up sample: {position: record of the VCF}, genome, summary, variants."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        def path(name):
            return os.path.join(tmp.name, name)

        def write(name, text):
            with open(path(name), "w") as f:
                f.write(text)

        def run(*command):
            p = subprocess.run(command, cwd=tmp.name, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)

        def table(name):
            with open(path(name), newline="") as f:
                return list(csv.DictReader(f, delimiter="\t"))

        write("in.g.vcf", gvcf())
        write("genome.fasta", f">virus\n{GENOME}\n")
        write("primer.bed", "".join(f"virus\t{start}\t{end}\t{name}\t1\t{strand}\tACGT\n"
                                    for name, start, end, strand in PRIMERS))
        write("fastp.json", json.dumps({"summary": {"after_filtering": {"total_reads": 400}}}))
        write("coverage.tsv", "depth\n" + "200\n" * 100)
        write("in-amplicons.tsv", "amplicon\tstart\tend\tkept\tremoved_by_normalise\n1\t0\t70\t100\t0\n2\t40\t100\t100\t0\n")
        run(sys.executable, os.path.join(TOOLS, "select_variants.py"), "in.g.vcf", "primer.bed", "--min-depth", "20",
            "--min-frequency", "0.2", "--fixed-frequency", "0.8", "--min-strand-frequency", min_strand_frequency)
        run("sh", os.path.join(TOOLS, "make_consensus.sh"), "genome.fasta", "consensus.vcf", "mask.txt", "made-up")
        run(sys.executable, os.path.join(TOOLS, "summarize_sample.py"), "--id", "made-up", "--fastp", "fastp.json",
            "--amplicons", "in-amplicons.tsv", "--coverage", "coverage.tsv", "--mask", "mask.txt",
            "--vcf", "made-up.vcf.gz", "--min-depth", "20", "--min-covered", "50", "--warn-covered", "90")
        with pysam.VariantFile(path("made-up.vcf.gz")) as vcf:
            records = {r.pos: dict(r.info) for r in vcf}
        with open(path("made-up.fasta")) as f:
            genome = "".join(line.strip() for line in f if line[0] != ">")
        return records, genome, table("summary.tsv")[0], table("variants.tsv")

    def genome(self, mixed):
        return "".join("R" if i in mixed else "G" if i == 45 else base for i, base in enumerate(GENOME, 1))

    def test_vcf_says_whether_it_was_checked(self):
        records, *_ = self.run_tools()
        self.assertEqual({p: r.get("StrandCheck") for p, r in records.items()}, CHECKS)
        self.assertEqual({p: r["ConsensusTag"] for p, r in records.items()},
                         {p: "fixed" if p == 45 else "ambiguous" if p in MIXED else "one_strand" for p in READS})

    def test_genome(self):
        self.assertEqual(self.run_tools()[1], self.genome(MIXED))

    def test_tables(self):
        *_, summary, variants = self.run_tools()
        self.assertEqual((summary["mixed_positions"], summary["strand_check_skipped"]), ("6", "3"))
        self.assertEqual({int(v["position"]): v["strand_check"] for v in variants},
                         {p: CHECKS[p] or "-" for p in [*MIXED, 45]})

    def test_turned_off(self):
        records, genome, summary, _ = self.run_tools(min_strand_frequency="0")
        self.assertFalse(any("StrandCheck" in r for r in records.values()))
        self.assertEqual(genome, self.genome([p for p in READS if p != 45]))
        self.assertEqual(summary["strand_check_skipped"], "0")


if __name__ == "__main__":
    unittest.main()
