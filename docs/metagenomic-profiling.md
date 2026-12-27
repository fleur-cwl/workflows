# Metagenomic profiling

Which organisms are in a metagenomic sample, and how much of each? Short reads are
trimmed, then compared with a set of genomes you choose or a ready-made database.

--8<-- "disclaimer.md"

<div class="flow"><svg viewBox="0 0 760 150" role="img" aria-label="Reads are trimmed with fastp and profiled with sylph against sketched genomes, then summarized in tables"><defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><path class="line" d="M105 35H153" marker-end="url(#arrow)"/><path class="line" d="M275 35H385V90" marker-end="url(#arrow)"/><path class="line" d="M105 115H153" marker-end="url(#arrow)"/><path class="line" d="M275 115H323" marker-end="url(#arrow)"/><path class="line" d="M445 115H493" marker-end="url(#arrow)"/><path class="line" d="M605 115H653" marker-end="url(#arrow)"/><g class="data"><rect x="5" y="12" width="100" height="46" rx="6"/><text x="55.0" y="39">Genomes</text></g><g class="step"><rect x="155" y="12" width="120" height="46" rx="6"/><text x="215.0" y="32">Sketch</text><text class="tool" x="215.0" y="48">sylph</text></g><g class="data"><rect x="5" y="92" width="100" height="46" rx="6"/><text x="55.0" y="119">Reads</text></g><g class="step"><rect x="155" y="92" width="120" height="46" rx="6"/><text x="215.0" y="112">Trim</text><text class="tool" x="215.0" y="128">fastp</text></g><g class="step"><rect x="325" y="92" width="120" height="46" rx="6"/><text x="385.0" y="112">Profile</text><text class="tool" x="385.0" y="128">sylph</text></g><g class="step"><rect x="495" y="92" width="110" height="46" rx="6"/><text x="550.0" y="119">Summarize</text></g><g class="data"><rect x="655" y="92" width="100" height="46" rx="6"/><text x="705.0" y="119">Tables</text></g></svg></div>

## Tools

| Step | Tool | Version |
|---|---|---|
| Trimming and read quality | [fastp](https://github.com/OpenGene/fastp) | 1.3.6 |
| Profiling | [sylph](https://github.com/bluenote-1577/sylph) | 1.0.0 |

## Inputs

- **Samples:** paired-end or single-end short reads, listed in a CSV file with
  columns `id`, `r1` and `r2`.
- **What to look for:** genomes as FASTA files (`--genomes`), or a sylph database
  (`--database`).

## Outputs

| File | Contents |
|---|---|
| `abundance.tsv` | Sequence abundance (%), one row per genome and one column per sample |
| `profiles.tsv` | One row per sample and genome found: abundances, identity and coverage |
| `reads.tsv` | Reads before and after trimming |
| `<sample>.sylph.tsv` | sylph's own output |
| `<sample>.fastp.html` | fastp's quality report |

## Run it

--8<-- "requirements.md"

```bash
git clone https://github.com/fleur-cwl/workflows.git && cd workflows/metagenomic-profiling
```

Download the test data (about 110 MB):

```bash
test/get-data.py
```

Run the workflow. It takes under a minute, once the containers are downloaded:

```bash
fleur run --outdir results metagenomic-profiling.cwl --samples test/samplesheet.csv --genomes test/data/genomes/*.fasta.gz
```

Check the results:

```bash
test/compare.py results
```

## Test data and results

Two mock communities with known contents, the ZymoBIOMICS standards D6305
(even) and D6310 (log), from
[Nicholls et al. (2019)](https://doi.org/10.1093/gigascience/giz043): 250,000 read
pairs of each. The genomes searched are those of the ten organisms in them, and
six of related species that aren't.

- **Even community:** all ten organisms are found, within 40% of their published
  abundances.
- **Log community:** four of ten are found. The other six are 0.089% of the DNA or
  less, too little for this few reads.
- None of the six related species is reported.

## Good to know

- Only what is in the genomes or database can be found. The abundances add up to
  100% even if most of the sample is something else.
- An organism that isn't reported may still be there, at a low level.

The [README](https://github.com/fleur-cwl/workflows/tree/main/metagenomic-profiling#readme)
has the details: your own samples, large databases, and how the results compare
with the published ones.
