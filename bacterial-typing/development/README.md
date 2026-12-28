# Developing the typing workflow

Isolates with known answers, to find out what goes wrong in [bacterial-typing](../),
and whether a change makes it better or worse.

> **This is development, not validation.** The workflow is changed because of
> what these isolates show, so it will look better on them than on others. The data
> are public and little checked, and the known answers have errors too.

```
data/batch-N.csv ── fleur run ── fleur export ── runs.db ──┐
                                                           ├── report.py ── report
        finished genomes ── answers/ (made once) ──────────┘
```

A round goes like this:

1. Run the isolates and look at what differs from the known answers.
2. Find out why, for each isolate, and write it in `notes.tsv`.
3. Change one thing, commit it, and run the same isolates again.
4. Compare the versions: what got better, and did anything get worse?

## Try it

This needs the version of Fleur on its
[`sql-export` branch](https://github.com/fleur-cwl/fleur/blob/sql-export/docs/export.md),
as `fleur export` is experimental. From this directory, for batch 1 of 4 (about 550 MB;
the run takes about 6 minutes with 16 CPUs):

```bash
./get-data.py 1
```

```bash
fleur run --outdir results/batch-1 ../bacterial-typing.cwl --samples data/batch-1.csv
```

```bash
fleur export --db runs.db
```

```bash
./report.py runs.db
```

To delete the intermediate files, about 250 MB per isolate, once the runs are exported:

```bash
fleur clean --keep 0
```

After a change of the workflow, `report.py` compares its results with those of the
version before. Fleur records a hash of the workflow's files with each run, so
versions are kept apart even without git commits.

## The isolates

All are from [FDA-ARGOS](https://www.ncbi.nlm.nih.gov/bioproject/231221), which has both
Illumina reads and finished genomes. `choose-isolates.py` took them in an order that has
nothing to do with what they are like (the hash of their accession). Reads are cut to 30x.

| File | Isolates | |
|---|---|---|
| `isolates.tsv` | 24 | To develop with, as often as needed: 8 each of *E. coli*, *Klebsiella pneumoniae* and *Staphylococcus aureus* |
| `held-out.tsv` | 24 | **Not to be run, or looked at, until the workflow is finished.** 8 more of each |

The held-out ones are to show, once, how the finished workflow does on isolates that
didn't shape it. Once a change is made because of them, they are used up. FDA-ARGOS has 93
more that fit.

## The known answers

They come from the finished genomes, by other means than the workflow's:

| | The workflow | The known answers |
|---|---|---|
| From | Short reads, assembled | The finished genome |
| Sequence type | mlst | `make-answers.py`: exact matches with the alleles of [PubMLST](https://pubmlst.org/) and [Institut Pasteur](https://bigsdb.pasteur.fr/) |
| Resistance genes | abricate: nucleotide BLAST | [AMRFinderPlus](https://github.com/ncbi/amr): protein BLAST and curated cut-offs |

They aren't fully independent:

- Both use NCBI's resistance genes and the same MLST schemes, though of other
  versions. A gene missing from those is missed by both.
- The finished genomes were made from PacBio reads and these same Illumina reads.
- They are what is in the genome, not what the isolate resists in the laboratory.

`answers/` has them ready. To make them again:

```bash
./get-data.py all
```

```bash
fleur run --outdir results/answers answers/find-genes.cwl --genomes 'data/genomes/*.fasta.gz'
```

```bash
answers/make-answers.py results/answers
```

## How they are compared

`report.py` works everything out again from the database each time.

- **The first result counts**, for each version. If a later one differs, the report says so.
- **Not assessed isn't wrong.** Isolates that the workflow fails for their quality are
  listed apart. A change that fails more of them can make the rest look better, so
  look at both numbers.
- **Intervals are over isolates, not genes.** Genes in one isolate often sit on the
  same plasmid and are found or missed together.
- **Names of genes** match if one is a broader name for the other, or if they are
  alleles of the same gene, by NCBI's own hierarchy. So `blaSHV-155` for `blaSHV-11`
  is right, but `aac(6')-Ib` for `aac(6')-Ib-cr` isn't.
- **Not counted either way:** genes that are incomplete in the finished genome, and
  those outside NCBI's core set, such as the `blaEC` that every *E. coli* has.

## Rounds so far

| Version | Right | With differences | Not assessed |
|---|---|---|---|
| 1. As it was | 14 | 10 | 0 |
| 2. Genome size and quality checks | 15 | 8 | 1 |

**Round 1** gave three kinds of reasons for the differences:

| Reason | Isolates | |
|---|---|---|
| The gene is found, under another name | 1281, 1309, 444, 6 | abricate gives the same names on the finished genomes, so the assembly isn't the cause. `aac(6')-Ib-cr5` becomes `aac(6')-Ib-D181Y`, which matters: the `cr` variant also acts on quinolones |
| The assembly lacks it | 1327, 775, 444 | In 1327 and 775 many reads are poor: after trimming, 7x and 17x are left of 30x. shovill then took the genome for much smaller than it is, and left out some of the rest as surplus |
| The finished genome probably lacks it | 2, 24, 47, 629 | The unexpected genes are on contigs that the reads support, but the finished genome lacks: probably plasmids |

1327 was the worst: its assembly was 3% of the genome, yet the run succeeded, and its
results looked like those of an isolate with few resistance genes.

[An experiment](depth/) then showed how the results fall apart with less depth, and that
shovill's guess of the genome size does much of the harm.

**Round 2** gave each isolate an expected genome size, and checks of the reads and the
assembly. 775 is now right, 1327 is reported as not assessed, and the other 22 compare as before.

**Next**, perhaps:

- a tool that tells `aac(6')-Ib-cr` from its relatives
- why 444 lacks `blaCTX-M` and `sul1`
- better answers for the four isolates whose finished genomes seem incomplete
- limits for the checks that come from more isolates, and poorer reads

## What a validation would need

A validation starts when the workflow is finished and frozen, with a plan that says in
advance what it is for, how good is good enough, and how that is measured. It would use data
that no change was based on, with well-established answers, and cover the whole assay, from the
sample to the result.
