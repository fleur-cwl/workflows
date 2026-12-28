# Development

How do we find out what goes wrong in a workflow, and whether a change makes it better?
This shows how, with [bacterial typing](bacterial-typing.md) as the example.

!!! warning "Development, not validation"

    The workflow is changed because of what these isolates show, so it will look better on
    them than on others. The known answers have errors too.

[Open the report](assets/typing-development.html){ .md-button .md-button--primary }

## How it works

1. **Run** 24 isolates of *E. coli*, *Klebsiella pneumoniae* and *S. aureus* that have both
   short reads and finished genomes, from
   [FDA-ARGOS](https://www.ncbi.nlm.nih.gov/bioproject/231221).
2. **Compare** with known answers, found in the finished genomes by other means:
   AMRFinderPlus, and exact matches with the public MLST alleles.
3. **Find out why** each isolate differs.
4. **Change one thing, and run the same isolates again.** Fleur records the version of the
   workflow with each run, so the report can say what got better and what got worse.

Another 24 isolates are held out: they aren't used until the workflow is finished, to see
how it does on isolates that didn't shape it.

## Rounds so far

| Version | Right | With differences | Not assessed |
|---|---|---|---|
| 1. As it was | 14 | 10 | 0 |
| 2. Genome size and quality checks | 15 | 8 | 1 |

In the first round, one isolate had an assembly of only 3% of its genome. The run still
succeeded, and it looked like an isolate with few resistance genes. Now it is reported as
not assessed, and another poor one is right.

Of the eight that still differ, four have a gene that abricate gives another name than
AMRFinderPlus does, one of which also lacks two genes. The other four have finished genomes
that are probably incomplete.

The [README](https://github.com/fleur-cwl/workflows/tree/main/bacterial-typing/development#readme)
has the commands, the rules, and what a validation would need.
