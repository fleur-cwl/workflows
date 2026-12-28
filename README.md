# Workflows

Example bioinformatics workflows in [CWL](https://www.commonwl.org/), made to
run with [Fleur](https://github.com/fleur-cwl/fleur). Each has its own
documentation, a small test dataset from public data, and a check of the
results against known answers.

> **For demonstration only.** These workflows are under development and have not
> been validated. Don't use them for clinical, diagnostic or public health
> decisions.

| Workflow | What it does | Test data |
|---|---|---|
| [metagenomic-profiling](metagenomic-profiling/) | Which organisms are in a metagenomic sample, and how much of each (fastp, sylph) | Two ZymoBIOMICS mock communities, 250,000 read pairs each |
| [bacterial-typing](bacterial-typing/) | Assembly, sequence type, resistance genes and plasmid types of bacterial isolates (fastp, shovill, QUAST, mlst, abricate) | *E. coli* K-12 and an NDM-1 *Klebsiella pneumoniae*, at 30x |
| [nanopore-assembly](nanopore-assembly/) | Assembly of bacterial isolates from Nanopore reads, with or without Illumina reads; sequence type, and which resistance genes and plasmid types are on which contig (fastplong, fastp, dragonflye, QUAST, mlst, abricate) | The same *Klebsiella*: 60x of MinION reads and 30x of Illumina reads |
| [tiling-amplicons](tiling-amplicons/) | Consensus genomes of viruses from tiling amplicons, such as ARTIC's (fastp, BWA-MEM2, align_trim, freebayes, bcftools) | Three SARS-CoV-2 samples, 28 MB |

[bacterial-typing/development](bacterial-typing/development/) shows how we find out what
goes wrong in a workflow, and whether a change makes it better.

## Requirements

- [Fleur](https://fleur-cwl.github.io/fleur/install/)
- Docker or Apptainer: the tools run in containers from
  [BioContainers](https://biocontainers.pro/), downloaded when first used
- Python 3.8 or later, for the scripts that download the test data and check
  the results

The workflows are standard CWL v1.2, so other CWL runners can run them too.

## Licence

[MIT](LICENSE). The tools that the workflows run, and the test data that the
scripts download, have licences of their own.
