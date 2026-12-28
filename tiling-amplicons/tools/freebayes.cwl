cwlVersion: v1.2
class: CommandLineTool
label: Find differences from the reference (freebayes)
doc: |
  Lists the bases that differ from the reference in at least some of the reads,
  and the depth of every position.
baseCommand: freebayes
requirements:
  # freebayes writes an index next to the reference
  InitialWorkDirRequirement:
    listing: [$(inputs.reference)]
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/freebayes:1.3.10--hbefcdb2_0
  ResourceRequirement:
    coresMin: 1
    ramMin: 2048
inputs:
  reads:
    type: File
    secondaryFiles: [.bai]
    inputBinding: {position: 2}
  reference:
    type: File
    inputBinding: {prefix: --fasta-reference, position: 1}
  min_frequency:
    type: float
    doc: Ignore bases in a smaller share of the reads.
    inputBinding: {prefix: --min-alternate-fraction, position: 1}
  min_count:
    type: int
    doc: Ignore bases in fewer reads.
    default: 10
    inputBinding: {prefix: --min-alternate-count, position: 1}
  min_depth:
    type: int
    inputBinding: {prefix: --min-coverage, position: 1}
arguments:
  # Mixtures of any proportion, not one or two copies of a chromosome
  - {prefix: --ploidy, valueFrom: "1"}
  - --pooled-continuous
  - --gvcf
  - {prefix: --gvcf-dont-use-chunk, valueFrom: "true"}
stdout: variants.g.vcf
outputs:
  gvcf:
    type: stdout
