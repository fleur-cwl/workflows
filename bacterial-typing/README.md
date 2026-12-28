# Bacterial assembly and typing

Assembles short reads of bacterial isolates, checks the assemblies, and finds
their sequence types (MLST), resistance genes and plasmid types.

```
per sample:

reads ── trim ── enough reads? ── assemble ── quast ── right length? ──┬── mlst ───────────────────────────┐
        (fastp)        │          (shovill)                 │          └── resistance genes, plasmid types ┼── tables
                       │ no                                 │ no           (abricate)                      │
                       └────────────────────────────────────┴── listed as failed ──────────────────────────┘
```

| Tool | For | CWL file |
|---|---|---|
| [fastp](https://github.com/OpenGene/fastp) | Trimming and read quality | [bio-cwl-tools](https://github.com/common-workflow-library/bio-cwl-tools) |
| [shovill](https://github.com/tseemann/shovill) | Assembly, with SPAdes | `tools/` |
| [QUAST](https://github.com/ablab/quast) | Assembly statistics | `tools/` |
| [mlst](https://github.com/tseemann/mlst) | Sequence types | `tools/` |
| [abricate](https://github.com/tseemann/abricate) | Resistance genes (NCBI's database by default) and plasmid types (PlasmidFinder) | `tools/` |

The tool from bio-cwl-tools is fetched from GitHub at run time, at a fixed
version, so the first run needs internet access.

## Try it

From this directory, download the test data (about 170 MB, a few minutes), run
the workflow, and check the results:

```bash
test/get-data.py
```

```bash
fleur run --outdir results bacterial-typing.cwl --samples test/samplesheet.csv
```

```bash
test/compare.py results
```

Add `--container-engine apptainer` to the run if you don't have Docker. The run
takes about 5 minutes with 8 CPUs. The first one also downloads about 2.3 GB of
containers.

## Your own samples

List them in a CSV file. Paths are relative to that file:

```csv
id,r1,r2,genome_size,mlst_scheme
isolateA,reads/A_R1.fastq.gz,reads/A_R2.fastq.gz,5500000,klebsiella
isolateB,reads/B_R1.fastq.gz,reads/B_R2.fastq.gz,,
```

| Column | |
|---|---|
| `id` | Unique sample name |
| `r1`, `r2` | Paired-end Illumina reads |
| `genome_size` | Optional, but the [quality checks](#quality-checks) need it: the size its genome should be, in bases. A typical one of the species will do, such as 5100000 for *E. coli*, 5500000 for *K. pneumoniae* and 2800000 for *S. aureus* |
| `reference` | Optional: a finished genome (FASTA) of the same or a close strain, for QUAST to compare the assembly with |
| `mlst_scheme` | Optional: a scheme of mlst, such as `klebsiella` or `ecoli_achtman_4`. Detected if left out |

**Give the `mlst_scheme` if you know the species.** The *Klebsiella* in the test
data fits two schemes perfectly: ST11 in `klebsiella`, and ST14464 in
`ecoli_achtman_4`, whose database has *Klebsiella* alleles in it. mlst then
picks one at random, so the answer can change from run to run. When that
happens, the other one is in the column `mlst_also_fits`.

To search another of abricate's databases for resistance genes, add for example
`--resistance_database resfinder` (or `card`, `argannot`, `megares`).

## Quality checks

An isolate that isn't good enough stops at one of two checks. It is still in
`summary.tsv`, with `fail` and the reason, and `NA` for what wasn't looked into.
The other isolates go on.

| Check | Fails | Warns | Options |
|---|---|---|---|
| Reads, after trimming | less than 15x of the genome size | less than 25x | `--min_depth`, `--warn_depth` |
| Assembly, from QUAST | shorter than 80% of the genome size, or longer than 120% | more than 500 contigs | `--min_length`, `--max_length`, `--warn_contigs` |

**Without a `genome_size`** neither can be checked: `qc` is then `not checked`, and the
isolate goes on, unless there are fewer than 10 million bases left after trimming. All
its reads are used for the assembly, however many, so very deep samples take longer.

**These limits are provisional.** They come from [an experiment](development/depth/) with
six isolates, not from a study of what is good enough for any use. The length is
allowed to be 20% off because genomes of one species differ in size. An assembly that
is too long may be a mix of two organisms; one that is too short may have parts
missing.

An isolate that passes can still lack genes: in that experiment, one lost three on a
plasmid although 98% of its genome was there. So take a gene that isn't reported as
"not found" rather than "not there".

## Results

| File | Contents |
|---|---|
| `summary.tsv` | One row per isolate: quality, sequence type, assembly statistics, and numbers of genes |
| `genes.tsv` | One row per resistance gene and plasmid type found, with its identity to the database's, and how much of it is there |
| `<sample>.fasta`, `<sample>.gfa` | The assembly, and its graph, to view with [Bandage](https://rrwick.github.io/Bandage/) |
| `<sample>.quast.html`, `<sample>.fastp.html` | Reports on the assembly and the reads |

In `summary.tsv`:

- `qc` is `pass`, `warn`, `fail` or `not checked`, and `qc_notes` says why. `depth` is after trimming.
- `mlst_status` is `PERFECT` when all the alleles match exactly. See
  [mlst](https://github.com/tseemann/mlst) for the others.
- `length`, `contigs` and `n50` count contigs of 500 bp and longer.
- `genome_fraction` and `misassemblies` need a `reference`. Real differences
  between the isolate and the reference count as misassemblies too.

abricate finds genes, not mutations: resistance from changes in the bacterium's
own genes, such as most quinolone resistance (gyrA, parC), isn't reported. Nor
does having a gene always make an isolate resistant: this doesn't replace a
susceptibility test.

## Test data

`test/get-data.py` downloads the start of two public datasets, for about 30x
coverage, and the finished genomes of the same strains:

- `ecoli`: *E. coli* K-12 MG1655, [SRR38629071](https://www.ebi.ac.uk/ena/browser/view/SRR38629071).
  A laboratory strain, ST10, without acquired resistance genes or plasmids: a
  check for false positives. Genome: GCF_000005845.2.
- `klebsiella`: *K. pneumoniae* ATCC BAA-2146,
  [SRR11308094](https://www.ebi.ac.uk/ena/browser/view/SRR11308094). ST11,
  resistant to nearly everything, with NDM-1 and four plasmids. Genome:
  GCF_000364385.3, described by
  [Hudson et al. (2014)](https://doi.org/10.1371/journal.pone.0099209).

`test/published-types.tsv` and `test/published-genes.tsv` are the published
answers. The genes and plasmid types are from tables 1 and 2 of that paper, under
the names that abricate gives them at the same places in the finished genome,
with the paper's own beside them. The mutations in table 2, and the efflux pumps
other than OqxAB and TetA, aren't in the file: abricate's database doesn't cover
them.

## Checking the results

`test/compare.py` runs
[adviso-compare](https://github.com/advISO-project/advISO_compare_tool), which
compares two tables by rules in a YAML file and writes an HTML report. It uses
the `adviso-compare` on your `PATH`, or else runs version 1.0.0 with
[uv](https://docs.astral.sh/uv/).

**With an earlier run** (`expected-*.tsv`). The same types and genes must be
found, with assembly statistics within 5%. This is the comparison that passes or
fails.

**With the published answers** (`published-*.tsv`). For information. Both
sequence types are right, and so are 26 of the 30 published genes and plasmid
types of the *Klebsiella*. These differences are normal:

| Difference | Why |
|---|---|
| Only one `aac(6')-Ib` gene (`-AKT`) of three | The genome has three nearly identical ones. Short reads can't tell such copies apart, so they are assembled as one |
| `blaSHV-155` rather than `blaSHV-158` and `blaSHV-187` | The genome has two copies of the paper's SHV-11. They too are assembled as one, and not whole, so another name fits best |
| `ble-MBL` and `mrx(A)` unexpected | They are there, next to `blaNDM-1` and `mph(A)`. The paper leaves out the first, for bleomycin, on purpose, and doesn't list the second |
| `IncFII(pAR0022)_1` unexpected | A second, weaker match at the same place as `IncFII_1_pKP91` |
| `blaEC-19` in the *E. coli* | The AmpC beta-lactamase that every *E. coli* has. It is in NCBI's database, but isn't acquired resistance |

So a gene that isn't reported may still be there, in particular one of several
similar copies, and its exact name may be off. It matters here: one of the three
`aac(6')-Ib` genes is the paper's AAC(6')-Ib-cr, which also gives some resistance
to quinolones. Long reads tell the copies apart: see
[nanopore-assembly](../nanopore-assembly/), with the same strain.

## Development

[development](development/) has 24 isolates with known answers, to find out what goes
wrong, and whether a change of the workflow makes it better or worse.

## Other CWL runners

`test/job.yml` has the test data as a job file:

```bash
cwltool --outdir results bacterial-typing.cwl test/job.yml
```
