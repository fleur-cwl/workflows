# Nanopore bacterial assembly

Assembles the Nanopore reads of bacterial isolates, usually into complete
chromosomes and plasmids, and finds their sequence types (MLST), and which
resistance genes and plasmid types are on which contig. If there are Illumina
reads of the same isolate too, they correct the remaining errors.

```
per sample:

Nanopore reads ── trim ──────┬── enough reads? ── assemble ── quast ── right length? ──┬── mlst ───────────────────────────┐
                 (fastplong) │         │        (dragonflye)                │          └── resistance genes, plasmid types ┼── tables
Illumina reads ── trim ──────┘         │ no                                 │ no           (abricate)                      │
 (optional)      (fastp)               └────────────────────────────────────┴── listed as failed ──────────────────────────┘
```

| Tool | For | CWL file |
|---|---|---|
| [fastplong](https://github.com/OpenGene/fastplong) | Trimming and filtering of the Nanopore reads | `tools/` |
| [fastp](https://github.com/OpenGene/fastp) | The same for the Illumina reads | [bio-cwl-tools](https://github.com/common-workflow-library/bio-cwl-tools) |
| [dragonflye](https://github.com/rpetit3/dragonflye) | Assembly with Flye, polishing with Racon, and with Polypolish if there are Illumina reads | `tools/` |
| [QUAST](https://github.com/ablab/quast) | Assembly statistics | `../bacterial-typing/tools/` |
| [mlst](https://github.com/tseemann/mlst) | Sequence types | `../bacterial-typing/tools/` |
| [abricate](https://github.com/tseemann/abricate) | Resistance genes (NCBI's database by default) and plasmid types (PlasmidFinder) | `../bacterial-typing/tools/` |

The tool from bio-cwl-tools is fetched from GitHub at run time, at a fixed
version, so the first run needs internet access.

## Try it

From this directory, download the test data (about 430 MB, five minutes or so),
run the workflow, and check the results:

```bash
test/get-data.py
```

```bash
fleur run --outdir results nanopore-assembly.cwl --samples test/samplesheet.csv
```

```bash
test/compare.py results
```

Add `--container-engine apptainer` to the run if you don't have Docker. The run
takes about 15 to 20 minutes with 8 CPUs, and needs 16 GB of memory. The first one
also downloads about 3 GB of containers.

## Your own samples

List them in a CSV file. Paths are relative to that file:

```csv
id,reads,r1,r2,genome_size,mlst_scheme
isolateA,nanopore/A.fastq.gz,illumina/A_R1.fastq.gz,illumina/A_R2.fastq.gz,5500000,klebsiella
isolateB,nanopore/B.fastq.gz,,,,
```

| Column | |
|---|---|
| `id` | Unique sample name |
| `reads` | Nanopore reads, in one FASTQ file |
| `r1`, `r2` | Optional: paired-end Illumina reads of the same isolate, to polish the assembly with |
| `genome_size` | Optional, but the [quality checks](#quality-checks) need it: the size its genome should be, in bases. A typical one of the species will do, such as 5100000 for *E. coli*, 5500000 for *K. pneumoniae* and 2800000 for *S. aureus* |
| `reference` | Optional: a finished genome (FASTA) of the same or a close strain, for QUAST to compare the assembly with |
| `mlst_scheme` | Optional: a scheme of mlst, such as `klebsiella` or `ecoli_achtman_4`. Detected if left out, but [better given](../bacterial-typing/README.md#your-own-samples) if you know the species |

Aim for 50x coverage or more after trimming. fastplong trims adapters, and drops
reads with more than 40% of their bases below Q15. For older reads that can be
most of them: the fastplong report shows how many are left. dragonflye drops
reads shorter than 1,000 bases, and uses 150x at most.

These options are for all the samples of a run, so run samples that were
sequenced differently separately:

| Option | |
|---|---|
| `--high_quality` | For reads with less than 5% errors, from recent flow cells (R10.4.1) and basecalling (`hac` or `sup`) |
| `--medaka_model` | Polish with [Medaka](https://github.com/nanoporetech/medaka) too, before any Illumina reads. The model must match the flow cell and basecaller, such as `r1041_e82_400bps_sup_v4.3.0`. Medaka may download it, so the task needs internet access |
| `--resistance_database` | Another of abricate's databases, such as `resfinder` or `card` |

## Quality checks

An isolate that isn't good enough stops at one of two checks. It is still in
`summary.tsv`, with `fail` and the reason, and `NA` for what wasn't looked into.
The other isolates go on.

| Check | Fails | Warns | Options |
|---|---|---|---|
| Nanopore reads, after trimming | less than 20x of the genome size | less than 50x | `--min_depth`, `--warn_depth` |
| Illumina reads, if there are any, after trimming | | less than 25x | `--warn_short_depth` |
| Assembly, from QUAST | shorter than 80% of the genome size, or longer than 120% | more than 50 contigs | `--min_length`, `--max_length`, `--warn_contigs` |

**These limits are provisional.** They are a guess, with one isolate to go by: the test
data, with the Nanopore reads cut to lower depths, and all the Illumina reads.

| Nanopore depth after trimming | Genome covered | Contigs (circular) | Sequence type | Published genes and plasmid types, of 30 |
|---|---|---|---|---|
| 9x | 94.2% | 48 (0) | right | 11, without NDM-1 |
| 14x | 97.8% | 30 (1) | right | 22 |
| 18x | 98.6% | 17 (1) | right | 24 |
| 27x | 98.7% | 9 (0) | right | 24 |
| 55x | 99.9% | 4 (4) | right | 29 |

The plasmids suffer first: here they have only a third of the depth of the chromosome.
So a right sequence type and an assembly of the right length don't mean that every
resistance gene was found, and an isolate with a `warn` for its depth may well lack some.

**Without a `genome_size`** neither can be checked: `qc` is then `not checked`, and the
isolate goes on, unless there are fewer than 10 million bases left after trimming. All
its reads are used for the assembly, however many, so very deep samples take longer.

## Results

| File | Contents |
|---|---|
| `summary.tsv` | One row per isolate: quality, sequence type, assembly statistics, and numbers of genes |
| `contigs.tsv` | One row per contig: length, depth, whether it is circular, and the plasmid types and resistance genes on it |
| `genes.tsv` | One row per resistance gene or plasmid type and contig, with its identity to the database's, and how much of it is there |
| `<sample>.fasta`, `<sample>.gfa` | The assembly, and Flye's graph from before polishing, to view with [Bandage](https://rrwick.github.io/Bandage/) |
| `<sample>.fastplong.html`, `<sample>.fastp.html` | Reports on the Nanopore and Illumina reads, before and after trimming. Their charts need internet access |
| `<sample>.quast.html` | Report on the assembly |

`qc` is `pass`, `warn`, `fail` or `not checked`, and `qc_notes` says why. `depth` in
`summary.tsv` is that of the Nanopore reads after trimming.

Contigs are numbered by length. A circular contig is a complete chromosome or
plasmid; circular ones are turned to start at a standard gene, such as dnaA. `genome_fraction`,
`misassemblies`, `mismatches_per_100kb` and `indels_per_100kb` need a
`reference`, and count real differences between the isolate and the reference too.

abricate finds genes, not mutations: resistance from changes in the bacterium's
own genes, such as most quinolone resistance (gyrA, parC), isn't reported. Nor
does having a gene always make an isolate resistant: this doesn't replace a
susceptibility test.

## Test data

*K. pneumoniae* ATCC BAA-2146, the NDM-1 strain that is in
[bacterial-typing](../bacterial-typing/) too, with a chromosome and four
plasmids. `test/get-data.py` downloads:

- the first 100,000 reads of a MinION run,
  [SRR23290059](https://www.ebi.ac.uk/ena/browser/view/SRR23290059), for about
  60x coverage. Half of the bases are in reads longer than 6,200 bases. The
  average quality is about Q13, low by today's standards, and the record doesn't
  say which flow cell and basecaller were used
- the Illumina reads that bacterial-typing uses, from
  [SRR11308094](https://www.ebi.ac.uk/ena/browser/view/SRR11308094), for about 30x
- the finished genome, GCF_000364385.3, described by
  [Hudson et al. (2014)](https://doi.org/10.1371/journal.pone.0099209)

`test/published-contigs.tsv` has the lengths of the chromosome and plasmids in
that genome. `test/published-genes.tsv` has the genes and plasmid types in tables
1 and 2 of the paper, under the names that abricate gives them. Where they are is
from running abricate on the finished genome. Some mutations and efflux pumps in
the paper are left out, as abricate's database doesn't cover them.

## Checking the results

`test/compare.py` runs
[adviso-compare](https://github.com/advISO-project/advISO_compare_tool), which
compares two tables by rules in a YAML file and writes an HTML report. It uses
the `adviso-compare` on your `PATH`, or else runs version 1.0.0 with
[uv](https://docs.astral.sh/uv/).

**With an earlier run** (`expected-*.tsv`). The same contigs, types and genes
must be found, with lengths within 1%. This is the comparison that passes or
fails.

**With the published answers** (`published-*.tsv`). For information. The sequence
type is right, the chromosome and the three large plasmids are complete, and all
but one of the published genes and plasmid types are found, on the right ones. These
differences are normal:

| Difference | Why |
|---|---|
| `contig00005` and `Col(pHAD28)_1` not found | The smallest plasmid, pMYS, of 2,014 bases, is missing. There are reads of it, but Flye has trouble with plasmids shorter than most reads. Without trimming it was assembled, though too long |
| `ble-MBL` and `mrx(A)` unexpected | They are there, next to `blaNDM-1` and `mph(A)`. The paper leaves out the first, for bleomycin, on purpose, and doesn't list the second |
| `IncFII(pAR0022)_1` unexpected | A second, weaker match at the same place as `IncFII_1_pKP91` |

### What each kind of read adds

The same strain, assembled three ways:

| | Illumina only ([bacterial-typing](../bacterial-typing/)) | Nanopore only | Both |
|---|---|---|---|
| Contigs | 96 | 4 | 4 |
| Finished genome covered | 98.3% | 99.93% | 99.93% |
| Differences from it, per 100,000 bases | 1 | 387 | 10 |
| Sequence type | ST11 | none | ST11 |
| Published genes and plasmid types | 26 of 30 | 29 of 30 | 29 of 30 |

The long reads get the structure right. In particular, they tell apart the three
copies of `aac(6')-Ib` that the short reads merged into one. But with reads of
this quality, about one base in 260 is still wrong after polishing, enough to
spoil the sequence type, and to give one copy of `blaCTX-M-15` another name.
Medaka didn't change that, with any of four models tried. Better reads would.

To see it for yourself, leave out `r1` and `r2`.

## Other CWL runners

`test/job.yml` has the test data as a job file:

```bash
cwltool --outdir results nanopore-assembly.cwl test/job.yml
```
