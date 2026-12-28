# Building up validation evidence

A demonstration of how evidence that a workflow gets the right answers can be
built up, a batch of samples at a time. It runs [bacterial-typing](../) on
isolates whose answers are known, keeps the results in a database, and works out
after each batch how often they were right, and how sure that is.

> **This isn't a validation of the workflow.** The number of isolates and the
> goals were chosen to show the method, not to support any use.

```
data/batch-N.csv ── fleur run ── fleur export ── evidence.db ──┐
                                                               ├── report.py ── report
          finished genomes ── answers/ (made once) ────────────┘
```

## Try it

This needs the version of Fleur on its
[`sql-export` branch](https://github.com/fleur-cwl/fleur/blob/sql-export/docs/export.md),
as `fleur export` is experimental. From this directory, for batch 1 (about 550 MB; the run takes about 6 minutes with 16 CPUs):

```bash
./get-data.py 1
```

```bash
fleur run --outdir results/batch-1 ../bacterial-typing.cwl --samples data/batch-1.csv
```

```bash
fleur export --db evidence.db
```

```bash
./report.py evidence.db
```

Then do the same for batches 2, 3 and 4. Each report has all the evidence so far.

## The plan

These were set, and committed, before the workflow had run on any of the isolates.

**Isolates** (`isolates.tsv`). 24 of [FDA-ARGOS](https://www.ncbi.nlm.nih.gov/bioproject/231221),
which has both Illumina reads and finished genomes: 8 each of *E. coli*, *Klebsiella
pneumoniae* and *Staphylococcus aureus*. `choose-isolates.py` took them in an order
that has nothing to do with what they are like (the hash of their accession), so
that nobody could pick easy ones. The reads are cut to 30x coverage.

**Measures and goals** (`plan.json`). For each isolate: is the sequence type
right, was no resistance gene missed, and was none unexpected? The goal for each is that
the lower end of the 95% interval is at least 75%. With 24 isolates that allows one
to be wrong.

**When to judge.** Once, at 24 isolates. The interval can be watched as it
narrows, but stopping as soon as it looks good would make the workflow look better
than it is.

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

## The rules

`report.py` works everything out again from the database each time.

- **One version at a time.** Fleur records a hash of the workflow's files with each
  run. When they change, the count starts again; the old evidence stays in the
  database (`--version` reports on it).
- **The first result counts.** Running an isolate again can't replace a bad
  result. If the later result differs, the report says so.
- **Isolates without a result are listed**, so a failed run isn't quietly left out.
- **Intervals are over isolates, not genes.** Genes in one isolate often sit on the
  same plasmid and are found or missed together, so counting them one by one would
  make the evidence look stronger than it is.
- **Names of genes** match if one is a broader name for the other, or if they are
  alleles of the same gene, by NCBI's own hierarchy. So `blaSHV-155` for `blaSHV-11`
  is right, but `aac(6')-Ib` for `aac(6')-Ib-cr` isn't.
- **Not counted either way:** genes that are incomplete in the finished genome, and
  those outside NCBI's core set, such as the `blaEC` that every *E. coli* has.

## What came out

| After 24 isolates | Right | 95% interval | Goal: at least 75% |
|---|---|---|---|
| Sequence type | 23 | 79% to 100% | met |
| No resistance gene missed | 18 | 53% to 90% | not met |
| No unexpected resistance gene | 16 | 45% to 84% | not met |

The report is on the [website](https://fleur-cwl.github.io/workflows/validation/).
It says which isolates differ, not why. Looking into the ten that do gave three
kinds of reasons:

| Reason | Isolates | |
|---|---|---|
| **The gene is found, under another name** | 1281, 1309, 444, 6 | abricate gives the same names on the finished genomes, so the assembly isn't the cause. It calls `aac(6')-Ib-cr5` `aac(6')-Ib-D181Y`. That matters: the `cr` variant also acts on quinolones. In 6, it calls `aac(6')-Ie::aph(2'')-Ia` `aph(2'')-Ii`, at 83% identity. Each counts as one missed and one unexpected |
| **The assembly lacks it** | 1327, 775, 444 | In 1327 and 775, many reads are poor: after trimming, 7x and 17x are left of 30x. shovill then takes the genome for much smaller than it is (0.1 and 0.5 Mb), and leaves out some of the rest as surplus. Given the right size, it finds both missing genes of 775, and some of those of 1327. Why 444 lacks `blaCTX-M` and `sul1` wasn't looked into |
| **The finished genome probably lacks it** | 2, 24, 47, 629 | The unexpected genes are on contigs that are mostly or wholly absent from the finished genome, though the reads have them. They look like plasmids that the finished genome is missing. So here the known answer is probably wrong, not the workflow |

These reasons don't change the count. The rules were set beforehand, and
excusing differences afterwards, one by one, is how a validation comes to say what
one hopes. What they are good for is the next round: a better workflow, better
answers, or a limit on which samples it is for, each followed by new evidence. That
would best come from other isolates, as these have now shaped the changes.

**1327 is the one to remember.** Its assembly was 3% of the genome, yet the run
succeeded, and its results looked like those of an isolate with few resistance genes.
Only the assembly's length in `summary.tsv` gave it away.

## After the first change

These results led to a change of the workflow: each isolate has an expected genome
size, which shovill gets, and isolates with too few reads or an assembly of the wrong
length are listed as failed. The same 24 isolates were run again, with a size typical of
their species:

```bash
./changes.py evidence.db 000469d447 2fd1fea9ad
```

| | Right | With differences | Not assessed |
|---|---|---|---|
| Before | 14 | 10 | 0 |
| After | 15 | 8 | 1 |

775 is now right: its two missing genes are found. 1327, with 7x left after trimming, is
no longer reported as if it had few resistance genes, but as not assessed. The answers for the other
22 compare as before.

This says that the change did what it was for, not how good the workflow is: it was
made because of these isolates. That would need others, that no change was based on.

## For a real validation

This shows the mechanics. A real one would also need, among other things:

- goals and numbers of isolates that follow from what the workflow is for
- isolates like those it will be used on, sequenced in the same laboratory in the same way
- answers from a reference method, such as susceptibility tests
- repeats, to see whether the same isolate gives the same result
- containers fixed by digest: the hash has their names and versions, not their contents
