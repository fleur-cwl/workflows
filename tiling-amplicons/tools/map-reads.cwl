cwlVersion: v1.2
class: CommandLineTool
label: Map read pairs to a genome (BWA-MEM2)
baseCommand: sh
hints:
  # bwa-mem2 2.2.1 and samtools
  DockerRequirement:
    dockerPull: quay.io/biocontainers/mulled-v2-e5d375990341c5aef3c9aff74f96f66f65375ef6:2cdf6bf1e92acbeb9b2834b1c58754167173a410-0
  ResourceRequirement:
    coresMin: 4
    ramMin: 4096
inputs:
  script:
    type: File
    default: {class: File, location: map_reads.sh}
    inputBinding: {position: 0}
  genome:
    type: File
    doc: FASTA file, with bwa-mem2's index.
    secondaryFiles: [.bwt.2bit.64, .ann, .amb, .pac, ".0123"]
    inputBinding: {position: 2}
  r1:
    type: File
    inputBinding: {position: 3}
  r2:
    type: File
    inputBinding: {position: 4}
arguments:
  - {valueFrom: $(runtime.cores), position: 1}
outputs:
  mapped_reads:
    type: File
    doc: BAM file, sorted by position.
    outputBinding: {glob: mapped.bam}
