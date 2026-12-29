# Consensus genomes from tiling amplicons

Makes consensus genomes of viruses from Illumina reads of tiling amplicons: PCR
products that overlap, and together cover the genome, such as those of
[ARTIC](https://artic.network/)'s primer schemes.

This is a simplified version of the Illumina part of
[artic-network/amplicon-nf](https://github.com/artic-network/amplicon-nf), and gives
the [same genomes](#compared-with-amplicon-nf) on the test data.

```
primer scheme ── get ── index ──┐
                (python) (BWA)  │
per sample:                     │
                                │
reads ── trim ───────────────── map ── clip primers ── find variants ── select ── make consensus ── genomes, tables
        (fastp)             (BWA-MEM2)  (align_trim)    (freebayes)    (python)    (bcftools)
```

| Tool | For | CWL file |
|---|---|---|
| [fastp](https://github.com/OpenGene/fastp) | Trimming and filtering of the reads | [bio-cwl-tools](https://github.com/common-workflow-library/bio-cwl-tools) |
| [BWA-MEM2](https://github.com/bwa-mem2/bwa-mem2) | Mapping them to the reference | bio-cwl-tools (index), `tools/` |
| [align_trim](https://github.com/artic-network/align_trim) | Finding out which amplicon each read is from, and clipping off the primers | `tools/` |
| [freebayes](https://github.com/freebayes/freebayes) | Differences from the reference | `tools/` |
| [bcftools](https://github.com/samtools/bcftools) | Applying them to the reference | `tools/` |

The tools from bio-cwl-tools, and the primer scheme, are fetched from GitHub at run
time, at fixed versions, so the workflow needs internet access.

## Try it

From this directory, download the test data (140 MB, of which 28 MB is kept), run
the workflow, and check the results:

```bash
test/get-data.py
```

```bash
fleur run --outdir results tiling-amplicons.cwl --samples test/samplesheet.csv --scheme artic-sars-cov-2/400/v4.0.0
```

```bash
test/compare.py results
```

Add `--container-engine apptainer` to the run if you don't have Docker. The run
takes less than a minute with 8 CPUs, after the containers are downloaded.

## Your own samples

List them in a CSV file. Paths are relative to that file:

```csv
id,r1,r2
sampleA,reads/A_R1.fastq.gz,reads/A_R2.fastq.gz
sampleB,reads/B_R1.fastq.gz,reads/B_R2.fastq.gz
```

All the samples of a run must have been made with the same primers. Give them as either:

- `--scheme`, the name of a scheme at [labs.primalscheme.com](https://labs.primalscheme.com),
  as `name/amplicon size/version`, such as `artic-sars-cov-2/400/v5.4.2`. The scheme
  is downloaded from [quick-lab/primerschemes](https://github.com/quick-lab/primerschemes)
- `--primers` and `--reference`, files of your own: a `primer.bed` in the format of
  that repository, and the genome that the primers are on, in FASTA

The version matters: with another version's primers, some may be left in the reads.

These options have the defaults of amplicon-nf, which doesn't have `--min_strand_frequency`:

| Option | Default | |
|---|---|---|
| `--min_depth` | 20 | Positions with fewer reads become N |
| `--min_frequency` | 0.2 | Ignore bases in a smaller share of the reads |
| `--fixed_frequency` | 0.8 | Bases in a larger share of the reads replace the reference's. Those in between make a mixed position, such as Y for C or T |
| `--min_strand_frequency` | 0.05 | A mixed position needs both bases in at least this share of the forward reads and of the reverse reads. A base that only one strand has is an error of the sequencing. Not checked where amplicons overlap, or with fewer than `--min_depth` reads on a strand, which [the results show](#the-check-for-both-strands). 0 = don't check anywhere |
| `--depth` | 200 | Read pairs to use of each amplicon at most; 0 = all |
| `--min_mapping_quality` | 20 | Leave out reads that map with less certainty |
| `--primer_distance` | 35 | How many bases from a primer's end a read may start and still be of that primer |
| `--min_covered`, `--warn_covered` | 50, 90 | Samples with less % of the genome covered fail, or get a warning |

Reads aren't checked for human DNA, which amplicon-nf removes. Do that before you
share them. The reads in the BAM files are only those that map to the virus.

## Results

| File | Contents |
|---|---|
| `summary.tsv` | One row per sample: quality, how much of the genome is covered, and numbers of variants |
| `variants.tsv` | One row per difference from the reference: position, bases, share of the reads that have it, depth, and for mixed positions whether [both strands were checked](#the-check-for-both-strands) |
| `amplicons.tsv` | One row per sample and amplicon, with its number of read pairs |
| `genomes.fasta` | The consensus genomes of all the samples, to upload to [Nextclade](https://clades.nextstrain.org/), for example |
| `<sample>.fasta`, `<sample>.vcf.gz` | The consensus genome of one sample, and the variants in it. Bases that only one strand has are in the VCF too, as `one_strand`, but not in the genome |
| `<sample>.bam` | The reads that it is from, without their primers, to view with [IGV](https://igv.org/) |
| `<sample>.fastp.html` | Report on the reads, before and after trimming. Its charts need internet access |

`qc` in `summary.tsv` is `pass`, `warn` or `fail`, and `qc_notes` says why. A sample
without reads of the virus, as a negative control should be, is listed as `fail`, with
`NA` for what can't be measured, and has no genome. `amplicons_low` is the number of
amplicons with fewer read pairs than `--min_depth`. `strand_check_skipped` is the number of
mixed positions with too few reads on one strand to [check both](#the-check-for-both-strands).

The `kind` of a variant is `substitution`, `deletion`, `insertion` or `mixed`. Mixed
positions may be from an infection with two variants of a virus, but also from contamination, or
from PCR errors when there was little virus in the sample. The very ends of the genome, outside the first and last primers,
are always N.

## Test data

Three SARS-CoV-2 samples that COG-UK sequenced in November 2021, with version 4 of
ARTIC's primers. They are from amplicon-nf's own test set. `test/get-data.py`
keeps every fifth read pair:

| Sample | Published genome | Why |
|---|---|---|
| [ERR7367919](https://www.ebi.ac.uk/ena/browser/view/ERR7367919) | [OV086359](https://www.ebi.ac.uk/ena/browser/view/OV086359) | A good one |
| [ERR7367158](https://www.ebi.ac.uk/ena/browser/view/ERR7367158) | [OV087017](https://www.ebi.ac.uk/ena/browser/view/OV087017) | One more deletion, of 8 bases |
| [ERR7375698](https://www.ebi.ac.uk/ena/browser/view/ERR7375698) | [OV023211](https://www.ebi.ac.uk/ena/browser/view/OV023211) | Poorly amplified: some amplicons are missing, and some positions are mixed |

`test/published-variants.tsv` lists where the published genomes differ from the
reference, from aligning the two.

## Checking the results

`test/test_strand_check.py` tests the [check for both strands](#the-check-for-both-strands) on a small made-up sample, in a
second and without the test data. It needs uv, or Python with pysam; and bcftools.

`test/compare.py` runs
[adviso-compare](https://github.com/advISO-project/advISO_compare_tool), which
compares two tables by rules in a YAML file and writes an HTML report. It uses
the `adviso-compare` on your `PATH`, or else runs version 1.0.0 with
[uv](https://docs.astral.sh/uv/).

**With an earlier run** (`expected-*.tsv`). This is the comparison that passes or fails.

**With the published genomes** (`published-variants.tsv`). For information. 131 of the
135 published variants are found. These differences are normal:

| Difference | Why |
|---|---|
| ERR7367158: a deletion of 8 bases at 27570, not 7 | The same deletion: the published genome has an N in place of its last base |
| ERR7375698: 2, 210 and 15451 not found | The published genome is from all of the reads. Of the fifth used here, at most one covers these positions |
| ERR7375698: 3738 and 7400 unexpected | Mixed positions, where 21% of the reads have another base: just over the limit of 20% |

Of the six mixed positions of ERR7375698, both strands were checked at two. Three have too few reads on a strand (76, 78 and 7400),
and one is where amplicons overlap (3738).

### The check for both strands

Some mixed positions are errors of the sequencing: only the reads of one strand have the second base, although
both strands are from the same PCR product. In 20 samples of the same kind as these, with up to 300,000 read
pairs each, 15 had such an error at position 25336, in up to a quarter of the reads. This is close to the limit of 20%, so chance
decided which genomes had it.

`--min_strand_frequency` takes them out. It doesn't check where two amplicons overlap: there, the strands may be from
different PCR products, of which one may have amplified only one of two viruses in a sample.
Nor can it check positions with fewer than `--min_depth` reads on one of the strands. Those stay in the genome as mixed
positions, so an error can get through there. A higher `--min_depth`, or another `--primer_distance`, can
leave too few reads on a strand where there were enough before.

`strand_check` in `variants.tsv`, and `StrandCheck` in the VCF, say what was done for each mixed position:

| Value | Meaning | In the genome |
|---|---|---|
| `done` | Both strands were checked | Yes, unless the VCF has it as `one_strand` |
| `few_reads` | Not checked: too few reads on a strand. Look at these yourself. `strand_check_skipped` in `summary.tsv` counts them | Yes |
| `overlap` | Not checked, on purpose: amplicons overlap | Yes |

It is `-` in `variants.tsv` for differences that aren't mixed, and for all of them with `--min_strand_frequency 0`; the VCF
then has no `StrandCheck`. For example, from the made-up sample of `test/test_strand_check.py` (some columns left out):

```
position  ref  alt  kind          frequency  depth  strand_check
20        A    G    mixed         0.300      200    done
30        A    G    mixed         0.420      119    few_reads
45        A    G    substitution  1.000      105    -
55        A    G    mixed         0.250      200    overlap
```

The VCF has the numbers of reads too: at position 30, 50 of 100 forward reads have the G, and there are only 19 reverse reads:

```
virus  30  .  A  G  .  .  DP=119;VAF=0.420168;FWD=50,100;REV=0,19;ConsensusTag=ambiguous;StrandCheck=few_reads
```

### Compared with amplicon-nf

On the same reads, amplicon-nf (commit `6ab5fd6`) makes the same three genomes, base
for base, including which positions are N. That is one virus, one primer scheme and
three samples, so it doesn't say how the two compare on others.

amplicon-nf has no check for both strands, so on other samples it may have more mixed positions.

Left out here, to keep it simple: Nanopore reads, removing human reads, FastQC and
MultiQC, HTML reports, Nextclade, files for submission to Pathoplexus, and schemes
that choose between several references (`refselect`).

`tools/select_variants.py` is adapted from amplicon-nf, which has an
[MIT licence](https://github.com/artic-network/amplicon-nf/blob/main/LICENSE).

## Other CWL runners

`test/job.yml` has the test data as a job file:

```bash
cwltool --outdir results tiling-amplicons.cwl test/job.yml
```
