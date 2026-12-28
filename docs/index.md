# Fleur workflows

Example bioinformatics workflows in the
[Common Workflow Language](https://www.commonwl.org/) (CWL), made to run with
[Fleur](https://fleur-cwl.github.io/fleur/). Each comes with a small test dataset
from public data, and a check of the results against known answers.

--8<-- "disclaimer.md"

## The workflows

| Workflow | What it does | Tools | Main outputs |
|---|---|---|---|
| [Metagenomic profiling](metagenomic-profiling.md) | Which organisms are in a sample, and how much of each | fastp, sylph | Abundance tables |
| [Bacterial typing](bacterial-typing.md) | Assembles bacterial isolates, and finds their sequence types, resistance genes and plasmid types | fastp, shovill, QUAST, mlst, abricate | Assemblies, and tables of types and genes |
| [Nanopore bacterial assembly](nanopore-assembly.md) | Assembles bacterial isolates into complete chromosomes and plasmids, and finds what is on each | fastplong, fastp, dragonflye, QUAST, mlst, abricate | Assemblies, and tables of contigs, types and genes |
| [Tiling amplicons](tiling-amplicons.md) | Makes consensus genomes of viruses from overlapping PCR products, such as ARTIC's | fastp, BWA-MEM2, align_trim, freebayes, bcftools | Genomes, and tables of variants |

Nanopore bacterial assembly takes long (Nanopore) reads, and optionally short ones too.
The others take short (Illumina) reads.

## Running them

--8<-- "requirements.md"

```bash
git clone https://github.com/fleur-cwl/workflows.git
```

Every workflow has its own directory, and runs the same way: download its test
data, run it, and check the results. For example:

```bash
cd workflows/metagenomic-profiling
```

```bash
test/get-data.py
```

```bash
fleur run --outdir results metagenomic-profiling.cwl --samples test/samplesheet.csv --genomes test/data/genomes/*.fasta.gz
```

```bash
test/compare.py results
```

The tools run in containers from [BioContainers](https://biocontainers.pro/),
which are downloaded when first used. Without Docker, add
`--container-engine apptainer` to the `fleur run` command.

The workflows are standard CWL v1.2. Each also has a job file, `test/job.yml`, to
run its test data with another CWL runner, such as cwltool.
