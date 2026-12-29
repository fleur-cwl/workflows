cwlVersion: v1.2
class: CommandLineTool
label: Decide what goes into the consensus genome
doc: |
  Sorts the differences into those that nearly all reads have (fixed) and those
  that only some have (ambiguous), and lists the positions with too few reads. Bases
  that only the reads of one strand have are errors, and left out, except where amplicons
  overlap. Mixed positions with too few reads on a strand to tell are kept, and marked in
  the VCF (StrandCheck=few_reads).
baseCommand: python3
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/align_trim:2.0.0--pyhdfd78af_0
  ResourceRequirement:
    coresMin: 1
    ramMin: 1024
inputs:
  script:
    type: File
    default: {class: File, location: select_variants.py}
    inputBinding: {position: 0}
  gvcf:
    type: File
    inputBinding: {position: 1}
  primer_bed:
    type: File
    inputBinding: {position: 2}
  min_depth:
    type: int
    inputBinding: {prefix: --min-depth, position: 3}
  min_frequency:
    type: float
    inputBinding: {prefix: --min-frequency, position: 3}
  fixed_frequency:
    type: float
    inputBinding: {prefix: --fixed-frequency, position: 3}
  min_strand_frequency:
    type: float
    inputBinding: {prefix: --min-strand-frequency, position: 3}
outputs:
  variants:
    type: File
    outputBinding: {glob: consensus.vcf}
  mask:
    type: File
    doc: Positions with too few reads.
    outputBinding: {glob: mask.txt}
