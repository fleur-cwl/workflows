cwlVersion: v1.2
class: CommandLineTool
label: Make the consensus genome (bcftools)
baseCommand: sh
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/bcftools:1.23.1--hb2cee57_0
  ResourceRequirement:
    coresMin: 1
    ramMin: 1024
inputs:
  script:
    type: File
    default: {class: File, location: make_consensus.sh}
    inputBinding: {position: 0}
  reference:
    type: File
    inputBinding: {position: 1}
  variants:
    type: File
    inputBinding: {position: 2}
  mask:
    type: File
    inputBinding: {position: 3}
  name:
    type: string
    doc: Name of the sample.
    inputBinding: {position: 4}
outputs:
  consensus:
    type: File
    outputBinding: {glob: $(inputs.name).fasta}
  vcf:
    type: File
    outputBinding: {glob: $(inputs.name).vcf.gz}
