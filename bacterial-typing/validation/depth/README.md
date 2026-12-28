# How much sequencing does the workflow need?

An experiment for development: six isolates that the workflow got wholly right at
30x (two of each species), with their reads cut to 5x to 25x. It is to help choose
QC limits for the workflow, not to set them.

The workflow has since changed: it now needs the genome size, partly because of these
results. To repeat the experiment, use the workflow and `evidence.db` of the commit
that added this file.

```bash
depth/run.py evidence.db
```

```bash
depth/analyse.py evidence.db
```

This took 41 minutes with 16 CPUs. It runs one depth at a time and deletes the reads
and intermediate files after each, so it needs little space. `results.tsv` has every
result, and `reads.tsv` what trimming and shovill did to the reads, also for the 24
isolates at 30x.

## Results

Depths are of the raw reads; trimming takes about 3 to 15% of these good ones. As it is, the
workflow lets shovill guess the genome's size. Where shovill then dropped reads, the
isolate was run again with the right size given.

| Raw depth | Failed runs | Sequence type | Genes found, of 37 | Genome covered | With the size given: type | genes | covered |
|---|---|---|---|---|---|---|---|
| 5x | 5 of 6 | 0 of 6 | 0 | 0% | 0 of 6 | 17 | 2–11% |
| 8x | 2 of 6 | 0 of 6 | 3 | 0–2% | 1 of 6 | 26 | 13–96% |
| 10x | 0 | 0 of 6 | 9 | 0–3% | 3 of 6 | 32 | 57–98% |
| 15x | 0 | 5 of 6 | 33 | 93–98% | (one isolate) | | |
| 20x | 0 | 4 of 6 | 34 | 97–98% | not needed | | |
| 25x | 0 | 6 of 6 | 34 | 98% | not needed | | |
| 30x | 0 | 6 of 6 | 37 | 98% | not needed | | |

- **The size guess does the most harm at 10x and below.** It counts sequences seen
  more than 10 times, so it was 0.01 to 0.16 Mb for genomes of 3 to 5 Mb. shovill
  then took the depth to be very high, and dropped half to 94% of the few reads there were.
- **What the workflow reports holds up; what it doesn't report may not.** In these 55
  runs it never gave a wrong sequence type, only none, and never an unexpected gene.
  It did miss genes. (One isolate at 20x had the status `NOVEL`, though its type is known.)
- **One bad isolate stops the whole batch.** When an assembly comes out empty, the
  run fails, and with it every other isolate in it.
- **A good assembly can still miss genes.** 1297 lacks `aadA5`, `dfrA17` and `sul1` at
  15x, 20x and 25x, with 97 to 98% of the genome covered. They are on a plasmid that
  is sequenced about as deeply as the chromosome; the cause wasn't found. No limit
  on depth or assembly size would have caught it, short of 30x.

## What it can't say

Six isolates, one try at each depth, and always the start of the same files, so the
depths aren't independent. All were good reads: poor ones, as in 1327 and 775, may
do worse at the same depth. The isolates were chosen because they were right at 30x,
so the results at 30x are no evidence of anything.
