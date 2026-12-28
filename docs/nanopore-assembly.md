# Nanopore bacterial assembly

Assembles the Nanopore reads of bacterial isolates, usually into complete
chromosomes and plasmids, and finds their sequence types (MLST), and which
resistance genes and plasmid types are on which contig.

--8<-- "disclaimer.md"

<div class="flow"><svg viewBox="0 0 860 250" role="img" aria-label="Nanopore reads are trimmed with fastplong, and Illumina reads, if there are any, with fastp. If enough Nanopore reads are left, dragonflye assembles them and polishes the assembly with the Illumina reads, and QUAST measures it. If its length is right, mlst and abricate type it. The results go into tables. Isolates that fail a check go straight to the tables, as failed"><defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><path class="line" d="M115 95H133" marker-end="url(#arrow)"/><path class="line" d="M115 31H133" marker-end="url(#arrow)"/><path class="line" d="M213 95H231" marker-end="url(#arrow)"/><path class="line" d="M213 31H380V70" marker-end="url(#arrow)"/><path class="line" d="M313 95H331" marker-end="url(#arrow)"/><path class="line" d="M431 95H449" marker-end="url(#arrow)"/><path class="line" d="M521 95H539" marker-end="url(#arrow)"/><path class="line" d="M631 95H642V41H661" marker-end="url(#arrow)"/><path class="line" d="M631 95H642V149H661" marker-end="url(#arrow)"/><path class="line" d="M783 41H804V219H771" marker-end="url(#arrow)"/><path class="line" d="M783 149H794V203H771" marker-end="url(#arrow)"/><path class="line" d="M273 118V211H673" marker-end="url(#arrow)"/><path class="line" d="M585 118V203H673" marker-end="url(#arrow)"/><g class="data"><rect x="5" y="72" width="110" height="46" rx="6"/><text x="60.0" y="99">Nanopore reads</text></g><g class="data"><rect x="5" y="8" width="110" height="46" rx="6"/><text x="60.0" y="28">Illumina reads</text><text class="tool" x="60.0" y="44">optional</text></g><g class="step"><rect x="135" y="72" width="78" height="46" rx="6"/><text x="174.0" y="92">Trim</text><text class="tool" x="174.0" y="108">fastplong</text></g><g class="step"><rect x="135" y="8" width="78" height="46" rx="6"/><text x="174.0" y="28">Trim</text><text class="tool" x="174.0" y="44">fastp</text></g><g class="step"><rect x="233" y="72" width="80" height="46" rx="6"/><text x="273.0" y="92">Enough</text><text class="tool" x="273.0" y="108">20x or more</text></g><g class="step"><rect x="333" y="72" width="98" height="46" rx="6"/><text x="382.0" y="92">Assemble</text><text class="tool" x="382.0" y="108">dragonflye</text></g><g class="step"><rect x="451" y="72" width="70" height="46" rx="6"/><text x="486.0" y="92">Measure</text><text class="tool" x="486.0" y="108">QUAST</text></g><g class="step"><rect x="541" y="72" width="90" height="46" rx="6"/><text x="586.0" y="92">Right length</text><text class="tool" x="586.0" y="108">80 to 120%</text></g><g class="step"><rect x="663" y="18" width="120" height="46" rx="6"/><text x="723.0" y="38">Sequence type</text><text class="tool" x="723.0" y="54">mlst</text></g><g class="step"><rect x="663" y="126" width="120" height="46" rx="6"/><text x="723.0" y="146">Genes, plasmids</text><text class="tool" x="723.0" y="162">abricate</text></g><g class="data"><rect x="675" y="188" width="96" height="46" rx="6"/><text x="723.0" y="215">Tables</text></g><text class="tool" x="430" y="228" text-anchor="middle">isolates that fail</text></svg></div>

Illumina reads of the same isolate are optional. They correct the errors that
remain in an assembly of Nanopore reads alone.

## Tools

| Step | Tool | Version |
|---|---|---|
| Trimming and filtering of the Nanopore reads | [fastplong](https://github.com/OpenGene/fastplong) | 0.7.0 |
| Trimming and filtering of the Illumina reads | [fastp](https://github.com/OpenGene/fastp) | 0.20.0 |
| Assembly and polishing | [dragonflye](https://github.com/rpetit3/dragonflye), with Flye, Racon, Medaka and Polypolish | 1.2.1 |
| Assembly quality | [QUAST](https://github.com/ablab/quast) | 5.2.0 |
| Sequence type | [mlst](https://github.com/tseemann/mlst) | 2.35.0 |
| Resistance genes and plasmid types | [abricate](https://github.com/tseemann/abricate), with the NCBI and PlasmidFinder databases | 1.4.0 |

## Inputs

**Samples:** Nanopore reads, listed in a CSV file with columns `id` and `reads`.
More columns are optional: `r1` and `r2`, paired-end Illumina reads; `genome_size`, the
size in bases that is typical of the species, which the quality checks need; `mlst_scheme`; and `reference`, a finished genome to compare the assembly with.

## Quality checks

An isolate with less than 20x of Nanopore reads after trimming isn't assembled, and an
assembly shorter than 80% or longer than 120% of the genome size isn't typed. Such isolates
are in the tables as failed, with the reason; the others go on. Isolates without a
`genome_size` aren't checked, and the tables say so. The limits are provisional, and can be
changed.

## Outputs

| File | Contents |
|---|---|
| `summary.tsv` | One row per isolate: quality, sequence type, assembly statistics, and numbers of genes |
| `contigs.tsv` | One row per contig: length, depth, whether it is circular, and the plasmid types and resistance genes on it |
| `genes.tsv` | One row per resistance gene or plasmid type and contig |
| `<sample>.fasta`, `<sample>.gfa` | The assembly and its graph |
| `<sample>.fastplong.html`, `<sample>.fastp.html`, `<sample>.quast.html` | Reports on the reads and the assembly |

## Run it

--8<-- "requirements.md"
This workflow also needs 16 GB of memory.

```bash
git clone https://github.com/fleur-cwl/workflows.git && cd workflows/nanopore-assembly
```

Download the test data (about 430 MB):

```bash
test/get-data.py
```

Run the workflow. It takes about 15 to 20 minutes with 8 CPUs, and the first run also
downloads about 3 GB of containers:

```bash
fleur run --outdir results nanopore-assembly.cwl --samples test/samplesheet.csv
```

Check the results:

```bash
test/compare.py results
```

## Test data and results

*Klebsiella pneumoniae* ATCC BAA-2146, the highly resistant strain that is in
[Bacterial typing](bacterial-typing.md) too, with four plasmids
([Hudson et al., 2014](https://doi.org/10.1371/journal.pone.0099209)): about 60x of
MinION reads, and 30x of Illumina reads. Assembled three ways:

| | Illumina only | Nanopore only | Both |
|---|---|---|---|
| Contigs | 96 | 4 | 4 |
| Finished genome covered | 98.3% | 99.93% | 99.93% |
| Differences from it, per 100,000 bases | 1 | 387 | 10 |
| Sequence type | ST11, as published | None: too many errors | ST11, as published |
| Published genes and plasmid types | 26 of 30 | 29 of 30 | 29 of 30 |

With both, the chromosome and the three large plasmids are complete, and every
gene found is on the right one. The fourth plasmid, of only 2,000 bases, is missing.

## Good to know

- How good an assembly of Nanopore reads alone is depends on the reads. These are
  of low quality by today's standards. For recent ones, add `--high_quality`, and
  `--medaka_model` with the model for your flow cell and basecaller.
- Plasmids shorter than most of the reads may be missed, as here.
- Resistance caused by mutations, such as most quinolone resistance, isn't
  reported.

The [README](https://github.com/fleur-cwl/workflows/tree/main/nanopore-assembly#readme)
has the details: your own samples, the options, and how the results compare with
the published ones.
