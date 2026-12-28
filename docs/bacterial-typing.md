# Bacterial typing

Assembles short reads of bacterial isolates, checks the assemblies, and finds their
sequence types (MLST), resistance genes and plasmid types.

--8<-- "disclaimer.md"

<div class="flow"><svg viewBox="0 0 760 250" role="img" aria-label="Reads are trimmed with fastp. If enough are left, they are assembled with shovill and QUAST measures the assembly. If its length is right, mlst and abricate type it. The results go into tables. Isolates that fail a check go straight to the tables, as failed"><defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><path class="line" d="M75 95H93" marker-end="url(#arrow)"/><path class="line" d="M165 95H183" marker-end="url(#arrow)"/><path class="line" d="M275 95H293" marker-end="url(#arrow)"/><path class="line" d="M375 95H393" marker-end="url(#arrow)"/><path class="line" d="M465 95H483" marker-end="url(#arrow)"/><path class="line" d="M575 95H585V41H603" marker-end="url(#arrow)"/><path class="line" d="M575 95H585V149H603" marker-end="url(#arrow)"/><path class="line" d="M725 41H742V219H713" marker-end="url(#arrow)"/><path class="line" d="M725 149H734V203H713" marker-end="url(#arrow)"/><path class="line" d="M229 118V211H613" marker-end="url(#arrow)"/><path class="line" d="M529 118V203H613" marker-end="url(#arrow)"/><g class="data"><rect x="5" y="72" width="70" height="46" rx="6"/><text x="40.0" y="99">Reads</text></g><g class="step"><rect x="95" y="72" width="70" height="46" rx="6"/><text x="130.0" y="92">Trim</text><text class="tool" x="130.0" y="108">fastp</text></g><g class="step"><rect x="185" y="72" width="90" height="46" rx="6"/><text x="230.0" y="92">Enough</text><text class="tool" x="230.0" y="108">15x or more</text></g><g class="step"><rect x="295" y="72" width="80" height="46" rx="6"/><text x="335.0" y="92">Assemble</text><text class="tool" x="335.0" y="108">shovill</text></g><g class="step"><rect x="395" y="72" width="70" height="46" rx="6"/><text x="430.0" y="92">Measure</text><text class="tool" x="430.0" y="108">QUAST</text></g><g class="step"><rect x="485" y="72" width="90" height="46" rx="6"/><text x="530.0" y="92">Right length</text><text class="tool" x="530.0" y="108">80 to 120%</text></g><g class="step"><rect x="605" y="18" width="120" height="46" rx="6"/><text x="665.0" y="38">Sequence type</text><text class="tool" x="665.0" y="54">mlst</text></g><g class="step"><rect x="605" y="126" width="120" height="46" rx="6"/><text x="665.0" y="146">Genes, plasmids</text><text class="tool" x="665.0" y="162">abricate</text></g><g class="data"><rect x="615" y="188" width="96" height="46" rx="6"/><text x="663.0" y="215">Tables</text></g><text class="tool" x="380" y="228" text-anchor="middle">isolates that fail</text></svg></div>

## Tools

| Step | Tool | Version |
|---|---|---|
| Trimming and read quality | [fastp](https://github.com/OpenGene/fastp) | 0.20.0 |
| Assembly | [shovill](https://github.com/tseemann/shovill), with SPAdes | 1.4.2 |
| Assembly quality | [QUAST](https://github.com/ablab/quast) | 5.2.0 |
| Sequence type | [mlst](https://github.com/tseemann/mlst) | 2.35.0 |
| Resistance genes and plasmid types | [abricate](https://github.com/tseemann/abricate), with the NCBI and PlasmidFinder databases | 1.4.0 |

## Inputs

**Samples:** paired-end short reads, listed in a CSV file with columns `id`, `r1`
and `r2`. More columns are optional: `genome_size`, the size in bases that is typical of
the species, which the quality checks need; `mlst_scheme`; and `reference`, a finished
genome to compare the assembly with.

## Quality checks

An isolate with less than 15x depth after trimming isn't assembled, and an assembly
shorter than 80% or longer than 120% of the genome size isn't typed. Such isolates are
in the tables as failed, with the reason; the others go on. Isolates without a
`genome_size` aren't checked, and the tables say so. The limits are provisional,
and can be changed.

## Outputs

| File | Contents |
|---|---|
| `summary.tsv` | One row per isolate: quality, sequence type, assembly statistics, and numbers of genes |
| `genes.tsv` | One row per resistance gene and plasmid type found |
| `<sample>.fasta`, `<sample>.gfa` | The assembly and its graph |
| `<sample>.quast.html`, `<sample>.fastp.html` | Reports on the assembly and the reads |

## Run it

--8<-- "requirements.md"

```bash
git clone https://github.com/fleur-cwl/workflows.git && cd workflows/bacterial-typing
```

Download the test data (about 170 MB):

```bash
test/get-data.py
```

Run the workflow. It takes about 5 minutes with 8 CPUs, and the first run also
downloads about 2.3 GB of containers:

```bash
fleur run --outdir results bacterial-typing.cwl --samples test/samplesheet.csv
```

Check the results:

```bash
test/compare.py results
```

## Test data and results

Two strains with finished genomes, at about 30x coverage: *E. coli* K-12, and
*Klebsiella pneumoniae* ATCC BAA-2146, a highly resistant strain with NDM-1
([Hudson et al., 2014](https://doi.org/10.1371/journal.pone.0099209)).

| | *E. coli* K-12 | *K. pneumoniae* BAA-2146 |
|---|---|---|
| Sequence type | ST10, as published | ST11, as published |
| Finished genome covered | 98.5% | 98.3% |
| Resistance genes and plasmid types | Only AmpC, which every *E. coli* has | 26 of the 30 published, including NDM-1 |

The four that are missed are nearly identical copies of genes, which short reads
can't tell apart.

## Good to know

- Give the `mlst_scheme` if you know the species. When two schemes fit equally
  well, mlst picks one at random; the column `mlst_also_fits` shows the other.
- Resistance caused by mutations, such as most quinolone resistance, isn't
  reported.
- A gene that isn't reported may still be there, in particular one of several
  similar copies.

The [README](https://github.com/fleur-cwl/workflows/tree/main/bacterial-typing#readme)
has the details: your own samples, other resistance databases, and how the results
compare with the published ones.
