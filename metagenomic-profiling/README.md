# Metagenomic profiling

Which organisms are in each metagenomic sample, and how much of each? Trims
short reads with [fastp](https://github.com/OpenGene/fastp) and profiles them
with [sylph](https://github.com/bluenote-1577/sylph), against genomes you
choose or a ready-made sylph database.

```
genomes ── sketch_genomes ─┐        (skipped if you give a database)
                           │
samples ── trim ──────── profile ── summarize ── tables
           (fastp)       (sylph)
           └── per sample ──┘
```

## Try it

From this directory, download the test data (about 110 MB, a minute or two),
run the workflow, and check the results:

```bash
test/get-data.py
```

```bash
fleur run --outdir results metagenomic-profiling.cwl --samples test/samplesheet.csv --genomes test/data/genomes/*.fasta.gz
```

```bash
test/compare.py results
```

Add `--container-engine apptainer` to the run if you don't have Docker. The run
takes under a minute, once the containers are downloaded (they are small).

## Your own samples

List them in a CSV file. Paths are relative to that file. Leave `r2` empty, or
leave the column out, for single-end reads:

```csv
id,r1,r2
sampleA,reads/sampleA_R1.fastq.gz,reads/sampleA_R2.fastq.gz
sampleB,reads/sampleB.fastq.gz,
```

Then say what to look for, with one of:

- `--genomes`: FASTA files, one per genome, gzipped or not. The file names are
  the names in the results.
- `--database`: a sylph database (`.syldb`). The
  [sylph documentation](https://sylph-docs.github.io/) has ready-made ones, for
  example of all GTDB species.

sylph only reports what is in the genomes or database it's given. Anything else
in the sample goes unreported, and **the abundances still add up to 100%**.

The tools ask for 4 CPUs and 2 GB of memory, enough for a few hundred genomes.
A large database needs much more. Give the step more in a file `fleur.yml` here:

```yaml
steps:
  profile: {cpus: 8, mem: 32 GB}
```

## Results

| File | Contents |
|---|---|
| `abundance.tsv` | Sequence abundance (%), one row per genome and one column per sample |
| `profiles.tsv` | One row per sample and genome found: both abundances, identity (ANI) and coverage |
| `reads.tsv` | Reads before and after trimming |
| `<sample>.sylph.tsv` | sylph's own output |
| `<sample>.fastp.html` | fastp's quality report |

There are two kinds of abundance, and they can differ a lot:

- **Sequence abundance** is the share of the DNA. An organism with a large
  genome has more of it.
- **Taxonomic abundance** is the share of the genomes, after allowing for their
  size. In the test data, *Cryptococcus* is 2.3% of the DNA but 0.3% of the
  genomes.

## Test data

`test/get-data.py` downloads:

- **Reads:** the first 250,000 read pairs of two mock communities, sequenced by
  [Nicholls et al. (2019)](https://doi.org/10.1093/gigascience/giz043). Both
  have the same eight bacteria and two yeasts.
  - `even` ([ERR2984773](https://www.ebi.ac.uk/ena/browser/view/ERR2984773)) is
    the ZymoBIOMICS DNA standard D6305: 12% of each bacterium, 2% of each yeast.
  - `log` ([ERR2935805](https://www.ebi.ac.uk/ena/browser/view/ERR2935805)) is
    the standard D6310, from 89.1% down to 0.000089%.
- **Genomes:** those of the ten strains, from their manufacturer, Zymo Research.
- **Decoys:** six genomes from NCBI of related species that are *not* in the
  samples, such as *Listeria innocua* next to *L. monocytogenes*. None should
  be found.

`test/published-composition.tsv` is the share of genomic DNA of each organism,
from Zymo's protocols for
[D6305](https://files.zymoresearch.com/protocols/_d6305_d6306_zymobiomics_microbial_community_dna_standard.pdf) and
[D6310](https://files.zymoresearch.com/protocols/_d6310_zymobiomics_microbial_community_standard_ii_(log_distribution).pdf).

This is a favourable test: the database has the genomes of the very strains in
the samples. Real samples rarely match a database as well.

## Checking the results

`test/compare.py` runs
[adviso-compare](https://github.com/advISO-project/advISO_compare_tool), which
compares two tables by rules in a YAML file and writes an HTML report. It uses
the `adviso-compare` on your `PATH`, or else runs version 1.0.0 with
[uv](https://docs.astral.sh/uv/). There are two comparisons:

**With an earlier run** (`expected-profiles.tsv`, `compare-expected.yaml`). The
same organisms must be found, with every value within 1%. This is the one that
passes or fails: it shows that the workflow works on your system, or that a
change to it didn't change the results.

**With the published composition** (`published-composition.tsv`,
`compare-published.yaml`). Abundances may be up to half above or below the
published ones. This is for information, and seven differences are normal:

| Sample | Difference | Why |
|---|---|---|
| `log` | Six organisms not found | They make up 0.089% of the DNA or less, so this few reads cover less than 1% of their genomes |
| `log` | *Saccharomyces* 1.5%, published 0.89% | Overestimated by sylph: the reads cover only about 4% of the genome. Mapping the same reads with minimap2 gives 0.6% |

The other 13 are all within 40%, and no decoy is found. The largest difference
among them, *Pseudomonas* in `even` (16.4%, published 12%), is in the reads
themselves: mapping gives 15.8%.

So with this few reads, take care with organisms at less than 0.1× coverage
(`effective_coverage` in `profiles.tsv`), and don't take one that isn't
reported as absent. More reads lower both limits.

## Other CWL runners

`test/job.yml` has the test data as a job file. With cwltool, the results are
identical:

```bash
cwltool --outdir results metagenomic-profiling.cwl test/job.yml
```
