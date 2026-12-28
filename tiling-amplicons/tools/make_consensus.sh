#!/bin/sh
# Apply the selected variants to the reference: first the ambiguous ones, as IUPAC
# codes such as Y for C or T, then the fixed ones. Positions with too few reads become N.
# Usage: make_consensus.sh REFERENCE VARIANTS MASK NAME
set -eu
cp "$1" reference.fasta
bcftools norm --fasta-ref reference.fasta --output-type z --output "$4.vcf.gz" "$2"
for kind in ambiguous fixed; do
  bcftools view --include "INFO/ConsensusTag=\"$kind\"" --output-type z --output $kind.vcf.gz "$4.vcf.gz"
  bcftools index $kind.vcf.gz
done
bcftools consensus --iupac-codes --samples - --fasta-ref reference.fasta ambiguous.vcf.gz > ambiguous.fasta
bcftools consensus --samples - --mask "$3" --fasta-ref ambiguous.fasta fixed.vcf.gz > fixed.fasta
# One sequence: named after the sample. More, as of a virus in segments: sample and segment.
awk -v name="$4" -v n="$(grep -c '>' fixed.fasta)" \
  '/^>/ {print ">" name (n > 1 ? "_" substr($1, 2) : ""); next} {print}' fixed.fasta > "$4.fasta"
