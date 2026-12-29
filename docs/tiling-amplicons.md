# Consensus genomes from tiling amplicons

Makes consensus genomes of viruses from Illumina reads of tiling amplicons: PCR
products that overlap, and together cover the genome, such as those of
[ARTIC](https://artic.network/)'s primer schemes.

--8<-- "disclaimer.md"

<div class="flow"><svg viewBox="0 0 860 130" role="img" aria-label="Reads are trimmed with fastp and mapped to the reference of the primer scheme with BWA-MEM2. align_trim clips off the primers, freebayes finds the differences from the reference, and bcftools applies them to make the consensus genome. The results are genomes and tables"><defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><path class="line" d="M75 95H98" marker-end="url(#arrow)"/><path class="line" d="M175 95H198" marker-end="url(#arrow)"/><path class="line" d="M295 95H318" marker-end="url(#arrow)"/><path class="line" d="M430 95H453" marker-end="url(#arrow)"/><path class="line" d="M565 95H588" marker-end="url(#arrow)"/><path class="line" d="M715 95H738" marker-end="url(#arrow)"/><path class="line" d="M190 31H247V70" marker-end="url(#arrow)"/><path class="line" d="M247 31H375V70" marker-end="url(#arrow)"/><g class="data"><rect x="60" y="8" width="130" height="46" rx="6"/><text x="125.0" y="28">Primer scheme</text><text class="tool" x="125.0" y="44">and reference</text></g><g class="data"><rect x="5" y="72" width="70" height="46" rx="6"/><text x="40.0" y="99">Reads</text></g><g class="step"><rect x="100" y="72" width="75" height="46" rx="6"/><text x="137.5" y="92">Trim</text><text class="tool" x="137.5" y="108">fastp</text></g><g class="step"><rect x="200" y="72" width="95" height="46" rx="6"/><text x="247.5" y="92">Map</text><text class="tool" x="247.5" y="108">BWA-MEM2</text></g><g class="step"><rect x="320" y="72" width="110" height="46" rx="6"/><text x="375.0" y="92">Clip primers</text><text class="tool" x="375.0" y="108">align_trim</text></g><g class="step"><rect x="455" y="72" width="110" height="46" rx="6"/><text x="510.0" y="92">Find variants</text><text class="tool" x="510.0" y="108">freebayes</text></g><g class="step"><rect x="590" y="72" width="125" height="46" rx="6"/><text x="652.5" y="92">Make consensus</text><text class="tool" x="652.5" y="108">bcftools</text></g><g class="data"><rect x="740" y="72" width="115" height="46" rx="6"/><text x="797.5" y="92">Genomes</text><text class="tool" x="797.5" y="108">and tables</text></g></svg></div>

This is a simplified version of the Illumina part of
[artic-network/amplicon-nf](https://github.com/artic-network/amplicon-nf), with the
same defaults.

## Tools

| Step | Tool | Version |
|---|---|---|
| Trimming and filtering | [fastp](https://github.com/OpenGene/fastp) | 0.20.0 |
| Mapping | [BWA-MEM2](https://github.com/bwa-mem2/bwa-mem2) | 2.2.1 |
| Clipping off primers | [align_trim](https://github.com/artic-network/align_trim) | 2.0.0 |
| Differences from the reference | [freebayes](https://github.com/freebayes/freebayes) | 1.3.10 |
| Consensus genome | [bcftools](https://github.com/samtools/bcftools) | 1.23.1 |

## Inputs

**Samples:** paired-end Illumina reads, listed in a CSV file with columns `id`, `r1`
and `r2`.

**Primer scheme:** the name of one at
[labs.primalscheme.com](https://labs.primalscheme.com), such as
`artic-sars-cov-2/400/v5.4.2`, or your own files of primers and their reference genome.

## Outputs

| File | Contents |
|---|---|
| `summary.tsv` | One row per sample: quality, how much of the genome is covered, and numbers of variants |
| `variants.tsv` | One row per difference from the reference: position, bases, share of the reads that have it, and depth |
| `amplicons.tsv` | One row per sample and amplicon, with its number of read pairs |
| `genomes.fasta` | The consensus genomes of all the samples, to upload to [Nextclade](https://clades.nextstrain.org/), for example |
| `<sample>.fasta`, `<sample>.vcf.gz` | The consensus genome of one sample, and the variants in it |
| `<sample>.bam` | The reads that it is from, without their primers, to view with [IGV](https://igv.org/) |
| `<sample>.fastp.html` | Report on the reads, before and after trimming. Its charts need internet access |

Positions with fewer than 20 reads are N. Where 20 to 80% of the reads have another
base than the reference, the genome has a code for both, such as Y for C or T.
Samples with less than 90% of the genome covered get a warning, and those with less than 50%
fail. A negative control should fail, with "no reads of the virus".

## Run it

--8<-- "requirements.md"

```bash
git clone https://github.com/fleur-cwl/workflows.git && cd workflows/tiling-amplicons
```

Download the test data (140 MB, of which 28 MB is kept):

```bash
test/get-data.py
```

Run the workflow. It takes less than a minute with 8 CPUs, after the containers are
downloaded:

```bash
fleur run --outdir results tiling-amplicons.cwl --samples test/samplesheet.csv --scheme artic-sars-cov-2/400/v4.0.0
```

Check the results:

```bash
test/compare.py results
```

## Test data and results

Three SARS-CoV-2 samples from COG-UK, of November 2021, with a fifth of their reads:

| Sample | Genome covered | Published variants found | Not in the published genome | Same genome as amplicon-nf |
|---|---|---|---|---|
| ERR7367919 | 99.6% | 43 of 43 | 0 | Yes |
| ERR7367158 | 99.6% | 46 of 46 | 0 | Yes |
| ERR7375698, poorly amplified | 88.4% | 43 of 46 | 2 | Yes |

The three that aren't found are where almost none of the reads used here are. The two others are mixed positions
at the 20% limit. One deletion in ERR7367158 is counted as found, although the published
genome has an N in place of its last base.

## Good to know

- All the samples of a run must have been made with the same primers, and the
  version of the scheme matters.
- Mixed positions that only the reads of one strand show are errors of the sequencing, and are left out, except
  where amplicons overlap. Where a strand has too few reads to tell, they stay in: `strand_check_skipped` in `summary.tsv`
  counts these, and `variants.tsv` shows which they are.
- Human reads aren't removed. Do that before you share the reads.
- Only tested with SARS-CoV-2 and one primer scheme so far. Nanopore reads aren't supported.

The [README](https://github.com/fleur-cwl/workflows/tree/main/tiling-amplicons#readme)
has the details: your own samples, the options, and how the results compare with
the published genomes.
