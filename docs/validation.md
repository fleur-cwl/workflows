# Validation demo

How often does a workflow get the right answer, and how sure is that? This shows how
the evidence can be built up a batch at a time, with
[bacterial typing](bacterial-typing.md) as the example.

!!! warning "Not a validation"

    The number of isolates and the goals were chosen to show the method, not to support
    any use of the workflow.

[Open the report](assets/validation-report.html){ .md-button .md-button--primary }

## How it works

1. **Plan first.** 24 isolates of *E. coli*, *Klebsiella pneumoniae* and *S. aureus*
   that have both short reads and finished genomes, from
   [FDA-ARGOS](https://www.ncbi.nlm.nih.gov/bioproject/231221), picked by a rule
   rather than by hand. The goals were set before the first run.
2. **Known answers by other means.** Resistance genes with AMRFinderPlus, and sequence
   types by exact matches with the public MLST alleles, both from the finished genomes.
3. **Run a batch, export, report.** Fleur runs six isolates at a time and exports the
   results to a database, which `report.py` compares with the known answers.
4. **Watch the interval narrow, but judge once,** when all 24 are there.

Each run is recorded with the version of the workflow. When the workflow changes, the
count starts again.

## What came out

| | Right | 95% interval | Goal: at least 75% |
|---|---|---|---|
| Sequence type | 23 of 24 | 79% to 100% | met |
| No resistance gene missed | 18 of 24 | 53% to 90% | not met |
| No unexpected resistance gene | 16 of 24 | 45% to 84% | not met |

Three kinds of reasons are behind the differences:

- **Another name for the same gene**, in four isolates. abricate names two genes
  differently from AMRFinderPlus, even on the finished genomes.
- **A gene that isn't in the assembly**, in three. In two of them, many reads were
  poor and little was left after trimming. One assembly had only 3% of the
  genome, and the run still succeeded.
- **A finished genome that is probably incomplete**, in four: the reads have
  sequences, likely plasmids, that it lacks.

One isolate is in two of these. They don't change the count, as the rules were set
beforehand, but they show what to improve before gathering new evidence.

These are the results of the first version of the workflow. It now checks the quality of
each isolate, and shovill is given the size of the genome. On the same isolates, one of
the two poor ones is now right, the other is reported as not assessed, and the rest are
as before.

The [README](https://github.com/fleur-cwl/workflows/tree/main/bacterial-typing/validation#readme)
has the commands to run it, the rules, and what a real validation would need besides.
