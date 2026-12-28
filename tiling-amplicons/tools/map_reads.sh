#!/bin/sh
# Map read pairs to a genome, and sort them by position into mapped.bam.
# Usage: map_reads.sh THREADS GENOME R1 R2
set -eu
# Without pipefail, which not every sh has, a failure of bwa-mem2 would go unnoticed
# -K: the same results with any number of threads
{ bwa-mem2 mem -v 1 -K 100000000 -t "$1" "$2" "$3" "$4" || touch failed; } | samtools sort --no-PG -@ 1 -m 500M -o mapped.bam -
[ ! -e failed ]
