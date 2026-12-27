# Bacterial typing

Assembles short reads of bacterial isolates, checks the assemblies, and finds their
sequence types (MLST), resistance genes and plasmid types.

--8<-- "disclaimer.md"

<div class="flow"><svg viewBox="0 0 760 190" role="img" aria-label="Reads are trimmed with fastp and assembled with shovill. The assembly goes to mlst, abricate and QUAST, whose results are summarized in tables"><defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><path class="line" d="M85 95H113" marker-end="url(#arrow)"/><path class="line" d="M215 95H243" marker-end="url(#arrow)"/><path class="line" d="M345 95H383" marker-end="url(#arrow)"/><path class="line" d="M345 95H365V31H383" marker-end="url(#arrow)"/><path class="line" d="M345 95H365V159H383" marker-end="url(#arrow)"/><path class="line" d="M515 95H553" marker-end="url(#arrow)"/><path class="line" d="M515 31H535V95H553" marker-end="url(#arrow)"/><path class="line" d="M515 159H535V95H553" marker-end="url(#arrow)"/><path class="line" d="M655 95H683" marker-end="url(#arrow)"/><g class="data"><rect x="5" y="72" width="80" height="46" rx="6"/><text x="45.0" y="99">Reads</text></g><g class="step"><rect x="115" y="72" width="100" height="46" rx="6"/><text x="165.0" y="92">Trim</text><text class="tool" x="165.0" y="108">fastp</text></g><g class="step"><rect x="245" y="72" width="100" height="46" rx="6"/><text x="295.0" y="92">Assemble</text><text class="tool" x="295.0" y="108">shovill</text></g><g class="step"><rect x="385" y="8" width="130" height="46" rx="6"/><text x="450.0" y="28">Sequence type</text><text class="tool" x="450.0" y="44">mlst</text></g><g class="step"><rect x="385" y="72" width="130" height="46" rx="6"/><text x="450.0" y="92">Genes, plasmids</text><text class="tool" x="450.0" y="108">abricate</text></g><g class="step"><rect x="385" y="136" width="130" height="46" rx="6"/><text x="450.0" y="156">Quality</text><text class="tool" x="450.0" y="172">QUAST</text></g><g class="step"><rect x="555" y="72" width="100" height="46" rx="6"/><text x="605.0" y="99">Summarize</text></g><g class="data"><rect x="685" y="72" width="70" height="46" rx="6"/><text x="720.0" y="99">Tables</text></g></svg></div>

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
and `r2`. Two more columns are optional: `mlst_scheme`, and `reference`, a finished
genome to compare the assembly with.

## Outputs

| File | Contents |
|---|---|
| `summary.tsv` | One row per isolate: sequence type, assembly statistics, and numbers of genes |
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
